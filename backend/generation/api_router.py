
"""Aggregate generation dashboard interfaces."""

from collections import Counter

from fastapi import APIRouter, Depends, HTTPException

from backend.fairness.irt import expected_score


def build_generation_snapshot(
    bank,
    bases,
    reserve,
    papers,
    generation_seconds=None,
):
    """Calculate dashboard statistics from existing exam data."""

    bank = tuple(bank)
    bases = tuple(bases)
    reserve = tuple(reserve)
    papers = tuple(papers)

    if not bank or not bases or not papers:
        raise ValueError("Generation data is unavailable")

    topic_counts = Counter(q.topic_id for q in bank)
    setter_counts = Counter(q.setter_id for q in bank)

    bank_map = {q.question_id: q for q in bank}

    base_map = {
        b.paper_id: b for b in bases
    }

    base_questions = [
        q.question_id
        for b in bases
        for q in b.questions
    ]

    reserve_ids = {
        q.question_id for q in reserve
    }

    signatures = [
        frozenset(q.question_id for q in p.questions)
        for p in papers
    ]

    signature_counts = Counter(signatures)

    maximum_setter = 0
    valid_count = 0
    swap_counts = []

    topic_passed = True
    setter_passed = True
    size_passed = True
    swap_passed = True
    profile_passed = True
    marks_passed = True
    membership_passed = True

    for paper, signature in zip(papers, signatures):

        topics = Counter(
            q.topic_id for q in paper.questions
        )

        setters = Counter(
            q.setter_id for q in paper.questions
        )

        paper_max = max(setters.values(), default=0)

        maximum_setter = max(
            maximum_setter, paper_max
        )

        size_ok = (
            len(paper.questions) == 90
            and len(signature) == 90
        )

        topic_ok = (
            set(topics) == set(topic_counts)
            and len(topics) == 10
            and all(n == 9 for n in topics.values())
        )

        setter_ok = paper_max <= 6

        marks_ok = all(
            q.marks == 1 for q in paper.questions
        )

        membership_ok = all(
            bank_map.get(q.question_id) == q
            for q in paper.questions
        )

        unique_ok = signature_counts[signature] == 1

        base = base_map.get(paper.base_id)

        swap_ok = False
        profile_ok = False

        if base is not None:

            original_ids = {
                q.question_id for q in base.questions
            }

            replacements = signature - original_ids

            swaps = len(replacements)
            swap_counts.append(swaps)

            swap_ok = (
                12 <= swaps <= 15
                and replacements <= reserve_ids
            )

            original_profile = Counter(
                (q.topic_id, q.difficulty)
                for q in base.questions
            )

            variant_profile = Counter(
                (q.topic_id, q.difficulty)
                for q in paper.questions
            )

            profile_ok = (
                original_profile == variant_profile
            )

        topic_passed &= topic_ok
        setter_passed &= setter_ok
        size_passed &= size_ok
        swap_passed &= swap_ok
        profile_passed &= profile_ok
        marks_passed &= marks_ok
        membership_passed &= membership_ok

        if all([
            size_ok,
            topic_ok,
            setter_ok,
            marks_ok,
            membership_ok,
            unique_ok,
            swap_ok,
            profile_ok,
        ]):
            valid_count += 1

    fairness_levels = []

    for ability in (-1, 0, 1):

        scores = [
            expected_score(paper, ability)
            for paper in papers
        ]

        minimum = min(scores)
        maximum = max(scores)
        spread = maximum - minimum

        fairness_levels.append({
            "ability": ability,
            "minimum_score": round(minimum, 6),
            "maximum_score": round(maximum, 6),
            "mean_score": round(
                sum(scores) / len(scores), 6
            ),
            "spread": round(spread, 6),
            "passed": spread <= 0.5,
        })

    fairness_passed = all(
        item["passed"] for item in fairness_levels
    )

    checks = {
        "question_count": len(bank) == 3000,
        "unique_question_ids": len(bank_map) == 3000,

        "bank_topic_distribution": (
            len(topic_counts) == 10
            and all(
                n == 300
                for n in topic_counts.values()
            )
        ),

        "bank_setter_distribution": (
            len(setter_counts) == 40
            and all(
                n == 75
                for n in setter_counts.values()
            )
        ),

        "base_paper_count": (
            len(bases) == 15
            and len(base_map) == 15
        ),

        "base_paper_size": all(
            len(b.questions) == 90 for b in bases
        ),

        "base_papers_disjoint": (
            len(base_questions) == 1350
            and len(set(base_questions)) == 1350
        ),

        "reserve_count": (
            len(reserve) == 1650
            and len(reserve_ids) == 1650
        ),

        "bank_partition": (
            not set(base_questions) & reserve_ids
            and set(base_questions) | reserve_ids
            == set(bank_map)
        ),

        "paper_count": len(papers) == 500,

        "unique_paper_ids": (
            len({p.paper_id for p in papers}) == 500
        ),

        "unique_papers": (
            len(signature_counts) == 500
        ),

        "questions_per_paper": size_passed,
        "topic_quota": topic_passed,
        "setter_quota": setter_passed,
        "replacement_constraint": swap_passed,
        "difficulty_profile": profile_passed,
        "marks_constraint": marks_passed,
        "question_membership": membership_passed,

        "difficulty_range": all(
            -2.5 <= q.difficulty <= 2.5
            for q in bank
        ),

        "irt_fairness": fairness_passed,
    }

    passed = all(checks.values())

    return {
        "status": {
            "status": (
                "COMPLETED" if passed else "FAILED"
            ),
            "total_questions": len(bank),
            "total_base_papers": len(bases),
            "total_variants": len(papers),
            "validation_passed": passed,
            "generation_time_seconds": (
                generation_seconds
            ),
        },

        "statistics": {
            "total_questions": len(bank),
            "total_topics": len(topic_counts),
            "total_setters": len(setter_counts),
            "topic_distribution": dict(topic_counts),
            "setter_distribution": dict(setter_counts),
            "base_papers": len(bases),
            "base_questions": len(base_questions),
            "reserve_questions": len(reserve),
            "total_variants": len(papers),
            "unique_variants": len(signature_counts),
            "minimum_difficulty": min(
                q.difficulty for q in bank
            ),
            "maximum_difficulty": max(
                q.difficulty for q in bank
            ),
            "generation_time_seconds": (
                generation_seconds
            ),
        },

        "fairness": {
            "model": "1PL IRT",
            "paper_count": len(papers),
            "threshold": 0.5,
            "passed": fairness_passed,
            "maximum_spread": max(
                item["spread"]
                for item in fairness_levels
            ),
            "levels": fairness_levels,
        },

        "validation": {
            "passed": passed,
            "total_papers": len(papers),
            "valid_papers": valid_count,
            "invalid_papers": (
                len(papers) - valid_count
            ),
            "maximum_setter_contribution": (
                maximum_setter
            ),
            "minimum_swaps": (
                min(swap_counts)
                if swap_counts else None
            ),
            "maximum_swaps": (
                max(swap_counts)
                if swap_counts else None
            ),
            "checks": checks,
        },
    }


def create_generation_router(
    snapshot_provider,
    authorize,
):
    """Create protected read-only dashboard endpoints."""

    if not callable(snapshot_provider):
        raise ValueError("Snapshot provider required")

    if not callable(authorize):
        raise ValueError("Authorization dependency required")

    router = APIRouter(
        prefix="/api/v1",
        tags=["Generation"],
        dependencies=[Depends(authorize)],
    )

    def get_snapshot():
        snapshot = snapshot_provider()

        if snapshot is None:
            raise HTTPException(
                status_code=503,
                detail="Generation results unavailable",
            )

        return snapshot

    @router.get("/generation/status")
    def generation_status():
        return get_snapshot()["status"]

    @router.get("/generation/statistics")
    def generation_statistics():
        return get_snapshot()["statistics"]

    @router.get("/fairness/report")
    def fairness_report():
        return get_snapshot()["fairness"]

    @router.get("/papers/validation")
    def paper_validation():
        return get_snapshot()["validation"]

    return router
