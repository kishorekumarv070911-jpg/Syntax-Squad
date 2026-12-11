
import pytest

from cryptography.exceptions import InvalidTag
from backend.security.encryption import GhostVault


PAPER = b"GHOST PAPER - Synthetic Examination"
AAD = b"P0001|version:1"


def test_key_length():
    key = GhostVault.generate_key()
    assert len(key) == 32


def test_encryption_decryption():
    key = GhostVault.generate_key()

    encrypted = GhostVault.encrypt(PAPER, key, AAD)

    assert encrypted != PAPER
    assert GhostVault.decrypt(encrypted, key, AAD) == PAPER


def test_wrong_key_rejected():
    key = GhostVault.generate_key()
    wrong_key = GhostVault.generate_key()

    encrypted = GhostVault.encrypt(PAPER, key, AAD)

    with pytest.raises(InvalidTag):
        GhostVault.decrypt(encrypted, wrong_key, AAD)


def test_tampered_paper_rejected():
    key = GhostVault.generate_key()

    encrypted = GhostVault.encrypt(PAPER, key, AAD)

    tampered = bytearray(encrypted)
    tampered[-1] ^= 1

    with pytest.raises(InvalidTag):
        GhostVault.decrypt(bytes(tampered), key, AAD)


def test_wrong_paper_identity_rejected():
    key = GhostVault.generate_key()

    encrypted = GhostVault.encrypt(PAPER, key, AAD)

    wrong_aad = b"P0002|version:1"

    with pytest.raises(InvalidTag):
        GhostVault.decrypt(encrypted, key, wrong_aad)


def test_randomized_encryption():
    key = GhostVault.generate_key()

    first = GhostVault.encrypt(PAPER, key, AAD)
    second = GhostVault.encrypt(PAPER, key, AAD)

    assert first != second
    assert first[:12] != second[:12]
