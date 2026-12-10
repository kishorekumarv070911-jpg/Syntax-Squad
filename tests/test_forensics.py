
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



from datetime import datetime, timezone, timedelta

from backend.monitoring.risk_engine import RiskEngine


def make_failed_login(
    actor="DEMO_USER_001",
    timestamp=None
):

    return SecurityEvent(
        event_type=EventType.LOGIN_FAILED,
        actor_id=actor,
        actor_role="CENTRE",
        outcome=EventOutcome.FAILED,
        timestamp=timestamp or datetime.now(timezone.utc)
    )


def test_low_risk_login():

    engine = RiskEngine()

    event = make_failed_login()

    alert = engine.classify(event)

    assert alert.risk_level == RiskLevel.LOW


def test_medium_risk_repeated_failures():

    engine = RiskEngine()

    history = [
        make_failed_login()
        for _ in range(2)
    ]

    event = make_failed_login()

    alert = engine.classify(event, history)

    assert alert.risk_level == RiskLevel.MEDIUM


def test_high_risk_repeated_failures():

    engine = RiskEngine()

    history = [
        make_failed_login()
        for _ in range(4)
    ]

    event = make_failed_login()

    alert = engine.classify(event, history)

    assert alert.risk_level == RiskLevel.HIGH


def test_old_failures_not_counted():

    engine = RiskEngine()

    now = datetime.now(timezone.utc)

    history = [
        make_failed_login(
            timestamp=now - timedelta(minutes=30)
        )
        for _ in range(5)
    ]

    event = make_failed_login(timestamp=now)

    alert = engine.classify(event, history)

    assert alert.risk_level == RiskLevel.LOW


def test_other_actor_failures_not_counted():

    engine = RiskEngine()

    history = [
        make_failed_login(actor="OTHER_USER")
        for _ in range(5)
    ]

    event = make_failed_login()

    alert = engine.classify(event, history)

    assert alert.risk_level == RiskLevel.LOW


def test_duplicate_history_not_counted_twice():

    engine = RiskEngine()

    event = make_failed_login()

    alert = engine.classify(
        event,
        [event, event, event]
    )

    assert alert.risk_level == RiskLevel.LOW


def test_premature_access_high_risk():

    engine = RiskEngine()

    event = SecurityEvent(
        event_type=EventType.PREMATURE_ACCESS_DENIED,
        actor_id="DEMO_USER_001",
        actor_role="CENTRE",
        outcome=EventOutcome.DENIED
    )

    alert = engine.classify(event)

    assert alert.risk_level == RiskLevel.HIGH


def test_cross_centre_access_high_risk():

    engine = RiskEngine()

    event = SecurityEvent(
        event_type=EventType.CROSS_CENTRE_ACCESS_DENIED,
        actor_id="DEMO_USER_001",
        actor_role="CENTRE",
        centre_id="CENTRE_001",
        target_centre_id="CENTRE_002",
        outcome=EventOutcome.DENIED
    )

    alert = engine.classify(event)

    assert alert.risk_level == RiskLevel.HIGH


def test_repeated_trustee_failures():

    engine = RiskEngine()

    history = [
        SecurityEvent(
            event_type=EventType.TRUSTEE_APPROVAL_FAILED,
            actor_id="TRUSTEE_001",
            actor_role="TRUSTEE",
            outcome=EventOutcome.FAILED
        )
        for _ in range(2)
    ]

    event = SecurityEvent(
        event_type=EventType.TRUSTEE_APPROVAL_FAILED,
        actor_id="TRUSTEE_001",
        actor_role="TRUSTEE",
        outcome=EventOutcome.FAILED
    )

    alert = engine.classify(event, history)

    assert alert.risk_level == RiskLevel.HIGH


def test_canary_high_risk():

    engine = RiskEngine()

    event = SecurityEvent(
        event_type=EventType.CANARY_TRIGGERED,
        actor_id="DEMO_USER_001",
        actor_role="CENTRE",
        outcome=EventOutcome.OBSERVED
    )

    alert = engine.classify(event)

    assert alert.risk_level == RiskLevel.HIGH
    assert alert.status == InvestigationStatus.OPEN


from backend.monitoring.sentinel import SentinelService


def test_sentinel_records_event_and_alert(tmp_path):

    service = SentinelService(
        tmp_path / "security.db"
    )

    event = make_failed_login()

    alert = service.record_event(event)

    assert alert.event_id == event.event_id
    assert alert.risk_level == RiskLevel.LOW
    assert service.store.count_events() == 1
    assert len(service.list_alerts()) == 1


def test_sentinel_automatic_risk_escalation(tmp_path):

    service = SentinelService(
        tmp_path / "security.db"
    )

    alerts = [
        service.record_event(make_failed_login())
        for _ in range(5)
    ]

    assert alerts[0].risk_level == RiskLevel.LOW
    assert alerts[2].risk_level == RiskLevel.MEDIUM
    assert alerts[4].risk_level == RiskLevel.HIGH

    assert service.store.count_events() == 5


