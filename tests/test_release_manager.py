
import pytest
import secrets

from dataclasses import replace
from datetime import timedelta

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey
)

from backend.security.authentication import Role
from backend.security.ownership import GhostOwnership

from backend.release.blind_assignment import BlindAssignment
from backend.release.verifiable_assignment import (
    VerifiableAssignment
)
from backend.release.release_manager import ReleaseManager

from backend.offline.blackout_mode import BlackoutMode

from test_secure_release import setup_release, submit


CONTEXT = b"MOCK-EXAM-001|version:1"
PAPER = b"GHOST PAPER - Synthetic examination questions"


@pytest.fixture
def setup_manager(setup_release):

    data = setup_release

    identity = GhostOwnership()

    password = secrets.token_urlsafe(24)

    identity.create_user(
        "authority", password, Role.AUTHORITY
    )

    identity.create_user(
        "admin001", password,
        Role.CENTRE_ADMIN, "C001"
    )

    identity.create_user(
        "admin002", password,
        Role.CENTRE_ADMIN, "C002"
    )

    assignment = BlindAssignment(
        data["release_at"],
        clock=lambda: data["clock"][0]
    )

    assignment.generate([
        f"P{i:04d}" for i in range(1, 501)
    ])

    signing_key = Ed25519PrivateKey.generate()

    verifier = VerifiableAssignment(
        assignment,
        CONTEXT,
        signing_key
    )

    paper_id = assignment.paper_for("C001")

    package = BlackoutMode.prepare_package(
        PAPER,
        paper_id,
        1,
        CONTEXT,
        data["paper_key"]
    )

    qr_key = Ed25519PrivateKey.generate()

    def make_manager(selected_package):

        return ReleaseManager(
            identity=identity,
            engine=data["engine"],
            assignment=assignment,
            verifier=verifier,
            assignment_public_key=signing_key.public_key(),
            qr_signing_key=qr_key,
            context=CONTEXT,
            version=1,
            packages={paper_id: selected_package},
            wrapped_keys={
                paper_id: data["wrapped_key"]
            },
            expires_at=(
                data["release_at"] + timedelta(hours=3)
            ),
            clock=lambda: data["clock"][0]
        )

    manager = make_manager(package)

    authority_token = identity.login(
        "authority", password
    )

    qr_token = manager.issue_qr(
        authority_token, "C001"
    )

    data.update({
        "manager": manager,
        "identity": identity,
        "authority_token": authority_token,
        "centre_token": identity.login(
            "admin001", password
        ),
        "other_centre_token": identity.login(
            "admin002", password
        ),
        "qr_token": qr_token,
        "package": package,
        "make_manager": make_manager
    })

    return data


def authorize(data, count=3):

    for i in range(1, count + 1):
        submit(data, i)

    data["clock"][0] = data["release_at"]


def retrieve(data):

    return data["manager"].retrieve_paper(
        data["centre_token"],
        data["qr_token"]
    )


def test_successful_paper_retrieval(setup_manager):

    data = setup_manager

    authorize(data)

    assert retrieve(data) == PAPER


def test_premature_retrieval_denied(setup_manager):

    data = setup_manager

    for i in range(1, 6):
        submit(data, i)

    with pytest.raises(PermissionError):
        retrieve(data)


def test_insufficient_trustees_denied(setup_manager):

    data = setup_manager

    authorize(data, count=2)

    with pytest.raises(PermissionError):
        retrieve(data)


def test_copied_qr_denied(setup_manager):

    data = setup_manager

    authorize(data)

    with pytest.raises(PermissionError):

        data["manager"].retrieve_paper(
            data["other_centre_token"],
            data["qr_token"]
        )


def test_invalid_session_denied(setup_manager):

    data = setup_manager

    authorize(data)

    with pytest.raises(PermissionError):

        data["manager"].retrieve_paper(
            "invalid-session",
            data["qr_token"]
        )


def test_revoked_centre_denied(setup_manager):

    data = setup_manager

    authorize(data)

    data["identity"].revoke_access(
        data["authority_token"],
        "admin001"
    )

    with pytest.raises(PermissionError):
        retrieve(data)


def test_tampered_paper_denied(setup_manager):

    data = setup_manager

    authorize(data)

    ciphertext = bytearray(
        data["package"].ciphertext
    )

    ciphertext[-1] ^= 1

    modified = replace(
        data["package"],
        ciphertext=bytes(ciphertext)
    )

    data["manager"] = data["make_manager"](
        modified
    )

    with pytest.raises(PermissionError):
        retrieve(data)
