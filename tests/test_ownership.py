
import pytest
import secrets

from backend.security.authentication import Role
from backend.security.ownership import GhostOwnership


@pytest.fixture
def setup_ownership():

    ownership = GhostOwnership()

    password = secrets.token_urlsafe(24)

    ownership.create_user(
        "authority", password, Role.AUTHORITY
    )

    ownership.create_user(
        "developer01", password, Role.DEVELOPER
    )

    ownership.create_user(
        "developer02", password, Role.DEVELOPER
    )

    ownership.create_user(
        "admin001", password,
        Role.CENTRE_ADMIN, "C001"
    )

    tokens = {
        username: ownership.login(username, password)
        for username in [
            "authority",
            "developer01",
            "developer02",
            "admin001"
        ]
    }

    return ownership, tokens, password


def test_revoke_invalidates_session(setup_ownership):

    ownership, tokens, _ = setup_ownership

    result = ownership.revoke_access(
        tokens["authority"], "developer01"
    )

    assert result["status"] == "REVOKED"

    with pytest.raises(PermissionError):
        ownership.authenticate(
            tokens["developer01"]
        )


def test_revoked_user_cannot_login(setup_ownership):

    ownership, tokens, password = setup_ownership

    ownership.revoke_access(
        tokens["authority"], "developer01"
    )

    with pytest.raises(PermissionError):
        ownership.login("developer01", password)


def test_revoked_account_cannot_be_recreated(
    setup_ownership
):

    ownership, tokens, password = setup_ownership

    ownership.revoke_access(
        tokens["authority"], "developer01"
    )

    with pytest.raises(PermissionError):

        ownership.create_user(
            "developer01",
            password,
            Role.DEVELOPER
        )


def test_ownership_transfer(setup_ownership):

    ownership, tokens, _ = setup_ownership

    result = ownership.transfer_ownership(
        tokens["authority"]
    )

    assert result["developers_revoked"] == 2
    assert result["sessions_invalidated"] == 2
    assert result["developer_access_locked"] is True

    for username in ["developer01", "developer02"]:

        with pytest.raises(PermissionError):
            ownership.authenticate(tokens[username])


def test_new_developer_blocked_after_transfer(
    setup_ownership
):

    ownership, tokens, password = setup_ownership

    ownership.transfer_ownership(
        tokens["authority"]
    )

    with pytest.raises(PermissionError):

        ownership.create_user(
            "developer03",
            password,
            Role.DEVELOPER
        )


@pytest.mark.parametrize(
    "username",
    ["developer01", "admin001"]
)
def test_unauthorized_transfer_denied(
    setup_ownership, username
):

    ownership, tokens, _ = setup_ownership

    with pytest.raises(PermissionError):

        ownership.transfer_ownership(
            tokens[username]
        )


def test_authority_account_protected(setup_ownership):

    ownership, tokens, _ = setup_ownership

    with pytest.raises(PermissionError):

        ownership.revoke_access(
            tokens["authority"], "authority"
        )


def test_centre_access_preserved(setup_ownership):

    ownership, tokens, _ = setup_ownership

    ownership.transfer_ownership(
        tokens["authority"]
    )

    user = ownership.require_centre(
        tokens["admin001"], "C001"
    )

    assert user.centre_id == "C001"


def test_ownership_status(setup_ownership):

    ownership, tokens, _ = setup_ownership

    ownership.transfer_ownership(
        tokens["authority"]
    )

    status = ownership.get_ownership_status(
        tokens["authority"]
    )

    assert status["active_developers"] == 0
    assert status["revoked_accounts"] == 2
    assert status["status"] == "AUTHORITY_CONTROLLED"
