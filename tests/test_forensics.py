
import pytest
from pydantic import ValidationError

from backend.monitoring.event_schema import (
    SecurityEvent,
    EventType,
    EventOutcome,
    SecurityAlert,
    RiskLevel,
    InvestigationStatus,
)


def test_create_security_event():

    event = SecurityEvent(
        event_type=EventType.LOGIN_FAILED,
        actor_id="DEMO_USER_001",
        actor_role="CENTRE",
        centre_id="CENTRE_001",
        outcome=EventOutcome.FAILED,
        description="Synthetic failed login"
    )

    assert event.actor_id == "DEMO_USER_001"
    assert event.event_type == EventType.LOGIN_FAILED
    assert event.event_id is not None
    assert event.timestamp.utcoffset() is not None


def test_unique_event_ids():

    data = {
        "event_type": EventType.LOGIN_FAILED,
        "actor_id": "DEMO_USER_001",
        "actor_role": "CENTRE",
        "outcome": EventOutcome.FAILED
    }

    event1 = SecurityEvent(**data)
    event2 = SecurityEvent(**data)

    assert event1.event_id != event2.event_id


def test_invalid_event_type():

    with pytest.raises(ValidationError):

        SecurityEvent(
            event_type="INVALID_EVENT",
            actor_id="DEMO_USER_001",
            actor_role="CENTRE",
            outcome=EventOutcome.FAILED
        )


def test_security_alert():

    event = SecurityEvent(
        event_type=EventType.PREMATURE_ACCESS_DENIED,
        actor_id="DEMO_USER_001",
        actor_role="CENTRE",
        outcome=EventOutcome.DENIED
    )

    alert = SecurityAlert(
        event_id=event.event_id,
        actor_id=event.actor_id,
        event_type=event.event_type,
        risk_level=RiskLevel.HIGH,
        reason="Synthetic premature access request denied"
    )

    assert alert.risk_level == RiskLevel.HIGH
    assert alert.status == InvestigationStatus.OPEN


def test_reject_unexpected_sensitive_field():

    with pytest.raises(ValidationError):

        SecurityEvent(
            event_type=EventType.LOGIN_FAILED,
            actor_id="DEMO_USER_001",
            actor_role="CENTRE",
            outcome=EventOutcome.FAILED,
            password="synthetic-test-value"
        )



import sqlite3

from backend.monitoring.event_store import EventStore


def test_store_security_event(tmp_path):

    store = EventStore(tmp_path / "security.db")

    event = SecurityEvent(
        event_type=EventType.LOGIN_FAILED,
        actor_id="DEMO_USER_001",
        actor_role="CENTRE",
        outcome=EventOutcome.FAILED
    )

    store.add_event(event)

    assert store.count_events() == 1
    assert store.get_event(event.event_id) == event


def test_persistent_event_storage(tmp_path):

    db_path = tmp_path / "security.db"

    store = EventStore(db_path)

    event = SecurityEvent(
        event_type=EventType.LOGIN_SUCCESS,
        actor_id="DEMO_USER_002",
        actor_role="CENTRE",
        outcome=EventOutcome.SUCCESS
    )

    store.add_event(event)

    reopened_store = EventStore(db_path)

    assert reopened_store.count_events() == 1
    assert reopened_store.get_event(event.event_id) == event


def test_filter_events_by_actor(tmp_path):

    store = EventStore(tmp_path / "security.db")

    for actor in ["USER_001", "USER_002", "USER_001"]:

        event = SecurityEvent(
            event_type=EventType.LOGIN_FAILED,
            actor_id=actor,
            actor_role="CENTRE",
            outcome=EventOutcome.FAILED
        )

        store.add_event(event)

    events = store.get_events_by_actor("USER_001")

    assert len(events) == 2

    assert all(
        event.actor_id == "USER_001"
        for event in events
    )

    assert len(store.list_events()) == 3


def test_reject_duplicate_event(tmp_path):

    store = EventStore(tmp_path / "security.db")

    event = SecurityEvent(
        event_type=EventType.LOGIN_FAILED,
        actor_id="DEMO_USER_001",
        actor_role="CENTRE",
        outcome=EventOutcome.FAILED
    )

    store.add_event(event)

    with pytest.raises(sqlite3.IntegrityError):
        store.add_event(event)

    assert store.count_events() == 1
