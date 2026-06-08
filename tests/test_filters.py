from opcua_namespace_diff.filters import DiffFilter
from opcua_namespace_diff.models import NamespaceNode


def test_namespace_filter_matches_index_and_uri() -> None:
    by_index = NamespaceNode(node_id="ns=4;s=Vendor.Node")
    by_uri = NamespaceNode(node_id="ns=2;s=Vendor.Node", namespace_uri="urn:vendor")

    assert DiffFilter(ignore_namespaces=("4",)).should_ignore_node(by_index)
    assert DiffFilter(ignore_namespaces=("urn:vendor",)).should_ignore_node(by_uri)


def test_nodeid_pattern_filter() -> None:
    node = NamespaceNode(node_id="ns=2;s=Internal.Diagnostics.Counter")

    assert DiffFilter(ignore_nodeid_patterns=(r"Diagnostics",)).should_ignore_node(node)


def test_filter_references_can_ignore_external_target_by_pattern() -> None:
    refs = [
        {
            "reference_type": "HasComponent",
            "target_node_id": "ns=2;s=RuntimeOnly.External",
            "is_forward": True,
        }
    ]
    parsed_refs = [NamespaceNode(node_id="ns=2;s=Owner", references=refs).references[0]]

    filtered = DiffFilter(ignore_nodeid_patterns=(r"RuntimeOnly",)).filter_references(
        parsed_refs,
        ignored_node_ids=set(),
    )

    assert filtered == []
