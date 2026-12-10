
from collections import Counter, defaultdict
from dataclasses import dataclass
from random import Random

from .constants import TOPICS, DIFFICULTIES
from .schemas import Question
from .question_bank import (
    generate_question_bank,
    validate_question_bank,
)

BASE_COUNT = 15
PAPER_SIZE = 90
MAX_PER_SETTER = 6
RESERVE_SIZE = 1650

EXPECTED_PROFILE = Counter({
    (f'T{t:02d}', b): 1
    for t in range(1, len(TOPICS) + 1)
    for b in DIFFICULTIES
})


@dataclass(frozen=True)
class BasePaper:
    paper_id: str
    questions: tuple[Question, ...]


def validate_base_paper(paper: BasePaper) -> None:

    items = paper.questions

    if len(items) != PAPER_SIZE:
        raise ValueError('Incorrect paper size')

    if len({q.question_id for q in items}) != PAPER_SIZE:
        raise ValueError('Duplicate question in paper')

    if Counter(
        (q.topic_id, q.difficulty) for q in items
    ) != EXPECTED_PROFILE:
        raise ValueError('Invalid topic or difficulty profile')

    if max(
        Counter(q.setter_id for q in items).values()
    ) > MAX_PER_SETTER:
        raise ValueError('Setter limit exceeded')

    if any(q.marks != 1 for q in items):
        raise ValueError('Invalid question marks')


def validate_base_collection(bank, papers, reserve) -> None:

    if len(papers) != BASE_COUNT or len(reserve) != RESERVE_SIZE:
        raise ValueError('Incorrect base or reserve count')

    if {p.paper_id for p in papers} != {
        f'B{i:02d}' for i in range(1, BASE_COUNT + 1)
    }:
        raise ValueError('Invalid base paper IDs')

    for paper in papers:
        validate_base_paper(paper)

    combined = [
        q for p in papers for q in p.questions
    ] + list(reserve)

    ids = [q.question_id for q in combined]

    if len(ids) != len(set(ids)):
        raise ValueError('Base or reserve overlap')

    if {
        q.question_id: q for q in combined
    } != {
        q.question_id: q for q in bank
    }:
        raise ValueError('Bank partition mismatch')


def generate_base_papers(bank, seed=2026):

    validate_question_bank(bank)

    rng = Random(seed)
    groups = defaultdict(list)

    for q in bank:
        groups[q.topic_id, q.difficulty].append(q)

    papers = []

    for i in range(1, BASE_COUNT + 1):

        selected = []
        setter_counts = Counter()

        slots = list(EXPECTED_PROFILE)
        rng.shuffle(slots)

        for slot in slots:

            candidates = [
                q for q in groups[slot]
                if setter_counts[q.setter_id] < MAX_PER_SETTER
            ]

            if not candidates:
                raise ValueError(
                    f'No eligible question for B{i:02d}: {slot}'
                )

            least = min(
                setter_counts[q.setter_id]
                for q in candidates
            )

            chosen = rng.choice([
                q for q in candidates
                if setter_counts[q.setter_id] == least
            ])

            groups[slot].remove(chosen)

            selected.append(chosen)

            setter_counts[chosen.setter_id] += 1

        rng.shuffle(selected)

        papers.append(
            BasePaper(
                f'B{i:02d}',
                tuple(selected)
            )
        )

    reserve = sorted(
        (q for group in groups.values() for q in group),
        key=lambda q: q.question_id
    )

    validate_base_collection(bank, papers, reserve)

    return papers, reserve


if __name__ == '__main__':

    bank = generate_question_bank()
    papers, reserve = generate_base_papers(bank)

    print('QUANTUM PAPER | BASE GENERATION')

    print('Base papers:', len(papers))

    print(
        'Questions per paper:',
        len(papers[0].questions)
    )

    print(
        'Unique base questions:',
        len({
            q.question_id
            for p in papers
            for q in p.questions
        })
    )

    print('Reserve questions:', len(reserve))

    print(
        'Maximum setter contribution:',
        max(
            max(
                Counter(
                    q.setter_id for q in p.questions
                ).values()
            )
            for p in papers
        )
    )

    print('Validation: PASSED')
