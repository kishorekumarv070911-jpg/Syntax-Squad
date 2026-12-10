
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


from backend.forensics.ambiguity_engine import (
    AmbiguityEngine,
    PaperRecord,
)

from backend.forensics.forensic_schema import (
    LeakAnalysisReport,
    QuestionMatch,
    MatchCandidate,
)


@pytest.fixture
def attribution_data():

    bank = []

    papers = []

    for paper_number in range(1, 5):

        paper_ids = []

        for index in range(20):

            qid = f"P{paper_number}_Q{index:02d}"

            setter = (

                "SETTER_SHARED"

                if index < 5

                else f"SETTER_{paper_number}_{index}"
            )

            bank.append(

                QuestionRecord(

                    question_id=qid,

                    topic_id="TOPIC_01",

                    setter_id=setter,

                    text=f"Synthetic question {qid}"
                )
            )

            paper_ids.append(qid)

        papers.append(

            PaperRecord(

                paper_id=f"PAPER_{paper_number}",

                question_ids=paper_ids
            )
        )

    return bank, papers


def make_attribution_report(
    bank,
    matched_ids,
    unmatched=0
):

    lookup = {
        question.question_id: question
        for question in bank
    }

    results = []

    for qid in matched_ids:

        question = lookup[qid]

        results.append(

            QuestionMatch(

                submitted_text=question.text,

                status=MatchStatus.MATCHED,

                matched_question_id=qid,

                similarity_score=1.0,

                score_margin=0.5,

                candidates=[

                    MatchCandidate(

                        question_id=qid,

                        topic_id=question.topic_id,

                        setter_id=question.setter_id,

                        original_text=question.text,

                        tfidf_score=1.0,

                        fuzzy_score=1.0,

                        similarity_score=1.0
                    )
                ],

                reason="Synthetic matched evidence."
            )
        )

    for _ in range(unmatched):

        results.append(

            QuestionMatch(

                submitted_text="Synthetic unknown content",

                status=MatchStatus.UNMATCHED,

                similarity_score=0.1,

                score_margin=0.0,

                candidates=[],

                reason="Synthetic unmatched evidence."
            )
        )

    total = len(results)

    return LeakAnalysisReport(

        total_questions=total,

        matched_count=len(matched_ids),

        uncertain_count=0,

        unmatched_count=unmatched,

        match_rate=(

            len(matched_ids) / total * 100

            if total else 0.0
        ),

        matched_question_ids=sorted(
            set(matched_ids)
        ),

        results=results,

        limitations=[
            "Synthetic attribution test fixture."
        ]
    )


def test_single_paper_attribution(
    attribution_data
):

    bank, papers = attribution_data

    engine = AmbiguityEngine(bank, papers)

    report = make_attribution_report(

        bank,

        papers[0].question_ids
    )

    result = engine.analyze(report)

    assert result.verdict == "SUPPORTED"

    assert result.top_candidates[0].hypothesis == (
        "SINGLE_PAPER"
    )

    assert result.top_candidates[0].source_ids == [
        "PAPER_1"
    ]


def test_two_paper_attribution(
    attribution_data
):

    bank, papers = attribution_data

    engine = AmbiguityEngine(bank, papers)

    evidence = (

        papers[0].question_ids[5:15]

        + papers[1].question_ids[5:15]
    )

    result = engine.analyze(

        make_attribution_report(bank, evidence)
    )

    assert result.verdict == "SUPPORTED"

    assert result.top_candidates[0].hypothesis == (
        "TWO_PAPER_MIXTURE"
    )

    assert set(
        result.top_candidates[0].source_ids
    ) == {"PAPER_1", "PAPER_2"}


def test_three_paper_attribution(
    attribution_data
):

    bank, papers = attribution_data

    engine = AmbiguityEngine(bank, papers)

    evidence = (

        papers[0].question_ids[5:12]

        + papers[1].question_ids[5:12]

        + papers[2].question_ids[5:11]
    )

    result = engine.analyze(

        make_attribution_report(bank, evidence)
    )

    assert result.verdict == "SUPPORTED"

    assert result.top_candidates[0].hypothesis == (
        "THREE_PAPER_MIXTURE"
    )


def test_setter_memory_hypothesis(
    attribution_data
):

    bank, papers = attribution_data

    engine = AmbiguityEngine(bank, papers)

    evidence = [

        question.question_id

        for question in bank

        if question.setter_id == "SETTER_SHARED"
    ]

    result = engine.analyze(

        make_attribution_report(bank, evidence)
    )

    assert result.top_candidates[0].hypothesis == (
        "SETTER_MEMORY"
    )

    assert result.top_candidates[0].source_ids == [
        "SETTER_SHARED"
    ]


