
from backend.monitoring.event_schema import (
    SecurityEvent,
    EventType,
    EventOutcome,
)


EVENT_MAPPING = {
    "LOGIN_SUCCESS": (
        EventType.LOGIN_SUCCESS,
        EventOutcome.SUCCESS
    ),

    "LOGIN_DENIED": (
        EventType.LOGIN_FAILED,
        EventOutcome.FAILED
    ),

    "PREMATURE_ACCESS_ATTEMPT": (
        EventType.PREMATURE_ACCESS_DENIED,
        EventOutcome.DENIED
    ),

    "PAPER_RELEASE_SUCCESS": (
        EventType.RELEASE_SUCCESS,
        EventOutcome.SUCCESS
    ),

    "PAPER_RELEASE_DENIED": (
        EventType.RELEASE_DENIED,
        EventOutcome.DENIED
    ),
}


def forward_security_event(
    sentinel,
    *,
    actor_id,
    actor_role,
    event_type,
    reason
):

    mapped = EVENT_MAPPING.get(event_type)

    if mapped is None:
        return None

    mapped_type, outcome = mapped

    centre_id = (
        actor_id
        if actor_role == "centre_admin"
        else None
    )

    event = SecurityEvent(
        event_type=mapped_type,
        actor_id=actor_id,
        actor_role=actor_role,
        centre_id=centre_id,
        outcome=outcome,
        description=reason
    )

    return sentinel.record_event(event)
