
import hashlib
import json
import sqlite3

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from cryptography.exceptions import InvalidSignature

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from backend.monitoring.event_store import EventStore


class AuditCheckpoint(BaseModel):

    model_config = ConfigDict(
        frozen=True,
        extra="forbid"
    )

    log_id: str

    record_count: int = Field(ge=0)

    head_hash: str = Field(
        pattern=r"^[0-9a-f]{64}$"
    )

    created_at: str

    signature: str = Field(
        pattern=r"^[0-9a-f]{128}$"
    )


class AuditVerification(BaseModel):

    valid: bool

    status: str

    verified_records: int

    current_records: int

    unverified_tail: int

    reason: str


class GhostWitness:

    GENESIS = hashlib.sha256(
        b"GHOST-PAPER-AUDIT-V1"
    ).hexdigest()


    def __init__(
        self,
        db_path: str | Path,
        log_id: str = "GHOST_PAPER_DEMO"
    ):

        self.store = EventStore(db_path)

        self.db_path = self.store.db_path

        self.log_id = log_id


    @staticmethod
    def canonical_bytes(data) -> bytes:

        return json.dumps(

            data,

            sort_keys=True,

            separators=(",", ":"),

            ensure_ascii=False,

            allow_nan=False

        ).encode("utf-8")


    def read_records(self) -> list[dict]:

        with closing(
            sqlite3.connect(self.db_path)
        ) as connection:

            connection.row_factory = sqlite3.Row

            rows = connection.execute("""
                SELECT
                    sequence,
                    event_id,
                    timestamp,
                    event_type,
                    actor_id,
                    event_json
                FROM student3_security_events
                ORDER BY sequence ASC
            """).fetchall()

        return [dict(row) for row in rows]


    def calculate_chain(
        self,
        records: list[dict]
    ) -> str:

        previous_hash = self.GENESIS

        for record in records:

            payload = {

                "previous_hash": previous_hash,

                "record": record
            }

            previous_hash = hashlib.sha256(

                self.canonical_bytes(payload)

            ).hexdigest()

        return previous_hash


    def checkpoint_payload(
        self,
        checkpoint: AuditCheckpoint
    ) -> bytes:

        return self.canonical_bytes({

            "domain": "GHOST-PAPER-CHECKPOINT-V1",

            "log_id": checkpoint.log_id,

            "record_count": checkpoint.record_count,

            "head_hash": checkpoint.head_hash,

            "created_at": checkpoint.created_at
        })


    def create_checkpoint(
        self,
        private_key: Ed25519PrivateKey,
        previous_checkpoint: AuditCheckpoint | None = None
    ) -> AuditCheckpoint:

        records = self.read_records()

        if previous_checkpoint is not None:

            verification = self._verify_records(

                records,

                previous_checkpoint,

                private_key.public_key()
            )

            if not verification.valid:

                raise ValueError(
                    "Previous checkpoint verification failed."
                )

        unsigned = AuditCheckpoint(

            log_id=self.log_id,

            record_count=len(records),

            head_hash=self.calculate_chain(records),

            created_at=datetime.now(
                timezone.utc
            ).isoformat(),

            signature="0" * 128
        )

        signature = private_key.sign(

            self.checkpoint_payload(unsigned)

        ).hex()

        return unsigned.model_copy(

            update={"signature": signature}
        )


    def _verify_records(
        self,
        records: list[dict],
        checkpoint: AuditCheckpoint,
        public_key: Ed25519PublicKey
    ) -> AuditVerification:

        current_count = len(records)

        def failure(status, reason):

            return AuditVerification(

                valid=False,

                status=status,

                verified_records=0,

                current_records=current_count,

                unverified_tail=current_count,

                reason=reason
            )

        if checkpoint.log_id != self.log_id:

            return failure(

                "LOG_ID_MISMATCH",

                "Checkpoint belongs to another audit log."
            )

        try:

            public_key.verify(

                bytes.fromhex(checkpoint.signature),

                self.checkpoint_payload(checkpoint)
            )

        except (InvalidSignature, ValueError):

            return failure(

                "INVALID_SIGNATURE",

                "Checkpoint signature verification failed."
            )

        if current_count < checkpoint.record_count:

            return failure(

                "MISSING_RECORDS",

                "The database contains fewer records "
                "than the preserved checkpoint."
            )

        verified_prefix = records[
            :checkpoint.record_count
        ]

        calculated_hash = self.calculate_chain(
            verified_prefix
        )

        if calculated_hash != checkpoint.head_hash:

            return failure(

                "INTEGRITY_MISMATCH",

                "Previously checkpointed records "
                "do not match the preserved fingerprint."
            )

        tail = current_count - checkpoint.record_count

        return AuditVerification(

            valid=True,

            status=(

                "VERIFIED_PREFIX"
                if tail else "VERIFIED"
            ),

            verified_records=checkpoint.record_count,

            current_records=current_count,

            unverified_tail=tail,

            reason=(

                "Checkpointed records verified; newer "
                "records remain unverified."

                if tail else

                "All current records match the "
                "preserved signed checkpoint."
            )
        )


    def verify_checkpoint(
        self,
        checkpoint: AuditCheckpoint,
        public_key: Ed25519PublicKey
    ) -> AuditVerification:

        return self._verify_records(

            self.read_records(),

            checkpoint,

            public_key
        )
