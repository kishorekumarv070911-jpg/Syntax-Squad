
import pytest

from datetime import datetime, timedelta, timezone

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey
)

from backend.release.ghost_qr import GhostQR


CONTEXT = b"MOCK-EXAM-001"


@pytest.fixture
def setup_qr():

    key = Ed25519PrivateKey.generate()

    start = datetime(
        2030, 1, 1, 9, 0,
        tzinfo=timezone.utc
    )

    end = start + timedelta(hours=3)

    token = GhostQR.issue(
        "C001", CONTEXT, 1,
        start, end, key
    )

    return key, start, end, token


def test_valid_credential(setup_qr):

    key, start, end, token = setup_qr

    result = GhostQR.verify(
        token, "C001", CONTEXT, 1,
        key.public_key(), start
    )

    assert result["status"] == "VERIFIED"


def test_500_unique_credentials(setup_qr):

    key, start, end, _ = setup_qr

    tokens = {
        GhostQR.issue(
            f"C{i:03d}", CONTEXT, 1,
            start, end, key
        )
        for i in range(1, 501)
    }

    assert len(tokens) == 500
    assert all(len(t) == 180 for t in tokens)


def test_premature_access_denied(setup_qr):

    key, start, end, token = setup_qr

    with pytest.raises(PermissionError):

        GhostQR.verify(
            token, "C001", CONTEXT, 1,
            key.public_key(),
            start - timedelta(seconds=1)
        )


def test_expired_credential_denied(setup_qr):

    key, start, end, token = setup_qr

    with pytest.raises(PermissionError):

        GhostQR.verify(
            token, "C001", CONTEXT, 1,
            key.public_key(), end
        )


def test_cross_centre_access_denied(setup_qr):

    key, start, end, token = setup_qr

    with pytest.raises(PermissionError):

        GhostQR.verify(
            token, "C002", CONTEXT, 1,
            key.public_key(), start
        )


def test_wrong_exam_context_denied(setup_qr):

    key, start, end, token = setup_qr

    with pytest.raises(PermissionError):

        GhostQR.verify(
            token, "C001", b"WRONG-EXAM", 1,
            key.public_key(), start
        )


def test_wrong_exam_version_denied(setup_qr):

    key, start, end, token = setup_qr

    with pytest.raises(PermissionError):

        GhostQR.verify(
            token, "C001", CONTEXT, 2,
            key.public_key(), start
        )


def test_tampered_token_denied(setup_qr):

    key, start, end, token = setup_qr

    changed = "A" if token[20] != "A" else "B"

    tampered = token[:20] + changed + token[21:]

    with pytest.raises(PermissionError):

        GhostQR.verify(
            tampered, "C001", CONTEXT, 1,
            key.public_key(), start
        )


def test_wrong_public_key_denied(setup_qr):

    key, start, end, token = setup_qr

    wrong_key = (
        Ed25519PrivateKey.generate().public_key()
    )

    with pytest.raises(PermissionError):

        GhostQR.verify(
            token, "C001", CONTEXT, 1,
            wrong_key, start
        )


def test_png_generation(setup_qr):

    key, start, end, token = setup_qr

    image = GhostQR.generate_png(token)

    assert image.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(image) > 100


def test_invalid_centre_denied(setup_qr):

    key, start, end, token = setup_qr

    with pytest.raises(ValueError):

        GhostQR.issue(
            "C501", CONTEXT, 1,
            start, end, key
        )


def test_malformed_token_denied(setup_qr):

    key, start, end, token = setup_qr

    with pytest.raises(PermissionError):

        GhostQR.verify(
            "INVALID-TOKEN!", "C001", CONTEXT, 1,
            key.public_key(), start
        )
