
import json
from dataclasses import asdict
from secrets import token_bytes

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .schemas import Question
from .question_bank import validate_question_bank

MAGIC = b'GPBANK1'
NONCE_SIZE = 12


def bank_aad(exam_id):

    if not isinstance(exam_id, str) or not exam_id.strip():
        raise ValueError('Invalid exam ID')

    return MAGIC + b':' + exam_id.encode('utf-8')


def bank_cipher(key):

    if not isinstance(key, bytes) or len(key) != 32:
        raise ValueError(
            'Expected a 32-byte AES-256 key'
        )

    return AESGCM(key)


def encrypt_bank(bank, key, exam_id):

    bank = list(bank)

    validate_question_bank(bank)

    cipher = bank_cipher(key)

    nonce = token_bytes(NONCE_SIZE)

    payload = json.dumps(
        [asdict(q) for q in bank],
        separators=(',', ':'),
        allow_nan=False
    ).encode('utf-8')

    ciphertext = cipher.encrypt(
        nonce,
        payload,
        bank_aad(exam_id)
    )

    return MAGIC + nonce + ciphertext


def decrypt_bank(blob, key, exam_id):

    if (
        not isinstance(blob, bytes)
        or not blob.startswith(MAGIC)
        or len(blob) < len(MAGIC) + NONCE_SIZE + 16
    ):
        raise ValueError(
            'Invalid encrypted bank format'
        )

    start = len(MAGIC)

    end = start + NONCE_SIZE

    payload = bank_cipher(key).decrypt(
        blob[start:end],
        blob[end:],
        bank_aad(exam_id)
    )

    records = json.loads(payload)

    bank = []

    for record in records:

        record['options'] = tuple(
            record['options']
        )

        bank.append(
            Question(**record)
        )

    validate_question_bank(bank)

    return bank
