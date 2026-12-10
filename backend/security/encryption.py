
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class GhostVault:
    """
    AES-256-GCM authenticated encryption
    for GHOST PAPER examination packages.
    """

    @staticmethod
    def generate_key() -> bytes:
        """Generate a secure 256-bit encryption key."""
        return AESGCM.generate_key(bit_length=256)

    @staticmethod
    def encrypt(
        plaintext: bytes,
        key: bytes,
        aad: bytes
    ) -> bytes:
        """Encrypt examination paper content."""

        if len(key) != 32:
            raise ValueError("AES-256 requires a 32-byte key.")

        nonce = os.urandom(12)
        aes = AESGCM(key)

        ciphertext = aes.encrypt(
            nonce,
            plaintext,
            aad
        )

        return nonce + ciphertext

    @staticmethod
    def decrypt(
        encrypted_data: bytes,
        key: bytes,
        aad: bytes
    ) -> bytes:
        """Decrypt and authenticate examination content."""

        if len(key) != 32:
            raise ValueError("Invalid encryption key length.")

        if len(encrypted_data) < 28:
            raise ValueError("Invalid encrypted package.")

        nonce = encrypted_data[:12]
        ciphertext = encrypted_data[12:]

        aes = AESGCM(key)

        return aes.decrypt(
            nonce,
            ciphertext,
            aad
        )


# Local demonstration using synthetic content
if __name__ == "__main__":

    key = GhostVault.generate_key()

    paper = b"GHOST PAPER - Confidential Mock Exam"

    aad = b"P0001|version:1"

    encrypted = GhostVault.encrypt(
        paper,
        key,
        aad
    )

    decrypted = GhostVault.decrypt(
        encrypted,
        key,
        aad
    )

    print("GHOST VAULT INITIALIZED")
    print("-----------------------")
    print("Algorithm: AES-256-GCM")
    print("Key size:", len(key) * 8, "bits")
    print("Original:", paper.decode())
    print("Encrypted:", encrypted.hex())
    print("Decrypted:", decrypted.decode())
    print("Verification:", paper == decrypted)
