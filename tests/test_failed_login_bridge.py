from uuid import UUID

from backend.security.audit_store import GhostAuditStore

from backend.monitoring.sentinel import SentinelService

from backend.monitoring.security_audit_bridge import (
    SecurityAuditBridge
)

from backend.monitoring.event_schema import (
    EventType,
    EventOutcome,
    RiskLevel,
)


def test_denied_login_risk_escalation(tmp_path):

    db_path = tmp_path / "synthetic_security.db"

    audit_store = GhostAuditStore(db_path)
    sentinel = SentinelService(db_path)

    bridge = SecurityAuditBridge(
        audit_store,
        sentinel
    )

    expected_levels = [
        RiskLevel.LOW,
        RiskLevel.LOW,
        RiskLevel.MEDIUM,
        RiskLevel.MEDIUM,
        RiskLevel.HIGH,
    ]

    for count, expected in enumerate(
        expected_levels,
        start=1
    ):

        original = bridge.record_event(
            actor_id="ANONYMOUS",
            actor_role="unknown",
            event_type="LOGIN_DENIED",
            risk_level="MEDIUM",
            reason="Synthetic denied authentication",
            status="DENIED"
        )

        event_id = UUID(str(original["event_id"]))

        event = sentinel.store.get_event(event_id)

        assert event.event_type == EventType.LOGIN_FAILED
        assert event.outcome == EventOutcome.DENIED
        assert event.actor_id == "ANONYMOUS"

        alert = next(
            alert
            for alert in sentinel.list_alerts()
            if alert.event_id == event_id
        )

        assert alert.risk_level == expected

        assert alert.reason == (
            f"{count} failed login attempt(s) "
            "within 10 minutes."
        )

        print(
            f"Attempt {count}: "
            f"{alert.risk_level.value} - PASSED"
        )

    summary = sentinel.get_summary()

    assert summary["total_alerts"] == 5
    assert summary["LOW"] == 2
    assert summary["MEDIUM"] == 2
    assert summary["HIGH"] == 1

    print("Original DENIED outcomes preserved.")
    print("FAILED LOGIN REGRESSION TEST PASSED")
