
from types import SimpleNamespace

from fastapi import Depends, HTTPException

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

from .integration import build_forensic_engines


def build_team_forensic_engines(
    questions,
    variants,
    paper_id_mapper
):

    converted_variants = []

    for paper in variants:

        external_id = paper_id_mapper(
            paper.paper_id
        )

        if (
            not isinstance(external_id, str)
            or not external_id.strip()
        ):

            raise ValueError(
                "Invalid external paper ID."
            )

        converted_variants.append(

            SimpleNamespace(

                paper_id=external_id,

                base_id=paper.base_id,

                version=paper.version,

                questions=paper.questions
            )
        )

    return build_forensic_engines(

        questions,

        converted_variants
    )


def make_investigator_authorizer(
    identity,
    auditor_role
):

    bearer = HTTPBearer(auto_error=False)

    def authorize(
        credentials: HTTPAuthorizationCredentials
        | None = Depends(bearer)
    ):

        if credentials is None:

            raise HTTPException(

                status_code=401,

                detail="Authentication required.",

                headers={
                    "WWW-Authenticate": "Bearer",
                    "Cache-Control": "no-store"
                }
            )

        token = credentials.credentials

        try:

            identity.authenticate(token)

        except PermissionError:

            raise HTTPException(

                status_code=401,

                detail="Invalid or expired session.",

                headers={
                    "WWW-Authenticate": "Bearer",
                    "Cache-Control": "no-store"
                }

            ) from None

        try:

            user = identity.require_role(

                token,

                {auditor_role}
            )

        except PermissionError:

            raise HTTPException(

                status_code=403,

                detail="Auditor access required.",

                headers={
                    "Cache-Control": "no-store"
                }

            ) from None

        if user.role != auditor_role:

            raise HTTPException(

                status_code=403,

                detail="Auditor access required.",

                headers={
                    "Cache-Control": "no-store"
                }
            )

        return True

    return authorize

def make_role_principal_authorizer(identity, required_role):
    """Return an authenticated principal with the required role."""

    bearer = HTTPBearer(auto_error=False)

    def authorize(
        credentials: HTTPAuthorizationCredentials
        | None = Depends(bearer)
    ):

        headers = {"Cache-Control": "no-store"}

        if credentials is None:
            raise HTTPException(
                status_code=401,
                detail="Authentication required",
                headers={
                    **headers,
                    "WWW-Authenticate": "Bearer"
                }
            )

        token = credentials.credentials

        try:
            identity.authenticate(token)

        except PermissionError:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired session",
                headers={
                    **headers,
                    "WWW-Authenticate": "Bearer"
                }
            ) from None

        try:
            principal = identity.require_role(
                token,
                {required_role}
            )

        except PermissionError:
            raise HTTPException(
                status_code=403,
                detail="Required role missing",
                headers=headers
            ) from None

        if principal.role != required_role:
            raise HTTPException(
                status_code=403,
                detail="Access denied",
                headers=headers
            )

        return principal

    return authorize
