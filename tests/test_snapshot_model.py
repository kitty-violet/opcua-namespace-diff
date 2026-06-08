import pytest

from opcua_namespace_diff.models import NamespaceNode, NamespaceSnapshot
from opcua_namespace_diff.security import redact_sensitive_mapping, sanitize_endpoint
from opcua_namespace_diff.snapshot import build_snapshot


def test_snapshot_rejects_duplicate_node_ids() -> None:
    with pytest.raises(ValueError, match="duplicate node_id"):
        NamespaceSnapshot(
            nodes=[
                NamespaceNode(node_id="ns=2;s=Temp"),
                NamespaceNode(node_id="ns=2;s=Temp"),
            ]
        )


def test_build_snapshot_redacts_endpoint_userinfo_and_metadata_secrets() -> None:
    snapshot = build_snapshot(
        endpoint="opc.tcp://engineer:secret@localhost:4840",
        nodes=[NamespaceNode(node_id="ns=2;s=Temp")],
        metadata={"username": "engineer", "password": "secret", "nested": {"token": "abc"}},
    )

    assert snapshot.endpoint == "opc.tcp://engineer:***@localhost:4840"
    assert snapshot.metadata["password"] == "***"
    assert snapshot.metadata["nested"]["token"] == "***"


def test_sanitize_endpoint_without_userinfo_is_unchanged() -> None:
    assert sanitize_endpoint("opc.tcp://localhost:4840") == "opc.tcp://localhost:4840"


def test_redact_sensitive_mapping_handles_lists() -> None:
    assert redact_sensitive_mapping([{"api_token": "abc"}, {"ok": "value"}]) == [
        {"api_token": "***"},
        {"ok": "value"},
    ]
