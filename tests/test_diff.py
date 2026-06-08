from opcua_namespace_diff.diff import diff_snapshots
from opcua_namespace_diff.filters import DiffFilter
from opcua_namespace_diff.models import ChangeType, NamespaceNode, NamespaceSnapshot, Reference


def make_snapshot(nodes: list[NamespaceNode]) -> NamespaceSnapshot:
    return NamespaceSnapshot(endpoint="opc.tcp://localhost:4840", nodes=nodes)


def node(node_id: str, **kwargs) -> NamespaceNode:
    return NamespaceNode(
        node_id=node_id,
        browse_name=kwargs.pop("browse_name", node_id),
        display_name=kwargs.pop("display_name", node_id),
        node_class=kwargs.pop("node_class", "Variable"),
        data_type=kwargs.pop("data_type", "Float"),
        value_rank=kwargs.pop("value_rank", -1),
        access_level=kwargs.pop("access_level", "CurrentRead"),
        user_access_level=kwargs.pop("user_access_level", "CurrentRead"),
        historizing=kwargs.pop("historizing", False),
        description=kwargs.pop("description", "Example node"),
        references=kwargs.pop("references", []),
        browse_path=kwargs.pop("browse_path", ["Objects", node_id]),
        namespace_uri=kwargs.pop("namespace_uri", "urn:example"),
        **kwargs,
    )


def test_detects_added_removed_changed_and_reference_changed() -> None:
    before = make_snapshot(
        [
            node(
                "ns=2;s=Line1",
                node_class="Object",
                references=[
                    Reference(
                        reference_type="HasComponent",
                        target_node_id="ns=2;s=Line1.Temp",
                        target_browse_name="2:Temp",
                    )
                ],
            ),
            node("ns=2;s=Line1.Temp", data_type="Float"),
            node("ns=2;s=Line1.Legacy", data_type="UInt16"),
        ]
    )
    after = make_snapshot(
        [
            node(
                "ns=2;s=Line1",
                node_class="Object",
                references=[
                    Reference(
                        reference_type="HasComponent",
                        target_node_id="ns=2;s=Line1.Temp",
                        target_browse_name="2:Temp",
                    ),
                    Reference(
                        reference_type="HasComponent",
                        target_node_id="ns=2;s=Line1.Speed",
                        target_browse_name="2:Speed",
                    ),
                ],
            ),
            node("ns=2;s=Line1.Temp", data_type="Double", access_level="CurrentReadWrite"),
            node("ns=2;s=Line1.Speed", data_type="Float"),
        ]
    )

    result = diff_snapshots(before, after)

    assert result.summary.added == 1
    assert result.summary.removed == 1
    assert result.summary.changed == 1
    assert result.summary.reference_changed == 1
    assert {diff.change_type for diff in result.diffs} == {
        ChangeType.ADDED,
        ChangeType.REMOVED,
        ChangeType.CHANGED,
        ChangeType.REFERENCE_CHANGED,
    }
    field_diff = next(diff for diff in result.diffs if diff.change_type is ChangeType.CHANGED)
    assert {change.field for change in field_diff.field_changes} == {"data_type", "access_level"}


def test_ignore_display_name_and_description() -> None:
    before = make_snapshot(
        [node("ns=2;s=Temp", display_name="Temperature", description="Old description")]
    )
    after = make_snapshot(
        [node("ns=2;s=Temp", display_name="Product Temperature", description="New description")]
    )

    without_filter = diff_snapshots(before, after)
    with_filter = diff_snapshots(
        before,
        after,
        DiffFilter(ignore_display_name=True, ignore_description=True),
    )

    assert without_filter.summary.changed == 1
    assert with_filter.summary.total == 0


def test_ignore_namespace_removes_node_and_related_references() -> None:
    before = make_snapshot(
        [
            node(
                "ns=2;s=Line1",
                node_class="Object",
                references=[
                    Reference(
                        reference_type="HasComponent",
                        target_node_id="ns=3;s=VendorDiagnostic",
                    )
                ],
            ),
            node("ns=3;s=VendorDiagnostic", namespace_uri="urn:vendor"),
        ]
    )
    after = make_snapshot([node("ns=2;s=Line1", node_class="Object", references=[])])

    result = diff_snapshots(before, after, DiffFilter(ignore_namespaces=("3",)))

    assert result.summary.total == 0


def test_ignore_nodeid_pattern() -> None:
    before = make_snapshot([node("ns=2;s=Line1.Temp"), node("ns=2;s=TmpRuntimeOnly")])
    after = make_snapshot([node("ns=2;s=Line1.Temp")])

    result = diff_snapshots(before, after, DiffFilter(ignore_nodeid_patterns=(r"Tmp",)))

    assert result.summary.total == 0
