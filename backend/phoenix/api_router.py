
"""Protected Phoenix recovery dashboard interfaces."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.phoenix.recovery import propose_recovery
from backend.phoenix.release_batch import check_recovery_window


class RecoveryRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(
        min_length=1,
        max_length=128,
    )


class RecoveryStatus(BaseModel):

    model_config = ConfigDict(extra="forbid")

    status: Literal[
        "READY",
        "PENDING_AUTHORIZATION",
        "NO_CHANGES",
        "PREPARED_NOT_ACTIVE",
    ]

    active_revision: int = Field(ge=1)

    pending_proposal_id: str | None = None

    affected_papers: int | None = Field(
        default=None,
        ge=0,
        le=500,
    )


class RecoveryProposalResponse(BaseModel):

    model_config = ConfigDict(extra="forbid")

    proposal_id: str

    case_id: str

    status: Literal[
        "PENDING_AUTHORIZATION",
        "NO_CHANGES",
    ]

    affected_papers: int = Field(
        ge=0,
        le=500,
    )

    fairness_passed: bool

    activation_performed: Literal[False] = False


def build_reviewed_recovery(
    *,
    bank,
    bases,
    reserve,
    papers,
    reviewed_question_ids,
    clock,
):
    """Prepare recovery using trusted reviewed evidence."""

    check_recovery_window(clock)

    bank = tuple(bank)
    bases = tuple(bases)
    reserve = tuple(reserve)
    papers = tuple(papers)

    reviewed_ids = set(reviewed_question_ids)

    if not reviewed_ids:
        raise ValueError(
            "Reviewed compromised questions are required"
        )

    known_ids = {
        question.question_id
        for question in bank
    }

    if not reviewed_ids <= known_ids:
        raise ValueError(
            "Unknown reviewed question identifiers"
        )

    result = propose_recovery(
        bank,
        bases,
        reserve,
        papers,
        reviewed_ids,
    )

    check_recovery_window(clock)

    # Internal result only.
    # Never return the full paper collection
    # directly through the dashboard.

    return result


def create_phoenix_router(
    *,
    status_provider,
    propose_for_case,
    authorize_status,
    authorize_proposal,
):
    """Connect Phoenix to shared authorized exam state."""

    callbacks = (
        status_provider,
        propose_for_case,
        authorize_status,
        authorize_proposal,
    )

    if not all(callable(item) for item in callbacks):
        raise ValueError(
            "Phoenix integration callbacks are required"
        )

    router = APIRouter(
        prefix="/api/v1/phoenix",
        tags=["Phoenix Recovery"],
    )

    @router.get(
        "/status",
        response_model=RecoveryStatus,
    )
    def recovery_status(
        principal=Depends(authorize_status),
    ):

        if principal is None:
            raise HTTPException(
                status_code=403,
                detail="Access denied",
            )

        result = status_provider(principal)

        if result is None:
            raise HTTPException(
                status_code=503,
                detail="Recovery state unavailable",
            )

        return result

    @router.post(
        "/propose",
        response_model=RecoveryProposalResponse,
    )
    def recovery_proposal(
        request: RecoveryRequest,
        principal=Depends(authorize_proposal),
    ):

        if principal is None:
            raise HTTPException(
                status_code=403,
                detail="Access denied",
            )

        result = propose_for_case(
            request.case_id,
            principal,
        )

        if result is None:
            raise HTTPException(
                status_code=409,
                detail="Reviewed recovery case unavailable",
            )

        return result

    return router
