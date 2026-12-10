
import pytest

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey
)

from backend.security.trustees import CerberusLock


@pytest.fixture
def setup_trustees():

    private_keys = {
        f"TR{i:02d}": Ed25519PrivateKey.generate()
        for i in range(1, 6)
    }

    public_keys = {
        trustee_id: key.public_key()
        for trustee_id, key in private_keys.items()
    }

    lock = CerberusLock(
        public_keys,
        b"MOCK-EXAM-001|version:1"
    )

    return lock, private_keys


def approve_trustee(lock, keys, trustee_id):

    signature = keys[trustee_id].sign(
        lock.approval_message
    )

    return lock.approve(trustee_id, signature)


def test_initially_locked(setup_trustees):

    lock, keys = setup_trustees

    assert lock.is_authorized() is False


def test_two_approvals_insufficient(setup_trustees):

    lock, keys = setup_trustees

    approve_trustee(lock, keys, "TR01")
    approve_trustee(lock, keys, "TR02")

    assert lock.is_authorized() is False


def test_three_approvals_authorized(setup_trustees):

    lock, keys = setup_trustees

    for trustee_id in ["TR01", "TR02", "TR03"]:
        approve_trustee(lock, keys, trustee_id)

    assert lock.is_authorized() is True


def test_duplicate_approval_rejected(setup_trustees):

    lock, keys = setup_trustees

    approve_trustee(lock, keys, "TR01")

    with pytest.raises(ValueError):
        approve_trustee(lock, keys, "TR01")

    assert lock.get_status()["approval_count"] == 1


def test_invalid_signature_rejected(setup_trustees):

    lock, keys = setup_trustees

    signature = keys["TR02"].sign(
        lock.approval_message
    )

    with pytest.raises(PermissionError):
        lock.approve("TR01", signature)


def test_unknown_trustee_rejected(setup_trustees):

    lock, keys = setup_trustees

    signature = keys["TR01"].sign(
        lock.approval_message
    )

    with pytest.raises(PermissionError):
        lock.approve("TR99", signature)


def test_all_five_approvals(setup_trustees):

    lock, keys = setup_trustees

    for trustee_id in keys:
        approve_trustee(lock, keys, trustee_id)

    assert lock.is_authorized() is True
    assert lock.get_status()["approval_count"] == 5


def test_wrong_exam_context_rejected(setup_trustees):

    lock, keys = setup_trustees

    public_keys = {
        trustee_id: key.public_key()
        for trustee_id, key in keys.items()
    }

    another_lock = CerberusLock(
        public_keys,
        b"MOCK-EXAM-002|version:1"
    )

    signature = keys["TR01"].sign(
        lock.approval_message
    )

    with pytest.raises(PermissionError):
        another_lock.approve("TR01", signature)
