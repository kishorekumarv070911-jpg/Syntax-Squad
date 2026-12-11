import pytest

from backend.forensics.case_registry import (
    ForensicCaseRegistry,
)


def test_create_case():
    registry = ForensicCaseRegistry()

    case = registry.create(["Q001", "Q002"])

    assert case.status == "PENDING_REVIEW"
    assert case.case_id.startswith("CASE-")
    assert case.reviewed_question_ids == ()
    assert registry.get_reviewed(case.case_id) is None


def test_valid_review():
    registry = ForensicCaseRegistry()

    case = registry.create(["Q001", "Q002"])

    reviewed = registry.review(
        case.case_id,
        ["Q001"],
        "synthetic-auditor"
    )

    assert reviewed.status == "REVIEWED"
    assert reviewed.reviewed_question_ids == ("Q001",)
    assert reviewed.reviewed_by == "synthetic-auditor"
    assert reviewed.reviewed_at is not None
    assert registry.get_reviewed(case.case_id) == reviewed


def test_unrelated_evidence_rejected():
    registry = ForensicCaseRegistry()
    case = registry.create(["Q001"])

    with pytest.raises(ValueError):
        registry.review(
            case.case_id,
            ["Q999"],
            "synthetic-auditor"
        )

    assert registry.get_reviewed(case.case_id) is None


def test_repeated_review_rejected():
    registry = ForensicCaseRegistry()
    case = registry.create(["Q001", "Q002"])

    registry.review(
        case.case_id,
        ["Q001"],
        "synthetic-auditor"
    )

    with pytest.raises(ValueError):
        registry.review(
            case.case_id,
            ["Q002"],
            "synthetic-auditor"
        )


def test_unknown_case_rejected():
    registry = ForensicCaseRegistry()

    with pytest.raises(KeyError):
        registry.review(
            "UNKNOWN-CASE",
            ["Q001"],
            "synthetic-auditor"
        )


def test_empty_evidence_rejected():
    registry = ForensicCaseRegistry()

    with pytest.raises(ValueError):
        registry.create([])


def test_missing_reviewer_rejected():
    registry = ForensicCaseRegistry()
    case = registry.create(["Q001"])

    with pytest.raises(ValueError):
        registry.review(case.case_id, ["Q001"], "")


def test_registry_capacity():
    registry = ForensicCaseRegistry(max_cases=1)

    registry.create(["Q001"])

    with pytest.raises(RuntimeError):
        registry.create(["Q002"])
