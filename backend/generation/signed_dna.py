
import json

from backend.generation.paper_dna import paper_dna

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey
)


def canonical_bytes(payload):

    return json.dumps(
        payload,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False
    ).encode('utf-8')


def sign_paper_dna(
    paper,
    exam_id,
    private_key: Ed25519PrivateKey
):

    if not isinstance(exam_id, str) or not exam_id:
        raise ValueError('Invalid exam ID')

    payload = {
        'schema': 'ghost-signed-dna-v1',
        'exam_id': exam_id,
        'record': paper_dna(paper)
    }

    signature = private_key.sign(
        canonical_bytes(payload)
    )

    return {
        'payload': payload,
        'signature': signature.hex()
    }


def verify_signed_dna(
    signed_record,
    expected_exam_id,
    public_key: Ed25519PublicKey
):

    payload = signed_record['payload']

    if payload['schema'] != 'ghost-signed-dna-v1':
        raise ValueError('Invalid schema')

    if payload['exam_id'] != expected_exam_id:
        raise ValueError('Exam identity mismatch')

    signature = bytes.fromhex(
        signed_record['signature']
    )

    public_key.verify(
        signature,
        canonical_bytes(payload)
    )

    return payload['record']


def build_signed_registry(
    papers,
    exam_id,
    private_key
):

    from backend.generation.paper_dna import (
        build_registry
    )

    papers = list(papers)

    build_registry(papers)

    records = {
        paper.paper_id: sign_paper_dna(
            paper,
            exam_id,
            private_key
        )
        for paper in papers
    }

    return {
        'exam_id': exam_id,
        'paper_count': len(records),
        'papers': records
    }
