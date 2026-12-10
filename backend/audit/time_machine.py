
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PublicKey,
)

from backend.monitoring.event_schema import (
    SecurityEvent,
    EventType,
    RiskLevel,
)

from backend.monitoring.risk_engine import RiskEngine

from .ghost_witness import (
    GhostWitness,
    AuditCheckpoint,
    AuditVerification,
)


class TimelineEntry(BaseModel):

    sequence: int

    event_id: str

    timestamp: datetime

    event_type: EventType

    actor_id: str

    actor_role: str

    centre_id: str | None = None

    target_centre_id: str | None = None

    resource_id: str | None = None

    outcome: str

    description: str

    risk_level: RiskLevel

    risk_reason: str

    integrity_status: str


class TimelineReport(BaseModel):

    total_database_events: int

    selected_events: int

    high_risk_count: int

    medium_risk_count: int

    low_risk_count: int

    verified_events: int

    unverified_events: int

    audit_status: str

    audit_verification: AuditVerification | None = None

    first_event_at: datetime | None = None

    last_event_at: datetime | None = None

    duration_seconds: float

    timeline: list[TimelineEntry]

    limitations: list[str]


class TimeMachine:

    def __init__(
        self,
        db_path: str | Path,
        log_id: str = "GHOST_PAPER_DEMO"
    ):

        self.witness = GhostWitness(
            db_path,
            log_id
        )

        self.risk_engine = RiskEngine()


    def reconstruct(
        self,
        actor_id: str | None = None,
        centre_id: str | None = None,
        event_type: EventType | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        checkpoint: AuditCheckpoint | None = None,
        public_key: Ed25519PublicKey | None = None
    ) -> TimelineReport:

        if (checkpoint is None) != (public_key is None):

            raise ValueError(
                "Checkpoint and public key must "
                "be supplied together."
            )

        for timestamp in (start_time, end_time):

            if timestamp is not None:

                if (
                    timestamp.tzinfo is None
                    or timestamp.utcoffset() is None
                ):

                    raise ValueError(
                        "Time filters must be "
                        "timezone-aware."
                    )

        if (
            start_time is not None
            and end_time is not None
            and start_time > end_time
        ):

            raise ValueError(
                "Start time cannot be after end time."
            )

        records = self.witness.read_records()

        verification = None

        verified_count = 0

        audit_status = "NOT_CHECKED"

        if checkpoint is not None:

            verification = self.witness._verify_records(

                records,

                checkpoint,

                public_key
            )

            audit_status = verification.status

            if verification.valid:

                verified_count = (
                    verification.verified_records
                )

        entries = []

        actor_history = {}

        for index, record in enumerate(records):

            event = SecurityEvent.model_validate_json(

                record["event_json"]
            )

            history = actor_history.setdefault(

                event.actor_id,

                []
            )

            risk = self.risk_engine.classify(

                event,

                history
            )

            history.append(event)

            if (
                actor_id is not None
                and event.actor_id != actor_id
            ):

                continue

            if (
                centre_id is not None
                and centre_id not in (
                    event.centre_id,
                    event.target_centre_id
                )
            ):

                continue

            if (
                event_type is not None
                and event.event_type != event_type
            ):

                continue

            if (
                start_time is not None
                and event.timestamp < start_time
            ):

                continue

            if (
                end_time is not None
                and event.timestamp > end_time
            ):

                continue

            if (
                verification is not None
                and not verification.valid
            ):

                integrity = "VERIFICATION_FAILED"

            elif index < verified_count:

                integrity = "VERIFIED"

            else:

                integrity = "UNVERIFIED"

            entries.append(

                TimelineEntry(

                    sequence=record["sequence"],

                    event_id=str(event.event_id),

                    timestamp=event.timestamp,

                    event_type=event.event_type,

                    actor_id=event.actor_id,

                    actor_role=event.actor_role,

                    centre_id=event.centre_id,

                    target_centre_id=(
                        event.target_centre_id
                    ),

                    resource_id=event.resource_id,

                    outcome=event.outcome.value,

                    description=event.description,

                    risk_level=risk.risk_level,

                    risk_reason=risk.reason,

                    integrity_status=integrity
                )
            )

        entries.sort(

            key=lambda entry: (

                entry.timestamp,

                entry.sequence
            )
        )

        first = (

            entries[0].timestamp

            if entries else None
        )

        last = (

            entries[-1].timestamp

            if entries else None
        )

        duration = (

            (last - first).total_seconds()

            if first is not None
            and last is not None

            else 0.0
        )

        verified = sum(

            entry.integrity_status == "VERIFIED"

            for entry in entries
        )

        return TimelineReport(

            total_database_events=len(records),

            selected_events=len(entries),

            high_risk_count=sum(

                entry.risk_level == RiskLevel.HIGH

                for entry in entries
            ),

            medium_risk_count=sum(

                entry.risk_level == RiskLevel.MEDIUM

                for entry in entries
            ),

            low_risk_count=sum(

                entry.risk_level == RiskLevel.LOW

                for entry in entries
            ),

            verified_events=verified,

            unverified_events=(
                len(entries) - verified
            ),

            audit_status=audit_status,

            audit_verification=verification,

            first_event_at=first,

            last_event_at=last,

            duration_seconds=duration,

            timeline=entries,

            limitations=[

                "Event timestamps represent recorded "
                "times, not independently trusted times.",

                "Risk levels are reconstructed using "
                "the current risk classification rules.",

                "Risk levels are not proof of "
                "malicious intent.",

                "Checkpoint verification protects "
                "record integrity, not factual accuracy.",

                "Unverified records require "
                "additional investigator review.",

                "Investigation status changes are "
                "not included in this timeline.",

                "Temporal correlation does not "
                "establish individual guilt.",

                "Access to timeline reports requires "
                "authorization during API integration."
            ]
        )
