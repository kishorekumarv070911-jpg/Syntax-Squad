
"""GHOST PAPER | Authority Ownership Protocol."""

from threading import RLock

from backend.security.authentication import (
    GhostIdentity,
    Role
)


class GhostOwnership(GhostIdentity):
    """Authority-controlled identity and access management."""

    PROTOCOL_VERSION = "1.0"

    def __init__(self):

        super().__init__()

        self._lock = RLock()
        self._revoked_users: set[str] = set()
        self._developer_access_locked = False

    def create_user(
        self,
        username,
        password,
        role,
        centre_id=None
    ):
        """Trusted account provisioning."""

        with self._lock:

            role = Role(role)

            if username in self._revoked_users:
                raise PermissionError(
                    "Revoked account cannot be recreated"
                )

            if (
                role == Role.DEVELOPER
                and self._developer_access_locked
            ):
                raise PermissionError(
                    "Developer access permanently disabled"
                )

            return super().create_user(
                username,
                password,
                role,
                centre_id
            )

    def login(self, username, password):

        with self._lock:

            if username in self._revoked_users:
                raise PermissionError("Invalid credentials")

            return super().login(username, password)

    def authenticate(self, token):

        with self._lock:
            return super().authenticate(token)

    def logout(self, token):

        with self._lock:
            return super().logout(token)

    def _revoke_user(self, username: str) -> int:
        """Remove a user and invalidate their sessions."""

        self.users.pop(username, None)

        self._revoked_users.add(username)

        active_sessions = [
            token
            for token, session in self.sessions.items()
            if session[0] == username
        ]

        for token in active_sessions:
            self.sessions.pop(token, None)

        return len(active_sessions)

    def revoke_access(
        self,
        authority_token: str,
        username: str
    ) -> dict:
        """Revoke a non-authority account."""

        with self._lock:

            self.require_role(
                authority_token,
                {Role.AUTHORITY}
            )

            user = self.users.get(username)

            if user is None:
                raise ValueError("Account not found")

            if user.role == Role.AUTHORITY:
                raise PermissionError(
                    "Authority account is protected"
                )

            invalidated = self._revoke_user(username)

            return {
                "protocol": "PHANTOM",
                "event_type": "ACCESS_REVOKED",
                "username": username,
                "sessions_invalidated": invalidated,
                "status": "REVOKED"
            }

    def transfer_ownership(
        self,
        authority_token: str
    ) -> dict:
        """Disable all developer application access."""

        with self._lock:

            self.require_role(
                authority_token,
                {Role.AUTHORITY}
            )

            developers = [
                username
                for username, user in self.users.items()
                if user.role == Role.DEVELOPER
            ]

            invalidated = 0

            for username in developers:

                invalidated += self._revoke_user(
                    username
                )

            self._developer_access_locked = True

            return {
                "protocol": "PHANTOM",
                "version": self.PROTOCOL_VERSION,
                "event_type": "OWNERSHIP_TRANSFERRED",
                "developers_revoked": len(developers),
                "sessions_invalidated": invalidated,
                "developer_access_locked": True,
                "owner": "EXAMINATION_AUTHORITY",
                "status": "TRANSFERRED"
            }

    def get_ownership_status(
        self,
        authority_token: str
    ) -> dict:

        with self._lock:

            self.require_role(
                authority_token,
                {Role.AUTHORITY}
            )

            return {
                "protocol": "PHANTOM",
                "developer_access_locked":
                    self._developer_access_locked,
                "active_accounts": len(self.users),
                "revoked_accounts":
                    len(self._revoked_users),
                "active_developers": sum(
                    user.role == Role.DEVELOPER
                    for user in self.users.values()
                ),
                "status": (
                    "AUTHORITY_CONTROLLED"
                    if self._developer_access_locked
                    else "DEVELOPMENT_MODE"
                )
            }
