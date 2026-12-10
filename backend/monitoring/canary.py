
from dataclasses import dataclass

from .event_schema import (
    SecurityEvent,
    SecurityAlert,
    EventType,
    EventOutcome,
)

from .sentinel import SentinelService


@dataclass(frozen=True)
class DecoyResource:

    resource_id: str
    name: str
    description: str


class CanaryService:

    def __init__(self, sentinel: SentinelService):

        self.sentinel = sentinel

        self._decoys = {
            "DEMO_DECOY_001": DecoyResource(
                resource_id="DEMO_DECOY_001",
                name="Synthetic Archive",
                description="Isolated demonstration decoy."
            ),

            "DEMO_DECOY_002": DecoyResource(
                resource_id="DEMO_DECOY_002",
                name="Synthetic Document",
                description="Contains no examination data."
            ),

            "DEMO_DECOY_003": DecoyResource(
                resource_id="DEMO_DECOY_003",
                name="Synthetic Registry",
                description="Local canary demonstration resource."
            )
        }

    def list_decoys(self) -> list[DecoyResource]:

        return list(self._decoys.values())

    def get_decoy(
        self,
        resource_id: str
    ) -> DecoyResource | None:

        return self._decoys.get(resource_id)

    def simulate_interaction(
        self,
        resource_id: str,
        actor_id: str,
        actor_role: str,
        simulated_authorized: bool,
        centre_id: str | None = None
    ) -> SecurityAlert | None:

        decoy = self.get_decoy(resource_id)

        if decoy is None:

            raise ValueError(
                "Unknown synthetic decoy resource."
            )

        if simulated_authorized:

            return None

        event = SecurityEvent(
            event_type=EventType.CANARY_TRIGGERED,
            actor_id=actor_id,
            actor_role=actor_role,
            centre_id=centre_id,
            resource_id=resource_id,
            outcome=EventOutcome.OBSERVED,
            description=(
                "Simulated unauthorized interaction "
                "with an isolated synthetic decoy."
            )
        )

        return self.sentinel.record_event(event)
