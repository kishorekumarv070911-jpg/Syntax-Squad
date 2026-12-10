
import pytest
import secrets

from datetime import datetime, timedelta, timezone

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey
)

from backend.security.authentication import (
    GhostIdentity,
    Role
)

from backend.security.encryption import GhostVault

from backend.security.secret_sharing import (
    GhostSecretSharing
)

from backend.security.time_lock import (
    TrustedTimeService
)

from backend.security.secure_release import (
    SecureReleaseEngine
)


@pytest.fixture
def setup_release():

    identity = GhostIdentity()

    private_keys = {}
    tokens = {}

    for i in range(1, 6):

        trustee_id = f"TR{i:02d}"

        password = secrets.token_urlsafe(24)

        identity.create_user(
            trustee_id,
            password,
            Role.TRUSTEE
        )

        tokens[trustee_id] = identity.login(
            trustee_id,
            password
        )

        private_keys[trustee_id] = (
            Ed25519PrivateKey.generate()
        )

    public_keys = {
        name: key.public_key()
        for name, key in private_keys.items()
    }

    release_at = datetime(
        2030, 1, 1, 9, 0,
        tzinfo=timezone.utc
    )

    clock = [
        release_at - timedelta(minutes=10)
    ]

    master_secret = GhostVault.generate_key()
    epoch_key = GhostVault.generate_key()
    paper_key = GhostVault.generate_key()

    shares = GhostSecretSharing.split(
        master_secret
    )

    time_service = TrustedTimeService(
        release_at,
        epoch_key,
        clock=lambda: clock[0]
    )

    engine = SecureReleaseEngine(
        identity,
        public_keys,
        b"MOCK-EXAM-001|version:1",
        time_service
    )

    wrapped_key = engine.seal_for_setup(
        paper_key,
        master_secret,
        epoch_key
    )

    return {
        "engine": engine,
        "shares": shares,
        "tokens": tokens,
        "private_keys": private_keys,
        "paper_key": paper_key,
        "wrapped_key": wrapped_key,
        "clock": clock,
        "release_at": release_at
    }


def submit(data, index):

    engine = data["engine"]

    share = data["shares"][index - 1]

    trustee_id = share.trustee_id

    key = data["private_keys"][trustee_id]

    approval_signature = key.sign(
        engine.approval_message
    )

    share_signature = key.sign(
        engine.share_message(share)
    )

    return engine.submit_share(
        data["tokens"][trustee_id],
        share,
        approval_signature,
        share_signature
    )


def test_initially_locked(setup_release):

    data = setup_release

    assert data["engine"].get_status()[
        "status"
    ] == "LOCKED"


def test_five_trustees_before_time_denied(setup_release):

    data = setup_release

    for i in range(1, 6):
        submit(data, i)

    with pytest.raises(PermissionError):

        data["engine"].unlock_paper_key(
            data["wrapped_key"]
        )


def test_two_shares_after_time_denied(setup_release):

    data = setup_release

    submit(data, 1)
    submit(data, 2)

    data["clock"][0] = data["release_at"]

    with pytest.raises(PermissionError):

        data["engine"].unlock_paper_key(
            data["wrapped_key"]
        )


def test_successful_secure_release(setup_release):

    data = setup_release

    for i in [1, 3, 5]:
        submit(data, i)

    data["clock"][0] = data["release_at"]

    recovered = data["engine"].unlock_paper_key(
        data["wrapped_key"]
    )

    assert recovered == data["paper_key"]


def test_duplicate_share_denied(setup_release):

    data = setup_release

    submit(data, 1)

    with pytest.raises(ValueError):
        submit(data, 1)


def test_wrong_trustee_identity_denied(setup_release):

    data = setup_release

    engine = data["engine"]
    share = data["shares"][0]

    key = data["private_keys"]["TR01"]

    with pytest.raises(PermissionError):

        engine.submit_share(
            data["tokens"]["TR02"],
            share,
            key.sign(engine.approval_message),
            key.sign(engine.share_message(share))
        )


def test_invalid_share_signature_denied(setup_release):

    data = setup_release

    engine = data["engine"]
    share = data["shares"][0]

    key = data["private_keys"]["TR01"]

    with pytest.raises(PermissionError):

        engine.submit_share(
            data["tokens"]["TR01"],
            share,
            key.sign(engine.approval_message),
            secrets.token_bytes(64)
        )

    assert engine.get_status()["shares_received"] == 0


def test_tampered_key_denied(setup_release):

    data = setup_release

    for i in range(1, 4):
        submit(data, i)

    data["clock"][0] = data["release_at"]

    tampered = bytearray(data["wrapped_key"])

    tampered[-1] ^= 1

    with pytest.raises(PermissionError):

        data["engine"].unlock_paper_key(
            bytes(tampered)
        )
