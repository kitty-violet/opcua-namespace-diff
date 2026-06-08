from __future__ import annotations

from collections import deque
from typing import Any

from opcua_namespace_diff.models import NamespaceNode, Reference
from opcua_namespace_diff.security import sanitize_endpoint
from opcua_namespace_diff.snapshot import build_snapshot


def _plain(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (list, tuple, set)):
        return [_plain(item) for item in value]
    if hasattr(value, "Text"):
        return value.Text
    if hasattr(value, "Name"):
        namespace_index = getattr(value, "NamespaceIndex", None)
        if namespace_index is not None:
            return f"ns={namespace_index};{value.Name}"
        return value.Name
    if hasattr(value, "name"):
        return value.name
    if hasattr(value, "to_string"):
        return value.to_string()
    return str(value)


async def capture_namespace_snapshot(
    *,
    endpoint: str,
    root_node: str = "i=85",
    max_depth: int = 4,
    max_nodes: int = 5000,
    timeout: float = 10.0,
    username: str | None = None,
    password: str | None = None,
):
    """Capture a read-only namespace snapshot from an OPC UA server."""

    try:
        from asyncua import Client
    except ImportError as exc:  # pragma: no cover - exercised only without optional dependency
        raise RuntimeError("asyncua is required for the snapshot command") from exc

    client = Client(endpoint, timeout=timeout)
    if username:
        client.set_user(username)
    if password:
        client.set_password(password)

    await client.connect()
    nodes: list[NamespaceNode] = []
    try:
        start = client.get_node(root_node)
        queue = deque([(start, 0, [])])
        seen: set[str] = set()
        while queue and len(nodes) < max_nodes:
            node, depth, parent_path = queue.popleft()
            node_id = _node_id_to_string(node)
            if node_id in seen:
                continue
            seen.add(node_id)

            captured = await _capture_node(node, parent_path)
            nodes.append(captured)

            if depth >= max_depth:
                continue
            try:
                children = await node.get_children()
            except Exception:
                children = []
            child_path = captured.browse_path
            for child in children:
                queue.append((child, depth + 1, child_path))
    finally:
        await client.disconnect()

    return build_snapshot(
        nodes=nodes,
        endpoint=sanitize_endpoint(endpoint),
        root_node=root_node,
        max_depth=max_depth,
        metadata={
            "capture_mode": "read_only_browse",
            "max_nodes": max_nodes,
            "username_provided": bool(username),
        },
    )


async def _capture_node(node: Any, parent_path: list[str]) -> NamespaceNode:
    browse_name = _plain(await _try_read(node.read_browse_name))
    display_name = _plain(await _try_read(node.read_display_name))
    node_class = _plain(await _try_read(node.read_node_class))
    data_type = _plain(await _try_read(getattr(node, "read_data_type", None)))
    value_rank = _plain(await _try_read(getattr(node, "read_value_rank", None)))
    access_level = _plain(
        await _try_read(getattr(node, "get_access_level", None))
        or await _read_attribute_value(node, "AccessLevel")
    )
    user_access_level = _plain(
        await _try_read(getattr(node, "get_user_access_level", None))
        or await _read_attribute_value(node, "UserAccessLevel")
    )
    historizing = _plain(await _read_attribute_value(node, "Historizing"))
    description = _plain(await _try_read(getattr(node, "read_description", None)))
    references = await _read_references(node)
    path_name = browse_name or display_name or _node_id_to_string(node)
    return NamespaceNode(
        node_id=_node_id_to_string(node),
        browse_name=browse_name,
        display_name=display_name,
        node_class=node_class,
        data_type=data_type,
        value_rank=value_rank,
        access_level=access_level,
        user_access_level=user_access_level,
        historizing=historizing,
        description=description,
        references=references,
        browse_path=[*parent_path, str(path_name)],
    )


async def _read_references(node: Any) -> list[Reference]:
    try:
        from asyncua import ua

        refs = await node.get_references(direction=ua.BrowseDirection.Both)
    except Exception:
        return []

    references: list[Reference] = []
    for ref in refs:
        references.append(
            Reference(
                reference_type=_plain(getattr(ref, "ReferenceTypeId", None)) or "",
                target_node_id=_plain(getattr(ref, "NodeId", None)) or "",
                target_browse_name=_plain(getattr(ref, "BrowseName", None)),
                is_forward=bool(getattr(ref, "IsForward", True)),
            )
        )
    return references


async def _try_read(reader: Any) -> Any:
    if reader is None:
        return None
    try:
        return await reader()
    except Exception:
        return None


async def _read_attribute_value(node: Any, attribute_name: str) -> Any:
    try:
        from asyncua import ua

        attribute = getattr(ua.AttributeIds, attribute_name)
        data_value = await node.read_attribute(attribute, raise_on_bad_status=False)
        return data_value.Value.Value
    except Exception:
        return None


def _node_id_to_string(node: Any) -> str:
    node_id = getattr(node, "nodeid", None)
    if node_id is None:
        return str(node)
    if hasattr(node_id, "to_string"):
        return node_id.to_string()
    return str(node_id)