def test_shared_paper_ambiguity(
    attribution_data
):

    bank, papers = attribution_data

    shared = papers[0].question_ids[:15]

    alternative = PaperRecord(

        paper_id="PAPER_5",

        question_ids=(

            shared

            + papers[1].question_ids[15:20]
        )
    )

    engine = AmbiguityEngine(

        bank,

        papers + [alternative]
    )

    evidence = shared + shared[:5]

    result = engine.analyze(

        make_attribution_report(bank, evidence)
    )

    assert result.verdict == "AMBIGUOUS"

    assert result.uncertainty == "HIGH"


def test_insufficient_unique_evidence(
    attribution_data
):

    bank, papers = attribution_data

    engine = AmbiguityEngine(bank, papers)

    evidence = papers[0].question_ids[:4] * 5

    result = engine.analyze(

        make_attribution_report(bank, evidence)
    )

    assert result.unique_matched_questions == 4

    assert result.verdict == "INCONCLUSIVE"


def test_possible_fabricated_content(
    attribution_data
):

    bank, papers = attribution_data

    engine = AmbiguityEngine(bank, papers)

    result = engine.analyze(

        make_attribution_report(

            bank,

            papers[0].question_ids[:16],

            unmatched=4
        )
    )

    assert result.unmatched_fraction == 0.20

    assert result.fabrication_assessment == (
        "POSSIBLE_UNVERIFIED"
    )


def test_completely_unmatched_evidence(
    attribution_data
):

    bank, papers = attribution_data

    engine = AmbiguityEngine(bank, papers)

    result = engine.analyze(

        make_attribution_report(

            bank,

            [],

            unmatched=20
        )
    )

    assert result.verdict == "INCONCLUSIVE"

    assert result.top_candidates == []


def test_duplicate_evidence_not_inflated(
    attribution_data
):

    bank, papers = attribution_data

    engine = AmbiguityEngine(bank, papers)

    evidence = papers[0].question_ids * 2

    result = engine.analyze(

        make_attribution_report(bank, evidence)
    )

    assert result.unique_matched_questions == 20

    assert result.top_candidates[0].matched_count == 20


def test_reject_unknown_paper_question(
    attribution_data
):

    bank, papers = attribution_data

    invalid_paper = PaperRecord(

        paper_id="INVALID_PAPER",

        question_ids=["UNKNOWN_Q999"]
    )

    with pytest.raises(ValueError):

        AmbiguityEngine(

            bank,

            papers + [invalid_paper]
        )



from backend.forensics.blast_radius import (
    BlastRadiusEngine,
)


def test_blast_radius_single_paper(
    attribution_data
):

    bank, papers = attribution_data

    engine = BlastRadiusEngine(papers)

    evidence = papers[0].question_ids[:10]

    report = make_attribution_report(
        bank,
        evidence
    )

    result = engine.analyze(report)

    assert result.total_papers == 4

    assert result.affected_papers == 1

    assert result.unaffected_papers == 3

    assert result.affected_papers_percentage == 25.0

    assert result.maximum_exposure_percentage == 50.0

    assert result.paper_exposures[0].paper_id == (
        "PAPER_1"
    )


def test_blast_radius_multiple_papers(
    attribution_data
):

    bank, papers = attribution_data

    engine = BlastRadiusEngine(papers)

    evidence = (

        papers[0].question_ids[:10]

        + papers[1].question_ids[:5]
    )

    result = engine.analyze(

        make_attribution_report(
            bank,
            evidence
        )
    )

    assert result.affected_papers == 2

    assert result.affected_papers_percentage == 50.0

    assert result.total_unique_matched_questions == 15

    assert result.total_possible_exposed_instances == 15

    assert result.paper_exposures[0].paper_id == (
        "PAPER_1"
    )


def test_blast_radius_shared_questions(
    attribution_data
):

    bank, papers = attribution_data

    shared = papers[0].question_ids[:5]

    additional_paper = PaperRecord(

        paper_id="PAPER_SHARED",

        question_ids=(

            shared

            + papers[1].question_ids[:15]
        )
    )

    engine = BlastRadiusEngine(

        papers + [additional_paper]
    )

    report = make_attribution_report(
        bank,
        shared
    )

    result = engine.analyze(report)

    assert result.affected_papers == 2

    assert result.total_unique_matched_questions == 5

    assert result.total_possible_exposed_instances == 10


def test_blast_radius_no_matches(
    attribution_data
):

    bank, papers = attribution_data

    engine = BlastRadiusEngine(papers)

    report = make_attribution_report(

        bank,

        [],

        unmatched=20
    )

    result = engine.analyze(report)

    assert result.affected_papers == 0

    assert result.unaffected_papers == 4

    assert result.maximum_exposure_percentage == 0.0

    assert result.paper_exposures == []

    assert result.phoenix_question_ids == []


