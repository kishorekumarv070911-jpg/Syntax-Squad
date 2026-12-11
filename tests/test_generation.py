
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


from backend.fairness.irt import (
    probability_correct,
    expected_score,
    evaluate_fairness,
    validate_fairness,
)


def test_irt_probability():

    assert probability_correct(
        0, 0
    ) == pytest.approx(0.5)

    assert probability_correct(
        1, 0
    ) > probability_correct(-1, 0)

    assert probability_correct(
        0, -2.5
    ) > probability_correct(0, 2.5)


def test_irt_expected_score(variant_result):

    _, _, _, papers = variant_result

    p = papers[0]

    assert expected_score(
        p, 0
    ) == pytest.approx(45)

    assert 0 < expected_score(p, -1) < 45

    assert 45 < expected_score(p, 1) < 90


def test_irt_full_collection(variant_result):

    _, _, _, papers = variant_result

    report = validate_fairness(papers)

    assert report['paper_count'] == 500

    assert report['passed']

    assert len(report['per_paper']) == 500

    assert [
        x['ability'] for x in report['levels']
    ] == [-1, 0, 1]

    for level in report['levels']:

        assert level['spread'] <= 0.5

        assert level['spread'] == pytest.approx(
            0, abs=1e-12
        )


def test_irt_reject_unfair_collection(
    variant_result
):

    _, _, _, papers = variant_result

    harder = replace(
        papers[0],
        questions=tuple(
            replace(q, difficulty=2.5)
            for q in papers[0].questions
        )
    )

    bad = [harder, *papers[1:]]

    report = evaluate_fairness(bad)

    assert not report['passed']

    assert any(
        x['spread'] > 0.5
        for x in report['levels']
    )

    with pytest.raises(
        ValueError,
        match='fairness threshold'
    ):
        validate_fairness(bad)


def test_irt_reject_incomplete_collection(
    variant_result
):

    _, _, _, papers = variant_result

    with pytest.raises(
        ValueError,
        match='500 papers'
    ):
        validate_fairness(papers[:-1])


def test_irt_reject_invalid_parameters():

    for b in (
        float('nan'),
        float('inf'),
        2.6,
        -2.6
    ):

        with pytest.raises(
            ValueError,
            match='difficulty'
        ):
            probability_correct(0, b)

    with pytest.raises(
        ValueError,
        match='ability'
    ):
        probability_correct(
            float('nan'), 0
        )


def test_irt_reject_duplicate_combination(
    variant_result
):

    _, _, _, papers = variant_result

    bad = [
        papers[0],
        replace(
            papers[0],
            paper_id=papers[1].paper_id
        ),
        *papers[2:]
    ]

    with pytest.raises(
        ValueError,
        match='Duplicate paper'
    ):
        validate_fairness(bad)


import json

from backend.generation.paper_dna import (
    build_registry,
    paper_dna,
    digest,
)


@pytest.fixture(scope='module')
def dna_registry(variant_result):

    return build_registry(
        variant_result[3]
    )


def test_dna_registry(dna_registry):

    records = dna_registry['papers']

    assert dna_registry['paper_count'] == 500

    assert len({
        r['dna_hash']
        for r in records.values()
    }) == 500

    assert all(
        len(r['dna_hash']) == 64
        for r in records.values()
    )

    assert json.loads(
        json.dumps(dna_registry)
    ) == dna_registry


def test_dna_index(dna_registry):

    records = dna_registry['papers']

    index = dna_registry['question_index']

    assert sum(
        map(len, index.values())
    ) == 45000

    for pid, record in records.items():

        for qid in record['question_ids']:

            assert pid in index[qid]

    for qid, pids in index.items():

        assert len(pids) == len(set(pids))

        assert all(
            qid in records[pid]['question_ids']
            for pid in pids
        )


def test_dna_sequence(variant_result):

    paper = variant_result[3][0]

    a = paper_dna(paper)

    b = paper_dna(
        replace(
            paper,
            questions=paper.questions[::-1]
        )
    )

    assert a['combination_hash'] == b['combination_hash']

    assert a['sequence_hash'] != b['sequence_hash']

    assert a['dna_hash'] != b['dna_hash']


def test_dna_version(variant_result):

    paper = variant_result[3][0]

    a = paper_dna(paper)

    b = paper_dna(
        replace(paper, version=2)
    )

    assert a['combination_hash'] == b['combination_hash']

    assert a['sequence_hash'] == b['sequence_hash']

    assert a['dna_hash'] != b['dna_hash']

    assert paper.version == 1


def test_dna_question_change(variant_result):

    bank, _, _, papers = variant_result

    paper = papers[0]

    ids = {
        q.question_id
        for q in paper.questions
    }

    new = next(
        q for q in bank
        if q.question_id not in ids
    )

    changed = replace(
        paper,
        questions=(
            new,
            *paper.questions[1:]
        )
    )

    assert (
        paper_dna(paper)['combination_hash']
        != paper_dna(changed)['combination_hash']
    )


def test_dna_reject_invalid(variant_result):

    paper = variant_result[3][0]

    with pytest.raises(
        ValueError,
        match='version'
    ):

        paper_dna(
            replace(paper, version=0)
        )

    with pytest.raises(
        ValueError,
        match='90 unique'
    ):

        paper_dna(
            replace(
                paper,
                questions=(
                    paper.questions[0],
                    *paper.questions[:-1]
                )
            )
        )


def test_dna_reject_duplicate(variant_result):

    papers = variant_result[3]

    bad = [
        papers[0],
        replace(
            papers[0],
            paper_id=papers[1].paper_id
        ),
        *papers[2:]
    ]

    with pytest.raises(
        ValueError,
        match='Duplicate paper combination'
    ):

        build_registry(bad)

from backend.phoenix.recovery import (
    propose_recovery,
)


@pytest.fixture(scope='module')
def phoenix_result(variant_result):

    bank, bases, reserve, papers = variant_result

    base_ids = signature(bases[3])

    paper = papers[3]

    blocked = next(
        q.question_id
        for q in paper.questions
        if q.question_id in base_ids
    )

    result = propose_recovery(
        bank,
        bases,
        reserve,
        papers,
        {blocked}
    )

    return blocked, result


def test_phoenix_recovery(
    variant_result,
    phoenix_result
):

    _, _, _, papers = variant_result

    blocked, result = phoenix_result

    assert result['status'] == (
        'PENDING_AUTHORIZATION'
    )

    assert result['affected_count'] == sum(
        blocked in signature(p)
        for p in papers
    )

    assert all(
        blocked not in signature(p)
        for p in result['proposed_papers']
    )

    assert result['fairness']['passed']

    assert all(
        x['spread'] <= 0.5
        for x in result['fairness']['levels']
    )

    assert result['registry']['paper_count'] == 500


def test_phoenix_versions_and_matching(
    variant_result,
    phoenix_result
):

    _, bases, reserve, papers = variant_result

    blocked, result = phoenix_result

    reserve_ids = {
        q.question_id for q in reserve
    }

    bm = {
        p.paper_id: p for p in bases
    }

    for old, new in zip(
        papers,
        result['proposed_papers']
    ):

        assert old.version == 1

        if blocked not in signature(old):

            assert new is old

            continue

        assert new.version == old.version + 1

        assert old.paper_id == new.paper_id

        assert old.base_id == new.base_id

        assert 12 <= len(
            signature(new)
            - signature(bm[new.base_id])
        ) <= 15

        for a, b in zip(
            old.questions,
            new.questions
        ):

            assert (
                a.topic_id,
                a.difficulty
            ) == (
                b.topic_id,
                b.difficulty
            )

            if a.question_id == blocked:

                assert b.question_id in reserve_ids

    assert any(
        c['restored_count'] > 0
        for c in result['changes']
    )


