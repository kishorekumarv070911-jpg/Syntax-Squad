
"""GHOST PAPER - Cryptographic Threshold Security."""

from dataclasses import dataclass, field
from typing import Sequence

from Crypto.Protocol.SecretSharing import Shamir


@dataclass(frozen=True, slots=True)
class TrusteeShare:
    """Confidential share assigned to one trustee."""

    index: int
    value: bytes = field(repr=False)

    @property
    def trustee_id(self) -> str:
        return f"TR{self.index:02d}"


class GhostSecretSharing:
    """Three-of-five cryptographic secret sharing."""

    THRESHOLD = 3
    TOTAL_TRUSTEES = 5
    SECRET_SIZE = 32

    @classmethod
    def split(cls, secret: bytes) -> tuple[TrusteeShare, ...]:
        """Divide a 256-bit secret into five shares."""

        if not isinstance(secret, bytes):
            raise TypeError("Secret must be bytes")

        if len(secret) != cls.SECRET_SIZE:
            raise ValueError("Secret must be 32 bytes")

        first_half = Shamir.split(
            cls.THRESHOLD,
            cls.TOTAL_TRUSTEES,
            secret[:16]
        )

        second_half = Shamir.split(
            cls.THRESHOLD,
            cls.TOTAL_TRUSTEES,
            secret[16:]
        )

        first = dict(first_half)
        second = dict(second_half)

        return tuple(
            TrusteeShare(
                index=index,
                value=first[index] + second[index]
            )
            for index in range(1, cls.TOTAL_TRUSTEES + 1)
        )

    @classmethod
    def reconstruct(
        cls,
        shares: Sequence[TrusteeShare]
    ) -> bytes:
        """Reconstruct using exactly three distinct shares."""

        if len(shares) != cls.THRESHOLD:
            raise PermissionError(
                "Exactly three trustee shares required"
            )

        indices = set()

        for share in shares:

            if not isinstance(share, TrusteeShare):
                raise TypeError("Invalid trustee share")

            if type(share.index) is not int:
                raise ValueError("Invalid trustee index")

            if not 1 <= share.index <= cls.TOTAL_TRUSTEES:
                raise ValueError("Invalid trustee index")

            if share.index in indices:
                raise ValueError("Duplicate trustee share")

            if not isinstance(share.value, bytes):
                raise TypeError("Share must contain bytes")

            if len(share.value) != cls.SECRET_SIZE:
                raise ValueError("Invalid share length")

            indices.add(share.index)

        first_half = Shamir.combine([
            (share.index, share.value[:16])
            for share in shares
        ])

        second_half = Shamir.combine([
            (share.index, share.value[16:])
            for share in shares
        ])

        return first_half + second_half


# Local demonstration using synthetic secrets

if __name__ == "__main__":

    import secrets

    master_secret = secrets.token_bytes(32)

    shares = GhostSecretSharing.split(
        master_secret
    )

    print("=" * 45)
    print(" GHOST PAPER | THRESHOLD SECURITY")
    print("=" * 45)

    print("Secret size: 256 bits")
    print("Trustees registered: 5")
    print("Required shares: 3")

    print("\nShare distribution:")

    for share in shares:
        print(
            f"  {share.trustee_id}: Share generated"
        )

    print("\nTesting insufficient shares:")

    try:
        GhostSecretSharing.reconstruct(
            shares[:2]
        )
    except PermissionError:
        print("  Two shares: ACCESS DENIED")

    recovered = GhostSecretSharing.reconstruct(
        [shares[0], shares[2], shares[4]]
    )

    print("\nTesting valid threshold:")
    print("  Trustees: TR01, TR03, TR05")
    print(
        "  Reconstruction:",
        "SUCCESS" if recovered == master_secret
        else "FAILED"
    )

    print("=" * 45)
