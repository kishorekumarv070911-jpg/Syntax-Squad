
import json

from backend.fairness.irt import validate_fairness


def external_paper_id(paper_id):

    if paper_id not in {
        f'P{i:03d}' for i in range(1, 501)
    }:
        raise ValueError('Invalid internal paper ID')

    return f'P{int(paper_id[1:]):04d}'


def serialize_paper(paper):

    payload = {
        'paper_id': external_paper_id(paper.paper_id),
        'version': paper.version,
        'questions': [
            {
                'number': number,
                'text': q.text,
                'options': list(q.options),
                'marks': q.marks
            }
            for number, q in enumerate(
                paper.questions, 1
            )
        ]
    }

    return json.dumps(
        payload,
        ensure_ascii=False,
        separators=(',', ':'),
        allow_nan=False
    ).encode('utf-8')


def prepare_initial_batch(
    *,
    papers,
    context,
    release_engine,
    master_secret,
    epoch_key,
    vault,
    blackout
):

    papers = tuple(papers)

    if not isinstance(context, bytes) or not context:
        raise ValueError('Invalid exam context')

    for secret in (master_secret, epoch_key):

        if not isinstance(secret, bytes) or len(secret) != 32:
            raise ValueError(
                'Expected a 32-byte setup secret'
            )

    if any(
        type(p.version) is not int
        or p.version != 1
        for p in papers
    ):
        raise ValueError(
            'Only initial paper version supported'
        )

    validate_fairness(papers)

    packages = {}
    wrapped_keys = {}

    for paper in papers:

        pid = external_paper_id(
            paper.paper_id
        )

        paper_key = vault.generate_key()

        package = blackout.prepare_package(
            serialize_paper(paper),
            pid,
            1,
            context,
            paper_key
        )

        wrapped = release_engine.seal_for_setup(
            paper_key,
            master_secret,
            epoch_key
        )

        if (
            package.paper_id != pid
            or package.version != 1
            or not package.ciphertext
            or not isinstance(wrapped, bytes)
            or not wrapped
        ):
            raise ValueError(
                'Invalid security package'
            )

        packages[pid] = package

        wrapped_keys[pid] = wrapped

    return packages, wrapped_keys
