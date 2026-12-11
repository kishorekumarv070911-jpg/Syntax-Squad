
"""GHOST PAPER | PHANTOM Security API Gateway."""

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response
)
from fastapi import Request
import base64
from backend.release.ghost_qr import GhostQR

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from pydantic import BaseModel, Field, SecretStr

from backend.security.authentication import Role
from backend.security.ownership import GhostOwnership
from backend.security.secure_release import SecureReleaseEngine
from backend.release.release_manager import ReleaseManager


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: SecretStr


class ReleaseRequest(BaseModel):
    qr_token: str = Field(min_length=1, max_length=200)


class QRRequest(BaseModel):
    centre_id: str = Field(pattern=r"^C[0-9]{3}$")


class RevokeRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)


def build_security_router(
    identity: GhostOwnership,
    engine: SecureReleaseEngine,
    manager: ReleaseManager
) -> APIRouter:

    router = APIRouter(
        prefix="/api",
        tags=["PHANTOM Security"]
    )

    bearer = HTTPBearer(auto_error=False)

    status_roles = {
        Role.AUTHORITY,
        Role.TRUSTEE,
        Role.CENTRE_ADMIN,
        Role.AUDITOR
    }

    def current_session(
        credentials: HTTPAuthorizationCredentials | None
        = Depends(bearer)
    ) -> str:

        if credentials is None:
            raise HTTPException(
                status_code=401,
                detail="Authentication required"
            )

        token = credentials.credentials

        try:
            identity.authenticate(token)

        except PermissionError:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired session"
            ) from None

        return token

    def require_roles(token, roles):

        try:
            return identity.require_role(token, roles)

        except PermissionError:
            raise HTTPException(
                status_code=403,
                detail="Access denied"
            ) from None

    @router.post("/auth/login")
    def login(
        request: LoginRequest,
        response: Response,
        http_request: Request
    ):

        try:

            token = identity.login(
                request.username,
                request.password.get_secret_value()
            )

            user = identity.authenticate(token)

        except PermissionError:
            raise HTTPException(
                status_code=401,
                detail="Invalid credentials"
            ) from None
        http_request.state.audit_actor = (
            user.centre_id or user.username,
            user.role.value
        )

        response.headers["Cache-Control"] = "no-store"

        return {
            "protocol": "PHANTOM",
            "access_token": token,
            "token_type": "bearer",
            "expires_in": 1800,
            "username": user.username,
            "role": user.role.value,
            "centre_id": user.centre_id,
            "status": "AUTHENTICATED"
        }

    @router.get("/auth/me")
    def get_identity(
        token: str = Depends(current_session)
    ):

        user = identity.authenticate(token)

        return {
            "username": user.username,
            "role": user.role.value,
            "centre_id": user.centre_id,
            "status": "ACTIVE"
        }

    @router.post("/auth/logout")
    def logout(
        token: str = Depends(current_session)
    ):

        identity.logout(token)

        return {"status": "LOGGED_OUT"}

    @router.get("/trustees/status")
    def trustee_status(
        token: str = Depends(current_session)
    ):

        require_roles(token, status_roles)

        return engine.get_status()["trustees"]

    @router.get("/release/status")
    def release_status(
        token: str = Depends(current_session)
    ):

        require_roles(token, status_roles)

        return engine.get_status()

    @router.post("/release/qr")
    def issue_qr(
        request: QRRequest,
        response: Response,
        token: str = Depends(current_session),
        include_image: bool = False
    ):

        require_roles(token, {Role.AUTHORITY})

        try:

            qr_token = manager.issue_qr(
                token,
                request.centre_id
            )

        except PermissionError:
            raise HTTPException(
                status_code=403,
                detail="QR issuance denied"
            ) from None

        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid centre credential request"
            ) from None

        response.headers["Cache-Control"] = "no-store"

        result = {
            "centre_id": request.centre_id,
            "qr_token": qr_token,
            "size_bytes": len(qr_token.encode("ascii")),
            "status": "ISSUED"
        }

        if include_image:
            result["qr_png_base64"] = base64.b64encode(
                GhostQR.generate_png(qr_token)
            ).decode("ascii")

        return result

    @router.post("/release/authorize")
    def authorize_release(
        request: ReleaseRequest,
        token: str = Depends(current_session)
    ):

        require_roles(token, {Role.CENTRE_ADMIN})

        try:

            paper = manager.retrieve_paper(
                token,
                request.qr_token
            )

        except PermissionError:
            raise HTTPException(
                status_code=403,
                detail="Paper release denied"
            ) from None

        return Response(
            content=paper,
            media_type="application/octet-stream",
            headers={
                "Cache-Control": "no-store",
                "Content-Disposition":
                    'attachment; filename="exam-paper.bin"',
                "X-Content-Type-Options": "nosniff"
            }
        )


    @router.get("/ownership/status")
    def ownership_status(
        response: Response,
        token: str = Depends(current_session)
    ):
        require_roles(token, {Role.AUTHORITY})
        response.headers["Cache-Control"] = "no-store"
        return identity.get_ownership_status(token)

    @router.post("/ownership/revoke")
    def revoke_access(
        request: RevokeRequest,
        token: str = Depends(current_session)
    ):

        require_roles(token, {Role.AUTHORITY})

        try:

            return identity.revoke_access(
                token,
                request.username
            )

        except PermissionError:
            raise HTTPException(
                status_code=403,
                detail="Revocation denied"
            ) from None

        except ValueError:
            raise HTTPException(
                status_code=404,
                detail="Account not found"
            ) from None

    @router.post("/ownership/transfer")
    def transfer_ownership(
        token: str = Depends(current_session)
    ):

        require_roles(token, {Role.AUTHORITY})

        return identity.transfer_ownership(token)

    return router
