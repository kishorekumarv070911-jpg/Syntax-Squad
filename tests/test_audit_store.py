
import pytest

from backend.security.audit_store import GhostAuditStore


@pytest.fixture
def store(tmp_path):

    return GhostAuditStore(
        tmp_path / "test_security.db"
    )


def record_denial(store):

    return store.record_event(
        actor_id="C001",
        actor_role="centre_admin",
        event_type="PREMATURE_ACCESS_ATTEMPT",
        risk_level="HIGH",
        reason="Synthetic early access test",
        status="DENIED"
    )


def test_database_created(store):

    assert store.path.exists()


def test_event_recorded(store):

    event = record_denial(store)

    events = store.get_events()

    assert len(events) == 1
    assert events[0]["event_id"] == event["event_id"]
    assert events[0]["actor_id"] == "C001"


def test_persistence_after_restart(store):

    record_denial(store)

    reopened = GhostAuditStore(store.path)

    assert len(reopened.get_events()) == 1


def test_unique_event_ids(store):

    first = record_denial(store)
    second = record_denial(store)

    assert first["event_id"] != second["event_id"]


def test_summary_accuracy(store):

    record_denial(store)
    record_denial(store)

    store.record_event(
        actor_id="authority",
        actor_role="authority",
        event_type="LOGIN_SUCCESS",
        risk_level="LOW",
        reason="Authentication successful",
        status="SUCCESS"
    )

    summary = store.get_summary()

    assert summary["total_events"] == 3
    assert summary["denied_events"] == 2
    assert summary["high_risk_events"] == 2
    assert summary["critical_events"] == 0


def test_event_limit(store):

    for _ in range(5):
        record_denial(store)

    assert len(store.get_events(limit=2)) == 2


def test_latest_event_first(store):

    first = record_denial(store)
    second = record_denial(store)

    events = store.get_events()

    assert events[0]["event_id"] == second["event_id"]
    assert events[1]["event_id"] == first["event_id"]


def test_invalid_risk_level(store):

    with pytest.raises(ValueError):

        store.record_event(
            actor_id="C001",
            actor_role="centre_admin",
            event_type="TEST",
            risk_level="UNKNOWN",
            reason="Invalid risk level",
            status="DENIED"
        )


def test_invalid_status(store):

    with pytest.raises(ValueError):

        store.record_event(
            actor_id="C001",
            actor_role="centre_admin",
            event_type="TEST",
            risk_level="HIGH",
            reason="Invalid status",
            status="UNKNOWN"
        )


def test_invalid_event_limit(store):

    with pytest.raises(ValueError):
        store.get_events(limit=0)