def test_blast_radius_confirmed_exposure(
    attribution_data
):

    bank, papers = attribution_data

    engine = BlastRadiusEngine(papers)

    evidence = papers[0].question_ids[:10]

    confirmed = evidence[:3]

    report = make_attribution_report(
        bank,
        evidence
    )

    result = engine.analyze(

        report,

        reviewed_question_ids=confirmed
    )

    assert result.total_unique_matched_questions == 10

    assert result.total_confirmed_compromised_questions == 3

    assert result.confirmed_affected_papers == 1

    assert result.phoenix_question_ids == sorted(
        confirmed
    )

    exposure = result.paper_exposures[0]

    assert exposure.confirmed_exposed_count == 3

    assert exposure.confirmed_exposure_percentage == 15.0


def test_blast_radius_no_automatic_recovery(
    attribution_data
):

    bank, papers = attribution_data

    engine = BlastRadiusEngine(papers)

    report = make_attribution_report(

        bank,

        papers[0].question_ids
    )

    result = engine.analyze(report)

    assert result.affected_papers == 1

    assert result.phoenix_question_ids == []

    assert result.confirmed_affected_papers == 0


def test_blast_radius_reject_unmatched_review(
    attribution_data
):

    bank, papers = attribution_data

    engine = BlastRadiusEngine(papers)

    report = make_attribution_report(

        bank,

        papers[0].question_ids[:10]
    )

    with pytest.raises(ValueError):

        engine.analyze(

            report,

            reviewed_question_ids=[
                "UNKNOWN_QUESTION"
            ]
        )


def test_blast_radius_duplicate_evidence(
    attribution_data
):

    bank, papers = attribution_data

    engine = BlastRadiusEngine(papers)

    evidence = papers[0].question_ids[:5] * 4

    report = make_attribution_report(
        bank,
        evidence
    )

    result = engine.analyze(report)

    assert result.total_unique_matched_questions == 5

    assert result.total_possible_exposed_instances == 5


def test_blast_radius_empty_registry():

    with pytest.raises(ValueError):

        BlastRadiusEngine([])


def test_blast_radius_duplicate_papers(
    attribution_data
):

    bank, papers = attribution_data

    with pytest.raises(ValueError):

        BlastRadiusEngine(

            papers + [papers[0]]
        )



from backend.audit.ghost_witness import (
    GhostWitness,
    AuditCheckpoint,
)

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)


@pytest.fixture
def audit_environment(tmp_path):

    db_path = tmp_path / "audit_test.db"

    sentinel = SentinelService(db_path)

    for _ in range(3):

        sentinel.record_event(
            make_failed_login()
        )

    witness = GhostWitness(db_path)

    private_key = Ed25519PrivateKey.generate()

    return sentinel, witness, private_key


def test_witness_valid_checkpoint(
    audit_environment
):

    sentinel, witness, key = audit_environment

    checkpoint = witness.create_checkpoint(key)

    result = witness.verify_checkpoint(

        checkpoint,

        key.public_key()
    )

    assert result.valid is True

    assert result.status == "VERIFIED"

    assert result.verified_records == 3


def test_witness_new_records_unverified(
    audit_environment
):

    sentinel, witness, key = audit_environment

    checkpoint = witness.create_checkpoint(key)

    sentinel.record_event(
        make_failed_login()
    )

    result = witness.verify_checkpoint(

        checkpoint,

        key.public_key()
    )

    assert result.valid is True

    assert result.status == "VERIFIED_PREFIX"

    assert result.verified_records == 3

    assert result.unverified_tail == 1


def test_witness_detect_modified_record(
    audit_environment
):

    sentinel, witness, key = audit_environment

    checkpoint = witness.create_checkpoint(key)

    # Modify only the temporary synthetic test database.

    with sqlite3.connect(witness.db_path) as connection:

        connection.execute("""
            UPDATE student3_security_events
            SET actor_id = ?
            WHERE sequence = 1
        """, ("SYNTHETIC_TEST_CHANGE",))

    result = witness.verify_checkpoint(

        checkpoint,

        key.public_key()
    )

    assert result.valid is False

    assert result.status == "INTEGRITY_MISMATCH"


def test_witness_detect_missing_record(
    audit_environment
):

    sentinel, witness, key = audit_environment

    checkpoint = witness.create_checkpoint(key)

    # Authorized integrity test on temporary data only.

    with sqlite3.connect(witness.db_path) as connection:

        connection.execute("""
            DELETE FROM student3_security_events
            WHERE sequence = 3
        """)

    result = witness.verify_checkpoint(

        checkpoint,

        key.public_key()
    )

    assert result.valid is False

    assert result.status == "MISSING_RECORDS"


def test_witness_wrong_public_key(
    audit_environment
):

    sentinel, witness, key = audit_environment

    checkpoint = witness.create_checkpoint(key)

    unrelated_key = Ed25519PrivateKey.generate()

    result = witness.verify_checkpoint(

        checkpoint,

        unrelated_key.public_key()
    )

    assert result.valid is False

    assert result.status == "INVALID_SIGNATURE"


