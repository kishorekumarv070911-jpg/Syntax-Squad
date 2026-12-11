
from datetime import timedelta

from .event_schema import (
    SecurityEvent,
    SecurityAlert,
    EventType,
    EventOutcome,
    RiskLevel,
)


class RiskEngine:

    WINDOW_MINUTES = 10

    def count_recent_failures(
        self,
        event: SecurityEvent,
        history: list[SecurityEvent]
    ) -> int:

        window_start = event.timestamp - timedelta(
            minutes=self.WINDOW_MINUTES
        )

        matching_ids = set()

        for previous in [*history, event]:

            if (
                previous.actor_id == event.actor_id
                and previous.event_type == event.event_type
                and (
                    previous.outcome == EventOutcome.FAILED
                    or (
                        event.event_type == EventType.LOGIN_FAILED
                        and previous.outcome == EventOutcome.DENIED
                    )
                )
                and window_start <= previous.timestamp
                <= event.timestamp
            ):
                matching_ids.add(previous.event_id)

        return len(matching_ids)

    def classify(
        self,
        event: SecurityEvent,
        history: list[SecurityEvent] | None = None
    ) -> SecurityAlert:

        if history is None:
            history = []

        risk = RiskLevel.LOW
        reason = "Routine security activity recorded."

        high_risk_events = {
            EventType.PREMATURE_ACCESS_DENIED:
                "Premature examination access was denied.",

            EventType.CROSS_CENTRE_ACCESS_DENIED:
                "A request targeting another centre was denied.",

            EventType.CANARY_TRIGGERED:
                "A monitored synthetic decoy was accessed.",

            EventType.LOG_INTEGRITY_FAILURE:
                "An audit integrity inconsistency was detected."
        }

        if event.event_type in high_risk_events:

            risk = RiskLevel.HIGH
            reason = high_risk_events[event.event_type]

        elif event.event_type == EventType.LOGIN_FAILED:

            count = self.count_recent_failures(
                event, history
            )

            if count >= 5:

                risk = RiskLevel.HIGH

            elif count >= 3:

                risk = RiskLevel.MEDIUM

            reason = (
                f"{count} failed login attempt(s) "
                f"within {self.WINDOW_MINUTES} minutes."
            )

        elif event.event_type == EventType.TRUSTEE_APPROVAL_FAILED:

            count = self.count_recent_failures(
                event, history
            )

            risk = RiskLevel.MEDIUM

            if count >= 3:
                risk = RiskLevel.HIGH

            reason = (
                f"{count} trustee approval failure(s) "
                f"within {self.WINDOW_MINUTES} minutes."
            )

        elif event.event_type == EventType.PHOENIX_PROPOSAL_DENIED:

            risk = RiskLevel.MEDIUM
            reason = "Phoenix recovery proposal was denied."

        elif event.event_type == EventType.RELEASE_DENIED:

            risk = RiskLevel.MEDIUM
            reason = "Examination release request was denied."

        return SecurityAlert(
            event_id=event.event_id,
            timestamp=event.timestamp,
            actor_id=event.actor_id,
            event_type=event.event_type,
            risk_level=risk,
            reason=reason
        )
