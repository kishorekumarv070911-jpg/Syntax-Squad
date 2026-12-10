
import pytest
import secrets

from dataclasses import replace
from datetime import timedelta

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey
)

from backend.security.authentication import (
    GhostIdentity,
    Role
)

from backend.security.encryption import GhostVault

from backend.release.blind_assignment import BlindAssignment

from backend.offline.blackout_mode import BlackoutMode

from test_secure_release import setup_release, submit


CONTEXT = b"MOCK-EXAM-001|version:1"
PLAINTEXT = b"Confidential synthetic examination paper"


@pytest.fixture
def setup_blackout(setup_release):

    data = setup_release

    assignment = BlindAssignment(
        data["release_at"],
        clock=lambda: data["clock"][0]
    )

    assignment.generate([
        f"P{i:04d}" for i in range(1, 501)
    ])

    identity = GhostIdentity()
    local_identity = GhostIdentity()

    password = secrets.token_urlsafe(24)

    identity.create_user(
        "authority",
        password,
        Role.AUTHORITY
    )

    local_identity.create_user(
        "admin001",
        password,
        Role.CENTRE_ADMIN,
        "C001"
    )

    paper_id = assignment.paper_for("C001")

    package = BlackoutMode.prepare_package(
        PLAINTEXT,
        paper_id,
        1,
        CONTEXT,
        data["paper_key"]
    )

    centre_key = GhostVault.generate_key()

    data.update({
        "assignment": assignment,
        "identity": identity,
        "authority_token": identity.login(
            "authority", password
        ),
        "local_identity": local_identity,
        "session_token": local_identity.login(
            "admin001", password
        ),
        "package": package,
        "centre_key": centre_key,
        "signing_key": Ed25519PrivateKey.generate(),
        "expires_at": data["release_at"] + timedelta(hours=3)
    })

    return data


def authorize(data):

    for i in range(1, 4):
        submit(data, i)

    data["clock"][0] = data["release_at"]


def issue(data):

    return BlackoutMode.issue_token(
        data["identity"],
        data["authority_token"],
        "C001",
        data["package"],
        CONTEXT,
        data["assignment"],
        data["engine"],
        {
            data["package"].paper_id:
                data["wrapped_key"]
        },
        {"C001": data["centre_key"]},
        data["signing_key"],
        data["expires_at"]
    )


def open_token(data, token):

    return BlackoutMode.open_offline(
        data["local_identity"],
        data["session_token"],
        token,
        "C001",
        data["package"],
        CONTEXT,
        data["centre_key"],
        data["signing_key"].public_key(),
        now=data["clock"][0]
    )


def test_successful_offline_release(setup_blackout):

    data = setup_blackout

    authorize(data)

    token = issue(data)

    assert open_token(data, token) == PLAINTEXT


def test_token_size_limit(setup_blackout):

    data = setup_blackout

    authorize(data)

    token = issue(data)

    assert len(token.encode("ascii")) == 200


def test_premature_release_denied(setup_blackout):

    data = setup_blackout

    for i in range(1, 6):
        submit(data, i)

    with pytest.raises(PermissionError):
        issue(data)


def test_insufficient_trustees_denied(setup_blackout):

    data = setup_blackout

    submit(data, 1)
    submit(data, 2)

    data["clock"][0] = data["release_at"]

    with pytest.raises(PermissionError):
        issue(data)


def test_tampered_token_denied(setup_blackout):

    data = setup_blackout

    authorize(data)

    token = issue(data)

    changed = "A" if token[20] != "A" else "B"

    tampered = token[:20] + changed + token[21:]

    with pytest.raises(PermissionError):
        open_token(data, tampered)


def test_wrong_centre_key_denied(setup_blackout):

    data = setup_blackout

    authorize(data)

    token = issue(data)

    data["centre_key"] = GhostVault.generate_key()

    with pytest.raises(PermissionError):
        open_token(data, token)


def test_expired_token_denied(setup_blackout):

    data = setup_blackout

    authorize(data)

    token = issue(data)

    data["clock"][0] = data["expires_at"]

    with pytest.raises(PermissionError):
        open_token(data, token)


def test_tampered_package_denied(setup_blackout):

    data = setup_blackout

    authorize(data)

    token = issue(data)

    ciphertext = bytearray(
        data["package"].ciphertext
    )

    ciphertext[-1] ^= 1

    data["package"] = replace(
        data["package"],
        ciphertext=bytes(ciphertext)
    )

    with pytest.raises(PermissionError):
        open_token(data, token)


def test_invalid_session_denied(setup_blackout):

    data = setup_blackout

    authorize(data)

    token = issue(data)

    data["session_token"] = "invalid-session"

    with pytest.raises(PermissionError):
        open_token(data, token)


def test_local_early_access_denied(setup_blackout):

    data = setup_blackout

    authorize(data)

    token = issue(data)

    data["clock"][0] = (
        data["release_at"] - timedelta(seconds=1)
    )

    with pytest.raises(PermissionError):
        open_token(data, token)