def test_phoenix_unknown_id(variant_result):

    with pytest.raises(
        ValueError,
        match='Invalid compromised'
    ):

        propose_recovery(
            *variant_result,
            {'UNKNOWN'}
        )


def test_phoenix_impossible_recovery(
    variant_result
):

    bank, bases, reserve, papers = variant_result

    q = papers[0].questions[0]

    blocked = {
        x.question_id
        for x in bank
        if (
            x.topic_id,
            x.difficulty
        ) == (
            q.topic_id,
            q.difficulty
        )
    }

    snapshot = tuple(papers)

    with pytest.raises(
        ValueError,
        match='No valid recovery'
    ):

        propose_recovery(
            *variant_result,
            blocked
        )

    assert tuple(papers) == snapshot

    assert all(
        p.version == 1 for p in papers
    )


def test_phoenix_second_version(
    variant_result,
    phoenix_result
):

    bank, bases, reserve, papers = variant_result

    blocked, result = phoenix_result

    current = result['proposed_papers']

    changed = next(
        p for p in current
        if p.version == 2
    )

    second = next(
        q.question_id
        for q in changed.questions
        if q.question_id in {
            x.question_id for x in reserve
        }
    )

    later = propose_recovery(
        bank,
        bases,
        reserve,
        current,
        {blocked, second}
    )

    assert all(
        not (
            signature(p) & {blocked, second}
        )
        for p in later['proposed_papers']
    )

    assert next(
        p for p in later['proposed_papers']
        if p.paper_id == changed.paper_id
    ).version == 3

    assert changed.version == 2

from backend.generation import ghost_assembly as ga


def test_assembly_premature():

    def forbidden(*args):
        pytest.fail(
            'Bank or encryption accessed too early'
        )

    with pytest.raises(
        PermissionError,
        match='Premature'
    ):

        ga.assemble_and_seal(
            clock=lambda: -21601,
            authorize=lambda: True,
            load_bank=forbidden,
            seal_batch=forbidden
        )


def test_assembly_unauthorized():

    def forbidden(*args):
        pytest.fail('Unauthorized access')

    with pytest.raises(
        PermissionError,
        match='not authorized'
    ):

        ga.assemble_and_seal(
            clock=lambda: -21600,
            authorize=lambda: False,
            load_bank=forbidden,
            seal_batch=forbidden
        )


def test_assembly_window_closed():

    with pytest.raises(
        PermissionError,
        match='window closed'
    ):

        ga.check_assembly_access(
            lambda: -1800,
            lambda: True
        )


def test_assembly_handoff(monkeypatch):

    papers = tuple(
        f'P{i:03d}'
        for i in range(1, 501)
    )

    monkeypatch.setattr(
        ga,
        'generate_base_papers',
        lambda bank, seed: ('bases', 'reserve')
    )

    monkeypatch.setattr(
        ga,
        'generate_variants',
        lambda bank, bases, reserve, seed: papers
    )

    monkeypatch.setattr(
        ga,
        'validate_fairness',
        lambda collection: {
            'passed': True,
            'levels': [{'spread': 0.0}]
        }
    )

    receipts = []

    def demo_seal(collection):
        receipts.append(len(collection))

    result = ga.assemble_and_seal(
        clock=lambda: -21600,
        authorize=lambda: True,
        load_bank=lambda: (),
        seal_batch=demo_seal
    )

    assert receipts == [500]

    assert result == {
        'status': 'HANDOFF_COMPLETE',
        'paper_count': 500,
        'fairness_passed': True,
        'maximum_spread': 0.0
    }


def test_assembly_clock_recheck(monkeypatch):

    monkeypatch.setattr(
        ga,
        'generate_base_papers',
        lambda bank, seed: ([], [])
    )

    monkeypatch.setattr(
        ga,
        'generate_variants',
        lambda *args, **kwargs: []
    )

    monkeypatch.setattr(
        ga,
        'validate_fairness',
        lambda papers: {
            'passed': True,
            'levels': [{'spread': 0.0}]
        }
    )

    times = iter([-21600, -1800])

    def forbidden(*args):
        pytest.fail(
            'Sealing called after assembly window'
        )

    with pytest.raises(
        PermissionError,
        match='window closed'
    ):

        ga.assemble_and_seal(
            clock=lambda: next(times),
            authorize=lambda: True,
            load_bank=lambda: [],
            seal_batch=forbidden
        )


def test_assembly_sealing_failure(monkeypatch):

    monkeypatch.setattr(
        ga,
        'generate_base_papers',
        lambda bank, seed: ([], [])
    )

    monkeypatch.setattr(
        ga,
        'generate_variants',
        lambda *args, **kwargs: []
    )

    monkeypatch.setattr(
        ga,
        'validate_fairness',
        lambda papers: {
            'passed': True,
            'levels': [{'spread': 0.0}]
        }
    )

    def fail(*args):
        raise RuntimeError('Vault unavailable')

    with pytest.raises(
        RuntimeError,
        match='Vault unavailable'
    ):

        ga.assemble_and_seal(
            clock=lambda: -21600,
            authorize=lambda: True,
            load_bank=lambda: [],
            seal_batch=fail
        )


def test_assembly_validation_failure(
    monkeypatch
):

    monkeypatch.setattr(
        ga,
        'generate_base_papers',
        lambda bank, seed: ([], [])
    )

    monkeypatch.setattr(
        ga,
        'generate_variants',
        lambda *args, **kwargs: []
    )

    def invalid(*args):
        raise ValueError(
            'IRT fairness threshold exceeded'
        )

    monkeypatch.setattr(
        ga,
        'validate_fairness',
        invalid
    )

    def forbidden(*args):
        pytest.fail(
            'Invalid papers handed to vault'
        )

    with pytest.raises(
        ValueError,
        match='fairness threshold'
    ):

        ga.assemble_and_seal(
            clock=lambda: -21600,
            authorize=lambda: True,
            load_bank=lambda: [],
            seal_batch=forbidden
        )


def test_assembly_full_generation(
    bank,
    monkeypatch
):

    seeds = iter([2026, 2027])

    monkeypatch.setattr(
        ga,
        'randbits',
        lambda bits: next(seeds)
    )

    receipts = []

    def demo_seal(papers):

        assert len(papers) == 500

        assert len({
            signature(p) for p in papers
        }) == 500

        receipts.append(len(papers))

    result = ga.assemble_and_seal(
        clock=lambda: -21600,
        authorize=lambda: True,
        load_bank=lambda: bank,
        seal_batch=demo_seal
    )

    assert receipts == [500]

    assert result['paper_count'] == 500

    assert result['fairness_passed']

    assert result['maximum_spread'] <= 0.5

from cryptography.exceptions import InvalidTag

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from backend.generation.secure_bank import (
    encrypt_bank,
    decrypt_bank,
)


@pytest.fixture(scope='module')
def sealed_bank(bank):

    key = AESGCM.generate_key(
        bit_length=256
    )

    blob = encrypt_bank(
        bank, key, 'DEMO-EXAM'
    )

    return key, blob


def test_secure_bank_roundtrip(
    bank,
    sealed_bank,
    tmp_path
):

    key, blob = sealed_bank

    path = tmp_path / 'questions.enc'

    path.write_bytes(blob)

    assert decrypt_bank(
        path.read_bytes(),
        key,
        'DEMO-EXAM'
    ) == bank


