"""Synthetic forensic investigation case registry."""

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4


@dataclass(frozen=True)
class ForensicCase:
    case_id: str
    candidate_question_ids: tuple[str, ...]
    created_at: str
    status: str = "PENDING_REVIEW"
    reviewed_question_ids: tuple[str, ...] = ()
    reviewed_by: str | None = None
    reviewed_at: str | None = None


class ForensicCaseRegistry:

    def __init__(self, max_cases=500):
        if max_cases < 1:
            raise ValueError("Invalid registry capacity")

        self._cases = {}
        self._lock = RLock()
        self._max_cases = max_cases

    @staticmethod
    def _normalize(question_ids):
        ids = tuple(question_ids)

        if not ids or len(ids) > 90:
            raise ValueError("Invalid evidence count")

        if any(
            not isinstance(q, str) or not q.strip()
            for q in ids
        ):
            raise ValueError("Invalid question identifier")

        return tuple(sorted(set(ids)))

    def create(self, matched_question_ids):

        candidates = self._normalize(
            matched_question_ids
        )

        with self._lock:

            if len(self._cases) >= self._max_cases:
                raise RuntimeError("Case registry capacity reached")

            case = ForensicCase(
                case_id="CASE-" + uuid4().hex,
                candidate_question_ids=candidates,
                created_at=datetime.now(
                    timezone.utc
                ).isoformat()
            )

            self._cases[case.case_id] = case

            return case

    def get(self, case_id):

        with self._lock:
            return self._cases.get(case_id)

    def review(self, case_id, reviewed_question_ids, reviewer):

        reviewed = self._normalize(
            reviewed_question_ids
        )

        if not isinstance(reviewer, str) or not reviewer.strip():
            raise ValueError("Reviewer identity required")

        with self._lock:

            case = self._cases.get(case_id)

            if case is None:
                raise KeyError("Unknown forensic case")

            if case.status != "PENDING_REVIEW":
                raise ValueError("Case already reviewed")

            if not set(reviewed).issubset(
                case.candidate_question_ids
            ):
                raise ValueError(
                    "Reviewed evidence must belong to the case"
                )

            updated = replace(
                case,
                status="REVIEWED",
                reviewed_question_ids=reviewed,
                reviewed_by=reviewer,
                reviewed_at=datetime.now(
                    timezone.utc
                ).isoformat()
            )

            self._cases[case_id] = updated

            return updated

    def reviewed_count(self):

        with self._lock:
            return sum(
                case.status == "REVIEWED"
                for case in self._cases.values()
            )

    def get_reviewed(self, case_id):

        with self._lock:

            case = self._cases.get(case_id)

            if case is None or case.status != "REVIEWED":
                return None

            return case
