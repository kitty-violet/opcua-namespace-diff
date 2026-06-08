from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jinja2 import Environment
from markupsafe import Markup, escape

from opcua_namespace_diff.models import ChangeType, DiffResult, NodeDiff, Reference


def write_report(result: DiffResult, path: str | Path) -> None:
    report_path = Path(path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    if report_path.suffix.lower() in {".html", ".htm"}:
        content = render_html(result)
    else:
        content = render_markdown(result)
    report_path.write_text(content, encoding="utf-8")


def write_diff_json(result: DiffResult, path: str | Path) -> None:
    report_path = Path(path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(result.model_dump(mode="json", exclude_none=True), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def render_markdown(result: DiffResult) -> str:
    lines = [
        "# OPC UA Namespace Diff Report",
        "",
        f"Generated: {result.generated_at}",
        f"Before: {_text(result.before_label)}",
        f"After: {_text(result.after_label)}",
        "",
        "## Summary",
        "",
        "| Type | Count |",
        "| --- | ---: |",
        f"| Added | {result.summary.added} |",
        f"| Removed | {result.summary.removed} |",
        f"| Changed | {result.summary.changed} |",
        f"| Reference changed | {result.summary.reference_changed} |",
        "",
    ]
    lines.extend(_node_table("Added Nodes", _by_type(result, ChangeType.ADDED), use_after=True))
    lines.extend(
        _node_table("Removed Nodes", _by_type(result, ChangeType.REMOVED), use_after=False)
    )
    lines.extend(_field_change_table(_by_type(result, ChangeType.CHANGED)))
    lines.extend(_reference_change_table(_by_type(result, ChangeType.REFERENCE_CHANGED)))
    return "\n".join(lines).rstrip() + "\n"


def render_html(result: DiffResult) -> str:
    env = Environment(autoescape=True)
    template = env.from_string(
        """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>OPC UA Namespace Diff Report</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 2rem; color: #1f2937; }
    h1, h2 { color: #111827; }
    table { border-collapse: collapse; width: 100%; margin: 1rem 0 2rem; }
    th, td { border: 1px solid #d1d5db; padding: 0.45rem 0.6rem; text-align: left; }
    th { background: #f3f4f6; }
    code { background: #f3f4f6; padding: 0.1rem 0.25rem; border-radius: 3px; }
    .muted { color: #6b7280; }
  </style>
</head>
<body>
  <h1>OPC UA Namespace Diff Report</h1>
  <p class="muted">Generated: {{ result.generated_at }}</p>
  <p><strong>Before:</strong> {{ result.before_label or "n/a" }}</p>
  <p><strong>After:</strong> {{ result.after_label or "n/a" }}</p>

  <h2>Summary</h2>
  <table>
    <tr><th>Type</th><th>Count</th></tr>
    <tr><td>Added</td><td>{{ result.summary.added }}</td></tr>
    <tr><td>Removed</td><td>{{ result.summary.removed }}</td></tr>
    <tr><td>Changed</td><td>{{ result.summary.changed }}</td></tr>
    <tr><td>Reference changed</td><td>{{ result.summary.reference_changed }}</td></tr>
  </table>

  {{ node_table("Added Nodes", by_type("added"), true) }}
  {{ node_table("Removed Nodes", by_type("removed"), false) }}
  {{ field_table(by_type("changed")) }}
  {{ reference_table(by_type("reference_changed")) }}
</body>
</html>
"""
    )
    return template.render(
        result=result,
        by_type=lambda change_type: _by_type(result, ChangeType(change_type)),
        node_table=lambda title, diffs, use_after: Markup(
            "\n".join(_node_table(title, diffs, use_after=use_after, html=True))
        ),
        field_table=lambda diffs: Markup("\n".join(_field_change_table(diffs, html=True))),
        reference_table=lambda diffs: Markup("\n".join(_reference_change_table(diffs, html=True))),
    )


def _by_type(result: DiffResult, change_type: ChangeType) -> list[NodeDiff]:
    return [diff for diff in result.diffs if diff.change_type is change_type]


def _node_table(
    title: str,
    diffs: list[NodeDiff],
    *,
    use_after: bool,
    html: bool = False,
) -> list[str]:
    if html:
        lines = [f"<h2>{title}</h2>"]
        if not diffs:
            return lines + ["<p class=\"muted\">No nodes.</p>"]
        lines.append("<table><tr><th>NodeId</th><th>BrowseName</th><th>NodeClass</th><th>Path</th></tr>")
        for diff in diffs:
            node = diff.after if use_after else diff.before
            if node is None:
                continue
            lines.append(
                "<tr>"
                f"<td><code>{_html(node.node_id)}</code></td>"
                f"<td>{_html(node.browse_name)}</td>"
                f"<td>{_html(node.node_class)}</td>"
                f"<td>{_html(' / '.join(node.browse_path))}</td>"
                "</tr>"
            )
        lines.append("</table>")
        return lines

    lines = [f"## {title}", ""]
    if not diffs:
        return lines + ["No nodes.", ""]
    lines.extend(["| NodeId | BrowseName | NodeClass | Path |", "| --- | --- | --- | --- |"])
    for diff in diffs:
        node = diff.after if use_after else diff.before
        if node is None:
            continue
        lines.append(
            f"| `{_text(node.node_id)}` | {_text(node.browse_name)} | "
            f"{_text(node.node_class)} | {_text(' / '.join(node.browse_path))} |"
        )
    lines.append("")
    return lines


def _field_change_table(diffs: list[NodeDiff], *, html: bool = False) -> list[str]:
    if html:
        lines = ["<h2>Field Changes</h2>"]
        if not diffs:
            return lines + ["<p class=\"muted\">No field changes.</p>"]
        lines.append(
            "<table><tr><th>NodeId</th><th>Field</th><th>Before</th><th>After</th></tr>"
        )
        for diff in diffs:
            for change in diff.field_changes:
                lines.append(
                    "<tr>"
                    f"<td><code>{_html(diff.node_id)}</code></td>"
                    f"<td>{_html(change.field)}</td>"
                    f"<td>{_html(_value(change.old))}</td>"
                    f"<td>{_html(_value(change.new))}</td>"
                    "</tr>"
                )
        lines.append("</table>")
        return lines

    lines = ["## Field Changes", ""]
    if not diffs:
        return lines + ["No field changes.", ""]
    lines.extend(["| NodeId | Field | Before | After |", "| --- | --- | --- | --- |"])
    for diff in diffs:
        for change in diff.field_changes:
            lines.append(
                f"| `{_text(diff.node_id)}` | {_text(change.field)} | "
                f"{_text(_value(change.old))} | {_text(_value(change.new))} |"
            )
    lines.append("")
    return lines


def _reference_change_table(diffs: list[NodeDiff], *, html: bool = False) -> list[str]:
    if html:
        lines = ["<h2>Reference Changes</h2>"]
        if not diffs:
            return lines + ["<p class=\"muted\">No reference changes.</p>"]
        lines.append("<table><tr><th>NodeId</th><th>Direction</th><th>Reference</th></tr>")
        for diff in diffs:
            for direction, refs in _reference_rows(diff):
                lines.append(
                    "<tr>"
                    f"<td><code>{_html(diff.node_id)}</code></td>"
                    f"<td>{direction}</td>"
                    f"<td>{_html(_format_reference(refs))}</td>"
                    "</tr>"
                )
        lines.append("</table>")
        return lines

    lines = ["## Reference Changes", ""]
    if not diffs:
        return lines + ["No reference changes.", ""]
    lines.extend(["| NodeId | Direction | Reference |", "| --- | --- | --- |"])
    for diff in diffs:
        for direction, ref in _reference_rows(diff):
            reference = _text(_format_reference(ref))
            lines.append(f"| `{_text(diff.node_id)}` | {direction} | {reference} |")
    lines.append("")
    return lines


def _reference_rows(diff: NodeDiff) -> list[tuple[str, Reference]]:
    if diff.reference_change is None:
        return []
    rows: list[tuple[str, Reference]] = []
    rows.extend(("added", ref) for ref in diff.reference_change.added)
    rows.extend(("removed", ref) for ref in diff.reference_change.removed)
    return rows


def _format_reference(ref: Reference) -> str:
    direction = "->" if ref.is_forward else "<-"
    browse = f" ({ref.target_browse_name})" if ref.target_browse_name else ""
    return f"{ref.reference_type} {direction} {ref.target_node_id}{browse}"


def _value(value: Any) -> str:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    if value is None:
        return ""
    return str(value)


def _text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value)
    return text.replace("\n", " ").replace("|", "\\|")


def _html(value: Any) -> str:
    if value is None:
        return ""
    return str(escape(str(value).replace("\n", " ")))
