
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
