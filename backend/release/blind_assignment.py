
"""GHOST PAPER | Secure Blind Assignment Protocol."""

from datetime import datetime, timedelta, timezone
from random import SystemRandom
from threading import RLock
from typing import Callable, Sequence


class BlindAssignment:
    """Secure one-to-one examination paper allocation."""

    TOTAL_CENTRES = 500
    TOTAL_PAPERS = 500
    ASSIGNMENT_WINDOW = timedelta(minutes=30)

    def __init__(
        self,
        release_at: datetime,
        clock: Callable[[], datetime] | None = None
    ):

        if release_at.utcoffset() is None:
            raise ValueError("Timezone required")

        self._release_at = release_at.astimezone(
            timezone.utc
        )

        self._clock = clock or (
            lambda: datetime.now(timezone.utc)
        )

        self._centre_ids = tuple(
            f"C{i:03d}"
            for i in range(1, 501)
        )

        self._expected_papers = {
            f"P{i:04d}"
            for i in range(1, 501)
        }

        self._assignments: dict[str, str] = {}
        self._assigned_at: datetime | None = None

        self._random = SystemRandom()
        self._lock = RLock()

    def generate(
        self,
        paper_ids: Sequence[str]
    ) -> dict:
        """Generate a single randomized allocation."""

        with self._lock:

            if self._assignments:
                raise PermissionError(
                    "Assignments already finalized"
                )

            now = self._clock()

            if now.utcoffset() is None:
                raise ValueError("Invalid clock timezone")

            assignment_opens = (
                self._release_at - self.ASSIGNMENT_WINDOW
            )

            if now < assignment_opens:
                raise PermissionError(
                    "Assignment window has not opened"
                )

            if now >= self._release_at:
                raise PermissionError(
                    "Assignment window has closed"
                )

            papers = list(paper_ids)

            if len(papers) != self.TOTAL_PAPERS:
                raise ValueError(
                    "Exactly 500 papers required"
                )

            if len(set(papers)) != self.TOTAL_PAPERS:
                raise ValueError(
                    "Duplicate paper identifiers"
                )

            if set(papers) != self._expected_papers:
                raise ValueError(
                    "Invalid paper identifiers"
                )

            papers.sort()
            self._random.shuffle(papers)

            self._assignments = dict(
                zip(self._centre_ids, papers)
            )

            self._assigned_at = now.astimezone(
                timezone.utc
            )

            return self.get_status()

    def paper_for(self, centre_id: str) -> str:
        """Internal lookup for the trusted release service."""

        with self._lock:

            if centre_id not in self._centre_ids:
                raise ValueError("Invalid centre identifier")

            if not self._assignments:
                raise PermissionError(
                    "Assignment not finalized"
                )

            return self._assignments[centre_id]

    def get_status(self) -> dict:
        """Return allocation metadata without revealing mapping."""

        with self._lock:

            assigned = len(self._assignments)

            return {
                "protocol": "PHANTOM",
                "module": "BLIND_ASSIGNMENT",
                "total_centres": self.TOTAL_CENTRES,
                "total_papers": self.TOTAL_PAPERS,
                "assigned_centres": assigned,
                "unique_papers": len(
                    set(self._assignments.values())
                ),
                "assignment_opens": (
                    self._release_at
                    - self.ASSIGNMENT_WINDOW
                ).isoformat(),
                "assigned_at": (
                    self._assigned_at.isoformat()
                    if self._assigned_at else None
                ),
                "status": (
                    "ASSIGNED" if assigned else "PENDING"
                )
            }


# Local demonstration

if __name__ == "__main__":

    now = datetime.now(timezone.utc)

    assignment = BlindAssignment(
        release_at=now + timedelta(minutes=15)
    )

    papers = [
        f"P{i:04d}"
        for i in range(1, 501)
    ]

    status = assignment.generate(papers)

    print("=" * 48)
    print(" GHOST PAPER | BLIND ASSIGNMENT")
    print("=" * 48)

    print("Registered centres:", status["total_centres"])
    print("Available papers:", status["total_papers"])
    print("Assigned centres:", status["assigned_centres"])
    print("Unique papers:", status["unique_papers"])
    print("Assignment status:", status["status"])
    print("Randomization: OS-backed secure randomness")
    print("Assignment mapping: NOT PUBLIC")

    print("=" * 48)
