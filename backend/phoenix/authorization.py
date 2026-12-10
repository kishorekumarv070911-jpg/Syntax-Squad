
from dataclasses import asdict

from backend.generation.paper_dna import digest

from backend.generation.signed_dna import (
    canonical_bytes
)

from backend.phoenix.recovery import (
    validate_active
)


def collection_hash(papers):

    records = [
        asdict(paper)
        for paper in sorted(
            papers,
            key=lambda p: p.paper_id
        )
    ]

    return digest(records)


def build_recovery_manifest(
    bank,
    bases,
    reserve,
    active_papers,
    proposed_papers,
    compromised_ids,
    exam_id
):

    if not isinstance(exam_id, str) or not exam_id:
        raise ValueError("Invalid exam ID")

    if isinstance(compromised_ids, str):
        raise ValueError("Expected question ID collection")

    active_papers = tuple(active_papers)
    proposed_papers = tuple(proposed_papers)

    compromised = set(compromised_ids)

    known_ids = {
        q.question_id for q in bank
    }

    if not compromised:
        raise ValueError("No compromised questions")

    if not compromised.issubset(known_ids):
        raise ValueError("Unknown question ID")

    # Validate both complete paper collections.

    validate_active(
        bank,
        bases,
        reserve,
        active_papers
    )

    validate_active(
        bank,
        bases,
        reserve,
        proposed_papers
    )

    active = {
        p.paper_id: p
        for p in active_papers
    }

    proposed = {
        p.paper_id: p
        for p in proposed_papers
    }

    if set(active) != set(proposed):
        raise ValueError("Paper identity mismatch")

    changes = []

    for pid in sorted(active):

        old = active[pid]
        new = proposed[pid]

        old_ids = {
            q.question_id
            for q in old.questions
        }

        new_ids = {
            q.question_id
            for q in new.questions
        }

        affected = bool(
            old_ids & compromised
        )

        if new_ids & compromised:
            raise ValueError(
                "Compromised question remains"
            )

        if old.base_id != new.base_id:
            raise ValueError(
                "Base family mismatch"
            )

        if affected:

            if new.version != old.version + 1:
                raise ValueError(
                    "Invalid recovery version"
                )

            changes.append({
                "paper_id": pid,
                "old_version": old.version,
                "new_version": new.version,
                "removed_count": len(
                    old_ids - new_ids
                ),
                "added_count": len(
                    new_ids - old_ids
                )
            })

        elif old != new:

            raise ValueError(
                "Unaffected paper was modified"
            )

    if not changes:
        raise ValueError(
            "No affected papers to recover"
        )

    return {
        "schema": "ghost-phoenix-approval-v1",
        "exam_id": exam_id,
        "active_hash": collection_hash(
            active_papers
        ),
        "proposed_hash": collection_hash(
            proposed_papers
        ),
        "compromised_question_ids": sorted(
            compromised
        ),
        "affected_count": len(changes),
        "changes": changes
    }


def verify_recovery_approval(
    bank,
    bases,
    reserve,
    active_papers,
    proposed_papers,
    compromised_ids,
    exam_id,
    signature,
    authority_public_key
):

    manifest = build_recovery_manifest(
        bank,
        bases,
        reserve,
        active_papers,
        proposed_papers,
        compromised_ids,
        exam_id
    )

    authority_public_key.verify(
        signature,
        canonical_bytes(manifest)
    )

    return {
        "status": "APPROVAL_VERIFIED",
        "manifest": manifest
    }