def test_sentinel_persistent_alerts(tmp_path):

    db_path = tmp_path / "security.db"

    service = SentinelService(db_path)

    alert = service.record_event(
        make_failed_login()
    )

    reopened_service = SentinelService(db_path)

    saved_alert = reopened_service.get_alert(
        alert.alert_id
    )

    assert saved_alert == alert


def test_sentinel_filter_high_risk(tmp_path):

    service = SentinelService(
        tmp_path / "security.db"
    )

    for _ in range(5):

        service.record_event(
            make_failed_login()
        )

    alerts = service.list_alerts(
        RiskLevel.HIGH
    )

    assert len(alerts) == 1

    assert alerts[0].risk_level == RiskLevel.HIGH


def test_sentinel_investigation_status(tmp_path):

    service = SentinelService(
        tmp_path / "security.db"
    )

    alert = service.record_event(
        make_failed_login()
    )

    updated_alert = service.update_alert_status(
        alert.alert_id,
        InvestigationStatus.INVESTIGATING
    )

    assert updated_alert.status == (
        InvestigationStatus.INVESTIGATING
    )

    service.update_alert_status(
        alert.alert_id,
        InvestigationStatus.RESOLVED
    )

    saved_alert = service.get_alert(
        alert.alert_id
    )

    assert saved_alert.status == (
        InvestigationStatus.RESOLVED
    )


def test_sentinel_summary(tmp_path):

    service = SentinelService(
        tmp_path / "security.db"
    )

    for _ in range(5):

        service.record_event(
            make_failed_login()
        )

    summary = service.get_summary()

    assert summary["total_alerts"] == 5
    assert summary["LOW"] == 2
    assert summary["MEDIUM"] == 2
    assert summary["HIGH"] == 1


def test_sentinel_reject_duplicate_event(tmp_path):

    service = SentinelService(
        tmp_path / "security.db"
    )

    event = make_failed_login()

    service.record_event(event)

    with pytest.raises(sqlite3.IntegrityError):

        service.record_event(event)

    assert service.store.count_events() == 1
    assert len(service.list_alerts()) == 1


from backend.monitoring.canary import CanaryService


def test_canary_decoy_registry(tmp_path):

    sentinel = SentinelService(
        tmp_path / "security.db"
    )

    canary = CanaryService(sentinel)

    decoys = canary.list_decoys()

    assert len(decoys) == 3

    assert len({
        decoy.resource_id
        for decoy in decoys
    }) == 3


def test_canary_unauthorized_interaction(tmp_path):

    sentinel = SentinelService(
        tmp_path / "security.db"
    )

    canary = CanaryService(sentinel)

    alert = canary.simulate_interaction(
        resource_id="DEMO_DECOY_001",
        actor_id="DEMO_USER_001",
        actor_role="CENTRE",
        simulated_authorized=False,
        centre_id="CENTRE_001"
    )

    assert alert is not None

    assert alert.risk_level == RiskLevel.HIGH

    assert alert.event_type == (
        EventType.CANARY_TRIGGERED
    )

    assert alert.status == (
        InvestigationStatus.OPEN
    )

    assert sentinel.store.count_events() == 1


def test_canary_authorized_interaction(tmp_path):

    sentinel = SentinelService(
        tmp_path / "security.db"
    )

    canary = CanaryService(sentinel)

    alert = canary.simulate_interaction(
        resource_id="DEMO_DECOY_001",
        actor_id="DEMO_ADMIN",
        actor_role="ADMIN",
        simulated_authorized=True
    )

    assert alert is None

    assert sentinel.store.count_events() == 0

    assert len(sentinel.list_alerts()) == 0


def test_canary_reject_unknown_resource(tmp_path):

    sentinel = SentinelService(
        tmp_path / "security.db"
    )

    canary = CanaryService(sentinel)

    with pytest.raises(ValueError):

        canary.simulate_interaction(
            resource_id="INVALID_DECOY",
            actor_id="DEMO_USER_001",
            actor_role="CENTRE",
            simulated_authorized=False
        )

    assert sentinel.store.count_events() == 0


def test_canary_alert_persistence(tmp_path):

    db_path = tmp_path / "security.db"

    sentinel = SentinelService(db_path)

    canary = CanaryService(sentinel)

    alert = canary.simulate_interaction(
        resource_id="DEMO_DECOY_002",
        actor_id="DEMO_USER_002",
        actor_role="CENTRE",
        simulated_authorized=False
    )

    reopened = SentinelService(db_path)

    saved_alert = reopened.get_alert(
        alert.alert_id
    )

    assert saved_alert == alert

    event = reopened.store.get_event(
        alert.event_id
    )

    assert event.resource_id == "DEMO_DECOY_002"

    assert reopened.get_summary()["HIGH"] == 1



