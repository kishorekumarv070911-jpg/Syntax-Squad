
"""GHOST PAPER | Automatic Security Monitoring."""

import logging
import sqlite3

from fastapi import Depends, HTTPException, Query
from fastapi.responses import JSONResponse

from fastapi.security import HTTPBearer
from starlette.concurrency import run_in_threadpool

from backend.security.authentication import Role
from backend.api.event_bridge import forward_security_event


logger = logging.getLogger(__name__)


def install_security_audit(app, identity, engine, store, sentinel=None):

    monitored_routes = {
        "/api/auth/login": "LOGIN",
        "/api/auth/logout": "LOGOUT",
        "/api/release/qr": "QR_ISSUANCE",
        "/api/release/authorize": "PAPER_RELEASE",
        "/api/ownership/revoke": "ACCESS_REVOCATION",
        "/api/ownership/transfer": "OWNERSHIP_TRANSFER",
        "/api/phoenix/activate": "PHOENIX_ACTIVATION",
        "/api/phoenix/assign": "PHOENIX_ASSIGNMENT",
        "/api/phoenix/suspend": "PHOENIX_SUSPENSION"
    }

    @app.middleware("http")
    async def monitor_security(request, call_next):

        path = request.url.path

        if (
            request.method != "POST"
            or path not in monitored_routes
        ):
            return await call_next(request)

        actor_id = "ANONYMOUS"
        actor_role = "unknown"

        authorization = request.headers.get(
            "Authorization", ""
        )

        scheme, _, token = authorization.partition(" ")

        if (
            path != "/api/auth/login"
            and scheme.lower() == "bearer"
            and token.strip()
        ):
            try:
                user = identity.authenticate(token.strip())

                actor_id = user.centre_id or user.username
                actor_role = user.role.value

            except PermissionError:
                pass

        # Require an audit intent before sensitive mutations.
        # Emergency suspension must remain available during
        # an audit storage outage.

        if (
            actor_role == "authority"
            and path in {
                "/api/phoenix/activate",
                "/api/phoenix/assign"
            }
        ):
            try:
                await run_in_threadpool(
                    store.record_event,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    event_type=monitored_routes[path] + "_INTENT",
                    risk_level="HIGH",
                    reason="Authorized recovery operation requested",
                    status="PENDING"
                )
            except sqlite3.Error:
                logger.error("Recovery audit storage unavailable")

                return JSONResponse(
                    status_code=503,
                    content={
                        "detail": "Audit service unavailable"
                    }
                )

        response = await call_next(request)

        actor_id, actor_role = getattr(
            request.state,
            "audit_actor",
            (actor_id, actor_role)
        )

        code = response.status_code

        event_type = monitored_routes[path]

        if 200 <= code < 300:

            event_type += "_SUCCESS"
            risk = "LOW"
            status = "SUCCESS"
            reason = "Authorized operation completed"

            if path.startswith("/api/phoenix/"):
                revision = getattr(
                    request.state,
                    "phoenix_revision",
                    None
                )

                if type(revision) is int:
                    reason += f"; active revision {revision}"

                risk = "HIGH"

        elif code >= 500:

            event_type += "_FAILED"
            risk = "HIGH"
            status = "FAILED"
            reason = "Internal service failure"

        else:

            event_type += "_DENIED"
            risk = "MEDIUM"
            status = "DENIED"
            reason = "Request rejected by security policy"

            if path == "/api/release/authorize":

                risk = "HIGH"

                time_reached = engine.get_status()[
                    "time_lock"
                ]["time_reached"]

                if (
                    code == 403
                    and actor_role == "centre_admin"
                    and not time_reached
                ):

                    event_type = "PREMATURE_ACCESS_ATTEMPT"

                    reason = (
                        "Authenticated centre requested "
                        "paper before scheduled release"
                    )

        try:

            await run_in_threadpool(
                store.record_event,
                actor_id=actor_id,
                actor_role=actor_role,
                event_type=event_type,
                risk_level=risk,
                reason=reason,
                status=status
            )

        except sqlite3.Error:

            logger.error("Security audit storage unavailable")

            if (
                path == "/api/release/authorize"
                and 200 <= code < 300
            ):
                return JSONResponse(
                    status_code=503,
                    content={
                        "detail": "Audit service unavailable"
                    }
                )

        if sentinel is not None:

            try:

                await run_in_threadpool(
                    forward_security_event,
                    sentinel,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    event_type=event_type,
                    reason=reason
                )

            except (sqlite3.Error, ValueError):

                logger.error(
                    "Sentinel event forwarding failed"
                )

        return response

    bearer = HTTPBearer(auto_error=False)

    def require_auditor(credentials=Depends(bearer)):

        if credentials is None:
            raise HTTPException(
                status_code=401,
                detail="Authentication required"
            )

        try:
            user = identity.authenticate(
                credentials.credentials
            )

        except PermissionError:

            raise HTTPException(
                status_code=401,
                detail="Invalid session"
            ) from None

        if user.role not in {
            Role.AUTHORITY,
            Role.AUDITOR
        }:

            raise HTTPException(
                status_code=403,
                detail="Audit access denied"
            )

        return user

    @app.get(
        "/api/security/events",
        tags=["Ghost Sentinel"]
    )
    def get_security_events(
        limit: int = Query(100, ge=1, le=1000),
        user=Depends(require_auditor)
    ):

        return {
            "events": store.get_events(limit),
            "status": "SUCCESS"
        }

    @app.get(
        "/api/security/summary",
        tags=["Ghost Sentinel"]
    )
    def get_security_summary(
        user=Depends(require_auditor)
    ):

        return store.get_summary()
