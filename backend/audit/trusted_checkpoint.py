"""Independent audit checkpoint tools for the synthetic demo."""

import argparse
import hashlib
import hmac
import os

from getpass import getpass
from pathlib import Path
from tempfile import NamedTemporaryFile

from cryptography.hazmat.primitives import serialization

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from backend.audit.ghost_witness import (
    AuditCheckpoint,
    GhostWitness,
)


def public_key_fingerprint(public_key):

    raw = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    )

    return hashlib.sha256(raw).hexdigest()


class TrustedCheckpointProvider:

    def __init__(
        self,
        checkpoint_path,
        public_key_path,
        expected_fingerprint
    ):

        self.checkpoint_path = Path(checkpoint_path)

        public_key = serialization.load_pem_public_key(
            Path(public_key_path).read_bytes()
        )

        if not isinstance(public_key, Ed25519PublicKey):
            raise ValueError("Expected an Ed25519 public key")

        actual = public_key_fingerprint(public_key)

        if not hmac.compare_digest(
            actual,
            expected_fingerprint.strip().lower()
        ):
            raise ValueError(
                "Trusted public key fingerprint mismatch"
            )

        self.public_key = public_key

    def __call__(self):

        try:

            checkpoint = AuditCheckpoint.model_validate_json(
                self.checkpoint_path.read_bytes()
            )

        except (OSError, ValueError):

            return None

        return checkpoint, self.public_key


def initialize_keys(private_path, public_path):

    private_path = Path(private_path)
    public_path = Path(public_path)

    if private_path.resolve() == public_path.resolve():
        raise ValueError("Use separate key files")

    if private_path.exists() or public_path.exists():
        raise FileExistsError("Refusing to overwrite existing keys")

    password = getpass("New signing key password: ")
    confirmation = getpass("Confirm signing key password: ")

    if len(password) < 12 or password != confirmation:
        raise ValueError(
            "Passwords must match and contain at least 12 characters"
        )

    private_key = Ed25519PrivateKey.generate()

    private_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(
            password.encode("utf-8")
        )
    )

    public_key = private_key.public_key()

    public_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )

    with private_path.open("xb") as file:
        file.write(private_bytes)

    with public_path.open("xb") as file:
        file.write(public_bytes)

    print("Independent signing keys created.")
    print("Trusted public key fingerprint:")
    print(public_key_fingerprint(public_key))


def sign_checkpoint(
    database_path,
    log_id,
    private_path,
    checkpoint_path
):

    database_path = Path(database_path)
    private_path = Path(private_path)
    checkpoint_path = Path(checkpoint_path)

    if not database_path.is_file():
        raise FileNotFoundError("Audit database unavailable")

    if checkpoint_path.resolve() in {
        database_path.resolve(),
        private_path.resolve()
    }:
        raise ValueError("Invalid checkpoint destination")

    password = getpass("Signing key password: ")

    private_key = serialization.load_pem_private_key(
        private_path.read_bytes(),
        password=password.encode("utf-8")
    )

    if not isinstance(private_key, Ed25519PrivateKey):
        raise ValueError("Expected an Ed25519 signing key")

    witness = GhostWitness(
        database_path,
        log_id=log_id
    )

    previous = None

    if checkpoint_path.exists():

        previous = AuditCheckpoint.model_validate_json(
            checkpoint_path.read_bytes()
        )

    checkpoint = witness.create_checkpoint(
        private_key,
        previous_checkpoint=previous
    )

    if checkpoint.record_count == 0:
        raise ValueError("Refusing to sign an empty audit log")

    temporary_path = None

    try:

        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=checkpoint_path.parent,
            delete=False
        ) as file:

            temporary_path = Path(file.name)

            file.write(
                checkpoint.model_dump_json(indent=2)
            )

            file.flush()
            os.fsync(file.fileno())

        os.replace(
            temporary_path,
            checkpoint_path
        )

    finally:

        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    print("Signed checkpoint preserved.")
    print("Log ID:", checkpoint.log_id)
    print("Checkpointed records:", checkpoint.record_count)
    print("Checkpoint file:", checkpoint_path)


def main():

    parser = argparse.ArgumentParser(
        description="Independent Ghost Witness checkpoint tools"
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True
    )

    initialize = commands.add_parser("init")

    initialize.add_argument("--private-key", required=True)
    initialize.add_argument("--public-key", required=True)

    sign = commands.add_parser("sign")

    sign.add_argument("--database", required=True)
    sign.add_argument("--log-id", required=True)
    sign.add_argument("--private-key", required=True)
    sign.add_argument("--checkpoint", required=True)

    args = parser.parse_args()

    if args.command == "init":

        initialize_keys(
            args.private_key,
            args.public_key
        )

    elif args.command == "sign":

        sign_checkpoint(
            args.database,
            args.log_id,
            args.private_key,
            args.checkpoint
        )


if __name__ == "__main__":

    main()
