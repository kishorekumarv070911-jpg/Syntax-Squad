
from backend.generation.signed_dna import (
    verify_signed_dna
)

from backend.generation.integration import (
    external_paper_id
)


def build_forensic_snapshot(
    signed_registry,
    exam_id,
    authority_public_key
):

    if signed_registry["exam_id"] != exam_id:
        raise ValueError("Exam identity mismatch")

    records = signed_registry["papers"]

    expected_ids = {
        f"P{i:03d}"
        for i in range(1, 501)
    }

    if (
        signed_registry["paper_count"] != 500
        or set(records) != expected_ids
    ):
        raise ValueError(
            "Expected 500 distinct paper records"
        )

    forensic_papers = []
    versions = {}

    for pid, signed in sorted(records.items()):

        record = verify_signed_dna(
            signed,
            exam_id,
            authority_public_key
        )

        if record["paper_id"] != pid:
            raise ValueError(
                "Paper identity mismatch"
            )

        ids = record["question_ids"]

        if len(ids) != 90 or len(set(ids)) != 90:
            raise ValueError(
                "Invalid question collection"
            )

        version = record["version"]

        if type(version) is not int or version < 1:
            raise ValueError(
                "Invalid paper version"
            )

        external_id = external_paper_id(pid)

        forensic_papers.append({
            "paper_id": external_id,
            "question_ids": list(ids),
            "base_family_id": record["base_id"]
        })

        versions[external_id] = version

    return {
        "exam_id": exam_id,
        "paper_count": len(forensic_papers),
        "papers": forensic_papers,
        "paper_versions": versions
    }
