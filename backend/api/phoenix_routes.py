"""Authority-controlled Phoenix recovery API."""

from cryptography.exceptions import InvalidSignature
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field

from backend.security.authentication import Role


class ActivationRequest(BaseModel):
    proposal_id: str = Field(
        min_length=1, max_length=128
    )


class SuspensionRequest(BaseModel):
    compromised_ids: list[str] = Field(
        min_length=1, max_length=3000
    )


def build_phoenix_router(
    identity,
    lifecycle,
    resolve_proposal
):
    router = APIRouter(
        prefix="/api/phoenix",
        tags=["Phoenix Recovery"]
    )

    bearer = HTTPBearer(auto_error=False)

    def require_authority(credentials=Depends(bearer)):
        if credentials is None:
            raise HTTPException(
                status_code=401,
                detail="Authentication required"
            )

        token = credentials.credentials

        try:
            user = identity.authenticate(token)
        except PermissionError:
            raise HTTPException(
                status_code=401,
                detail="Invalid session"
            ) from None

        if user.role != Role.AUTHORITY:
            raise HTTPException(
                status_code=403,
                detail="Authority access required"
            )

        return token

    def execute(request, operation):
        try:
            result = operation()

        except (PermissionError, InvalidSignature):
            raise HTTPException(
                status_code=403,
                detail="Operation denied by recovery policy"
            ) from None

        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid recovery request"
            ) from None

        except RuntimeError:
            raise HTTPException(
                status_code=503,
                detail="Recovery service unavailable"
            ) from None

        request.state.phoenix_revision = (
            result["active_revision"]
        )

        return result

    @router.get("/status")
    def status(token=Depends(require_authority)):
        return lifecycle.get_status()

    @router.post("/activate")
    def activate(
        body: ActivationRequest,
        request: Request,
        token=Depends(require_authority)
    ):
        proposal = resolve_proposal(body.proposal_id)

        if proposal is None:
            raise HTTPException(
                status_code=404,
                detail="Recovery proposal unavailable"
            )

        return execute(
            request,
            lambda: lifecycle.activate_recovery(
                token,
                proposed_papers=proposal["proposed_papers"],
                compromised_ids=proposal["compromised_ids"],
                signature=proposal["signature"]
            )
        )

    @router.post("/assign")
    def assign(
        request: Request,
        token=Depends(require_authority)
    ):
        return execute(
            request,
            lambda: lifecycle.finalize_assignment(token)
        )

    @router.post("/suspend")
    def suspend(
        body: SuspensionRequest,
        request: Request,
        token=Depends(require_authority)
    ):
        return execute(
            request,
            lambda: lifecycle.suspend_examination(
                token,
                compromised_ids=body.compromised_ids
            )
        )

    return router
