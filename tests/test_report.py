from pathlib import Path

from opcua_namespace_diff.diff import diff_snapshots
from opcua_namespace_diff.models import NamespaceNode, NamespaceSnapshot
from opcua_namespace_diff.report import render_html, render_markdown, write_diff_json, write_report


def test_markdown_report_contains_summary_and_old_new_values(tmp_path: Path) -> None:
    before = NamespaceSnapshot(nodes=[NamespaceNode(node_id="ns=2;s=Temp", data_type="Float")])
    after = NamespaceSnapshot(nodes=[NamespaceNode(node_id="ns=2;s=Temp", data_type="Double")])

    result = diff_snapshots(before, after)
    report = render_markdown(result)

    assert "| Changed | 1 |" in report
    assert "Float" in report
    assert "Double" in report


def test_html_report_escapes_node_text() -> None:
    before = NamespaceSnapshot(
        nodes=[NamespaceNode(node_id="ns=2;s=<Temp>", display_name="<Temp>")]
    )
    after = NamespaceSnapshot(
        nodes=[NamespaceNode(node_id="ns=2;s=<Temp>", display_name="<NewTemp>")]
    )

    html = render_html(diff_snapshots(before, after))

    assert "&lt;Temp&gt;" in html
    assert "<NewTemp>" not in html


def test_write_report_and_diff_json(tmp_path: Path) -> None:
    before = NamespaceSnapshot(nodes=[NamespaceNode(node_id="ns=2;s=A")])
    after = NamespaceSnapshot(
        nodes=[NamespaceNode(node_id="ns=2;s=A"), NamespaceNode(node_id="ns=2;s=B")]
    )
    result = diff_snapshots(before, after)
    report_path = tmp_path / "report.md"
    json_path = tmp_path / "diff.json"

    write_report(result, report_path)
    write_diff_json(result, json_path)

    assert report_path.read_text(encoding="utf-8").startswith("# OPC UA Namespace Diff Report")
    assert '"added": 1' in json_path.read_text(encoding="utf-8")
