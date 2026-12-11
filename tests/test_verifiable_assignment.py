
import pytest
import secrets

from dataclasses import replace
from datetime import datetime, timedelta, timezone

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey
)

from backend.release.blind_assignment import (
    BlindAssignment
)

from backend.release.verifiable_assignment import (
    VerifiableAssignment
)


CONTEXT = b"MOCK-EXAM-001|version:1"


@pytest.fixture
def setup_verification():

    now = datetime.now(timezone.utc)

    assignment = BlindAssignment(
        now + timedelta(minutes=15)
    )

    assignment.generate([
        f"P{i:04d}" for i in range(1, 501)
    ])

    private_key = Ed25519PrivateKey.generate()

    verifier = VerifiableAssignment(
        assignment,
        CONTEXT,
        private_key
    )

    return verifier, private_key.public_key()


def verify(verifier, public_key, proof):

    return VerifiableAssignment.verify(
        proof,
        verifier.signed_root,
        public_key,
        CONTEXT,
        proof.centre_id,
        proof.paper_id
    )


def test_all_500_assignments_verified(setup_verification):

    verifier, public_key = setup_verification

    for i in range(1, 501):

        proof = verifier.proof_for(f"C{i:03d}")

        assert verify(
            verifier, public_key, proof
        )


def test_modified_paper_rejected(setup_verification):

    verifier, public_key = setup_verification

    proof = verifier.proof_for("C001")

    wrong_paper = (
        "P0002" if proof.paper_id == "P0001"
        else "P0001"
    )

    tampered = replace(
        proof,
        paper_id=wrong_paper
    )

    assert not verify(
        verifier, public_key, tampered
    )


def test_tampered_proof_rejected(setup_verification):

    verifier, public_key = setup_verification

    proof = verifier.proof_for("C001")

    siblings = list(proof.siblings)
    siblings[0] = secrets.token_bytes(32)

    tampered = replace(
        proof,
        siblings=tuple(siblings)
    )

    assert not verify(
        verifier, public_key, tampered
    )


def test_wrong_salt_rejected(setup_verification):

    verifier, public_key = setup_verification

    proof = verifier.proof_for("C001")

    tampered = replace(
        proof,
        salt=secrets.token_bytes(32)
    )

    assert not verify(
        verifier, public_key, tampered
    )


def test_cross_centre_proof_rejected(setup_verification):

    verifier, public_key = setup_verification

    proof = verifier.proof_for("C001")

    assert not VerifiableAssignment.verify(
        proof,
        verifier.signed_root,
        public_key,
        CONTEXT,
        "C002",
        proof.paper_id
    )


def test_wrong_exam_context_rejected(setup_verification):

    verifier, public_key = setup_verification

    proof = verifier.proof_for("C001")

    assert not VerifiableAssignment.verify(
        proof,
        verifier.signed_root,
        public_key,
        b"MOCK-EXAM-002",
        proof.centre_id,
        proof.paper_id
    )


def test_invalid_signature_rejected(setup_verification):

    verifier, public_key = setup_verification

    proof = verifier.proof_for("C001")

    invalid_root = replace(
        verifier.signed_root,
        signature=secrets.token_bytes(64)
    )

    assert not VerifiableAssignment.verify(
        proof,
        invalid_root,
        public_key,
        CONTEXT,
        proof.centre_id,
        proof.paper_id
    )


def test_wrong_signing_key_rejected(setup_verification):

    verifier, public_key = setup_verification

    wrong_key = (
        Ed25519PrivateKey.generate().public_key()
    )

    proof = verifier.proof_for("C001")

    assert not verify(
        verifier, wrong_key, proof
    )


def test_unfinalized_assignment_rejected():

    assignment = BlindAssignment(
        datetime.now(timezone.utc)
        + timedelta(minutes=15)
    )

    with pytest.raises(PermissionError):

        VerifiableAssignment(
            assignment,
            CONTEXT,
            Ed25519PrivateKey.generate()
        )


def test_modified_root_rejected(setup_verification):

    verifier, public_key = setup_verification

    proof = verifier.proof_for("C001")

    modified_root = replace(
        verifier.signed_root,
        root=secrets.token_bytes(32)
    )

    assert not VerifiableAssignment.verify(
        proof,
        modified_root,
        public_key,
        CONTEXT,
        proof.centre_id,
        proof.paper_id
    )
