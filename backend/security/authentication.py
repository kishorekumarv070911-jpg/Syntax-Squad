
import hashlib
import secrets
import time

from dataclasses import dataclass
from enum import Enum


class Role(str, Enum):
    AUTHORITY = "authority"
    CENTRE_ADMIN = "centre_admin"
    TRUSTEE = "trustee"
    SETTER = "setter"
    AUDITOR = "auditor"
    DEVELOPER = "developer"


@dataclass(frozen=True)
class User:
    username: str
    role: Role
    salt: bytes
    password_hash: bytes
    centre_id: str | None = None


class GhostIdentity:

    def __init__(self):
        self.users = {}
        self.sessions = {}

    @staticmethod
    def hash_password(password, salt):
        return hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt,
            600_000
        )

    def create_user(
        self,
        username,
        password,
        role,
        centre_id=None
    ):
        role = Role(role)

        if username in self.users:
            raise ValueError("User already exists")

        if len(password) < 12:
            raise ValueError("Password too short")

        if role == Role.CENTRE_ADMIN and not centre_id:
            raise ValueError("Centre ID required")

        salt = secrets.token_bytes(16)

        user = User(
            username=username,
            role=role,
            salt=salt,
            password_hash=self.hash_password(
                password, salt
            ),
            centre_id=centre_id
        )

        self.users[username] = user

    def login(self, username, password):
        user = self.users.get(username)

        if user is None:
            raise PermissionError("Invalid credentials")

        candidate = self.hash_password(
            password,
            user.salt
        )

        if not secrets.compare_digest(
            candidate,
            user.password_hash
        ):
            raise PermissionError("Invalid credentials")

        token = secrets.token_urlsafe(32)

        self.sessions[token] = (
            username,
            time.monotonic() + 1800
        )

        return token

    def authenticate(self, token):
        session = self.sessions.get(token)

        if session is None:
            raise PermissionError("Invalid session")

        username, expiry = session

        if time.monotonic() >= expiry:
            self.sessions.pop(token, None)
            raise PermissionError("Session expired")

        user = self.users.get(username)

        if user is None:
            raise PermissionError("Access revoked")

        return user

    def require_role(self, token, allowed_roles):
        user = self.authenticate(token)

        if user.role not in allowed_roles:
            raise PermissionError("Unauthorized role")

        return user

    def require_centre(self, token, centre_id):
        user = self.require_role(
            token,
            {Role.CENTRE_ADMIN}
        )

        if user.centre_id != centre_id:
            raise PermissionError(
                "Cross-centre access denied"
            )

        return user

    def logout(self, token):
        self.sessions.pop(token, None)


# Local demonstration
if __name__ == "__main__":

    identity = GhostIdentity()

    demo_password = secrets.token_urlsafe(24)

    identity.create_user(
        "admin001",
        demo_password,
        Role.CENTRE_ADMIN,
        "C001"
    )

    token = identity.login(
        "admin001",
        demo_password
    )

    user = identity.require_centre(
        token,
        "C001"
    )

    print("GHOST IDENTITY INITIALIZED")
    print("--------------------------")
    print("Login: Successful")
    print("Username:", user.username)
    print("Role:", user.role.value)
    print("Centre:", user.centre_id)
    print("Centre authorization: Successful")

    identity.logout(token)
    print("Logout: Successful")
