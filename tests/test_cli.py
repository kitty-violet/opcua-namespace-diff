from pathlib import Path

from typer.testing import CliRunner

from opcua_namespace_diff.cli import app

runner = CliRunner()


def test_diff_cli_writes_report_and_json(tmp_path: Path) -> None:
    before = Path("examples/before.json").resolve()
    after = Path("examples/after.json").resolve()
    report = tmp_path / "report.md"
    json_out = tmp_path / "diff.json"

    result = runner.invoke(
        app,
        ["diff", str(before), str(after), "--out", str(report), "--json-out", str(json_out)],
    )

    assert result.exit_code == 0, result.output
    assert report.exists()
    assert json_out.exists()
    assert "reference_changed" in result.output


def test_diff_cli_fail_on_change_returns_two() -> None:
    before = Path("examples/before.json").resolve()
    after = Path("examples/after.json").resolve()

    result = runner.invoke(app, ["diff", str(before), str(after), "--fail-on-change"])

    assert result.exit_code == 2
