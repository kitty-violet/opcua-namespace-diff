from __future__ import annotations

from typing import Any

from opcua_namespace_diff.filters import DEFAULT_FILTER, DiffFilter
from opcua_namespace_diff.models import (
    ChangeType,
    DiffResult,
    DiffSummary,
    FieldChange,
    NamespaceNode,
    NamespaceSnapshot,
    NodeDiff,
    Reference,
    ReferenceChange,
)

COMPARE_FIELDS = (
    "browse_name",
    "display_name",
    "node_class",
    "data_type",
    "value_rank",
    "access_level",
    "user_access_level",
    "historizing",
    "description",
    "browse_path",
)


def diff_snapshots(
    before: NamespaceSnapshot,
    after: NamespaceSnapshot,
    diff_filter: DiffFilter = DEFAULT_FILTER,
    *,
    before_label: str | None = None,
    after_label: str | None = None,
) -> DiffResult:
    before_map = diff_filter.node_map(before)
    after_map = diff_filter.node_map(after)
    before_ignored = {node.node_id for node in before.nodes if node.node_id not in before_map}
    after_ignored = {node.node_id for node in after.nodes if node.node_id not in after_map}
    ignored_node_ids = before_ignored | after_ignored

    diffs: list[NodeDiff] = []

    for node_id in sorted(after_map.keys() - before_map.keys()):
        diffs.append(
            NodeDiff(change_type=ChangeType.ADDED, node_id=node_id, after=after_map[node_id])
        )

    for node_id in sorted(before_map.keys() - after_map.keys()):
        diffs.append(
            NodeDiff(change_type=ChangeType.REMOVED, node_id=node_id, before=before_map[node_id])
        )

    for node_id in sorted(before_map.keys() & after_map.keys()):
        before_node = before_map[node_id]
        after_node = after_map[node_id]
        field_changes = _compare_fields(before_node, after_node, diff_filter.ignored_fields)
        if field_changes:
            diffs.append(
                NodeDiff(
                    change_type=ChangeType.CHANGED,
                    node_id=node_id,
                    before=before_node,
                    after=after_node,
                    field_changes=field_changes,
                )
            )

        reference_change = _compare_references(
            diff_filter.filter_references(before_node.references, ignored_node_ids),
            diff_filter.filter_references(after_node.references, ignored_node_ids),
        )
        if reference_change.has_changes:
            diffs.append(
                NodeDiff(
                    change_type=ChangeType.REFERENCE_CHANGED,
                    node_id=node_id,
                    before=before_node,
                    after=after_node,
                    reference_change=reference_change,
                )
            )

    summary = DiffSummary(
        added=sum(1 for diff in diffs if diff.change_type is ChangeType.ADDED),
        removed=sum(1 for diff in diffs if diff.change_type is ChangeType.REMOVED),
        changed=sum(1 for diff in diffs if diff.change_type is ChangeType.CHANGED),
        reference_changed=sum(
            1 for diff in diffs if diff.change_type is ChangeType.REFERENCE_CHANGED
        ),
    )
    return DiffResult(
        before_label=before_label or before.endpoint,
        after_label=after_label or after.endpoint,
        summary=summary,
        diffs=diffs,
    )


def _compare_fields(
    before: NamespaceNode,
    after: NamespaceNode,
    ignored_fields: set[str],
) -> list[FieldChange]:
    changes: list[FieldChange] = []
    for field in COMPARE_FIELDS:
        if field in ignored_fields:
            continue
        old = _normalize_value(getattr(before, field))
        new = _normalize_value(getattr(after, field))
        if old != new:
            changes.append(FieldChange(field=field, old=old, new=new))
    return changes


def _compare_references(before: list[Reference], after: list[Reference]) -> ReferenceChange:
    before_refs = {ref.fingerprint(): ref for ref in before}
    after_refs = {ref.fingerprint(): ref for ref in after}
    added = [after_refs[key] for key in sorted(after_refs.keys() - before_refs.keys())]
    removed = [before_refs[key] for key in sorted(before_refs.keys() - after_refs.keys())]
    return ReferenceChange(added=added, removed=removed)


def _normalize_value(value: Any) -> Any:
    if isinstance(value, list):
        return [_normalize_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _normalize_value(value[key]) for key in sorted(value)}
    return value
