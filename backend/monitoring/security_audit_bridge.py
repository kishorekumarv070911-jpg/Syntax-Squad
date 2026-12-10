import re

from backend.monitoring.event_schema import (
    SecurityEvent,
    EventType,
    EventOutcome,
)


EVENT_MAPPING = {
    ("LOGIN_SUCCESS", "SUCCESS"): (
        EventType.LOGIN_SUCCESS,
        EventOutcome.SUCCESS,
        "Successful authentication observed."
    ),

    ("LOGIN_DENIED", "DENIED"): (
        EventType.LOGIN_FAILED,
        EventOutcome.DENIED,
        "Login request denied; identity not established."
    ),

    ("PREMATURE_ACCESS_ATTEMPT", "DENIED"): (
        EventType.PREMATURE_ACCESS_DENIED,
        EventOutcome.DENIED,
        "Centre request denied before scheduled release."
    ),

    ("PAPER_RELEASE_SUCCESS", "SUCCESS"): (
        EventType.RELEASE_SUCCESS,
        EventOutcome.SUCCESS,
        "Authorized paper release observed."
    ),

    ("PAPER_RELEASE_DENIED", "DENIED"): (
        EventType.RELEASE_DENIED,
        EventOutcome.DENIED,
        "Paper release request denied."
    ),
}


class SecurityAuditBridge:

    def __init__(self, audit_store, sentinel):

        self.audit_store = audit_store
        self.sentinel = sentinel

    def record_event(
        self,
        actor_id,
        actor_role,
        event_type,
        risk_level,
        reason,
        status
    ):

        original = self.audit_store.record_event(
            actor_id=actor_id,
            actor_role=actor_role,
            event_type=event_type,
            risk_level=risk_level,
            reason=reason,
            status=status
        )

        mapping = EVENT_MAPPING.get(
            (event_type, status)
        )

        if mapping is None:
            return original

        mapped_type, outcome, description = mapping

        if mapped_type == EventType.LOGIN_FAILED:
            actor_id = "ANONYMOUS"
            actor_role = "unknown"

        centre_id = None

        if (
            actor_role == "centre_admin"
            and re.fullmatch(r"C[0-9]{3}", actor_id)
        ):
            centre_id = actor_id

        event = SecurityEvent(
            event_id=original["event_id"],
            timestamp=original["timestamp"],
            event_type=mapped_type,
            actor_id=actor_id,
            actor_role=actor_role,
            centre_id=centre_id,
            outcome=outcome,
            description=description
        )

        self.sentinel.record_event(event)

        return original

    def get_events(self, limit=100):

        return self.audit_store.get_events(limit)

    def get_summary(self):

        return self.audit_store.get_summary()
