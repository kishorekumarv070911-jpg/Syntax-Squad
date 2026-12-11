"""Shared Phoenix lifecycle for synthetic examinations."""

import math

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from pydantic import Field

from backend.security.authentication import Role
from backend.forensics.api_router import LeakRequest

from backend.monitoring.event_schema import (
    SecurityEvent,
    EventType,
    EventOutcome,
)

from backend.phoenix.api_router import create_phoenix_router
from backend.phoenix.release_batch import check_recovery_window


class ReviewedEvidence(LeakRequest):

    reviewed_question_ids: list[str] = Field(
        min_length=1,
        max_length=90
    )


def install_phoenix_lifecycle(
    app, identity, bank, bases, reserve,
    variants, engines, release_at,
    clock, audit_store, version,
    *,
    case_registry,
    phoenix_service,
    sentinel,
    propose_for_case
):

    if phoenix_service.registry is not case_registry:
        raise ValueError("Shared case registry required")

    bearer = HTTPBearer(auto_error=False)

    def authorize(*roles):

        def dependency(credentials=Depends(bearer)):

            if credentials is None:
                raise HTTPException(
                    401, "Authentication required"
                )

            try:
                identity.authenticate(
                    credentials.credentials
                )
            except PermissionError:
                raise HTTPException(
                    401, "Invalid or expired session"
                ) from None

            try:
                return identity.require_role(
                    credentials.credentials,
                    set(roles)
                )
            except PermissionError:
                raise HTTPException(
                    403, "Access denied"
                ) from None

        return dependency

    read_access = authorize(
        Role.AUDITOR,
        Role.AUTHORITY
    )

    review_access = authorize(Role.AUDITOR)
    proposal_access = authorize(Role.AUTHORITY)

    def relative_clock():
        return math.floor(
            (clock() - release_at).total_seconds()
        )

    @app.post("/api/v1/phoenix/review")
    def review_evidence(
        request: ReviewedEvidence,
        user=Depends(review_access)
    ):

        evidence = engines.leak_detector.analyze_leak(
            request.submitted_questions
        )

        reviewed = set(request.reviewed_question_ids)

        if not reviewed <= set(
            evidence.matched_question_ids
        ):
            raise HTTPException(
                422,
                "Reviewed IDs must match forensic evidence"
            )

        try:
            case = case_registry.create(
                evidence.matched_question_ids
            )

        except RuntimeError:
            raise HTTPException(
                503, "Investigation capacity reached"
            ) from None

        sentinel.record_event(
            SecurityEvent(
                event_type=EventType.FORENSIC_CASE_CREATED,
                actor_id=user.username,
                actor_role="AUDITOR",
                resource_id=case.case_id,
                outcome=EventOutcome.SUCCESS,
                description="Synthetic forensic case created."
            )
        )

        case = case_registry.review(
            case.case_id,
            reviewed,
            user.username
        )

        sentinel.record_event(
            SecurityEvent(
                event_type=EventType.FORENSIC_CASE_REVIEWED,
                actor_id=user.username,
                actor_role="AUDITOR",
                resource_id=case.case_id,
                outcome=EventOutcome.SUCCESS,
                description=(
                    "Evidence reviewed. "
                    "Recovery not automatically authorized."
                )
            )
        )

        audit_store.record_event(
            actor_id=user.username,
            actor_role=user.role.value,
            event_type="PHOENIX_EVIDENCE_REVIEWED",
            risk_level="MEDIUM",
            reason="Reviewed evidence case " + case.case_id,
            status="SUCCESS"
        )

        return {
            "case_id": case.case_id,
            "reviewed_questions": len(
                case.reviewed_question_ids
            ),
            "recovery_authorized": False
        }

    @app.get("/api/v1/phoenix/lifecycle")
    def lifecycle(user=Depends(read_access)):

        seconds = relative_clock()

        try:
            check_recovery_window(relative_clock)
            window_open = True
        except PermissionError:
            window_open = False

        status = phoenix_service.status(user)

        return {
            "seconds_until_release": max(0, -seconds),
            "recovery_window_open": window_open,
            "reviewed_cases": case_registry.reviewed_count(),
            "active_revision": status["active_revision"],
            "recovery_status": status["status"],
            "activation_available": False
        }

    app.include_router(
        create_phoenix_router(
            status_provider=phoenix_service.status,
            propose_for_case=propose_for_case,
            authorize_status=read_access,
            authorize_proposal=proposal_access
        )
    )
