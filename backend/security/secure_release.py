
"""GHOST PAPER | Unified Cryptographic Release Engine."""

from itertools import combinations

from cryptography.exceptions import (
    InvalidSignature,
    InvalidTag
)

from backend.security.authentication import (
    GhostIdentity,
    Role
)

from backend.security.trustees import CerberusLock

from backend.security.secret_sharing import (
    GhostSecretSharing,
    TrusteeShare
)

from backend.security.time_lock import (
    TrustedTimeService,
    TimeLockedVault
)


class SecureReleaseEngine:
    """Coordinates authenticated threshold key release."""

    PROTOCOL_VERSION = "1.0"

    def __init__(
        self,
        identity: GhostIdentity,
        public_keys: dict,
        release_context: bytes,
        time_service: TrustedTimeService
    ):
        self._identity = identity
        self._public_keys = dict(public_keys)
        self._time_service = time_service

        self._cerberus = CerberusLock(
            public_keys,
            release_context
        )

        self._shares: dict[int, TrusteeShare] = {}

    @property
    def approval_message(self) -> bytes:
        return self._cerberus.approval_message

    def share_message(self, share: TrusteeShare) -> bytes:
        """Bind a confidential share to its release context."""

        if not isinstance(share, TrusteeShare):
            raise TypeError("Invalid trustee share")

        if type(share.index) is not int:
            raise ValueError("Invalid trustee index")

        if not 1 <= share.index <= 5:
            raise ValueError("Invalid trustee index")

        if not isinstance(share.value, bytes):
            raise TypeError("Invalid share value")

        if len(share.value) != 32:
            raise ValueError("Invalid share length")

        return (
            b"GHOST-PAPER|TRUSTEE-SHARE|"
            + self.approval_message
            + bytes([share.index])
            + share.value
        )

    def submit_share(
        self,
        token: str,
        share: TrusteeShare,
        approval_signature: bytes,
        share_signature: bytes
    ) -> dict:
        """Accept a share from its authenticated trustee."""

        user = self._identity.require_role(
            token,
            {Role.TRUSTEE}
        )

        message = self.share_message(share)

        trustee_id = share.trustee_id

        if user.username != trustee_id:
            raise PermissionError(
                "Trustee identity mismatch"
            )

        if trustee_id not in self._public_keys:
            raise PermissionError("Unknown trustee")

        if share.index in self._shares:
            raise ValueError("Share already submitted")

        try:
            self._public_keys[trustee_id].verify(
                share_signature,
                message
            )

        except InvalidSignature:
            raise PermissionError(
                "Invalid share signature"
            ) from None

        self._cerberus.approve(
            trustee_id,
            approval_signature
        )

        self._shares[share.index] = share

        return self.get_status()

    def seal_for_setup(
        self,
        paper_key: bytes,
        master_secret: bytes,
        epoch_key: bytes
    ) -> bytes:
        """Trusted provisioning operation."""

        return TimeLockedVault.seal_paper_key(
            paper_key,
            master_secret,
            epoch_key,
            self._cerberus
        )

    def unlock_paper_key(
        self,
        wrapped_key: bytes
    ) -> bytes:
        """Reconstruct and unlock a paper key."""

        if not self._cerberus.is_authorized():
            raise PermissionError(
                "Insufficient trustee approvals"
            )

        if len(self._shares) < 3:
            raise PermissionError(
                "Insufficient cryptographic shares"
            )

        if not self._time_service.is_release_time():
            raise PermissionError(
                "Scheduled release time not reached"
            )

        # Try available three-share combinations.
        # Authenticated encryption verifies the result.

        for selected in combinations(
            self._shares.values(), 3
        ):
            master_secret = GhostSecretSharing.reconstruct(
                selected
            )

            try:
                return TimeLockedVault.unlock_paper_key(
                    wrapped_key,
                    master_secret,
                    self._cerberus,
                    self._time_service
                )

            except InvalidTag:
                continue

        raise PermissionError(
            "Cryptographic key verification failed"
        )

    def get_status(self) -> dict:
        """Return security metadata without exposing secrets."""

        trustee_status = self._cerberus.get_status()

        time_status = self._time_service.get_status()

        ready = (
            trustee_status["authorized"]
            and len(self._shares) >= 3
            and time_status["time_reached"]
        )

        return {
            "protocol": "PHANTOM",
            "version": self.PROTOCOL_VERSION,
            "trustees": trustee_status,
            "shares_received": len(self._shares),
            "shares_required": 3,
            "time_lock": time_status,
            "policy_satisfied": ready,
            "status": (
                "READY_FOR_VERIFICATION"
                if ready else "LOCKED"
            )
        }