def test_witness_modified_checkpoint(
    audit_environment
):

    sentinel, witness, key = audit_environment

    checkpoint = witness.create_checkpoint(key)

    modified_checkpoint = checkpoint.model_copy(

        update={"record_count": 2}
    )

    result = witness.verify_checkpoint(

        modified_checkpoint,

        key.public_key()
    )

    assert result.valid is False

    assert result.status == "INVALID_SIGNATURE"


def test_witness_wrong_log_identity(
    audit_environment
):

    sentinel, witness, key = audit_environment

    checkpoint = witness.create_checkpoint(key)

    another_log = GhostWitness(

        witness.db_path,

        log_id="ANOTHER_SYNTHETIC_EXAM"
    )

    result = another_log.verify_checkpoint(

        checkpoint,

        key.public_key()
    )

    assert result.valid is False

    assert result.status == "LOG_ID_MISMATCH"


def test_witness_checkpoint_serialization(
    audit_environment
):

    sentinel, witness, key = audit_environment

    checkpoint = witness.create_checkpoint(key)

    restored = AuditCheckpoint.model_validate_json(

        checkpoint.model_dump_json()
    )

    result = witness.verify_checkpoint(

        restored,

        key.public_key()
    )

    assert result.valid is True


def test_witness_extend_checkpoint(
    audit_environment
):

    sentinel, witness, key = audit_environment

    first = witness.create_checkpoint(key)

    sentinel.record_event(
        make_failed_login()
    )

    second = witness.create_checkpoint(

        key,

        previous_checkpoint=first
    )

    result = witness.verify_checkpoint(

        second,

        key.public_key()
    )

    assert result.valid is True

    assert result.verified_records == 4

    assert result.unverified_tail == 0



from datetime import datetime, timedelta, timezone

from backend.audit.time_machine import TimeMachine

from backend.monitoring.event_schema import (
    EventType,
    RiskLevel,
)


@pytest.fixture
def timeline_environment(tmp_path):

    db_path = tmp_path / "timeline_test.db"

    sentinel = SentinelService(db_path)

    base_time = datetime(
        2026, 12, 10,
        9, 0, 0,
        tzinfo=timezone.utc
    )

    for index in range(5):

        event = make_failed_login().model_copy(

            update={

                "timestamp": (
                    base_time
                    + timedelta(minutes=index)
                ),

                "actor_id": "ACTOR_A",

                "centre_id": "CENTRE_001"
            }
        )

        sentinel.record_event(event)

    machine = TimeMachine(db_path)

    key = Ed25519PrivateKey.generate()

    return sentinel, machine, key, base_time


def test_time_machine_complete_timeline(
    timeline_environment
):

    sentinel, machine, key, base = (
        timeline_environment
    )

    report = machine.reconstruct()

    assert report.total_database_events == 5

    assert report.selected_events == 5

    assert report.first_event_at == base

    assert report.last_event_at == (
        base + timedelta(minutes=4)
    )

    assert report.duration_seconds == 240.0

    assert report.audit_status == "NOT_CHECKED"

    assert report.unverified_events == 5


def test_time_machine_chronological_sorting(
    timeline_environment
):

    sentinel, machine, key, base = (
        timeline_environment
    )

    earlier = make_failed_login().model_copy(

        update={

            "timestamp": (
                base - timedelta(minutes=1)
            ),

            "actor_id": "ACTOR_B"
        }
    )

    sentinel.record_event(earlier)

    report = machine.reconstruct()

    timestamps = [

        entry.timestamp

        for entry in report.timeline
    ]

    assert timestamps == sorted(timestamps)

    assert report.timeline[0].actor_id == (
        "ACTOR_B"
    )

    assert report.selected_events == 6


def test_time_machine_actor_filter(
    timeline_environment
):

    sentinel, machine, key, base = (
        timeline_environment
    )

    sentinel.record_event(

        make_failed_login().model_copy(

            update={"actor_id": "ACTOR_B"}
        )
    )

    report = machine.reconstruct(

        actor_id="ACTOR_A"
    )

    assert report.total_database_events == 6

    assert report.selected_events == 5

    assert all(

        entry.actor_id == "ACTOR_A"

        for entry in report.timeline
    )


def test_time_machine_centre_filter(
    timeline_environment
):

    sentinel, machine, key, base = (
        timeline_environment
    )

    report = machine.reconstruct(

        centre_id="CENTRE_001"
    )

    assert report.selected_events == 5

    empty = machine.reconstruct(

        centre_id="CENTRE_UNKNOWN"
    )

    assert empty.selected_events == 0


