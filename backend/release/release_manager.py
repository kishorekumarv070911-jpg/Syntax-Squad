
"""GHOST PAPER | Central Secure Release Manager."""

from datetime import datetime, timezone
from typing import Callable

from cryptography.exceptions import InvalidTag

from backend.security.authentication import Role
from backend.security.ownership import GhostOwnership
from backend.security.encryption import GhostVault
from backend.security.secure_release import SecureReleaseEngine

from backend.release.blind_assignment import BlindAssignment
from backend.release.verifiable_assignment import (
    VerifiableAssignment
)
from backend.release.ghost_qr import GhostQR

from backend.offline.blackout_mode import (
    BlackoutMode,
    OfflinePackage
)


class ReleaseManager:
    """Coordinates authenticated online paper retrieval."""

    PROTOCOL_VERSION = "1.0"

    def __init__(
        self,
        identity: GhostOwnership,
        engine: SecureReleaseEngine,
        assignment: BlindAssignment,
        verifier: VerifiableAssignment,
        assignment_public_key,
        qr_signing_key,
        context: bytes,
        version: int,
        packages: dict[str, OfflinePackage],
        wrapped_keys: dict[str, bytes],
        expires_at: datetime,
        clock: Callable[[], datetime] | None = None
    ):

        if not isinstance(context, bytes) or not context:
            raise ValueError("Invalid exam context")

        if type(version) is not int or version < 1:
            raise ValueError("Invalid exam version")

        self._identity = identity
        self._engine = engine
        self._assignment = assignment
        self._verifier = verifier

        self._signed_root = verifier.signed_root
        self._assignment_public_key = assignment_public_key

        self._qr_signing_key = qr_signing_key
        self._qr_public_key = qr_signing_key.public_key()

        self._context = context
        self._version = version

        self._packages = dict(packages)
        self._wrapped_keys = dict(wrapped_keys)

        self._release_at = datetime.fromisoformat(
            engine.get_status()["time_lock"][
                "scheduled_release"
            ]
        )

        if expires_at.utcoffset() is None:
            raise ValueError("Timezone required")

        if expires_at <= self._release_at:
            raise ValueError("Invalid examination expiry")

        self._expires_at = expires_at

        self._clock = clock or (
            lambda: datetime.now(timezone.utc)
        )

    def issue_qr(
        self,
        authority_token: str,
        centre_id: str
    ) -> str:
        """Issue a centre credential as the authority."""

        self._identity.require_role(
            authority_token,
            {Role.AUTHORITY}
        )

        return GhostQR.issue(
            centre_id,
            self._context,
            self._version,
            self._release_at,
            self._expires_at,
            self._qr_signing_key
        )

    def retrieve_paper(
        self,
        session_token: str,
        qr_token: str
    ) -> bytes:
        """Retrieve only the authenticated centre's paper."""

        user = self._identity.require_role(
            session_token,
            {Role.CENTRE_ADMIN}
        )

        centre_id = user.centre_id

        if centre_id is None:
            raise PermissionError("Centre identity missing")

        now = self._clock()

        if now.utcoffset() is None:
            raise ValueError("Invalid clock timezone")

        if not self._release_at <= now < self._expires_at:
            raise PermissionError(
                "Outside examination release window"
            )

        GhostQR.verify(
            qr_token,
            centre_id,
            self._context,
            self._version,
            self._qr_public_key,
            now=now
        )

        paper_id = self._assignment.paper_for(
            centre_id
        )

        proof = self._verifier.proof_for(
            centre_id
        )

        verified = VerifiableAssignment.verify(
            proof,
            self._signed_root,
            self._assignment_public_key,
            self._context,
            centre_id,
            paper_id
        )

        if not verified:
            raise PermissionError(
                "Assignment integrity verification failed"
            )

        package = self._packages.get(paper_id)
        wrapped_key = self._wrapped_keys.get(paper_id)

        if package is None or wrapped_key is None:
            raise PermissionError(
                "Assigned package unavailable"
            )

        if (
            package.paper_id != paper_id
            or package.version != self._version
        ):
            raise PermissionError(
                "Package metadata mismatch"
            )

        paper_key = self._engine.unlock_paper_key(
            wrapped_key
        )

        aad = BlackoutMode.paper_aad(
            self._context,
            paper_id,
            self._version
        )

        try:

            return GhostVault.decrypt(
                package.ciphertext,
                paper_key,
                aad
            )

        except InvalidTag:

            raise PermissionError(
                "Paper integrity verification failed"
            ) from None
