from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


def utc_now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class ChangeType(StrEnum):
    ADDED = "added"
    REMOVED = "removed"
    CHANGED = "changed"
    REFERENCE_CHANGED = "reference_changed"


class Reference(BaseModel):
    """A browse reference captured from an OPC UA node."""

    model_config = ConfigDict(extra="allow")

    reference_type: str
    target_node_id: str
    target_browse_name: str | None = None
    is_forward: bool = True

    def fingerprint(self) -> tuple[str, str, bool]:
        return (self.reference_type, self.target_node_id, self.is_forward)


class NamespaceNode(BaseModel):
    """Serializable node shape used by snapshot JSON files."""

    model_config = ConfigDict(extra="allow")

    node_id: str
    browse_name: str | None = None
    display_name: str | None = None
    node_class: str | None = None
    data_type: str | None = None
    value_rank: int | str | None = None
    access_level: Any = None
    user_access_level: Any = None
    historizing: bool | None = None
    description: str | None = None
    references: list[Reference] = Field(default_factory=list)
    browse_path: list[str] = Field(default_factory=list)
    namespace_uri: str | None = None

    @model_validator(mode="after")
    def strip_empty_browse_path(self) -> NamespaceNode:
        self.browse_path = [str(part) for part in self.browse_path if str(part)]
        return self


class NamespaceSnapshot(BaseModel):
    """A complete read-only namespace snapshot."""

    model_config = ConfigDict(extra="allow")

    schema_version: str = "1.0"
    generated_at: str = Field(default_factory=utc_now_iso)
    endpoint: str | None = None
    root_node: str = "i=85"
    max_depth: int | None = None
    nodes: list[NamespaceNode]
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def ensure_unique_node_ids(self) -> NamespaceSnapshot:
        seen: set[str] = set()
        duplicates: list[str] = []
        for node in self.nodes:
            if node.node_id in seen:
                duplicates.append(node.node_id)
            seen.add(node.node_id)
        if duplicates:
            duplicate_list = ", ".join(sorted(set(duplicates)))
            raise ValueError(f"snapshot contains duplicate node_id values: {duplicate_list}")
        return self

    def node_map(self) -> dict[str, NamespaceNode]:
        return {node.node_id: node for node in self.nodes}


class FieldChange(BaseModel):
    field: str
    old: Any
    new: Any


class ReferenceChange(BaseModel):
    added: list[Reference] = Field(default_factory=list)
    removed: list[Reference] = Field(default_factory=list)

    @property
    def has_changes(self) -> bool:
        return bool(self.added or self.removed)


class NodeDiff(BaseModel):
    change_type: ChangeType
    node_id: str
    before: NamespaceNode | None = None
    after: NamespaceNode | None = None
    field_changes: list[FieldChange] = Field(default_factory=list)
    reference_change: ReferenceChange | None = None


class DiffSummary(BaseModel):
    added: int = 0
    removed: int = 0
    changed: int = 0
    reference_changed: int = 0

    @property
    def total(self) -> int:
        return self.added + self.removed + self.changed + self.reference_changed


class DiffResult(BaseModel):
    generated_at: str = Field(default_factory=utc_now_iso)
    before_label: str | None = None
    after_label: str | None = None
    summary: DiffSummary
    diffs: list[NodeDiff] = Field(default_factory=list)

    @property
    def has_changes(self) -> bool:
        return self.summary.total > 0
