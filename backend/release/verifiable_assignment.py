
"""GHOST PAPER | Verifiable Assignment Protocol."""

import hashlib
import secrets

from dataclasses import dataclass, field

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey
)

from backend.release.blind_assignment import BlindAssignment


@dataclass(frozen=True, slots=True)
class SignedAssignmentRoot:
    root: bytes
    signature: bytes


@dataclass(frozen=True, slots=True)
class AssignmentProof:
    centre_id: str
    paper_id: str
    salt: bytes = field(repr=False)
    siblings: tuple[bytes, ...] = field(repr=False)


class VerifiableAssignment:
    """Signed Merkle commitments for finalized assignments."""

    TOTAL_CENTRES = 500
    PROOF_DEPTH = 9

    @staticmethod
    def _hash(data: bytes) -> bytes:
        return hashlib.sha256(data).digest()

    @classmethod
    def _leaf(cls, context, centre_id, paper_id, salt):
        return cls._hash(
            b"\x00"
            + cls._hash(context)
            + centre_id.encode("ascii")
            + paper_id.encode("ascii")
            + salt
        )

    @classmethod
    def _parent(cls, left, right):
        return cls._hash(b"\x01" + left + right)

    @classmethod
    def _root_message(cls, context, root):
        return (
            b"GHOST-PAPER|ASSIGNMENT-ROOT|V1|"
            + cls._hash(context)
            + root
        )

    def __init__(
        self,
        assignment: BlindAssignment,
        context: bytes,
        signing_key: Ed25519PrivateKey
    ):

        if not isinstance(context, bytes) or not context:
            raise ValueError("Valid exam context required")

        status = assignment.get_status()

        if status["status"] != "ASSIGNED":
            raise PermissionError(
                "Assignment must be finalized first"
            )

        self._context = context

        self._centres = [
            f"C{i:03d}" for i in range(1, 501)
        ]

        self._mapping = {
            centre: assignment.paper_for(centre)
            for centre in self._centres
        }

        if len(set(self._mapping.values())) != 500:
            raise ValueError("Duplicate paper assignments")

        self._salts = {
            centre: secrets.token_bytes(32)
            for centre in self._centres
        }

        leaves = [
            self._leaf(
                context,
                centre,
                self._mapping[centre],
                self._salts[centre]
            )
            for centre in self._centres
        ]

        self._levels = [leaves]

        current = leaves

        while len(current) > 1:

            nodes = list(current)

            if len(nodes) % 2:
                nodes.append(nodes[-1])

            current = [
                self._parent(nodes[i], nodes[i + 1])
                for i in range(0, len(nodes), 2)
            ]

            self._levels.append(current)

        root = self._levels[-1][0]

        self._signed_root = SignedAssignmentRoot(
            root=root,
            signature=signing_key.sign(
                self._root_message(context, root)
            )
        )

    @property
    def signed_root(self) -> SignedAssignmentRoot:
        return self._signed_root

    def proof_for(self, centre_id: str) -> AssignmentProof:
        """Internal retrieval for an authorized centre."""

        if centre_id not in self._mapping:
            raise ValueError("Invalid centre identifier")

        index = self._centres.index(centre_id)

        siblings = []

        for level in self._levels[:-1]:

            sibling_index = index ^ 1

            if sibling_index >= len(level):
                sibling_index = index

            siblings.append(level[sibling_index])

            index //= 2

        return AssignmentProof(
            centre_id=centre_id,
            paper_id=self._mapping[centre_id],
            salt=self._salts[centre_id],
            siblings=tuple(siblings)
        )

    @classmethod
    def verify(
        cls,
        proof: AssignmentProof,
        signed_root: SignedAssignmentRoot,
        public_key: Ed25519PublicKey,
        context: bytes,
        expected_centre: str,
        expected_paper: str
    ) -> bool:
        """Verify a centre's assignment against a signed root."""

        if not isinstance(proof, AssignmentProof):
            return False

        if not isinstance(signed_root, SignedAssignmentRoot):
            return False

        if not isinstance(context, bytes) or not context:
            return False

        if proof.centre_id != expected_centre:
            return False

        if proof.paper_id != expected_paper:
            return False

        valid_centres = {
            f"C{i:03d}" for i in range(1, 501)
        }

        valid_papers = {
            f"P{i:04d}" for i in range(1, 501)
        }

        if proof.centre_id not in valid_centres:
            return False

        if proof.paper_id not in valid_papers:
            return False

        if not isinstance(proof.salt, bytes):
            return False

        if len(proof.salt) != 32:
            return False

        if len(proof.siblings) != cls.PROOF_DEPTH:
            return False

        if any(
            not isinstance(node, bytes) or len(node) != 32
            for node in proof.siblings
        ):
            return False

        if not isinstance(signed_root.root, bytes):
            return False

        if len(signed_root.root) != 32:
            return False

        try:
            public_key.verify(
                signed_root.signature,
                cls._root_message(
                    context,
                    signed_root.root
                )
            )

        except (InvalidSignature, TypeError, ValueError):
            return False

        current = cls._leaf(
            context,
            proof.centre_id,
            proof.paper_id,
            proof.salt
        )

        index = int(proof.centre_id[1:]) - 1

        for sibling in proof.siblings:

            if index % 2 == 0:
                current = cls._parent(
                    current, sibling
                )
            else:
                current = cls._parent(
                    sibling, current
                )

            index //= 2

        return secrets.compare_digest(
            current,
            signed_root.root
        )

    def get_status(self) -> dict:

        return {
            "protocol": "PHANTOM",
            "module": "VERIFIABLE_ASSIGNMENT",
            "algorithm": "SHA-256",
            "signature_algorithm": "Ed25519",
            "committed_centres": len(self._mapping),
            "merkle_root": self._signed_root.root.hex(),
            "tree_depth": len(self._levels) - 1,
            "status": "SIGNED"
        }
