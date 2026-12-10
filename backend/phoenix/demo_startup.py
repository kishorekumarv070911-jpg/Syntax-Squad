"""Explicit synthetic Phoenix recovery demonstration."""

from collections import Counter

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey
)

from backend.generation.signed_dna import canonical_bytes

from backend.phoenix.recovery import propose_recovery

from backend.phoenix.authorization import (
    build_recovery_manifest
)


def prepare_demo_proposal(
    bank, bases, reserve, variants, exam_id
):

    active = tuple(variants)

    frequencies = Counter(
        q.question_id
        for paper in active
        for q in paper.questions
    )

    candidates = [
        q.question_id
        for q in reserve
        if frequencies[q.question_id] > 0
    ]

    if not candidates:
        raise ValueError("No synthetic recovery candidate")

    selected = min(
        candidates,
        key=lambda qid: (frequencies[qid], qid)
    )

    # Explicit synthetic fixture, not an AI accusation.
    compromised = [selected]

    proposal = propose_recovery(
        bank,
        bases,
        reserve,
        active,
        compromised
    )

    if proposal["status"] != "PENDING_AUTHORIZATION":
        raise ValueError("Recovery proposal unavailable")

    approval = {
        "bank": bank,
        "bases": bases,
        "reserve": reserve,
        "active_papers": active,
        "proposed_papers": proposal["proposed_papers"],
        "compromised_ids": compromised,
        "exam_id": exam_id
    }

    manifest = build_recovery_manifest(**approval)

    # Synthetic authority for this opt-in demonstration.
    authority_key = Ed25519PrivateKey.generate()

    signature = authority_key.sign(
        canonical_bytes(manifest)
    )

    return {
        "approval": approval,
        "signature": signature,
        "authority_public_key": authority_key.public_key(),
        "papers": proposal["proposed_papers"],
        "affected_count": manifest["affected_count"]
    }