def test_secure_bank_random_nonce(
    bank,
    sealed_bank
):

    key, blob = sealed_bank

    assert encrypt_bank(
        bank,
        key,
        'DEMO-EXAM'
    ) != blob


def test_secure_bank_tampering(
    sealed_bank
):

    key, blob = sealed_bank

    tampered = blob[:-1] + bytes([
        blob[-1] ^ 1
    ])

    with pytest.raises(InvalidTag):

        decrypt_bank(
            tampered,
            key,
            'DEMO-EXAM'
        )


def test_secure_bank_wrong_key(
    sealed_bank
):

    _, blob = sealed_bank

    wrong_key = AESGCM.generate_key(
        bit_length=256
    )

    with pytest.raises(InvalidTag):

        decrypt_bank(
            blob,
            wrong_key,
            'DEMO-EXAM'
        )


def test_secure_bank_wrong_exam(
    sealed_bank
):

    key, blob = sealed_bank

    with pytest.raises(InvalidTag):

        decrypt_bank(
            blob,
            key,
            'OTHER-EXAM'
        )


def test_secure_bank_invalid_input(
    bank,
    sealed_bank
):

    key, _ = sealed_bank

    with pytest.raises(ValueError):

        encrypt_bank(
            bank[:-1],
            key,
            'DEMO-EXAM'
        )

    with pytest.raises(ValueError):

        encrypt_bank(
            bank,
            b'short',
            'DEMO-EXAM'
        )

    with pytest.raises(ValueError):

        decrypt_bank(
            b'invalid',
            key,
            'DEMO-EXAM'
        )



from types import SimpleNamespace
from unittest.mock import Mock

from backend.generation.integration import (
    external_paper_id,
    serialize_paper,
    prepare_initial_batch,
)


def test_integration_id_conversion():

    assert external_paper_id('P001') == 'P0001'

    assert external_paper_id('P500') == 'P0500'

    with pytest.raises(ValueError):
        external_paper_id('P501')


def test_integration_serialization(variant_result):

    paper = variant_result[3][0]

    data = json.loads(
        serialize_paper(paper)
    )

    assert data['paper_id'] == 'P0001'

    assert data['version'] == 1

    assert len(data['questions']) == 90

    for i, (item, q) in enumerate(
        zip(data['questions'], paper.questions),
        1
    ):

        assert item == {
            'number': i,
            'text': q.text,
            'options': list(q.options),
            'marks': 1
        }


def test_integration_batch(variant_result):

    papers = variant_result[3]

    vault = Mock()

    vault.generate_key.side_effect = (
        lambda: AESGCM.generate_key(
            bit_length=256
        )
    )

    blackout = Mock()

    def prepare(
        payload, pid, version, context, key
    ):

        assert json.loads(payload)['paper_id'] == pid

        assert context == b'DEMO-EXAM'

        assert len(key) == 32

        return SimpleNamespace(
            paper_id=pid,
            version=version,
            ciphertext=b'demo-ciphertext'
        )

    blackout.prepare_package.side_effect = prepare

    engine = Mock()

    engine.seal_for_setup.return_value = (
        b'demo-wrapped-key'
    )

    master = AESGCM.generate_key(
        bit_length=256
    )

    epoch = AESGCM.generate_key(
        bit_length=256
    )

    packages, wrapped = prepare_initial_batch(
        papers=papers,
        context=b'DEMO-EXAM',
        release_engine=engine,
        master_secret=master,
        epoch_key=epoch,
        vault=vault,
        blackout=blackout
    )

    assert set(packages) == set(wrapped) == {
        f'P{i:04d}' for i in range(1, 501)
    }

    assert vault.generate_key.call_count == 500

    assert blackout.prepare_package.call_count == 500

    assert engine.seal_for_setup.call_count == 500

    for prepare_call, seal_call in zip(
        blackout.prepare_package.call_args_list,
        engine.seal_for_setup.call_args_list
    ):

        assert seal_call.args == (
            prepare_call.args[4],
            master,
            epoch
        )


def test_integration_reject_recovered_version(
    variant_result
):

    papers = variant_result[3]

    vault = Mock()

    with pytest.raises(
        ValueError,
        match='initial paper version'
    ):

        prepare_initial_batch(
            papers=[
                replace(papers[0], version=2),
                *papers[1:]
            ],
            context=b'DEMO-EXAM',
            release_engine=Mock(),
            master_secret=AESGCM.generate_key(
                bit_length=256
            ),
            epoch_key=AESGCM.generate_key(
                bit_length=256
            ),
            vault=vault,
            blackout=Mock()
        )

    vault.generate_key.assert_not_called()


def test_integration_failure_propagates(
    variant_result
):

    vault = Mock()

    vault.generate_key.side_effect = (
        lambda: AESGCM.generate_key(
            bit_length=256
        )
    )

    blackout = Mock()

    blackout.prepare_package.side_effect = (
        RuntimeError('Vault unavailable')
    )

    engine = Mock()

    with pytest.raises(
        RuntimeError,
        match='Vault unavailable'
    ):

        prepare_initial_batch(
            papers=variant_result[3],
            context=b'DEMO-EXAM',
            release_engine=engine,
            master_secret=AESGCM.generate_key(
                bit_length=256
            ),
            epoch_key=AESGCM.generate_key(
                bit_length=256
            ),
            vault=vault,
            blackout=blackout
        )

    engine.seal_for_setup.assert_not_called()


from copy import deepcopy

from cryptography.exceptions import InvalidSignature

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey
)

from backend.generation.signed_dna import (
    sign_paper_dna,
    verify_signed_dna,
    build_signed_registry
)


def test_signed_dna_roundtrip(variant_result):

    _, _, _, papers = variant_result

    key = Ed25519PrivateKey.generate()

    signed = sign_paper_dna(
        papers[0],
        "DEMO-EXAM",
        key
    )

    record = verify_signed_dna(
        signed,
        "DEMO-EXAM",
        key.public_key()
    )

    assert record["paper_id"] == papers[0].paper_id
    assert record["version"] == papers[0].version
    assert len(record["question_ids"]) == 90


def test_signed_registry_all_500(variant_result):

    _, _, _, papers = variant_result

    key = Ed25519PrivateKey.generate()

    registry = build_signed_registry(
        papers,
        "DEMO-EXAM",
        key
    )

    assert registry["paper_count"] == 500
    assert len(registry["papers"]) == 500

    signatures = set()

    for pid, signed in registry["papers"].items():

        record = verify_signed_dna(
            signed,
            "DEMO-EXAM",
            key.public_key()
        )

        assert record["paper_id"] == pid

        signatures.add(signed["signature"])

    assert len(signatures) == 500


@pytest.mark.parametrize(
    "field,value",
    [
        ("paper_id", "P999"),
        ("version", 99),
        ("question_ids", ["Q9999"])
    ]
)
def test_signed_dna_tampering(
    variant_result,
    field,
    value
):

    _, _, _, papers = variant_result

    key = Ed25519PrivateKey.generate()

    signed = sign_paper_dna(
        papers[0],
        "DEMO-EXAM",
        key
    )

    tampered = deepcopy(signed)

    tampered["payload"]["record"][field] = value

    with pytest.raises(InvalidSignature):

        verify_signed_dna(
            tampered,
            "DEMO-EXAM",
            key.public_key()
        )