from backend.forensics.forensic_schema import (
    QuestionRecord,
    MatchStatus,
)

from backend.forensics.leak_detector import (
    LeakDetector,
)

from backend.forensics.text_normalizer import (
    normalize_text,
)


@pytest.fixture
def synthetic_question_bank():

    return [

        QuestionRecord(
            question_id="Q001",
            topic_id="TOPIC_01",
            setter_id="SETTER_01",
            text=(
                "Explain how green plants convert "
                "sunlight into chemical energy during "
                "the process of photosynthesis."
            )
        ),

        QuestionRecord(
            question_id="Q002",
            topic_id="TOPIC_02",
            setter_id="SETTER_02",
            text=(
                "Calculate the gravitational force "
                "between two objects using Newton's "
                "law of universal gravitation."
            )
        ),

        QuestionRecord(
            question_id="Q003",
            topic_id="TOPIC_03",
            setter_id="SETTER_03",
            text=(
                "Describe the structure of an atom "
                "including protons neutrons and electrons."
            )
        ),

        QuestionRecord(
            question_id="Q004",
            topic_id="TOPIC_04",
            setter_id="SETTER_04",
            text=(
                "Find the derivative of the polynomial "
                "function with respect to its variable."
            )
        )
    ]


def test_normalization():

    assert normalize_text(
        "  WHAT   IS  5 + 10? "
    ) == "what is 5 + 10?"


def test_leak_exact_match(
    synthetic_question_bank
):

    detector = LeakDetector(
        synthetic_question_bank
    )

    result = detector.match_question(
        synthetic_question_bank[0].text
    )

    assert result.status == MatchStatus.MATCHED

    assert result.matched_question_id == "Q001"

    assert result.similarity_score >= 0.99


def test_leak_modified_question(
    synthetic_question_bank
):

    detector = LeakDetector(
        synthetic_question_bank
    )

    modified = (
        synthetic_question_bank[0].text.replace(
            "sunlight",
            "sunlite"
        )
    )

    result = detector.match_question(modified)

    assert result.status == MatchStatus.MATCHED

    assert result.matched_question_id == "Q001"


def test_leak_unmatched_question(
    synthetic_question_bank
):

    detector = LeakDetector(
        synthetic_question_bank
    )

    result = detector.match_question(
        "Purple velvet jazz violin concert tickets."
    )

    assert result.status == MatchStatus.UNMATCHED

    assert result.matched_question_id is None


def test_leak_ambiguous_question(
    synthetic_question_bank
):

    original = synthetic_question_bank[0]

    duplicate_text = QuestionRecord(

        question_id="Q005",

        topic_id=original.topic_id,

        setter_id="SETTER_05",

        text=original.text
    )

    detector = LeakDetector(
        synthetic_question_bank + [duplicate_text]
    )

    result = detector.match_question(
        original.text
    )

    assert result.status == MatchStatus.UNCERTAIN

    assert result.matched_question_id is None

    assert result.score_margin < 0.07


def test_leak_batch_analysis(
    synthetic_question_bank
):

    detector = LeakDetector(
        synthetic_question_bank
    )

    submitted = [

        synthetic_question_bank[i % 4].text

        for i in range(16)

    ] + [

        "Purple velvet jazz violin concert tickets."

        for _ in range(4)
    ]

    report = detector.analyze_leak(submitted)

    assert report.total_questions == 20

    assert report.matched_count == 16

    assert report.unmatched_count == 4

    assert report.uncertain_count == 0

    assert report.match_rate == 80.0

    assert len(report.matched_question_ids) == 4


def test_leak_maximum_batch(
    synthetic_question_bank
):

    detector = LeakDetector(
        synthetic_question_bank
    )

    submitted = [

        synthetic_question_bank[i % 4].text

        for i in range(90)
    ]

    report = detector.analyze_leak(submitted)

    assert report.total_questions == 90

    assert report.matched_count == 90


@pytest.mark.parametrize("size", [19, 91])
def test_leak_reject_invalid_batch_size(
    synthetic_question_bank,
    size
):

    detector = LeakDetector(
        synthetic_question_bank
    )

    with pytest.raises(ValueError):

        detector.analyze_leak(

            [synthetic_question_bank[0].text] * size
        )


def test_leak_reject_duplicate_ids(
    synthetic_question_bank
):

    with pytest.raises(ValueError):

        LeakDetector(

            synthetic_question_bank
            + [synthetic_question_bank[0]]
        )


def test_leak_reject_empty_question(
    synthetic_question_bank
):

    detector = LeakDetector(
        synthetic_question_bank
    )

    with pytest.raises(ValueError):

        detector.match_question("   ")


def test_leak_reject_empty_bank():

    with pytest.raises(ValueError):

        LeakDetector([])
