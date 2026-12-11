
from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    AwareDatetime,
)


class EventType(str, Enum):
    LOGIN_SUCCESS = "LOGIN_SUCCESS"
    LOGIN_FAILED = "LOGIN_FAILED"

    PAPER_ACCESS_REQUEST = "PAPER_ACCESS_REQUEST"
    PREMATURE_ACCESS_DENIED = "PREMATURE_ACCESS_DENIED"

    CROSS_CENTRE_ACCESS_DENIED = "CROSS_CENTRE_ACCESS_DENIED"

    TRUSTEE_APPROVAL_SUCCESS = "TRUSTEE_APPROVAL_SUCCESS"
    TRUSTEE_APPROVAL_FAILED = "TRUSTEE_APPROVAL_FAILED"

    RELEASE_SUCCESS = "RELEASE_SUCCESS"
    RELEASE_DENIED = "RELEASE_DENIED"

    CANARY_TRIGGERED = "CANARY_TRIGGERED"

    LOG_INTEGRITY_FAILURE = "LOG_INTEGRITY_FAILURE"

    FORENSIC_CASE_CREATED = "FORENSIC_CASE_CREATED"
    FORENSIC_CASE_REVIEWED = "FORENSIC_CASE_REVIEWED"
    PHOENIX_PROPOSAL_PREPARED = "PHOENIX_PROPOSAL_PREPARED"
    PHOENIX_PROPOSAL_DENIED = "PHOENIX_PROPOSAL_DENIED"
    PHOENIX_RECOVERY_PREPARED = "PHOENIX_RECOVERY_PREPARED"


class EventOutcome(str, Enum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    DENIED = "DENIED"
    OBSERVED = "OBSERVED"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class InvestigationStatus(str, Enum):
    OPEN = "OPEN"
    INVESTIGATING = "INVESTIGATING"
    RESOLVED = "RESOLVED"
    DISMISSED = "DISMISSED"


class SecurityEvent(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        frozen=True
    )

    event_id: UUID = Field(default_factory=uuid4)

    timestamp: AwareDatetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    event_type: EventType

    actor_id: str = Field(
        min_length=1,
        max_length=100
    )

    actor_role: str = Field(
        min_length=1,
        max_length=50
    )

    centre_id: str | None = None

    target_centre_id: str | None = None

    resource_id: str | None = None

    outcome: EventOutcome

    description: str = Field(
        default="",
        max_length=500
    )


class SecurityAlert(BaseModel):

    model_config = ConfigDict(extra="forbid")

    alert_id: UUID = Field(default_factory=uuid4)

    event_id: UUID

    timestamp: AwareDatetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    actor_id: str

    event_type: EventType

    risk_level: RiskLevel

    reason: str

    status: InvestigationStatus = InvestigationStatus.OPEN
