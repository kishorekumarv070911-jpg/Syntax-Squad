
from datetime import datetime, timezone

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from backend.security.encryption import GhostVault


class TrustedTimeService:

    def __init__(self, release_at, epoch_key, clock=None):

        if release_at.utcoffset() is None:
            raise ValueError("Timezone required")

        if len(epoch_key) != 32:
            raise ValueError("Invalid epoch key")

        self._release_at = release_at
        self._epoch_key = epoch_key

        self._clock = clock or (
            lambda: datetime.now(timezone.utc)
        )

    def is_release_time(self):

        return self._clock() >= self._release_at

    def release_key(self):

        if not self.is_release_time():
            raise PermissionError(
                "Premature release denied"
            )

        return self._epoch_key

    def get_status(self):

        return {
            "scheduled_release":
                self._release_at.isoformat(),
            "time_reached":
                self.is_release_time()
        }


class TimeLockedVault:

    @staticmethod
    def derive_key(master_secret, epoch_key, context):

        if len(master_secret) != 32:
            raise ValueError("Invalid master secret")

        if len(epoch_key) != 32:
            raise ValueError("Invalid epoch key")

        combined_secret = bytes(
            a ^ b for a, b in zip(
                master_secret, epoch_key
            )
        )

        return HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=None,
            info=b"GHOST-PAPER|TIME-LOCK|" + context
        ).derive(combined_secret)

    @classmethod
    def seal_paper_key(
        cls,
        paper_key,
        master_secret,
        epoch_key,
        cerberus
    ):

        if len(paper_key) != 32:
            raise ValueError("Invalid paper key")

        context = cerberus.approval_message

        unlocking_key = cls.derive_key(
            master_secret,
            epoch_key,
            context
        )

        return GhostVault.encrypt(
            paper_key,
            unlocking_key,
            context
        )

    @classmethod
    def unlock_paper_key(
        cls,
        wrapped_key,
        master_secret,
        cerberus,
        time_service
    ):

        if not cerberus.is_authorized():
            raise PermissionError(
                "Insufficient trustee approvals"
            )

        epoch_key = time_service.release_key()

        context = cerberus.approval_message

        unlocking_key = cls.derive_key(
            master_secret,
            epoch_key,
            context
        )

        return GhostVault.decrypt(
            wrapped_key,
            unlocking_key,
            context
        )