def test_time_machine_time_range(
    timeline_environment
):

    sentinel, machine, key, base = (
        timeline_environment
    )

    report = machine.reconstruct(

        start_time=base + timedelta(minutes=1),

        end_time=base + timedelta(minutes=3),

        event_type=EventType.LOGIN_FAILED
    )

    assert report.selected_events == 3

    assert report.duration_seconds == 120.0


def test_time_machine_risk_escalation(
    timeline_environment
):

    sentinel, machine, key, base = (
        timeline_environment
    )

    report = machine.reconstruct()

    assert report.low_risk_count == 2

    assert report.medium_risk_count == 2

    assert report.high_risk_count == 1

    assert report.timeline[-1].risk_level == (
        RiskLevel.HIGH
    )

    filtered = machine.reconstruct(

        start_time=base + timedelta(minutes=4)
    )

    assert filtered.selected_events == 1

    assert filtered.high_risk_count == 1


def test_time_machine_verified_timeline(
    timeline_environment
):

    sentinel, machine, key, base = (
        timeline_environment
    )

    checkpoint = machine.witness.create_checkpoint(
        key
    )

    report = machine.reconstruct(

        checkpoint=checkpoint,

        public_key=key.public_key()
    )

    assert report.audit_status == "VERIFIED"

    assert report.verified_events == 5

    assert report.unverified_events == 0

    assert all(

        entry.integrity_status == "VERIFIED"

        for entry in report.timeline
    )


def test_time_machine_unverified_tail(
    timeline_environment
):

    sentinel, machine, key, base = (
        timeline_environment
    )

    checkpoint = machine.witness.create_checkpoint(
        key
    )

    sentinel.record_event(

        make_failed_login().model_copy(

            update={

                "timestamp": (
                    base + timedelta(minutes=5)
                )
            }
        )
    )

    report = machine.reconstruct(

        checkpoint=checkpoint,

        public_key=key.public_key()
    )

    assert report.audit_status == "VERIFIED_PREFIX"

    assert report.verified_events == 5

    assert report.unverified_events == 1

    assert report.timeline[-1].integrity_status == (
        "UNVERIFIED"
    )


def test_time_machine_failed_verification(
    timeline_environment
):

    sentinel, machine, key, base = (
        timeline_environment
    )

    checkpoint = machine.witness.create_checkpoint(
        key
    )

    unrelated_key = Ed25519PrivateKey.generate()

    report = machine.reconstruct(

        checkpoint=checkpoint,

        public_key=unrelated_key.public_key()
    )

    assert report.audit_status == "INVALID_SIGNATURE"

    assert report.verified_events == 0

    assert report.unverified_events == 5

    assert all(

        entry.integrity_status == (
            "VERIFICATION_FAILED"
        )

        for entry in report.timeline
    )


def test_time_machine_invalid_inputs(
    timeline_environment
):

    sentinel, machine, key, base = (
        timeline_environment
    )

    with pytest.raises(ValueError):

        machine.reconstruct(

            start_time=base + timedelta(minutes=5),

            end_time=base
        )

    with pytest.raises(ValueError):

        machine.reconstruct(

            start_time=datetime(2026, 12, 10)
        )

    with pytest.raises(ValueError):

        machine.reconstruct(

            public_key=key.public_key()
        )


def test_time_machine_empty_database(tmp_path):

    machine = TimeMachine(

        tmp_path / "empty_timeline.db"
    )

    report = machine.reconstruct()

    assert report.total_database_events == 0

    assert report.selected_events == 0

    assert report.timeline == []

    assert report.duration_seconds == 0.0

    assert report.first_event_at is None

    assert report.last_event_at is None



from types import SimpleNamespace

from backend.forensics.integration import (
    adapt_question_bank,
    adapt_paper_registry,
    build_forensic_engines,
)


@pytest.fixture
def integration_data():

    questions = [

        SimpleNamespace(

            question_id="Q001",

            topic_id="TOPIC_01",

            setter_id="SETTER_01",

            text=(
                "Explain how green plants convert "
                "sunlight into chemical energy."
            ),

            options=("A", "B", "C", "D"),

            correct_option=0,

            difficulty=0.5,

            marks=1
        ),

        SimpleNamespace(

            question_id="Q002",

            topic_id="TOPIC_02",

            setter_id="SETTER_02",

            text=(
                "Calculate the gravitational force "
                "between two celestial bodies."
            ),

            options=("A", "B", "C", "D"),

            correct_option=1,

            difficulty=0.8,

            marks=1
        )
    ]

    variants = [

        SimpleNamespace(

            paper_id="P001",

            base_id="BASE_01",

            version=1,

            questions=[questions[0]]
        ),

        SimpleNamespace(

            paper_id="P002",

            base_id="BASE_02",

            version=2,

            questions=[questions[1]]
        )
    ]

    return questions, variants


