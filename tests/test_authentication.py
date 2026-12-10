
import pytest
import secrets
import time

from backend.security.authentication import (
    GhostIdentity,
    Role
)


@pytest.fixture
def setup_identity():
    identity = GhostIdentity()
    password = secrets.token_urlsafe(24)

    identity.create_user(
        "admin001",
        password,
        Role.CENTRE_ADMIN,
        "C001"
    )

    return identity, password


def test_valid_login(setup_identity):
    identity, password = setup_identity

    token = identity.login("admin001", password)

    assert identity.authenticate(token).username == "admin001"


def test_wrong_password(setup_identity):
    identity, password = setup_identity

    with pytest.raises(PermissionError):
        identity.login("admin001", "incorrect-password")


def test_invalid_user(setup_identity):
    identity, password = setup_identity

    with pytest.raises(PermissionError):
        identity.login("unknown_user", password)


def test_valid_centre_access(setup_identity):
    identity, password = setup_identity

    token = identity.login("admin001", password)

    user = identity.require_centre(token, "C001")

    assert user.centre_id == "C001"


def test_cross_centre_access_denied(setup_identity):
    identity, password = setup_identity

    token = identity.login("admin001", password)

    with pytest.raises(PermissionError):
        identity.require_centre(token, "C002")


def test_unauthorized_role(setup_identity):
    identity, password = setup_identity

    token = identity.login("admin001", password)

    with pytest.raises(PermissionError):
        identity.require_role(token, {Role.TRUSTEE})


def test_logout(setup_identity):
    identity, password = setup_identity

    token = identity.login("admin001", password)

    identity.logout(token)

    with pytest.raises(PermissionError):
        identity.authenticate(token)


def test_expired_session(setup_identity):
    identity, password = setup_identity

    token = identity.login("admin001", password)

    identity.sessions[token] = (
        "admin001",
        time.monotonic() - 1
    )

    with pytest.raises(PermissionError):
        identity.authenticate(token)
