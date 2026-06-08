# OPC UA Namespace Diff

Read-only OPC UA namespace snapshots and JSON diffs for industrial change reviews.

Use it before firmware upgrades, production-line retrofits, SCADA/MES/IIoT synchronization, and acceptance testing to answer: which nodes were added, removed, changed, or rewired through references?

## Safety

OPC UA Namespace Diff is a read-only inspection tool.

The `snapshot` command browses the OPC UA address space only. It does not subscribe to values, write node values, call methods, modify server state, or control equipment.

Do not pass passwords directly on the command line. Use `--password-env` to read the password from an environment variable. Connection credentials are never written to snapshots, diff reports, logs, or generated HTML.

## Install

```bash
pip install opcua-namespace-diff
```

For local development:

```bash
git clone https://github.com/kitty-violet/opcua-namespace-diff.git
cd opcua-namespace-diff
python -m pip install -e ".[dev]"
```

## Quick Start

Compare the included example snapshots:

```bash
opcua-namespace-diff diff examples/before.json examples/after.json --out examples/diff_report.md
```

Capture a read-only snapshot from a local test server:

```bash
opcua-namespace-diff snapshot --endpoint opc.tcp://localhost:4840 --root-node i=85 --max-depth 4 --out before.json
```

Use environment variables for passwords:

```bash
set OPCUA_PASSWORD=example-password
opcua-namespace-diff snapshot --endpoint opc.tcp://localhost:4840 --username EXAMPLE_USERNAME --password-env OPCUA_PASSWORD --out snapshot.json
```

## CLI

```bash
opcua-namespace-diff snapshot \
  --endpoint opc.tcp://localhost:4840 \
  --root-node i=85 \
  --max-depth 4 \
  --max-nodes 5000 \
  --timeout 10 \
  --username EXAMPLE_USERNAME \
  --password-env OPCUA_PASSWORD \
  --out snapshot.json
```

```bash
opcua-namespace-diff diff before.json after.json \
  --ignore-display-name \
  --ignore-description \
  --ignore-namespace 3 \
  --ignore-nodeid-pattern "Diagnostics" \
  --out diff_report.html \
  --json-out diff.json \
  --fail-on-change
```

`--fail-on-change` returns exit code `2` when any difference is found, which makes the tool useful in CI gates.

## Snapshot Schema

Each node in a snapshot contains:

```text
node_id
browse_name
display_name
node_class
data_type
value_rank
access_level
user_access_level
historizing
description
references
browse_path
namespace_uri
```

The root snapshot also stores `schema_version`, `generated_at`, `endpoint`, `root_node`, `max_depth`, `metadata`, and `nodes`.

## Diff Types

`added`: a node appears in the after snapshot but not the before snapshot.

`removed`: a node appears in the before snapshot but not the after snapshot.

`changed`: one or more node fields changed, with old and new values shown.

`reference_changed`: a node's browse references changed, such as `HasComponent`, `Organizes`, or `HasProperty`.

## Ignore Rules

You can suppress expected churn:

```bash
opcua-namespace-diff diff before.json after.json \
  --ignore-display-name \
  --ignore-description \
  --ignore-namespace urn:vendor:diagnostics \
  --ignore-nodeid-pattern "RuntimeOnly|Diagnostics"
```

Ignored nodes are removed from comparison, and references pointing to ignored nodes are also ignored.
For references whose target node is not present in the snapshot, namespace URI
ignore rules may not have enough metadata to match the target; use
`--ignore-nodeid-pattern` or namespace-index ignores for those external targets.

## Examples

The included `examples/before.json` and `examples/after.json` cover:

```text
added: ns=2;s=Line1.Speed
removed: ns=2;s=Line1.LegacyCounter
changed: DataType, DisplayName, Description, Historizing, AccessLevel
reference_changed: Line1 HasComponent target changed from Pressure to Speed
```

Generate Markdown:

```bash
opcua-namespace-diff diff examples/before.json examples/after.json --out examples/diff_report.md
```

Generate HTML and machine-readable JSON:

```bash
opcua-namespace-diff diff examples/before.json examples/after.json --out diff_report.html --json-out diff.json
```

## Development

```bash
python -m pip install -e ".[dev]"
ruff check .
pytest
```

## Roadmap

MVP: read-only snapshot, offline JSON diff, Markdown/HTML reports, ignore rules, tests.

v0.2: richer OPC UA browsing diagnostics, namespace URI table, optional certificate policy metadata.

v0.3: baseline approval files, CI diff gates, and richer report grouping by browse path.

## License

MIT
