
"""GHOST PAPER | Blackout Continuity Protocol."""

import base64
import hashlib
import struct

from dataclasses import dataclass, field
from datetime import datetime, timezone

from cryptography.exceptions import InvalidSignature, InvalidTag

from backend.security.encryption import GhostVault
from backend.security.authentication import Role
from backend.release.ghost_qr import GhostQR


@dataclass(frozen=True, slots=True)
class OfflinePackage:
    """Pre-positioned encrypted examination paper."""

    paper_id: str
    version: int
    ciphertext: bytes = field(repr=False)


class BlackoutMode:
    """Authenticated offline examination key release."""

    FORMAT_VERSION = 1
    MAX_TOKEN_BYTES = 200

    HEADER = struct.Struct("!BHHIQQ")

    @staticmethod
    def _paper_number(paper_id: str) -> int:

        valid = {
            f"P{i:04d}" for i in range(1, 501)
        }

        if paper_id not in valid:
            raise ValueError("Invalid paper identifier")

        return int(paper_id[1:])

    @classmethod
    def paper_aad(cls, context, paper_id, version):

        if not isinstance(context, bytes) or not context:
            raise ValueError("Invalid exam context")

        if type(version) is not int or not 1 <= version <= 0xFFFFFFFF:
            raise ValueError("Invalid exam version")

        return (
            b"GHOST-PAPER|OFFLINE-PAPER|V1|"
            + hashlib.sha256(context).digest()
            + struct.pack(
                "!HI",
                cls._paper_number(paper_id),
                version
            )
        )

    @classmethod
    def prepare_package(
        cls,
        plaintext,
        paper_id,
        version,
        context,
        paper_key
    ) -> OfflinePackage:
        """Encrypt the paper before examination day release."""

        aad = cls.paper_aad(
            context, paper_id, version
        )

        return OfflinePackage(
            paper_id=paper_id,
            version=version,
            ciphertext=GhostVault.encrypt(
                plaintext, paper_key, aad
            )
        )

    @classmethod
    def _binding(cls, context, package):

        return (
            b"GHOST-PAPER|BLACKOUT|V1|"
            + cls.paper_aad(
                context,
                package.paper_id,
                package.version
            )
            + hashlib.sha256(
                package.ciphertext
            ).digest()
        )

    @classmethod
    def issue_token(
        cls,
        identity,
        authority_token,
        centre_id,
        package,
        context,
        assignment,
        release_engine,
        wrapped_keys,
        centre_keys,
        signing_key,
        expires_at
    ) -> str:
        """Trusted central authority release operation."""

        identity.require_role(
            authority_token,
            {Role.AUTHORITY}
        )

        if assignment.paper_for(centre_id) != package.paper_id:
            raise PermissionError(
                "Incorrect paper assignment"
            )

        centre_number = GhostQR._centre_number(
            centre_id
        )

        paper_number = cls._paper_number(
            package.paper_id
        )

        status = release_engine.get_status()

        release_at = datetime.fromisoformat(
            status["time_lock"]["scheduled_release"]
        )

        start = GhostQR._timestamp(release_at)
        end = GhostQR._timestamp(expires_at)

        if end <= start:
            raise ValueError("Invalid expiry time")

        binding = cls._binding(
            context, package
        )

        # Existing threshold and time-lock authorization.

        paper_key = release_engine.unlock_paper_key(
            wrapped_keys[package.paper_id]
        )

        header = cls.HEADER.pack(
            cls.FORMAT_VERSION,
            centre_number,
            paper_number,
            package.version,
            start,
            end
        )

        encrypted_key = GhostVault.encrypt(
            paper_key,
            centre_keys[centre_id],
            binding + header
        )

        payload = header + encrypted_key

        signature = signing_key.sign(
            binding + payload
        )

        token = base64.urlsafe_b64encode(
            payload + signature
        ).decode("ascii")

        if len(token.encode("ascii")) > cls.MAX_TOKEN_BYTES:
            raise ValueError("Token size exceeded")

        return token

    @classmethod
    def open_offline(
        cls,
        local_identity,
        session_token,
        token,
        centre_id,
        package,
        context,
        centre_key,
        public_key,
        now=None
    ) -> bytes:
        """Verify and decrypt locally without network access."""

        local_identity.require_centre(
            session_token,
            centre_id
        )

        if not isinstance(token, str):
            raise PermissionError("Invalid token")

        if len(token) != cls.MAX_TOKEN_BYTES:
            raise PermissionError("Invalid token size")

        try:
            raw = base64.b64decode(
                token,
                altchars=b"-_",
                validate=True
            )

        except (ValueError, TypeError):
            raise PermissionError(
                "Malformed release token"
            ) from None

        if len(raw) != cls.HEADER.size + 60 + 64:
            raise PermissionError("Invalid token format")

        if base64.urlsafe_b64encode(raw).decode("ascii") != token:
            raise PermissionError("Invalid token encoding")

        payload = raw[:-64]
        signature = raw[-64:]

        binding = cls._binding(
            context, package
        )

        try:
            public_key.verify(
                signature,
                binding + payload
            )

        except InvalidSignature:
            raise PermissionError(
                "Invalid release signature"
            ) from None

        header = payload[:cls.HEADER.size]

        (
            format_version,
            centre_number,
            paper_number,
            version,
            start,
            end
        ) = cls.HEADER.unpack(header)

        if format_version != cls.FORMAT_VERSION:
            raise PermissionError("Unsupported format")

        if centre_number != GhostQR._centre_number(centre_id):
            raise PermissionError("Centre mismatch")

        if paper_number != cls._paper_number(package.paper_id):
            raise PermissionError("Paper mismatch")

        if version != package.version:
            raise PermissionError("Version mismatch")

        current = now or datetime.now(timezone.utc)

        if current.utcoffset() is None:
            raise ValueError("Timezone required")

        if not start <= current.timestamp() < end:
            raise PermissionError(
                "Release token outside validity period"
            )

        try:

            paper_key = GhostVault.decrypt(
                payload[cls.HEADER.size:],
                centre_key,
                binding + header
            )

            return GhostVault.decrypt(
                package.ciphertext,
                paper_key,
                cls.paper_aad(
                    context,
                    package.paper_id,
                    package.version
                )
            )

        except InvalidTag:
            raise PermissionError(
                "Cryptographic verification failed"
            ) from None
