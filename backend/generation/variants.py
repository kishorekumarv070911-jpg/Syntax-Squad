
from collections import Counter, defaultdict
from dataclasses import dataclass
from random import Random

from .base_papers import (
    BasePaper,
    MAX_PER_SETTER,
    validate_base_paper,
    validate_base_collection,
    generate_base_papers,
    generate_question_bank,
)

VARIANT_COUNT = 500


@dataclass(frozen=True)
class PaperVariant(BasePaper):
    base_id: str
    version: int = 1


def signature(paper):
    return frozenset(
        q.question_id for q in paper.questions
    )


def validate_variants(bank, bases, reserve, variants):

    validate_base_collection(bank, bases, reserve)

    if len(variants) != VARIANT_COUNT:
        raise ValueError('Incorrect variant count')

    if {p.paper_id for p in variants} != {
        f'P{i:03d}' for i in range(1, 501)
    }:
        raise ValueError('Invalid paper IDs')

    base_map = {
        p.paper_id: p for p in bases
    }

    reserve_map = {
        q.question_id: q for q in reserve
    }

    seen = set()
    families = Counter()

    for p in variants:

        validate_base_paper(p)

        if p.base_id not in base_map or p.version != 1:
            raise ValueError(
                'Invalid family or initial version'
            )

        families[p.base_id] += 1

        original = {
            q.question_id: q
            for q in base_map[p.base_id].questions
        }

        current = {
            q.question_id: q
            for q in p.questions
        }

        for qid, q in current.items():

            if original.get(
                qid, reserve_map.get(qid)
            ) != q:

                raise ValueError(
                    'Question not in base or reserve'
                )

        added = current.keys() - original.keys()

        if not 12 <= len(added) <= 15:
            raise ValueError(
                'Invalid replacement count'
            )

        sig = signature(p)

        if sig in seen:
            raise ValueError(
                'Duplicate paper combination'
            )

        seen.add(sig)

    if families != {
        f'B{i:02d}': 34 if i <= 5 else 33
        for i in range(1, 16)
    }:
        raise ValueError(
            'Incorrect family distribution'
        )


def generate_variants(
    bank, bases, reserve, seed=2027
):

    validate_base_collection(bank, bases, reserve)

    rng = Random(seed)

    groups = defaultdict(list)

    for q in reserve:
        groups[q.topic_id, q.difficulty].append(q)

    bases = sorted(
        bases, key=lambda p: p.paper_id
    )

    usage = Counter()
    history = defaultdict(list)
    seen = set()
    variants = []

    for i in range(VARIANT_COUNT):

        base = bases[i % len(bases)]

        best = None
        best_score = None

        # Compare eight candidate variants
        for _ in range(8):

            items = list(base.questions)

            counts = Counter(
                q.setter_id for q in items
            )

            positions = rng.sample(
                range(90), 12 + i % 4
            )

            added = []

            for pos in positions:

                old = items[pos]

                counts[old.setter_id] -= 1

                candidates = [
                    q for q in groups[
                        old.topic_id,
                        old.difficulty
                    ]
                    if counts[q.setter_id]
                    < MAX_PER_SETTER
                ]

                if not candidates:
                    break

                rng.shuffle(candidates)

                new = min(
                    candidates,
                    key=lambda q: (
                        usage[q.question_id],
                        counts[q.setter_id]
                    )
                )

                items[pos] = new

                counts[new.setter_id] += 1

                added.append(new.question_id)

            else:

                rng.shuffle(items)

                candidate = PaperVariant(
                    f'P{i+1:03d}',
                    tuple(items),
                    base.paper_id
                )

                sig = signature(candidate)

                if sig in seen:
                    continue

                overlap = max(
                    (
                        len(sig & s)
                        for s in history[
                            base.paper_id
                        ]
                    ),
                    default=0
                )

                score = (
                    overlap,
                    sum(
                        usage[qid]
                        for qid in added
                    )
                )

                if (
                    best_score is None
                    or score < best_score
                ):

                    best = (
                        candidate, sig, added
                    )

                    best_score = score

        if best is None:
            raise ValueError(
                f'Cannot generate valid P{i+1:03d}'
            )

        paper, sig, added = best

        variants.append(paper)

        seen.add(sig)

        history[base.paper_id].append(sig)

        usage.update(added)

    validate_variants(
        bank, bases, reserve, variants
    )

    return variants


if __name__ == '__main__':

    bank = generate_question_bank()

    bases, reserve = generate_base_papers(bank)

    papers = generate_variants(
        bank, bases, reserve
    )

    print('QUANTUM PAPER | SYNTHETIC VARIANTS')

    print('Variants:', len(papers))

    print(
        'Unique combinations:',
        len({signature(p) for p in papers})
    )

    print(
        'Maximum setter contribution:',
        max(
            max(
                Counter(
                    q.setter_id
                    for q in p.questions
                ).values()
            )
            for p in papers
        )
    )

    print(
        'Family sizes:',
        sorted(
            Counter(
                p.base_id for p in papers
            ).values()
        )
    )

    print('Validation: PASSED')
