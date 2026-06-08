from __future__ import annotations

import re
from dataclasses import dataclass, field

from opcua_namespace_diff.models import NamespaceNode, NamespaceSnapshot, Reference


def _namespace_index_from_node_id(node_id: str) -> str:
    match = re.search(r"(?:^|;)ns=(\d+)(?=;|$)", node_id)
    if match:
        return match.group(1)
    return "0"


def _normalize_namespace(namespace: str) -> str:
    text = namespace.strip()
    if text.startswith("ns="):
        return text[3:]
    return text


@dataclass(frozen=True)
class DiffFilter:
    ignore_display_name: bool = False
    ignore_description: bool = False
    ignore_namespaces: tuple[str, ...] = ()
    ignore_nodeid_patterns: tuple[str, ...] = ()
    _compiled_patterns: tuple[re.Pattern[str], ...] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "_compiled_patterns",
            tuple(re.compile(pattern) for pattern in self.ignore_nodeid_patterns),
        )

    @property
    def ignored_fields(self) -> set[str]:
        fields: set[str] = set()
        if self.ignore_display_name:
            fields.add("display_name")
        if self.ignore_description:
            fields.add("description")
        return fields

    def should_ignore_node(self, node: NamespaceNode) -> bool:
        return self.should_ignore_node_id(node.node_id, node.namespace_uri)

    def should_ignore_node_id(self, node_id: str, namespace_uri: str | None = None) -> bool:
        if self._matches_namespace(node_id, namespace_uri):
            return True
        return any(pattern.search(node_id) for pattern in self._compiled_patterns)

    def node_map(self, snapshot: NamespaceSnapshot) -> dict[str, NamespaceNode]:
        return {node.node_id: node for node in snapshot.nodes if not self.should_ignore_node(node)}

    def filter_references(
        self,
        references: list[Reference],
        ignored_node_ids: set[str],
    ) -> list[Reference]:
        return [
            ref
            for ref in references
            if ref.target_node_id not in ignored_node_ids
            and not self.should_ignore_node_id(ref.target_node_id)
        ]

    def _matches_namespace(self, node_id: str, namespace_uri: str | None = None) -> bool:
        if not self.ignore_namespaces:
            return False
        namespace_index = _namespace_index_from_node_id(node_id)
        ignored = {_normalize_namespace(item) for item in self.ignore_namespaces}
        return namespace_index in ignored or (
            namespace_uri is not None and namespace_uri in ignored
        )


DEFAULT_FILTER = DiffFilter()