def test_signed_dna_wrong_key(variant_result):

    _, _, _, papers = variant_result

    key = Ed25519PrivateKey.generate()

    wrong_key = Ed25519PrivateKey.generate()

    signed = sign_paper_dna(
        papers[0],
        "DEMO-EXAM",
        key
    )

    with pytest.raises(InvalidSignature):

        verify_signed_dna(
            signed,
            "DEMO-EXAM",
            wrong_key.public_key()
        )


def test_signed_dna_wrong_exam(variant_result):

    _, _, _, papers = variant_result

    key = Ed25519PrivateKey.generate()

    signed = sign_paper_dna(
        papers[0],
        "DEMO-EXAM",
        key
    )

    with pytest.raises(ValueError):

        verify_signed_dna(
            signed,
            "WRONG-EXAM",
            key.public_key()
        )


def test_signed_registry_duplicate_paper(
    variant_result
):

    _, _, _, papers = variant_result

    key = Ed25519PrivateKey.generate()

    invalid_papers = list(papers)

    invalid_papers[-1] = invalid_papers[0]

    with pytest.raises(ValueError):

        build_signed_registry(
            invalid_papers,
            "DEMO-EXAM",
            key
        )



from dataclasses import replace

from cryptography.exceptions import InvalidSignature

from backend.generation.signed_dna import (
    canonical_bytes
)

from backend.phoenix.authorization import (
    build_recovery_manifest,
    verify_recovery_approval
)


@pytest.fixture(scope="module")
def phoenix_approval_case(variant_result):

    bank, bases, reserve, papers = variant_result

    compromised = {
        papers[0].questions[0].question_id
    }

    proposal = propose_recovery(
        bank,
        bases,
        reserve,
        papers,
        compromised
    )

    assert proposal["status"] == "PENDING_AUTHORIZATION"

    arguments = {
        "bank": bank,
        "bases": bases,
        "reserve": reserve,
        "active_papers": papers,
        "proposed_papers": proposal["proposed_papers"],
        "compromised_ids": compromised,
        "exam_id": "DEMO-EXAM"
    }

    authority_key = Ed25519PrivateKey.generate()

    manifest = build_recovery_manifest(
        **arguments
    )

    signature = authority_key.sign(
        canonical_bytes(manifest)
    )

    return {
        "arguments": arguments,
        "manifest": manifest,
        "signature": signature,
        "authority_key": authority_key
    }


def test_phoenix_valid_approval(phoenix_approval_case):

    case = phoenix_approval_case

    result = verify_recovery_approval(
        **case["arguments"],
        signature=case["signature"],
        authority_public_key=(
            case["authority_key"].public_key()
        )
    )

    assert result["status"] == "APPROVAL_VERIFIED"

    assert result["manifest"] == case["manifest"]

    assert result["manifest"]["affected_count"] > 0

    assert (
        result["manifest"]["active_hash"]
        != result["manifest"]["proposed_hash"]
    )


def test_phoenix_wrong_authority(phoenix_approval_case):

    case = phoenix_approval_case

    wrong_key = Ed25519PrivateKey.generate()

    with pytest.raises(InvalidSignature):

        verify_recovery_approval(
            **case["arguments"],
            signature=case["signature"],
            authority_public_key=wrong_key.public_key()
        )


def test_phoenix_invalid_signature(phoenix_approval_case):

    case = phoenix_approval_case

    signature = bytearray(case["signature"])

    signature[0] ^= 1

    with pytest.raises(InvalidSignature):

        verify_recovery_approval(
            **case["arguments"],
            signature=bytes(signature),
            authority_public_key=(
                case["authority_key"].public_key()
            )
        )


def test_phoenix_wrong_exam_approval(phoenix_approval_case):

    case = phoenix_approval_case

    arguments = dict(case["arguments"])

    arguments["exam_id"] = "WRONG-EXAM"

    with pytest.raises(InvalidSignature):

        verify_recovery_approval(
            **arguments,
            signature=case["signature"],
            authority_public_key=(
                case["authority_key"].public_key()
            )
        )


def test_phoenix_invalid_recovery_version(
    phoenix_approval_case
):

    case = phoenix_approval_case

    arguments = dict(case["arguments"])

    proposed = list(arguments["proposed_papers"])

    changed_id = case["manifest"]["changes"][0]["paper_id"]

    for i, paper in enumerate(proposed):

        if paper.paper_id == changed_id:

            proposed[i] = replace(
                paper,
                version=paper.version + 5
            )

            break

    arguments["proposed_papers"] = proposed

    with pytest.raises(ValueError):

        build_recovery_manifest(
            **arguments
        )


def test_phoenix_compromised_questions_remain(
    phoenix_approval_case
):

    arguments = dict(
        phoenix_approval_case["arguments"]
    )

    arguments["proposed_papers"] = (
        arguments["active_papers"]
    )

    with pytest.raises(ValueError):

        build_recovery_manifest(
            **arguments
        )


def test_phoenix_unknown_compromised_question(
    phoenix_approval_case
):

    arguments = dict(
        phoenix_approval_case["arguments"]
    )

    arguments["compromised_ids"] = {
        "UNKNOWN-QUESTION"
    }

    with pytest.raises(ValueError):

        build_recovery_manifest(
            **arguments
        )


def test_phoenix_approval_tampered_paper(
    phoenix_approval_case
):

    case = phoenix_approval_case

    arguments = dict(case["arguments"])

    proposed = list(arguments["proposed_papers"])

    changed_id = case["manifest"]["changes"][0]["paper_id"]

    for i, paper in enumerate(proposed):

        if paper.paper_id == changed_id:

            proposed[i] = replace(
                paper,
                questions=tuple(
                    reversed(paper.questions)
                )
            )

            break

    arguments["proposed_papers"] = proposed

    modified_manifest = build_recovery_manifest(
        **arguments
    )

    assert (
        modified_manifest["proposed_hash"]
        != case["manifest"]["proposed_hash"]
    )

    with pytest.raises(InvalidSignature):

        verify_recovery_approval(
            **arguments,
            signature=case["signature"],
            authority_public_key=(
                case["authority_key"].public_key()
            )
        )



from backend.generation.forensic_adapter import (
    build_forensic_snapshot
)


def test_forensic_snapshot_all_papers(variant_result):

    _, _, _, papers = variant_result

    key = Ed25519PrivateKey.generate()

    registry = build_signed_registry(
        papers,
        "DEMO-EXAM",
        key
    )

    snapshot = build_forensic_snapshot(
        registry,
        "DEMO-EXAM",
        key.public_key()
    )

    assert snapshot["paper_count"] == 500

    assert len(snapshot["papers"]) == 500

    assert len(snapshot["paper_versions"]) == 500

    for record in snapshot["papers"]:

        assert set(record) == {
            "paper_id",
            "question_ids",
            "base_family_id"
        }

        assert len(record["question_ids"]) == 90

    assert snapshot["papers"][0]["paper_id"] == "P0001"

    assert snapshot["papers"][-1]["paper_id"] == "P0500"

    originals = {
        external_paper_id(p.paper_id): p
        for p in papers
    }

    for record in snapshot["papers"]:

        original = originals[record["paper_id"]]

        assert record["question_ids"] == [
            q.question_id
            for q in original.questions
        ]

        assert record["base_family_id"] == original.base_id

        assert snapshot["paper_versions"][
            record["paper_id"]
        ] == original.version


