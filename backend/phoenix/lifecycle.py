
from threading import RLock
from uuid import uuid4

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from pydantic import Field

from backend.security.authentication import Role
from backend.forensics.api_router import LeakRequest
from backend.phoenix.api_router import (
    create_phoenix_router,
    build_reviewed_recovery,
)
from backend.phoenix.release_batch import check_recovery_window


class ReviewedEvidence(LeakRequest):
    reviewed_question_ids: list[str] = Field(
        min_length=1, max_length=90
    )


def install_phoenix_lifecycle(
    app, identity, bank, bases, reserve,
    variants, engines, release_at,
    clock, audit_store, version
):
    cases = {}
    pending = {}
    lock = RLock()
    bearer = HTTPBearer(auto_error=False)

    def authorize(*roles):
        def dependency(credentials=Depends(bearer)):
            if credentials is None:
                raise HTTPException(401, "Authentication required")
            try:
                return identity.require_role(
                    credentials.credentials, set(roles)
                )
            except PermissionError:
                raise HTTPException(403, "Access denied") from None
        return dependency

    read_access = authorize(Role.AUDITOR, Role.AUTHORITY)
    review_access = authorize(Role.AUDITOR)
    proposal_access = authorize(Role.AUTHORITY)

    def relative_clock():
        return int((clock() - release_at).total_seconds())

    def status_provider(principal):
        with lock:
            return {
                "status": pending.get("status", "READY"),
                "active_revision": version,
                "pending_proposal_id": pending.get("proposal_id"),
                "affected_papers": pending.get("affected_papers")
            }

    @app.post("/api/v1/phoenix/review")
    def review_evidence(
        request: ReviewedEvidence,
        user=Depends(review_access)
    ):
        evidence = engines.leak_detector.analyze_leak(
            request.submitted_questions
        )

        reviewed = set(request.reviewed_question_ids)

        if not reviewed <= set(evidence.matched_question_ids):
            raise HTTPException(
                422, "Reviewed IDs must match forensic evidence"
            )

        with lock:
            case_id = uuid4().hex

            audit_store.record_event(
                actor_id=user.username,
                actor_role=user.role.value,
                event_type="PHOENIX_EVIDENCE_REVIEWED",
                risk_level="MEDIUM",
                reason="Reviewed evidence case " + case_id,
                status="SUCCESS"
            )

            cases[case_id] = frozenset(reviewed)

        return {
            "case_id": case_id,
            "reviewed_questions": len(reviewed),
            "recovery_authorized": False
        }

    def propose_for_case(case_id, principal):
        with lock:
            if case_id not in cases:
                return None

            if pending.get("status") == "PENDING_AUTHORIZATION":
                raise HTTPException(409, "Recovery proposal already pending")

            try:
                result = build_reviewed_recovery(
                    bank=bank,
                    bases=bases,
                    reserve=reserve,
                    papers=variants,
                    reviewed_question_ids=cases[case_id],
                    clock=relative_clock
                )
            except PermissionError:
                raise HTTPException(409, "Recovery window closed") from None
            except ValueError:
                raise HTTPException(422, "Recovery validation failed") from None

            proposal_id = uuid4().hex

            response = {
                "proposal_id": proposal_id,
                "case_id": case_id,
                "status": result["status"],
                "affected_papers": result["affected_count"],
                "fairness_passed": result["fairness"]["passed"],
                "activation_performed": False
            }

            audit_store.record_event(
                actor_id=principal.username,
                actor_role=principal.role.value,
                event_type="PHOENIX_PROPOSAL_PREPARED",
                risk_level="MEDIUM",
                reason="Recovery proposal " + proposal_id,
                status="SUCCESS"
            )

            pending.update(response)
            pending["internal_result"] = result
            return response

    @app.get("/api/v1/phoenix/lifecycle")
    def lifecycle(user=Depends(read_access)):
        seconds = relative_clock()

        try:
            check_recovery_window(relative_clock)
            window_open = True
        except PermissionError:
            window_open = False

        with lock:
            return {
                "seconds_until_release": max(0, -seconds),
                "recovery_window_open": window_open,
                "reviewed_cases": len(cases),
                "active_revision": version,
                "recovery_status": pending.get("status", "READY"),
                "activation_available": False
            }

    app.include_router(
        create_phoenix_router(
            status_provider=status_provider,
            propose_for_case=propose_for_case,
            authorize_status=read_access,
            authorize_proposal=proposal_access
        )
    )