def test_integration_question_adapter(
    integration_data
):

    questions, variants = integration_data

    adapted = adapt_question_bank(
        questions
    )

    assert len(adapted) == 2

    assert adapted[0].question_id == "Q001"

    assert adapted[0].setter_id == "SETTER_01"

    assert "correct_option" not in (
        adapted[0].model_dump()
    )

    assert "options" not in (
        adapted[0].model_dump()
    )


def test_integration_paper_adapter(
    integration_data
):

    questions, variants = integration_data

    adapted = adapt_paper_registry(
        variants
    )

    assert len(adapted) == 2

    assert adapted[0].paper_id == "P001"

    assert adapted[0].base_family_id == (
        "BASE_01"
    )

    assert adapted[0].question_ids == [
        "Q001"
    ]


def test_integration_build_engines(
    integration_data
):

    questions, variants = integration_data

    engines = build_forensic_engines(

        questions,

        variants
    )

    assert isinstance(
        engines.leak_detector,
        LeakDetector
    )

    assert isinstance(
        engines.ambiguity_engine,
        AmbiguityEngine
    )

    assert isinstance(
        engines.blast_radius,
        BlastRadiusEngine
    )

    assert engines.paper_versions == {

        "P001": 1,

        "P002": 2
    }


def test_integration_complete_pipeline(
    integration_data
):

    questions, variants = integration_data

    engines = build_forensic_engines(

        questions,

        variants
    )

    submitted = [

        questions[0].text

        for _ in range(20)
    ]

    leak = engines.leak_detector.analyze_leak(
        submitted
    )

    attribution = engines.ambiguity_engine.analyze(
        leak
    )

    exposure = engines.blast_radius.analyze(
        leak
    )

    assert leak.matched_count == 20

    assert leak.matched_question_ids == [
        "Q001"
    ]

    assert attribution.verdict == (
        "INCONCLUSIVE"
    )

    assert attribution.unique_matched_questions == 1

    assert exposure.affected_papers == 1

    assert exposure.phoenix_question_ids == []


def test_integration_duplicate_paper(
    integration_data
):

    questions, variants = integration_data

    with pytest.raises(ValueError):

        build_forensic_engines(

            questions,

            variants + [variants[0]]
        )


def test_integration_unknown_question(
    integration_data
):

    questions, variants = integration_data

    variants[0].questions = [

        SimpleNamespace(
            question_id="UNKNOWN_QUESTION"
        )
    ]

    with pytest.raises(ValueError):

        build_forensic_engines(

            questions,

            variants
        )


def test_integration_invalid_version(
    integration_data
):

    questions, variants = integration_data

    variants[0].version = 0

    with pytest.raises(ValueError):

        build_forensic_engines(

            questions,

            variants
        )


def test_integration_duplicate_question(
    integration_data
):

    questions, variants = integration_data

    with pytest.raises(ValueError):

        build_forensic_engines(

            questions + [questions[0]],

            variants
        )


def test_integration_empty_inputs(
    integration_data
):

    questions, variants = integration_data

    with pytest.raises(ValueError):

        build_forensic_engines(
            [],
            variants
        )

    with pytest.raises(ValueError):

        build_forensic_engines(
            questions,
            []
        )



from fastapi import FastAPI

from fastapi.testclient import TestClient

from backend.forensics.api_router import (
    create_forensic_router,
)


@pytest.fixture
def api_environment(
    tmp_path,
    integration_data
):

    questions, variants = integration_data

    db_path = tmp_path / "api_test.db"

    sentinel = SentinelService(db_path)

    sentinel.record_event(
        make_failed_login()
    )

    engines = build_forensic_engines(

        questions,

        variants
    )

    machine = TimeMachine(db_path)

    return sentinel, engines, machine, questions


def make_api_client(
    environment,
    authorize=None,
    checkpoint_provider=None
):

    sentinel, engines, machine, questions = (
        environment
    )

    app = FastAPI()

    kwargs = {

        "sentinel": sentinel,

        "engines": engines,

        "time_machine": machine,

        "checkpoint_provider": (
            checkpoint_provider
        )
    }

    if authorize is not None:

        kwargs["authorize"] = authorize

    app.include_router(

        create_forensic_router(**kwargs)
    )

    return TestClient(app)


@pytest.mark.parametrize(
    "method,path",
    [

        ("GET", "/api/security/summary"),

        ("GET", "/api/security/alerts"),

        ("POST", "/api/forensics/analyze"),

        ("GET", "/api/audit/timeline"),

        ("GET", "/api/audit/verify")
    ]
)
def test_api_denied_by_default(
    api_environment,
    method,
    path
):

    with make_api_client(
        api_environment
    ) as client:

        response = client.request(
            method,
            path
        )

        assert response.status_code == 403


