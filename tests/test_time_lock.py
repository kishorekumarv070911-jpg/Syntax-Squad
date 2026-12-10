
import pytest

from datetime import datetime, timedelta, timezone

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey
)

from backend.security.encryption import GhostVault
from backend.security.trustees import CerberusLock
from backend.security.time_lock import (
    TrustedTimeService,
    TimeLockedVault
)


@pytest.fixture
def setup_vault():

    release_at = datetime(
        2030, 1, 1, 9, 0,
        tzinfo=timezone.utc
    )

    clock = [
        release_at - timedelta(seconds=1)
    ]

    private_keys = {
        f"TR{i:02d}": Ed25519PrivateKey.generate()
        for i in range(1, 6)
    }

    public_keys = {
        name: key.public_key()
        for name, key in private_keys.items()
    }

    cerberus = CerberusLock(
        public_keys,
        b"MOCK-EXAM-001|version:1"
    )

    master_secret = GhostVault.generate_key()
    epoch_key = GhostVault.generate_key()
    paper_key = GhostVault.generate_key()

    time_service = TrustedTimeService(
        release_at,
        epoch_key,
        clock=lambda: clock[0]
    )

    wrapped_key = TimeLockedVault.seal_paper_key(
        paper_key,
        master_secret,
        epoch_key,
        cerberus
    )

    return {
        "cerberus": cerberus,
        "private_keys": private_keys,
        "master_secret": master_secret,
        "paper_key": paper_key,
        "wrapped_key": wrapped_key,
        "time_service": time_service,
        "release_at": release_at,
        "clock": clock
    }


def approve(data, count):

    lock = data["cerberus"]

    for i in range(1, count + 1):

        trustee_id = f"TR{i:02d}"

        signature = data["private_keys"][
            trustee_id
        ].sign(lock.approval_message)

        lock.approve(trustee_id, signature)


def unlock(data):

    return TimeLockedVault.unlock_paper_key(
        data["wrapped_key"],
        data["master_secret"],
        data["cerberus"],
        data["time_service"]
    )


def test_time_service_locked_before_release(setup_vault):

    data = setup_vault

    with pytest.raises(PermissionError):
        data["time_service"].release_key()


def test_five_approvals_before_time_denied(setup_vault):

    data = setup_vault

    approve(data, 5)

    with pytest.raises(PermissionError):
        unlock(data)


def test_two_approvals_after_time_denied(setup_vault):

    data = setup_vault

    approve(data, 2)

    data["clock"][0] = data["release_at"]

    with pytest.raises(PermissionError):
        unlock(data)


def test_three_approvals_at_release_allowed(setup_vault):

    data = setup_vault

    approve(data, 3)

    data["clock"][0] = data["release_at"]

    assert unlock(data) == data["paper_key"]


def test_wrong_master_secret_rejected(setup_vault):

    data = setup_vault

    approve(data, 3)

    data["clock"][0] = data["release_at"]

    data["master_secret"] = GhostVault.generate_key()

    with pytest.raises(InvalidTag):
        unlock(data)


def test_tampered_wrapped_key_rejected(setup_vault):

    data = setup_vault

    approve(data, 3)

    data["clock"][0] = data["release_at"]

    tampered = bytearray(data["wrapped_key"])
    tampered[-1] ^= 1

    data["wrapped_key"] = bytes(tampered)

    with pytest.raises(InvalidTag):
        unlock(data)
