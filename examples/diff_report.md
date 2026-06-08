# OPC UA Namespace Diff Report

Generated: 2026-06-06T09:24:15Z
Before: examples\before.json
After: examples\after.json

## Summary

| Type | Count |
| --- | ---: |
| Added | 1 |
| Removed | 1 |
| Changed | 1 |
| Reference changed | 1 |

## Added Nodes

| NodeId | BrowseName | NodeClass | Path |
| --- | --- | --- | --- |
| `ns=2;s=Line1.Speed` | 2:Speed | Variable | Objects / Line1 / Speed |

## Removed Nodes

| NodeId | BrowseName | NodeClass | Path |
| --- | --- | --- | --- |
| `ns=2;s=Line1.LegacyCounter` | 2:LegacyCounter | Variable | Objects / Line1 / LegacyCounter |

## Field Changes

| NodeId | Field | Before | After |
| --- | --- | --- | --- |
| `ns=2;s=Line1.Temperature` | display_name | Temperature | Product Temperature |
| `ns=2;s=Line1.Temperature` | data_type | Float | Double |
| `ns=2;s=Line1.Temperature` | access_level | CurrentRead | CurrentRead \| CurrentWrite |
| `ns=2;s=Line1.Temperature` | historizing | False | True |
| `ns=2;s=Line1.Temperature` | description | Main tank temperature | Main tank product temperature |

## Reference Changes

| NodeId | Direction | Reference |
| --- | --- | --- |
| `ns=2;s=Line1` | added | HasComponent -> ns=2;s=Line1.Speed (2:Speed) |
| `ns=2;s=Line1` | removed | HasComponent -> ns=2;s=Line1.Pressure (2:Pressure) |