def test_api_reject_invalid_authorization(
    api_environment
):

    with make_api_client(

        api_environment,

        authorize=lambda: "investigator"

    ) as client:

        response = client.get(
            "/api/security/summary"
        )

        assert response.status_code == 403


def test_api_security_dashboard(
    api_environment
):

    sentinel, engines, machine, questions = (
        api_environment
    )

    # Test-only authorization dependency.

    with make_api_client(

        api_environment,

        authorize=lambda: True

    ) as client:

        summary = client.get(
            "/api/security/summary"
        )

        assert summary.status_code == 200

        assert summary.json() == (
            sentinel.get_summary()
        )

        assert summary.headers[
            "cache-control"
        ] == "no-store"

        alerts = client.get(
            "/api/security/alerts"
        )

        assert alerts.status_code == 200

        assert len(alerts.json()) == 1


def test_api_complete_forensic_analysis(
    api_environment
):

    sentinel, engines, machine, questions = (
        api_environment
    )

    with make_api_client(

        api_environment,

        authorize=lambda: True

    ) as client:

        response = client.post(

            "/api/forensics/analyze",

            json={

                "submitted_questions": [

                    questions[0].text

                    for _ in range(20)
                ]
            }
        )

        assert response.status_code == 200

        data = response.json()

        assert data["leak_analysis"][
            "matched_count"
        ] == 20

        assert data["attribution"][
            "verdict"
        ] == "INCONCLUSIVE"

        assert data["blast_radius"][
            "affected_papers"
        ] == 1

        assert data["blast_radius"][
            "phoenix_question_ids"
        ] == []

        assert data["recovery_authorized"] is False

        assert "original_text" not in response.text

        assert "correct_option" not in response.text

        assert questions[0].text not in response.text


def test_api_reject_invalid_leak(
    api_environment
):

    with make_api_client(

        api_environment,

        authorize=lambda: True

    ) as client:

        response = client.post(

            "/api/forensics/analyze",

            json={

                "submitted_questions": [
                    "Synthetic test question"
                ]
            }
        )

        assert response.status_code == 422

        response = client.post(

            "/api/forensics/analyze",

            json={

                "submitted_questions": [
                    "   "
                ] * 20
            }
        )

        assert response.status_code == 422


def test_api_timeline(
    api_environment
):

    with make_api_client(

        api_environment,

        authorize=lambda: True

    ) as client:

        response = client.get(
            "/api/audit/timeline"
        )

        assert response.status_code == 200

        data = response.json()

        assert data["selected_events"] == 1

        assert data["audit_status"] == (
            "NOT_CHECKED"
        )


def test_api_missing_checkpoint(
    api_environment
):

    with make_api_client(

        api_environment,

        authorize=lambda: True

    ) as client:

        response = client.get(
            "/api/audit/verify"
        )

        assert response.status_code == 503


def test_api_trusted_checkpoint(
    api_environment
):

    sentinel, engines, machine, questions = (
        api_environment
    )

    key = Ed25519PrivateKey.generate()

    checkpoint = machine.witness.create_checkpoint(
        key
    )

    def trusted_checkpoint():

        return checkpoint, key.public_key()

    with make_api_client(

        api_environment,

        authorize=lambda: True,

        checkpoint_provider=trusted_checkpoint

    ) as client:

        response = client.get(
            "/api/audit/verify"
        )

        assert response.status_code == 200

        assert response.json()["valid"] is True

        assert response.json()["status"] == (
            "VERIFIED"
        )

        timeline = client.get(
            "/api/audit/timeline"
        )

        assert timeline.status_code == 200

        assert timeline.json()[
            "verified_events"
        ] == 1



from backend.forensics.benchmark import (

    make_benchmark_data,

    make_cases,

    matching_metrics,
)


def test_benchmark_dataset_dimensions():

    bank, papers = make_benchmark_data()

    assert len(bank) == 3000

    assert len(papers) == 500

    assert len({

        question.question_id

        for question in bank

    }) == 3000

    assert len({

        question.setter_id

        for question in bank

    }) == 40

    assert len({

        paper.base_family_id

        for paper in papers

    }) == 15

    assert all(

        len(set(paper.question_ids)) == 90

        for paper in papers
    )

    assert len({

        frozenset(paper.question_ids)

        for paper in papers

    }) == 500


def test_benchmark_metric_calculation():

    truth = [

        "Q001",

        "Q002",

        None,

        None
    ]

    predictions = [

        "Q001",

        "Q999",

        "Q888",

        None
    ]

    metrics = matching_metrics(

        truth,

        predictions
    )

    assert metrics["correct_question_ids"] == 1

    assert metrics["incorrect_question_ids"] == 1

    assert metrics["false_positive_decoys"] == 1

    assert metrics["precision_pct"] == 33.33

    assert metrics["recall_pct"] == 50.0

    assert metrics[
        "decoy_false_positive_rate_pct"
    ] == 50.0


