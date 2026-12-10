
"""GHOST PAPER | Signed Centre QR Credentials."""

import base64
import hashlib
import secrets
import struct
import binascii

from io import BytesIO
from datetime import datetime, timezone

import qrcode

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey
)


class GhostQR:
    """Compact, digitally signed centre credentials."""

    FORMAT_VERSION = 1
    MAX_CENTRES = 500
    MAX_TOKEN_BYTES = 200

    FORMAT = struct.Struct("!BHI32sQQ16s")

    @classmethod
    def _centre_number(cls, centre_id: str) -> int:

        if not isinstance(centre_id, str):
            raise ValueError("Invalid centre ID")

        if (
            len(centre_id) != 4
            or centre_id[0] != "C"
            or not centre_id[1:].isascii()
            or not centre_id[1:].isdigit()
        ):
            raise ValueError("Invalid centre ID")

        number = int(centre_id[1:])

        if not 1 <= number <= cls.MAX_CENTRES:
            raise ValueError("Invalid centre ID")

        return number

    @staticmethod
    def _exam_hash(context: bytes) -> bytes:

        if not isinstance(context, bytes) or not context:
            raise ValueError("Invalid exam context")

        return hashlib.sha256(context).digest()

    @staticmethod
    def _timestamp(value: datetime) -> int:

        if value.utcoffset() is None:
            raise ValueError("Timezone required")

        if value.microsecond != 0:
            raise ValueError("Whole seconds required")

        timestamp = int(value.timestamp())

        if timestamp < 0:
            raise ValueError("Invalid timestamp")

        return timestamp

    @classmethod
    def issue(
        cls,
        centre_id: str,
        context: bytes,
        exam_version: int,
        release_at: datetime,
        expires_at: datetime,
        signing_key: Ed25519PrivateKey
    ) -> str:
        """Trusted authority credential issuance."""

        centre_number = cls._centre_number(centre_id)

        if (
            type(exam_version) is not int
            or not 1 <= exam_version <= 0xFFFFFFFF
        ):
            raise ValueError("Invalid exam version")

        start = cls._timestamp(release_at)
        end = cls._timestamp(expires_at)

        if end <= start:
            raise ValueError("Invalid validity period")

        payload = cls.FORMAT.pack(
            cls.FORMAT_VERSION,
            centre_number,
            exam_version,
            cls._exam_hash(context),
            start,
            end,
            secrets.token_bytes(16)
        )

        signature = signing_key.sign(
            b"GHOST-PAPER|CENTRE-QR|" + payload
        )

        token = base64.urlsafe_b64encode(
            payload + signature
        ).decode("ascii")

        if len(token) > cls.MAX_TOKEN_BYTES:
            raise ValueError("Credential size exceeded")

        return token

    @classmethod
    def verify(
        cls,
        token: str,
        expected_centre: str,
        context: bytes,
        exam_version: int,
        public_key: Ed25519PublicKey,
        now: datetime | None = None
    ) -> dict:
        """Verify credential integrity and validity."""

        expected_number = cls._centre_number(
            expected_centre
        )

        if not isinstance(token, str):
            raise PermissionError("Invalid credential")

        if len(token) > cls.MAX_TOKEN_BYTES:
            raise PermissionError("Invalid credential size")

        try:
            raw = base64.b64decode(
                token,
                altchars=b"-_",
                validate=True
            )

        except (ValueError, binascii.Error):
            raise PermissionError(
                "Malformed credential"
            ) from None

        if len(raw) != cls.FORMAT.size + 64:
            raise PermissionError("Invalid credential format")

        if base64.urlsafe_b64encode(raw).decode("ascii") != token:
            raise PermissionError("Invalid credential encoding")

        payload = raw[:-64]
        signature = raw[-64:]

        try:
            public_key.verify(
                signature,
                b"GHOST-PAPER|CENTRE-QR|" + payload
            )

        except InvalidSignature:
            raise PermissionError(
                "Invalid credential signature"
            ) from None

        (
            format_version,
            centre_number,
            version,
            exam_hash,
            start,
            end,
            credential_id
        ) = cls.FORMAT.unpack(payload)

        if format_version != cls.FORMAT_VERSION:
            raise PermissionError("Unsupported format")

        if centre_number != expected_number:
            raise PermissionError("Centre mismatch")

        if version != exam_version:
            raise PermissionError("Exam version mismatch")

        if not secrets.compare_digest(
            exam_hash,
            cls._exam_hash(context)
        ):
            raise PermissionError("Exam context mismatch")

        current = now or datetime.now(timezone.utc)

        if current.utcoffset() is None:
            raise ValueError("Timezone required")

        if current.timestamp() < start:
            raise PermissionError(
                "Credential not active"
            )

        if current.timestamp() >= end:
            raise PermissionError(
                "Credential expired"
            )

        return {
            "protocol": "PHANTOM",
            "centre_id": expected_centre,
            "exam_version": version,
            "credential_id": credential_id.hex(),
            "signature_verified": True,
            "status": "VERIFIED"
        }

    @staticmethod
    def generate_png(token: str) -> bytes:
        """Generate a scannable QR image in memory."""

        qr = qrcode.QRCode(
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10,
            border=4
        )

        qr.add_data(token)
        qr.make(fit=True)

        image = qr.make_image(
            fill_color="black",
            back_color="white"
        )

        buffer = BytesIO()
        image.save(buffer, format="PNG")

        return buffer.getvalue()


# Local demonstration

if __name__ == "__main__":

    from datetime import timedelta
    from pathlib import Path
    import tempfile

    private_key = Ed25519PrivateKey.generate()

    now = datetime.now(timezone.utc).replace(
        microsecond=0
    )

    token = GhostQR.issue(
        centre_id="C001",
        context=b"MOCK-EXAM-001",
        exam_version=1,
        release_at=now,
        expires_at=now + timedelta(hours=3),
        signing_key=private_key
    )

    result = GhostQR.verify(
        token,
        "C001",
        b"MOCK-EXAM-001",
        1,
        private_key.public_key()
    )

    path = (
        Path(tempfile.gettempdir())
        / "ghost_qr_C001.png"
    )

    path.write_bytes(
        GhostQR.generate_png(token)
    )

    print("=" * 45)
    print(" GHOST PAPER | SECURE QR PROTOCOL")
    print("=" * 45)
    print("Centre:", result["centre_id"])
    print("Signature: Ed25519")
    print("Credential size:", len(token), "bytes")
    print("Verification:", result["status"])
    print("QR generation: SUCCESS")
    print("QR image:", path)
    print("=" * 45)
