
from collections import Counter
from math import exp, fsum, isfinite

from backend.generation.constants import TOPICS

ABILITIES = (-1, 0, 1)
MAX_SPREAD = 0.5
PAPER_COUNT = 500
TOLERANCE = 1e-12


def probability_correct(ability, difficulty):

    if not isfinite(ability):
        raise ValueError('Invalid ability')

    if not isfinite(difficulty) or not -2.5 <= difficulty <= 2.5:
        raise ValueError('Invalid difficulty')

    z = ability - difficulty

    if z >= 0:
        return 1 / (1 + exp(-z))

    e = exp(z)

    return e / (1 + e)


def expected_score(paper, ability):

    if len(paper.questions) != 90:
        raise ValueError('Invalid paper size')

    if any(q.marks != 1 for q in paper.questions):
        raise ValueError('Invalid question marks')

    return fsum(
        probability_correct(
            ability, q.difficulty
        )
        for q in paper.questions
    )


def evaluate_fairness(papers):

    papers = list(papers)

    if len(papers) != PAPER_COUNT:
        raise ValueError('Expected exactly 500 papers')

    if {p.paper_id for p in papers} != {
        f'P{i:03d}'
        for i in range(1, PAPER_COUNT + 1)
    }:
        raise ValueError('Invalid paper IDs')

    expected_topics = {
        f'T{i:02d}': 9
        for i in range(1, len(TOPICS) + 1)
    }

    seen = set()
    scores = {}

    for paper in papers:

        items = paper.questions

        sig = frozenset(
            q.question_id for q in items
        )

        if len(items) != 90 or len(sig) != 90:
            raise ValueError(
                'Invalid or duplicate questions'
            )

        if sig in seen:
            raise ValueError(
                'Duplicate paper combination'
            )

        seen.add(sig)

        if Counter(
            q.topic_id for q in items
        ) != expected_topics:
            raise ValueError('Invalid topic quota')

        if max(
            Counter(
                q.setter_id for q in items
            ).values()
        ) > 6:
            raise ValueError('Setter limit exceeded')

        scores[paper.paper_id] = {
            str(a): expected_score(paper, a)
            for a in ABILITIES
        }

    levels = []

    for a in ABILITIES:

        values = [
            s[str(a)] for s in scores.values()
        ]

        low = min(values)
        high = max(values)

        spread = high - low

        levels.append({
            'ability': a,
            'min_score': low,
            'max_score': high,
            'mean_score': fsum(values) / len(values),
            'spread': spread,
            'passed': spread <= MAX_SPREAD + TOLERANCE,
        })

    return {
        'paper_count': len(papers),
        'threshold': MAX_SPREAD,
        'passed': all(
            level['passed'] for level in levels
        ),
        'levels': levels,
        'per_paper': scores,
    }


def validate_fairness(papers):

    report = evaluate_fairness(papers)

    if not report['passed']:
        raise ValueError(
            'IRT fairness threshold exceeded'
        )

    return report


if __name__ == '__main__':

    from backend.generation.question_bank import generate_question_bank
    from backend.generation.base_papers import generate_base_papers
    from backend.generation.variants import generate_variants

    bank = generate_question_bank()

    bases, reserve = generate_base_papers(bank)

    papers = generate_variants(
        bank, bases, reserve
    )

    report = validate_fairness(papers)

    print('IRT FAIRNESS ENGINE | SYNTHETIC DATA ONLY')

    print('Papers:', report['paper_count'])

    for level in report['levels']:

        print(
            f"Ability {level['ability']:+d}: "
            f"min={level['min_score']:.6f}, "
            f"max={level['max_score']:.6f}, "
            f"spread={level['spread']:.9f}"
        )

    print('Threshold:', report['threshold'])

    print('Validation: PASSED')
