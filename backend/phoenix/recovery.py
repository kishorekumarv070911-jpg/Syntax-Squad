
from collections import Counter, defaultdict
from dataclasses import replace
from random import Random

from backend.generation.base_papers import (
    validate_base_paper,
)

from backend.generation.variants import (
    signature,
    validate_variants,
)

from backend.fairness.irt import validate_fairness

from backend.generation.paper_dna import build_registry


def validate_active(bank, bases, reserve, papers):

    if any(
        type(p.version) is not int or p.version < 1
        for p in papers
    ):
        raise ValueError('Invalid active paper version')

    # Reuse structural validation without modifying
    # the actual paper versions.

    validate_variants(
        bank,
        bases,
        reserve,
        [
            replace(p, version=1)
            for p in papers
        ]
    )

    return validate_fairness(papers)


def propose_recovery(
    bank,
    bases,
    reserve,
    papers,
    compromised_ids,
    seed=2028
):

    papers = tuple(papers)

    if isinstance(compromised_ids, str):
        raise ValueError(
            'Provide a collection of question IDs'
        )

    blocked = set(compromised_ids)

    if not blocked or not blocked <= {
        q.question_id for q in bank
    }:
        raise ValueError(
            'Invalid compromised question IDs'
        )

    validate_active(
        bank, bases, reserve, papers
    )

    rng = Random(seed)

    base_map = {
        p.paper_id: p for p in bases
    }

    groups = defaultdict(list)

    # Exclude every confirmed compromised question.

    for q in reserve:

        if q.question_id not in blocked:

            groups[
                q.topic_id, q.difficulty
            ].append(q)

    affected = [
        p for p in papers
        if signature(p) & blocked
    ]

    occupied = {
        signature(p) for p in papers
    }

    updates = {}
    changes = []

    for paper in affected:

        base = base_map[paper.base_id]

        original = {
            (q.topic_id, q.difficulty): q
            for q in base.questions
        }

        hits = [
            i for i, q in enumerate(
                paper.questions
            )
            if q.question_id in blocked
        ]

        swaps = len(
            signature(paper) - signature(base)
        )

        extra = sum(
            paper.questions[i].question_id
            in signature(base)
            for i in hits
        )

        restore_count = max(
            0, swaps + extra - 15
        )

        eligible = [
            i for i, q in enumerate(
                paper.questions
            )
            if i not in hits

            and q.question_id != original[
                q.topic_id, q.difficulty
            ].question_id

            and original[
                q.topic_id, q.difficulty
            ].question_id not in blocked
        ]

        if len(eligible) < restore_count:

            raise ValueError(
                f'No valid recovery for {paper.paper_id}'
            )

        # Bounded search for a valid recovery.

        for _ in range(128):

            items = list(paper.questions)

            restored = rng.sample(
                eligible, restore_count
            )

            counts = Counter(
                q.setter_id for q in items
            )

            for i in hits + restored:
                counts[items[i].setter_id] -= 1

            # Restore safe base items if necessary.

            for i in restored:

                q = items[i]

                new = original[
                    q.topic_id, q.difficulty
                ]

                items[i] = new

                counts[new.setter_id] += 1

            if max(counts.values()) > 6:
                continue

            order = hits.copy()

            rng.shuffle(order)

            # Replace all compromised questions.

            for i in order:

                q = items[i]

                candidates = [
                    x for x in groups[
                        q.topic_id,
                        q.difficulty
                    ]
                    if counts[x.setter_id] < 6
                ]

                if not candidates:
                    break

                rng.shuffle(candidates)

                new = min(
                    candidates,
                    key=lambda x: counts[x.setter_id]
                )

                items[i] = new

                counts[new.setter_id] += 1

            else:

                candidate = replace(
                    paper,
                    questions=tuple(items),
                    version=paper.version + 1
                )

                sig = signature(candidate)

                if sig in occupied or sig & blocked:
                    continue

                if not 12 <= len(
                    sig - signature(base)
                ) <= 15:
                    continue

                validate_base_paper(candidate)

                updates[paper.paper_id] = candidate

                occupied.add(sig)

                changes.append({
                    'paper_id': paper.paper_id,
                    'old_version': paper.version,
                    'new_version': candidate.version,
                    'replaced_count': len(hits),
                    'restored_count': len(restored),
                })

                break

        else:

            raise ValueError(
                f'No valid recovery for {paper.paper_id}'
            )

    # Construct a separate proposed collection.

    proposed = tuple(
        updates.get(p.paper_id, p)
        for p in papers
    )

    if any(
        signature(p) & blocked
        for p in proposed
    ):
        raise ValueError(
            'Compromised question remains'
        )

    # Revalidate all 500 papers.

    fairness = validate_active(
        bank,
        bases,
        reserve,
        proposed
    )

    registry = build_registry(proposed)

    return {
        'status': (
            'PENDING_AUTHORIZATION'
            if changes else 'NO_CHANGES'
        ),
        'affected_count': len(changes),
        'changes': changes,
        'proposed_papers': proposed,
        'fairness': fairness,
        'registry': registry,
    }
