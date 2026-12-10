
from collections import Counter
from dataclasses import replace

import pytest

from backend.generation.constants import DIFFICULTIES

from backend.generation.question_bank import (
    generate_question_bank,
    validate_question_bank,
    make_item,
)


@pytest.fixture(scope='module')
def bank():
    return generate_question_bank()


def test_total_and_unique_ids(bank):

    assert len(bank) == 3000

    assert len({
        q.question_id for q in bank
    }) == 3000

    assert len({
        q.text for q in bank
    }) == 3000


def test_topic_counts(bank):

    assert Counter(q.topic_id for q in bank) == {
        f'T{i:02d}': 300
        for i in range(1, 11)
    }


def test_setter_counts(bank):

    assert Counter(q.setter_id for q in bank) == {
        f'S{i:02d}': 75
        for i in range(1, 41)
    }


def test_difficulty_groups(bank):

    counts = Counter(
        (q.topic_id, q.difficulty)
        for q in bank
    )

    assert len(counts) == 90

    assert all(
        33 <= count <= 34
        for count in counts.values()
    )

    assert {
        q.difficulty for q in bank
    } == set(DIFFICULTIES)

    assert all(
        -2.5 <= q.difficulty <= 2.5
        for q in bank
    )


def test_options_answers_and_marks(bank):

    for g, q in enumerate(bank):

        _, answer = make_item(
            g // 300,
            g % 300 + 1
        )

        assert q.marks == 1

        assert len(q.options) == len(
            set(q.options)
        ) == 4

        assert 0 <= q.correct_option < 4

        assert (
            q.options[q.correct_option]
            == str(answer)
        )


def test_reproducibility(bank):

    assert bank == generate_question_bank()


def test_reject_invalid_bank(bank):

    with pytest.raises(ValueError):
        validate_question_bank(bank[:-1])

    with pytest.raises(ValueError):
        validate_question_bank([
            replace(bank[0], difficulty=9.0),
            *bank[1:]
        ])

    with pytest.raises(ValueError):
        validate_question_bank([
            bank[1],
            *bank[1:]
        ])



from backend.generation.base_papers import (
    generate_base_papers,
    validate_base_paper,
    validate_base_collection,
)


@pytest.fixture(scope='module')
def base_result(bank):
    return generate_base_papers(bank)


def test_base_partition(bank, base_result):

    papers, reserve = base_result

    assert len(papers) == 15
    assert len(reserve) == 1650

    base_ids = [
        q.question_id
        for p in papers
        for q in p.questions
    ]

    reserve_ids = {
        q.question_id for q in reserve
    }

    assert len(base_ids) == len(set(base_ids)) == 1350

    assert len(reserve_ids) == 1650

    assert set(base_ids).isdisjoint(reserve_ids)

    assert set(base_ids) | reserve_ids == {
        q.question_id for q in bank
    }


def test_base_constraints(base_result):

    papers, _ = base_result

    for paper in papers:

        validate_base_paper(paper)

        assert len(paper.questions) == 90

        assert set(
            Counter(
                q.topic_id for q in paper.questions
            ).values()
        ) == {9}

        assert max(
            Counter(
                q.setter_id for q in paper.questions
            ).values()
        ) <= 6

        assert all(
            q.marks == 1 for q in paper.questions
        )


def test_base_difficulty_profile(base_result):

    papers, _ = base_result

    for paper in papers:

        counts = Counter(
            (q.topic_id, q.difficulty)
            for q in paper.questions
        )

        assert len(counts) == 90

        assert set(counts.values()) == {1}


def test_base_reproducibility(bank, base_result):

    assert generate_base_papers(bank) == base_result


def test_invalid_base_rejected(base_result):

    papers, _ = base_result

    paper = papers[0]

    bad = replace(
        paper,
        questions=tuple(
            replace(q, setter_id='S01')
            for q in paper.questions
        )
    )

    with pytest.raises(
        ValueError,
        match='Setter limit'
    ):
        validate_base_paper(bad)


def test_invalid_partition_rejected(bank, base_result):

    papers, reserve = base_result

    bad_reserve = [
        papers[0].questions[0],
        *reserve[1:]
    ]

    with pytest.raises(
        ValueError,
        match='overlap'
    ):
        validate_base_collection(
            bank,
            papers,
            bad_reserve
        )

from backend.generation.variants import (
    generate_variants,
    validate_variants,
    signature,
)


@pytest.fixture(scope='module')
def variant_result(bank, base_result):

    bases, reserve = base_result

    papers = generate_variants(
        bank, bases, reserve
    )

    return bank, bases, reserve, papers


def test_variant_count_and_uniqueness(
    variant_result
):

    _, _, _, papers = variant_result

    assert len(papers) == 500

    assert len({
        signature(p) for p in papers
    }) == 500

    assert len({
        p.paper_id for p in papers
    }) == 500


def test_variant_constraints(variant_result):

    _, _, _, papers = variant_result

    for paper in papers:
        validate_base_paper(paper)


def test_variant_replacements(variant_result):

    _, bases, reserve, papers = variant_result

    base_map = {
        p.paper_id: signature(p)
        for p in bases
    }

    reserve_ids = {
        q.question_id for q in reserve
    }

    for paper in papers:

        added = (
            signature(paper)
            - base_map[paper.base_id]
        )

        removed = (
            base_map[paper.base_id]
            - signature(paper)
        )

        assert 12 <= len(added) == len(removed) <= 15

        assert added <= reserve_ids


def test_variant_family_distribution(
    variant_result
):

    _, _, _, papers = variant_result

    assert sorted(
        Counter(
            p.base_id for p in papers
        ).values()
    ) == [33] * 10 + [34] * 5


def test_duplicate_variant_rejected(
    variant_result
):

    bank, bases, reserve, papers = variant_result

    bad = [*papers]

    bad[15] = replace(
        papers[0],
        paper_id=papers[15].paper_id
    )

    with pytest.raises(
        ValueError,
        match='Duplicate paper'
    ):

        validate_variants(
            bank, bases, reserve, bad
        )


def test_variant_reproducibility(
    variant_result
):

    bank, bases, reserve, papers = variant_result

    assert generate_variants(
        bank, bases, reserve
    ) == papers