def test_benchmark_scenario_validation():

    bank, papers = make_benchmark_data()

    cases = make_cases(bank, papers)

    lookup = {

        question.question_id: question.text

        for question in bank
    }

    assert len(cases) == 7

    assert sum(

        len(case.items)

        for case in cases

    ) == 280

    for case in cases:

        assert 20 <= len(case.items) <= 90

        genuine = [

            qid

            for _, qid in case.items

            if qid is not None
        ]

        assert len(genuine) == len(
            set(genuine)
        )

        for text, qid in case.items:

            if qid is None:

                continue

            original = lookup[qid].split()

            modified = text.split()

            assert len(original) == len(
                modified
            )

            changed = sum(

                first != second

                for first, second in zip(

                    original,

                    modified
                )
            )

            assert changed / len(original) <= 0.10

        if case.name != "fabricated_content":

            decoys = sum(

                qid is None

                for _, qid in case.items
            )

            assert decoys / len(case.items) <= 0.20



from backend.forensics.team_bridge import (
    build_team_forensic_engines,
    make_investigator_authorizer,
)


class SyntheticTestIdentity:

    def __init__(self):

        self.sessions = {

            "test-auditor": SimpleNamespace(
                role="auditor"
            ),

            "test-centre": SimpleNamespace(
                role="centre_admin"
            ),

            "test-developer": SimpleNamespace(
                role="developer"
            )
        }

    def authenticate(self, token):

        user = self.sessions.get(token)

        if user is None:

            raise PermissionError(
                "Invalid test session."
            )

        return user

    def require_role(self, token, allowed_roles):

        user = self.authenticate(token)

        if user.role not in allowed_roles:

            raise PermissionError(
                "Unauthorized test role."
            )

        return user


def test_team_bridge_paper_id_conversion(
    integration_data
):

    questions, variants = integration_data

    def mapper(paper_id):

        return f"P{int(paper_id[1:]):04d}"

    engines = build_team_forensic_engines(

        questions,

        variants,

        mapper
    )

    assert engines.paper_versions == {

        "P0001": 1,

        "P0002": 2
    }

    assert engines.paper_registry[0].paper_id == (
        "P0001"
    )

    assert engines.paper_registry[0].base_family_id == (
        "BASE_01"
    )

    report = engines.leak_detector.analyze_leak(

        [questions[0].text] * 20
    )

    exposure = engines.blast_radius.analyze(
        report
    )

    assert exposure.paper_exposures[0].paper_id == (
        "P0001"
    )


def test_team_bridge_duplicate_external_ids(
    integration_data
):

    questions, variants = integration_data

    with pytest.raises(ValueError):

        build_team_forensic_engines(

            questions,

            variants,

            lambda paper_id: "P0001"
        )


def test_team_bridge_invalid_external_id(
    integration_data
):

    questions, variants = integration_data

    with pytest.raises(ValueError):

        build_team_forensic_engines(

            questions,

            variants,

            lambda paper_id: ""
        )


def test_team_bridge_auditor_authorized(
    api_environment
):

    identity = SyntheticTestIdentity()

    authorize = make_investigator_authorizer(

        identity,

        "auditor"
    )

    with make_api_client(

        api_environment,

        authorize=authorize

    ) as client:

        response = client.get(

            "/api/security/summary",

            headers={

                "Authorization": (
                    "Bearer test-auditor"
                )
            }
        )

        assert response.status_code == 200

        assert response.headers[
            "cache-control"
        ] == "no-store"


@pytest.mark.parametrize(

    "token,expected_status",

    [

        (None, 401),

        ("unknown-test-token", 401),

        ("test-centre", 403),

        ("test-developer", 403)
    ]
)
def test_team_bridge_access_rejection(

    api_environment,

    token,

    expected_status
):

    identity = SyntheticTestIdentity()

    authorize = make_investigator_authorizer(

        identity,

        "auditor"
    )

    headers = {}

    if token is not None:

        headers["Authorization"] = (
            f"Bearer {token}"
        )

    with make_api_client(

        api_environment,

        authorize=authorize

    ) as client:

        response = client.get(

            "/api/security/summary",

            headers=headers
        )

        assert response.status_code == (
            expected_status
        )


def test_team_bridge_revoked_session(
    api_environment
):

    identity = SyntheticTestIdentity()

    authorize = make_investigator_authorizer(

        identity,

        "auditor"
    )

    with make_api_client(

        api_environment,

        authorize=authorize

    ) as client:

        headers = {

            "Authorization": "Bearer test-auditor"
        }

        first = client.get(

            "/api/security/summary",

            headers=headers
        )

        assert first.status_code == 200

        identity.sessions.pop(
            "test-auditor"
        )

        second = client.get(

            "/api/security/summary",

            headers=headers
        )

        assert second.status_code == 401
