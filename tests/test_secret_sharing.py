
import secrets
import pytest

from itertools import combinations

from backend.security.secret_sharing import (
    GhostSecretSharing,
    TrusteeShare
)


@pytest.fixture
def setup_shares():

    secret = secrets.token_bytes(32)
    shares = GhostSecretSharing.split(secret)

    return secret, shares


def test_five_shares_created(setup_shares):

    secret, shares = setup_shares

    assert len(shares) == 5
    assert len({s.index for s in shares}) == 5
    assert all(len(s.value) == 32 for s in shares)


@pytest.mark.parametrize(
    "indices",
    list(combinations(range(5), 3))
)
def test_all_trustee_combinations(
    setup_shares,
    indices
):

    secret, shares = setup_shares

    selected = [shares[i] for i in indices]

    recovered = GhostSecretSharing.reconstruct(
        selected
    )

    assert recovered == secret


@pytest.mark.parametrize("count", [2, 4])
def test_invalid_share_count(setup_shares, count):

    secret, shares = setup_shares

    with pytest.raises(PermissionError):
        GhostSecretSharing.reconstruct(
            shares[:count]
        )


def test_duplicate_shares_rejected(setup_shares):

    secret, shares = setup_shares

    with pytest.raises(ValueError):
        GhostSecretSharing.reconstruct([
            shares[0],
            shares[0],
            shares[1]
        ])


def test_invalid_share_length(setup_shares):

    secret, shares = setup_shares

    invalid = TrusteeShare(
        index=3,
        value=b"invalid"
    )

    with pytest.raises(ValueError):
        GhostSecretSharing.reconstruct([
            shares[0],
            shares[1],
            invalid
        ])


def test_invalid_trustee_index(setup_shares):

    secret, shares = setup_shares

    invalid = TrusteeShare(
        index=99,
        value=secrets.token_bytes(32)
    )

    with pytest.raises(ValueError):
        GhostSecretSharing.reconstruct([
            shares[0],
            shares[1],
            invalid
        ])


def test_invalid_secret_size():

    with pytest.raises(ValueError):
        GhostSecretSharing.split(
            secrets.token_bytes(16)
        )
