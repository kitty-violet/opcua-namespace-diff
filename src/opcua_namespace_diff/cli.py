from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.table import Table

from opcua_namespace_diff.client import capture_namespace_snapshot
from opcua_namespace_diff.diff import diff_snapshots
from opcua_namespace_diff.filters import DiffFilter
from opcua_namespace_diff.report import write_diff_json, write_report
from opcua_namespace_diff.security import read_password_from_env
from opcua_namespace_diff.snapshot import load_snapshot, save_snapshot

app = typer.Typer(
    help="Read-only OPC UA namespace snapshots and JSON diffs.",
    no_args_is_help=True,
)
console = Console()


@app.command()
def snapshot(
    endpoint: Annotated[str, typer.Option("--endpoint", help="OPC UA endpoint URL.")],
    root_node: Annotated[str, typer.Option("--root-node", help="Root NodeId to browse.")] = "i=85",
    max_depth: Annotated[int, typer.Option("--max-depth", min=0)] = 4,
    max_nodes: Annotated[int, typer.Option("--max-nodes", min=1)] = 5000,
    timeout: Annotated[float, typer.Option("--timeout", min=0.1)] = 10.0,
    username: Annotated[
        Optional[str],
        typer.Option("--username", help="Optional username."),
    ] = None,
    password_env: Annotated[
        Optional[str],
        typer.Option("--password-env", help="Read the password from this environment variable."),
    ] = None,
    out: Annotated[Path, typer.Option("--out", help="Output snapshot JSON path.")] = Path(
        "snapshot.json"
    ),
) -> None:
    """Capture a read-only namespace snapshot from an OPC UA server."""

    try:
        password = read_password_from_env(password_env)
        captured = asyncio.run(
            capture_namespace_snapshot(
                endpoint=endpoint,
                root_node=root_node,
                max_depth=max_depth,
                max_nodes=max_nodes,
                timeout=timeout,
                username=username,
                password=password,
            )
        )
        save_snapshot(captured, out)
    except Exception as exc:
        console.print(f"[red]snapshot failed:[/red] {exc}")
        raise typer.Exit(1) from exc

    console.print(f"[green]snapshot saved:[/green] {out} ({len(captured.nodes)} nodes)")


@app.command("diff")
def diff_command(
    before: Annotated[Path, typer.Argument(help="Before snapshot JSON.")],
    after: Annotated[Path, typer.Argument(help="After snapshot JSON.")],
    ignore_display_name: Annotated[
        bool,
        typer.Option("--ignore-display-name", help="Ignore DisplayName changes."),
    ] = False,
    ignore_description: Annotated[
        bool,
        typer.Option("--ignore-description", help="Ignore Description changes."),
    ] = False,
    ignore_namespace: Annotated[
        Optional[list[str]],
        typer.Option(
            "--ignore-namespace",
            help="Ignore a namespace index or URI. Can be repeated.",
        ),
    ] = None,
    ignore_nodeid_pattern: Annotated[
        Optional[list[str]],
        typer.Option(
            "--ignore-nodeid-pattern",
            help="Ignore NodeIds matching this regex. Can be repeated.",
        ),
    ] = None,
    out: Annotated[
        Optional[Path],
        typer.Option("--out", help="Write Markdown or HTML report based on file extension."),
    ] = None,
    json_out: Annotated[
        Optional[Path],
        typer.Option("--json-out", help="Write machine-readable diff JSON."),
    ] = None,
    fail_on_change: Annotated[
        bool,
        typer.Option("--fail-on-change", help="Return exit code 2 when any change is found."),
    ] = False,
) -> None:
    """Compare two snapshot JSON files."""

    diff_filter = DiffFilter(
        ignore_display_name=ignore_display_name,
        ignore_description=ignore_description,
        ignore_namespaces=tuple(ignore_namespace or ()),
        ignore_nodeid_patterns=tuple(ignore_nodeid_pattern or ()),
    )
    try:
        before_snapshot = load_snapshot(before)
        after_snapshot = load_snapshot(after)
        result = diff_snapshots(
            before_snapshot,
            after_snapshot,
            diff_filter,
            before_label=str(before),
            after_label=str(after),
        )
        if out:
            write_report(result, out)
        if json_out:
            write_diff_json(result, json_out)
    except Exception as exc:
        console.print(f"[red]diff failed:[/red] {exc}")
        raise typer.Exit(1) from exc

    _print_summary(result.summary)
    if out:
        console.print(f"[green]report saved:[/green] {out}")
    if json_out:
        console.print(f"[green]json diff saved:[/green] {json_out}")
    if fail_on_change and result.has_changes:
        raise typer.Exit(2)


def _print_summary(summary) -> None:
    table = Table(title="OPC UA Namespace Diff")
    table.add_column("Type")
    table.add_column("Count", justify="right")
    table.add_row("added", str(summary.added))
    table.add_row("removed", str(summary.removed))
    table.add_row("changed", str(summary.changed))
    table.add_row("reference_changed", str(summary.reference_changed))
    console.print(table)


if __name__ == "__main__":
    app()
