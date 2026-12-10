
from collections import defaultdict
from hashlib import sha256
import json


def digest(value):

    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True
    )

    return sha256(
        payload.encode('utf-8')
    ).hexdigest()


def paper_dna(paper):

    if paper.paper_id not in {
        f'P{i:03d}' for i in range(1, 501)
    }:
        raise ValueError('Invalid paper ID')

    if paper.base_id not in {
        f'B{i:02d}' for i in range(1, 16)
    }:
        raise ValueError('Invalid base family')

    if type(paper.version) is not int or paper.version < 1:
        raise ValueError('Invalid paper version')

    ids = [
        q.question_id
        for q in paper.questions
    ]

    if len(ids) != 90 or len(set(ids)) != 90:
        raise ValueError(
            'Expected 90 unique question IDs'
        )

    combination = digest(sorted(ids))

    sequence = digest(ids)

    identity = {
        'schema': 'ghost-paper-dna-v1',
        'paper_id': paper.paper_id,
        'base_id': paper.base_id,
        'version': paper.version,
        'combination_hash': combination,
        'sequence_hash': sequence,
    }

    return {
        **identity,
        'dna_hash': digest(identity),
        'question_ids': ids,
    }


def build_registry(papers):

    papers = list(papers)

    if (
        len(papers) != 500
        or len({p.paper_id for p in papers}) != 500
    ):
        raise ValueError(
            'Expected 500 distinct paper IDs'
        )

    records = {}

    index = defaultdict(list)

    combinations = set()

    for p in sorted(
        papers,
        key=lambda p: p.paper_id
    ):

        record = paper_dna(p)

        if record['combination_hash'] in combinations:
            raise ValueError(
                'Duplicate paper combination'
            )

        combinations.add(
            record['combination_hash']
        )

        records[p.paper_id] = record

        for qid in record['question_ids']:

            index[qid].append(p.paper_id)

    return {
        'paper_count': len(records),
        'papers': records,
        'question_index': dict(
            sorted(index.items())
        ),
    }