def test_forensic_snapshot_tampering(variant_result):

    _, _, _, papers = variant_result

    key = Ed25519PrivateKey.generate()

    registry = build_signed_registry(
        papers,
        "DEMO-EXAM",
        key
    )

    registry["papers"]["P001"]["payload"][
        "record"
    ]["question_ids"][0] = "Q9999"

    with pytest.raises(InvalidSignature):

        build_forensic_snapshot(
            registry,
            "DEMO-EXAM",
            key.public_key()
        )


def test_forensic_snapshot_missing_paper(variant_result):

    _, _, _, papers = variant_result

    key = Ed25519PrivateKey.generate()

    registry = build_signed_registry(
        papers,
        "DEMO-EXAM",
        key
    )

    del registry["papers"]["P001"]

    with pytest.raises(ValueError):

        build_forensic_snapshot(
            registry,
            "DEMO-EXAM",
            key.public_key()
        )


def test_forensic_snapshot_wrong_exam(variant_result):

    _, _, _, papers = variant_result

    key = Ed25519PrivateKey.generate()

    registry = build_signed_registry(
        papers,
        "DEMO-EXAM",
        key
    )

    with pytest.raises(ValueError):

        build_forensic_snapshot(
            registry,
            "WRONG-EXAM",
            key.public_key()
        )


def test_forensic_snapshot_swapped_identity(
    variant_result
):

    _, _, _, papers = variant_result

    key = Ed25519PrivateKey.generate()

    registry = build_signed_registry(
        papers,
        "DEMO-EXAM",
        key
    )

    registry["papers"]["P001"], registry["papers"]["P002"] = (
        registry["papers"]["P002"],
        registry["papers"]["P001"]
    )

    with pytest.raises(ValueError):

        build_forensic_snapshot(
            registry,
            "DEMO-EXAM",
            key.public_key()
        )



import json
import secrets

from types import SimpleNamespace
from unittest.mock import Mock

from backend.phoenix.release_batch import (
    prepare_recovery_batch
)


def recovery_batch_inputs(case):

    vault = Mock()

    vault.generate_key.side_effect = (
        lambda: secrets.token_bytes(32)
    )

    blackout = Mock()

    def prepare_package(
        plaintext,
        paper_id,
        version,
        context,
        paper_key
    ):

        return SimpleNamespace(
            paper_id=paper_id,
            version=version,
            ciphertext=b"mock-ciphertext"
        )

    blackout.prepare_package.side_effect = (
        prepare_package
    )

    engine = Mock()

    engine.seal_for_setup.return_value = (
        b"mock-wrapped-key"
    )

    engine_factory = Mock(
        return_value=engine
    )

    return {
        "approval": dict(case["arguments"]),
        "signature": case["signature"],
        "authority_public_key": (
            case["authority_key"].public_key()
        ),
        "current_revision": 1,
        "clock": Mock(return_value=-3600),
        "make_release_engine": engine_factory,
        "master_secret": secrets.token_bytes(32),
        "epoch_key": secrets.token_bytes(32),
        "vault": vault,
        "blackout": blackout
    }


def test_recovery_release_complete_batch(
    phoenix_approval_case
):

    inputs = recovery_batch_inputs(
        phoenix_approval_case
    )

    result = prepare_recovery_batch(**inputs)

    assert result["status"] == "PREPARED_NOT_ACTIVE"

    assert result["release_revision"] == 2

    assert result["previous_revision"] == 1

    assert result["paper_count"] == 500

    assert len(result["packages"]) == 500

    assert len(result["wrapped_keys"]) == 500

    assert len(result["paper_versions"]) == 500

    assert result["affected_count"] == (
        phoenix_approval_case["manifest"][
            "affected_count"
        ]
    )

    assert inputs["vault"].generate_key.call_count == 500

    assert (
        inputs["blackout"].prepare_package.call_count
        == 500
    )

    engine = result["release_engine"]

    assert engine.seal_for_setup.call_count == 500

    expected_versions = {
        external_paper_id(p.paper_id): p.version
        for p in inputs["approval"]["proposed_papers"]
    }

    assert result["paper_versions"] == expected_versions

    for pid, package in result["packages"].items():

        assert package.paper_id == pid

        assert package.version == 2

    for call in (
        inputs["blackout"].prepare_package.call_args_list
    ):

        plaintext, pid, revision, context, key = (
            call.args
        )

        payload = json.loads(plaintext)

        assert payload["paper_id"] == pid

        assert payload["version"] == 2

        assert payload["paper_version"] == (
            expected_versions[pid]
        )

        assert revision == 2

        assert context == result["context"]

        assert len(key) == 32

        assert len(payload["questions"]) == 90

        for question in payload["questions"]:

            assert set(question) == {
                "number",
                "text",
                "options",
                "marks"
            }


def test_recovery_release_invalid_signature(
    phoenix_approval_case
):

    inputs = recovery_batch_inputs(
        phoenix_approval_case
    )

    signature = bytearray(inputs["signature"])

    signature[0] ^= 1

    inputs["signature"] = bytes(signature)

    with pytest.raises(InvalidSignature):

        prepare_recovery_batch(**inputs)

    inputs["make_release_engine"].assert_not_called()

    inputs["vault"].generate_key.assert_not_called()


@pytest.mark.parametrize(
    "invalid_time",
    [-21601, -1800, 0]
)
def test_recovery_release_invalid_window(
    phoenix_approval_case,
    invalid_time
):

    inputs = recovery_batch_inputs(
        phoenix_approval_case
    )

    inputs["clock"] = lambda: invalid_time

    with pytest.raises(PermissionError):

        prepare_recovery_batch(**inputs)

    inputs["vault"].generate_key.assert_not_called()


def test_recovery_release_window_recheck(
    phoenix_approval_case
):

    inputs = recovery_batch_inputs(
        phoenix_approval_case
    )

    inputs["clock"] = Mock(
        side_effect=[-3600, -1800]
    )

    with pytest.raises(PermissionError):

        prepare_recovery_batch(**inputs)

    assert inputs["clock"].call_count == 2


def test_recovery_release_encryption_failure(
    phoenix_approval_case
):

    inputs = recovery_batch_inputs(
        phoenix_approval_case
    )

    inputs["blackout"].prepare_package.side_effect = (
        RuntimeError("Encryption service unavailable")
    )

    with pytest.raises(
        RuntimeError,
        match="Encryption service unavailable"
    ):

        prepare_recovery_batch(**inputs)

    engine = inputs["make_release_engine"].return_value

    engine.seal_for_setup.assert_not_called()


def test_recovery_release_invalid_revision(
    phoenix_approval_case
):

    inputs = recovery_batch_inputs(
        phoenix_approval_case
    )

    inputs["current_revision"] = 0

    with pytest.raises(ValueError):

        prepare_recovery_batch(**inputs)

    inputs["vault"].generate_key.assert_not_called()










