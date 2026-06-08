from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from opcua_namespace_diff.models import NamespaceNode, NamespaceSnapshot
from opcua_namespace_diff.security import redact_sensitive_mapping, sanitize_endpoint


def load_snapshot(path: str | Path) -> NamespaceSnapshot:
    snapshot_path = Path(path)
    data = json.loads(snapshot_path.read_text(encoding="utf-8"))
    return NamespaceSnapshot.model_validate(data)


def save_snapshot(snapshot: NamespaceSnapshot, path: str | Path) -> None:
    snapshot_path = Path(path)
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    data = snapshot.model_dump(mode="json", exclude_none=True)
    snapshot_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def build_snapshot(
    *,
    nodes: list[NamespaceNode],
    endpoint: str | None = None,
    root_node: str = "i=85",
    max_depth: int | None = None,
    metadata: dict[str, Any] | None = None,
) -> NamespaceSnapshot:
    return NamespaceSnapshot(
        endpoint=sanitize_endpoint(endpoint),
        root_node=root_node,
        max_depth=max_depth,
        nodes=nodes,
        metadata=redact_sensitive_mapping(metadata or {}),
    )
