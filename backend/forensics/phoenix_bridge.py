"""Connect reviewed synthetic forensic cases to Phoenix proposals."""

from threading import RLock
from uuid import uuid4

from fastapi import HTTPException

from backend.phoenix.api_router import build_reviewed_recovery
from backend.phoenix.release_batch import check_recovery_window


class PhoenixCaseService:

    def __init__(
        self,
        registry,
        bank,
        bases,
        reserve,
        papers,
        clock,
    ):
        self.registry = registry
        self.bank = tuple(bank)
        self.bases = tuple(bases)
        self.reserve = tuple(reserve)
        self.papers = tuple(papers)
        self.clock = clock

        self._lock = RLock()
        self._pending = None
        self._pending_result = None

    def status(self, principal):

        with self._lock:

            return {
                "status": (
                    "PENDING_AUTHORIZATION"
                    if self._pending else "READY"
                ),
                "active_revision": getattr(self, "active_revision", 1),
                "pending_proposal_id": (
                    self._pending["proposal_id"]
                    if self._pending else None
                ),
                "affected_papers": (
                    self._pending["affected_papers"]
                    if self._pending else None
                )
            }

    def propose(self, case_id, principal):

        with self._lock:

            case = self.registry.get_reviewed(case_id)

            if case is None:
                return None

            try:
                check_recovery_window(self.clock)

            except (ValueError, PermissionError, RuntimeError):
                raise HTTPException(
                    status_code=409,
                    detail="Phoenix recovery window is closed"
                ) from None

            if self._pending is not None:

                if self._pending["case_id"] == case_id:
                    return dict(self._pending)

                raise HTTPException(
                    status_code=409,
                    detail="Another recovery proposal is pending"
                )

            try:
                result = build_reviewed_recovery(
                    bank=self.bank,
                    bases=self.bases,
                    reserve=self.reserve,
                    papers=self.papers,
                    reviewed_question_ids=(
                        case.reviewed_question_ids
                    ),
                    clock=self.clock
                )

            except (ValueError, PermissionError, RuntimeError):
                raise HTTPException(
                    status_code=409,
                    detail="Recovery proposal could not be prepared"
                ) from None

            status = result["status"]

            if status not in (
                "PENDING_AUTHORIZATION",
                "NO_CHANGES",
            ):
                raise HTTPException(
                    status_code=409,
                    detail="Unexpected recovery state"
                )

            fairness_passed = (
                result["fairness"]["passed"] is True
            )

            if not fairness_passed:
                raise HTTPException(
                    status_code=409,
                    detail="Recovery fairness validation failed"
                )

            proposal = {
                "proposal_id": "PROP-" + uuid4().hex,
                "case_id": case_id,
                "status": status,
                "affected_papers": result["affected_count"],
                "fairness_passed": fairness_passed,
                "activation_performed": False
            }

            if status == "PENDING_AUTHORIZATION":
                self._pending = dict(proposal)
                self._pending_result = result

            return proposal