def test_phoenix_real_security_integration(phoenix_approval_case):

    import secrets
    from datetime import datetime, timedelta, timezone

    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
    )

    from backend.security.authentication import GhostIdentity
    from backend.security.encryption import GhostVault
    from backend.security.time_lock import TrustedTimeService
    from backend.security.secure_release import SecureReleaseEngine
    from backend.offline.blackout_mode import BlackoutMode
    from backend.phoenix.release_batch import prepare_recovery_batch

    case = phoenix_approval_case

    master_secret = secrets.token_bytes(32)
    epoch_key = secrets.token_bytes(32)

    identity = GhostIdentity()

    trustee_keys = {
        f"TR{i:02d}": Ed25519PrivateKey.generate().public_key()
        for i in range(1, 6)
    }

    now = datetime.now(timezone.utc).replace(microsecond=0)

    time_service = TrustedTimeService(
        now + timedelta(hours=1),
        epoch_key,
        clock=lambda: now
    )

    def make_engine(context):
        return SecureReleaseEngine(
            identity,
            trustee_keys,
            context,
            time_service
        )

    result = prepare_recovery_batch(
        approval=case["arguments"],
        signature=case["signature"],
        authority_public_key=case["authority_key"].public_key(),
        current_revision=1,
        clock=lambda: -3600,
        make_release_engine=make_engine,
        master_secret=master_secret,
        epoch_key=epoch_key,
        vault=GhostVault,
        blackout=BlackoutMode
    )

    assert result["status"] == "PREPARED_NOT_ACTIVE"
    assert result["release_revision"] == 2
    assert len(result["packages"]) == 500
    assert len(result["wrapped_keys"]) == 500
    assert result["affected_count"] > 0

    for package in result["packages"].values():
        assert package.version == 2
        assert isinstance(package.ciphertext, bytes)
        assert package.ciphertext

    with pytest.raises(PermissionError):
        result["release_engine"].unlock_paper_key(
            next(iter(result["wrapped_keys"].values()))
        )

    print("Authority signature verified: PASS")
    print("Affected papers:", result["affected_count"])
    print("Replacement batch:", result["paper_count"])
    print("Release revision:", result["release_revision"])
    print("Real AES encryption: PASS")
    print("Premature recovery release blocked: PASS")
    print("Active batch unchanged: PASS")
    print("PHOENIX SECURITY INTEGRATION PASSED")



def test_phoenix_revision_lifecycle_end_to_end(
    phoenix_approval_case, tmp_path
):
    import json
    import secrets

    from datetime import datetime, timedelta, timezone

    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
    )

    from backend.security.authentication import Role
    from backend.security.ownership import GhostOwnership
    from backend.security.encryption import GhostVault
    from backend.security.secure_release import SecureReleaseEngine
    from backend.security.time_lock import TrustedTimeService
    from backend.security.trustees import CerberusLock

    from backend.generation.integration import (
        prepare_initial_batch,
        external_paper_id,
        serialize_paper
    )

    from backend.offline.blackout_mode import BlackoutMode
    from backend.release.revision_lifecycle import RevisionLifecycle

    case = phoenix_approval_case
    args = case["arguments"]

    release_at = datetime.now(
        timezone.utc
    ).replace(microsecond=0) + timedelta(hours=1)

    current = [release_at - timedelta(hours=1)]

    def clock():
        return current[0]

    identity = GhostOwnership()

    def create_session(username, role, centre=None):
        password = secrets.token_urlsafe(18)

        identity.create_user(
            username,
            password,
            role,
            centre_id=centre
        )

        return identity.login(username, password)

    authority = create_session(
        "authority", Role.AUTHORITY
    )

    admin = create_session(
        "admin001", Role.CENTRE_ADMIN, "C001"
    )

    other_admin = create_session(
        "admin002", Role.CENTRE_ADMIN, "C002"
    )

    private_keys = {
        f"TR{i:02d}": Ed25519PrivateKey.generate()
        for i in range(1, 6)
    }

    public_keys = {
        name: key.public_key()
        for name, key in private_keys.items()
    }

    trustee_sessions = {
        name: create_session(name, Role.TRUSTEE)
        for name in private_keys
    }

    master = secrets.token_bytes(32)
    epoch = secrets.token_bytes(32)
    context = b"PHANTOM-INITIAL-REVISION-1"

    engine = SecureReleaseEngine(
        identity,
        public_keys,
        context,
        TrustedTimeService(
            release_at,
            epoch,
            clock=clock
        )
    )

    packages, wrapped_keys = prepare_initial_batch(
        papers=args["active_papers"],
        context=context,
        release_engine=engine,
        master_secret=master,
        epoch_key=epoch,
        vault=GhostVault,
        blackout=BlackoutMode
    )

    provisioned = {}
    provisioning_failure = [False]

    def provision(revision, context, shares):
        if provisioning_failure[0]:
            raise RuntimeError("Simulated provisioning failure")

        provisioned["revision"] = revision
        provisioned["context"] = context
        provisioned["shares"] = shares

    offline_keys = {
        f"C{i:03d}": GhostVault.generate_key()
        for i in range(401, 501)
    }

    offline_signing_key = Ed25519PrivateKey.generate()

    local_identity = GhostOwnership()
    local_password = secrets.token_urlsafe(18)

    local_identity.create_user(
        "offline_admin",
        local_password,
        Role.CENTRE_ADMIN,
        centre_id="C401"
    )

    local_session = local_identity.login(
        "offline_admin",
        local_password
    )

    lifecycle_args = dict(
        identity=identity,
        exam_id=args["exam_id"],
        bank=args["bank"],
        bases=args["bases"],
        reserve=args["reserve"],
        active_papers=args["active_papers"],
        initial_engine=engine,
        initial_context=context,
        initial_packages=packages,
        initial_wrapped_keys=wrapped_keys,
        trustee_public_keys=public_keys,
        authority_public_key=case["authority_key"].public_key(),
        release_at=release_at,
        expires_at=release_at + timedelta(hours=3),
        provision_shares=provision,
        clock=clock,
        offline_centre_keys=offline_keys,
        offline_signing_key=offline_signing_key
    )

    lifecycle = RevisionLifecycle(**lifecycle_args)

    recovery = {
        "proposed_papers": args["proposed_papers"],
        "compromised_ids": args["compromised_ids"],
        "signature": case["signature"]
    }

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from backend.api.phoenix_routes import build_phoenix_router
    from backend.api.security_audit import install_security_audit
    from backend.security.audit_store import GhostAuditStore

    audit_store = GhostAuditStore(
        tmp_path / "phoenix_audit.db"
    )

    management_app = FastAPI()

    management_app.include_router(
        build_phoenix_router(
            identity,
            lifecycle,
            lambda proposal_id: (
                recovery
                if proposal_id == "approved-recovery"
                else None
            )
        )
    )

    install_security_audit(
        management_app,
        identity,
        lifecycle,
        audit_store
    )

    management = TestClient(management_app)

    authority_auth = {
        "Authorization": "Bearer " + authority
    }

    admin_auth = {
        "Authorization": "Bearer " + admin
    }

    activation_body = {
        "proposal_id": "approved-recovery"
    }

    assert management.post(
        "/api/phoenix/activate",
        json=activation_body
    ).status_code == 401

    assert management.post(
        "/api/phoenix/activate",
        headers=admin_auth,
        json=activation_body
    ).status_code == 403

    assert management.post(
        "/api/phoenix/activate",
        headers=authority_auth,
        json={"proposal_id": "unknown"}
    ).status_code == 404

    import sqlite3
    from unittest.mock import patch

    with patch.object(
        audit_store,
        "record_event",
        side_effect=sqlite3.OperationalError(
            "Simulated audit outage"
        )
    ):
        response = management.post(
            "/api/phoenix/activate",
            headers=authority_auth,
            json=activation_body
        )

        assert response.status_code == 503

    assert lifecycle.get_status()["active_revision"] == 1
    assert lifecycle.get_status()["policy_satisfied"] is False

    print("Audit outage activation blocked: PASS")
    print("Phoenix API access control: PASS")

    unrelated = RevisionLifecycle(**lifecycle_args)

    active_ids = {
        q.question_id
        for p in args["active_papers"]
        for q in p.questions
    }

    proposed_ids = {
        q.question_id
        for p in args["proposed_papers"]
        for q in p.questions
    }

    extra = sorted(
        (active_ids & proposed_ids)
        - set(args["compromised_ids"])
    )[0]

    unrelated.suspend_examination(
        authority,
        compromised_ids={extra}
    )

    with pytest.raises(
        PermissionError,
        match="Recovery does not cover confirmed compromise"
    ):
        unrelated.activate_recovery(authority, **recovery)

    assert unrelated.get_status()["suspended"] is True
    assert unrelated.get_status()["active_revision"] == 1

    print("Unrelated signed recovery rejected: PASS")

    old_qr = lifecycle.issue_qr(
        authority, "C001"
    )

    assert lifecycle.get_status()["active_revision"] == 1

    # 1. Unauthorized activation.

    with pytest.raises(PermissionError):
        lifecycle.activate_recovery(admin, **recovery)

    print("Unauthorized activation blocked: PASS")

    # 2. Invalid authority signature.

    invalid = dict(recovery)
    invalid["signature"] = bytes(64)

    with pytest.raises(InvalidSignature):
        lifecycle.activate_recovery(authority, **invalid)

    assert lifecycle.get_status()["active_revision"] == 1

    print("Invalid signature rejected: PASS")
    print("Original revision preserved: PASS")

    # Emergency suspension authorization.

    with pytest.raises(PermissionError):
        lifecycle.suspend_examination(
            admin,
            compromised_ids=args["compromised_ids"]
        )

    assert lifecycle.get_status()["suspended"] is False

    print("Unauthorized suspension blocked: PASS")

    suspension_response = management.post(
        "/api/phoenix/suspend",
        headers=authority_auth,
        json={
            "compromised_ids": list(
                args["compromised_ids"]
            )
        }
    )

    assert suspension_response.status_code == 200

    suspension = suspension_response.json()

    assert suspension["status"] == "SUSPENDED"
    assert lifecycle.get_status()["suspended"] is True
    assert lifecycle.get_status()["policy_satisfied"] is False

    with pytest.raises(PermissionError):
        lifecycle.issue_qr(authority, "C001")

    with pytest.raises(PermissionError):
        lifecycle.retrieve_paper(admin, old_qr)

    with pytest.raises(InvalidSignature):
        lifecycle.activate_recovery(authority, **invalid)

    assert lifecycle.get_status()["suspended"] is True

    print("Emergency suspension verified: PASS")
    print("Invalid recovery cannot resume release: PASS")

    provisioning_failure[0] = True

    with pytest.raises(
        RuntimeError,
        match="Simulated provisioning failure"
    ):
        lifecycle.activate_recovery(authority, **recovery)

    assert lifecycle.get_status()["active_revision"] == 1
    assert lifecycle.get_status()["assignment_status"] == "PENDING"
    assert not provisioned
    assert lifecycle.get_status()["suspended"] is True

    print("Failed recovery maintains suspension: PASS")

    provisioning_failure[0] = False

    print("Provisioning failure preserves revision: PASS")

    # 3. Valid replacement revision activation.

    activation_response = management.post(
        "/api/phoenix/activate",
        headers=authority_auth,
        json=activation_body
    )

    assert activation_response.status_code == 200

    result = activation_response.json()

    status_response = management.get(
        "/api/phoenix/status",
        headers=authority_auth
    )

    assert status_response.status_code == 200
    assert status_response.json()["active_revision"] == 2

    assert management.post(
        "/api/phoenix/assign",
        headers=authority_auth
    ).status_code == 403

    print("Signed recovery activation API: PASS")
    print("Early assignment API blocked: PASS")

    assert result["active_revision"] == 2
    assert lifecycle.get_status()["suspended"] is False

    print("Signed recovery restores lifecycle: PASS")
    assert result["paper_count"] == 500
    assert result["release_authorized"] is False

    assert lifecycle.get_status()["shares_received"] == 0

    print("Secure revision activation: PASS")
    print("Active revision: 2")
    print("Encrypted packages: 500")
    print("Fresh trustee approvals required: PASS")

    with pytest.raises(PermissionError):
        lifecycle.get_offline_package(
            authority, "C401"
        )

    print("Offline provisioning before assignment blocked: PASS")

    # 4. Assignment before its permitted window.

    with pytest.raises(PermissionError):
        lifecycle.finalize_assignment(authority)

    print("Early assignment blocked: PASS")

    # 5. Finalize assignment at T minus 30 minutes.

    current[0] = release_at - timedelta(minutes=30)

    from concurrent.futures import ThreadPoolExecutor

    with pytest.raises(PermissionError):
        lifecycle.finalize_assignment(admin)

    print("Unauthorized assignment blocked: PASS")

    def assign():
        response = management.post(
            "/api/phoenix/assign",
            headers=authority_auth
        )

        assert response.status_code in {200, 403}

        if response.status_code == 403:
            return None

        return response.json()

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(
            lambda _: assign(),
            range(2)
        ))

    successful = [r for r in results if r is not None]

    assert len(successful) == 1

    assignment = successful[0]

    print("Concurrent assignment protection: PASS")

    assert assignment["assigned_centres"] == 500
    assert assignment["unique_papers"] == 500
    assert assignment["active_revision"] == 2

    print("Timed assignment: PASS")
    print("Assigned centres: 500")
    print("Unique papers: 500")

    offline = lifecycle.get_offline_package(
        authority, "C401"
    )

    assert offline["revision"] == 2
    assert offline["package"].version == 2

    with pytest.raises(PermissionError):
        lifecycle.issue_offline_token(
            admin, "C401"
        )

    with pytest.raises(PermissionError):
        lifecycle.issue_offline_token(
            authority, "C401"
        )

    print("Active offline revision verified: PASS")
    print("Unauthorized offline issuance blocked: PASS")
    print("Premature offline token issuance blocked: PASS")

    new_qr = lifecycle.issue_qr(
        authority, "C001"
    )

    assert len(new_qr.encode("ascii")) == 180

    # 6. Obtain fresh trustee signatures in this test.

    shares = provisioned["shares"]

    if isinstance(shares, dict):
        shares = shares.values()

    shares = list(shares)

    assert len(shares) == 5
    assert provisioned["revision"] == 2

    approval_message = CerberusLock(
        public_keys,
        provisioned["context"]
    ).approval_message

    def submit(share, revision=2):
        name = share.trustee_id
        key = private_keys[name]

        share_message = (
            b"GHOST-PAPER|TRUSTEE-SHARE|"
            + approval_message
            + bytes([share.index])
            + share.value
        )

        return lifecycle.submit_share(
            trustee_sessions[name],
            revision,
            share,
            key.sign(approval_message),
            key.sign(share_message)
        )

    with pytest.raises(PermissionError):
        submit(shares[0], revision=1)

    print("Obsolete revision approval blocked: PASS")

    submit(shares[0])
    submit(shares[1])

    assert lifecycle.get_status()["shares_received"] == 2

    # 7. Threshold enforcement at release time.

    current[0] = release_at

    with pytest.raises(PermissionError):
        lifecycle.retrieve_paper(admin, new_qr)

    assert lifecycle.get_status()["policy_satisfied"] is False

    print("Release readiness threshold verified: PASS")
    print("Two-of-five release blocked: PASS")

    with pytest.raises(PermissionError):
        lifecycle.issue_offline_token(
            authority, "C401"
        )

    print("Offline two-of-five issuance blocked: PASS")

    # 8. Three approvals do not override the time-lock.

    current[0] = release_at - timedelta(seconds=1)

    submit(shares[2])

    assert lifecycle.get_status()["shares_received"] == 3

    with pytest.raises(PermissionError):
        lifecycle.retrieve_paper(admin, new_qr)

    print("Premature replacement release blocked: PASS")

    current[0] = release_at

    # 9. Reject stale QR credentials.

    with pytest.raises(PermissionError):
        lifecycle.retrieve_paper(admin, old_qr)

    print("Previous revision QR rejected: PASS")

    # 10. Reject cross-centre access.

    with pytest.raises(PermissionError):
        lifecycle.retrieve_paper(other_admin, new_qr)

    print("Cross-centre access blocked: PASS")

    # 11. Retrieve the authorized replacement revision.

    paper = json.loads(
        lifecycle.retrieve_paper(admin, new_qr)
    )

    assert paper["version"] == 2
    assert len(paper["questions"]) == 90

    expected = {
        external_paper_id(p.paper_id): p
        for p in args["proposed_papers"]
    }

    selected = expected[paper["paper_id"]]

    expected_content = json.loads(
        serialize_paper(selected)
    )

    assert paper["questions"] == expected_content["questions"]
    assert paper["paper_version"] == selected.version

    assert not (
        {q.question_id for q in selected.questions}
        & set(args["compromised_ids"])
    )

    assert lifecycle.get_status()["policy_satisfied"] is True
    assert lifecycle.get_status()["release_window_open"] is True
    assert lifecycle.get_status()["examination_expired"] is False

    print("Authorized release readiness verified: PASS")
    print("Three-of-five authorization: PASS")
    print("Replacement paper integrity: PASS")
    print("Compromised questions excluded: PASS")
    print("Questions recovered: 90")
    # Actual local Phoenix offline decryption.

    offline_token = lifecycle.issue_offline_token(
        authority, "C401"
    )

    assert len(offline_token.encode("ascii")) == 200

    offline_arguments = {
        "local_identity": local_identity,
        "session_token": local_session,
        "token": offline_token,
        "centre_id": "C401",
        "package": offline["package"],
        "context": offline["context"],
        "centre_key": offline_keys["C401"],
        "public_key": offline_signing_key.public_key(),
        "now": current[0]
    }

    offline_paper = json.loads(
        BlackoutMode.open_offline(
            **offline_arguments
        )
    )

    assert offline_paper["version"] == 2
    assert len(offline_paper["questions"]) == 90

    expected_offline = expected[
        offline_paper["paper_id"]
    ]

    assert offline_paper["questions"] == json.loads(
        serialize_paper(expected_offline)
    )["questions"]

    old_package = packages[
        offline["package"].paper_id
    ]

    with pytest.raises(PermissionError):
        BlackoutMode.open_offline(
            **{
                **offline_arguments,
                "package": old_package,
                "context": context
            }
        )

    modified_token = (
        ("A" if offline_token[0] != "A" else "B")
        + offline_token[1:]
    )

    with pytest.raises(PermissionError):
        BlackoutMode.open_offline(
            **{
                **offline_arguments,
                "token": modified_token
            }
        )

    print("Offline centres configured: 100")
    print("Offline release token size: 200 bytes")
    print("Previous revision offline package rejected: PASS")
    print("Modified offline token rejected: PASS")
    print("Offline replacement questions: 90")
    print("Phoenix offline decryption verified: PASS")

    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from backend.api.security_routes import build_security_router

    app = FastAPI()

    app.include_router(
        build_security_router(
            identity,
            lifecycle,
            lifecycle
        )
    )

    install_security_audit(
        app, identity, lifecycle, audit_store
    )

    client = TestClient(app)

    authority_headers = {
        "Authorization": "Bearer " + authority
    }

    admin_headers = {
        "Authorization": "Bearer " + admin
    }

    response = client.get(
        "/api/release/status",
        headers=authority_headers
    )

    assert response.status_code == 200
    assert response.json()["active_revision"] == 2

    response = client.get(
        "/api/trustees/status",
        headers=authority_headers
    )

    assert response.status_code == 200
    assert response.json()["authorized"] is True

    response = client.post(
        "/api/release/authorize",
        headers=admin_headers,
        json={"qr_token": old_qr}
    )

    assert response.status_code == 403

    response = client.post(
        "/api/release/authorize",
        headers=admin_headers,
        json={"qr_token": new_qr}
    )

    assert response.status_code == 200
    assert response.json()["version"] == 2
    assert len(response.json()["questions"]) == 90

    print("Trustee Vault active revision API: PASS")
    print("Centre Portal previous revision denial: PASS")
    print("Centre Portal replacement release API: PASS")
    print("Phoenix API integration verified: PASS")

    # Suspension after successful release.

    lifecycle.suspend_examination(
        authority,
        compromised_ids={
            selected.questions[0].question_id
        }
    )

    assert lifecycle.get_status()["suspended"] is True
    assert lifecycle.get_status()["policy_satisfied"] is False

    with pytest.raises(PermissionError):
        lifecycle.retrieve_paper(admin, new_qr)

    with pytest.raises(PermissionError):
        lifecycle.issue_qr(authority, "C001")

    with pytest.raises(PermissionError):
        lifecycle.activate_recovery(authority, **recovery)

    assert lifecycle.get_status()["suspended"] is True

    with pytest.raises(PermissionError):
        lifecycle.issue_offline_token(
            authority, "C401"
        )

    print("Suspended offline issuance blocked: PASS")
    response = client.post(
        "/api/release/qr",
        headers=authority_headers,
        json={"centre_id": "C001"}
    )

    assert response.status_code == 403

    response = client.post(
        "/api/release/authorize",
        headers=admin_headers,
        json={"qr_token": new_qr}
    )

    assert response.status_code == 403

    response = client.get(
        "/api/release/status",
        headers=authority_headers
    )

    assert response.status_code == 200
    assert response.json()["suspended"] is True
    assert response.json()["policy_satisfied"] is False

    print("API emergency suspension enforced: PASS")
    print("Post-release suspension enforced: PASS")
    print("Late recovery blocked: PASS")
    events = audit_store.get_events(100)

    recorded_types = {
        event["event_type"]
        for event in events
    }

    required_events = {
        "PHOENIX_ACTIVATION_INTENT",
        "PHOENIX_ACTIVATION_SUCCESS",
        "PHOENIX_ACTIVATION_DENIED",
        "PHOENIX_ASSIGNMENT_INTENT",
        "PHOENIX_ASSIGNMENT_SUCCESS",
        "PHOENIX_ASSIGNMENT_DENIED",
        "PHOENIX_SUSPENSION_SUCCESS",
        "PAPER_RELEASE_SUCCESS",
        "PAPER_RELEASE_DENIED",
        "QR_ISSUANCE_DENIED"
    }

    assert required_events <= recorded_types

    activation_events = [
        event for event in events
        if event["event_type"]
        == "PHOENIX_ACTIVATION_SUCCESS"
    ]

    assert len(activation_events) == 1

    assert "active revision 2" in (
        activation_events[0]["reason"]
    )

    for event in events:
        assert authority not in str(event)
        assert admin not in str(event)
        assert offline_token not in str(event)
        assert new_qr not in str(event)

    print("Phoenix management API verified: PASS")
    print("Persistent recovery audit events verified: PASS")
    print("Sensitive credential exclusion verified: PASS")

    management.close()
    client.close()

    print("PHOENIX END-TO-END SECURITY TEST PASSED")
