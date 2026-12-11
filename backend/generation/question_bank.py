
from collections import Counter
from random import Random

from .constants import (
    TOPICS,
    QUESTIONS_PER_TOPIC,
    SETTER_COUNT,
    QUESTIONS_PER_SETTER,
    DIFFICULTIES,
    TOTAL_QUESTIONS,
)
from .schemas import Question


def make_item(topic: int, n: int) -> tuple[str, int]:

    templates = (
        (
            f'A cart moves at 3 m/s for {n} seconds. '
            'Find distance in metres.',
            3 * n,
        ),
        (
            f'A heater transfers 4 J each second for '
            f'{n} seconds. Find energy in joules.',
            4 * n,
        ),
        (
            f'A current of 2 A flows for {n} seconds. '
            'Find charge in coulombs.',
            2 * n,
        ),
        (
            f'A source produces 5 cycles each second '
            f'for {n} seconds. Find total cycles.',
            5 * n,
        ),
        (
            f'An optical sensor counts 6 light pulses '
            f'per second for {n} seconds. Find total pulses.',
            6 * n,
        ),
        (
            f'A solution has 2 mol/L concentration '
            f'and volume {n} L. Find moles of solute.',
            2 * n,
        ),
        (
            f'Count oxygen atoms in {n} formula units of MgO.',
            n,
        ),
        (
            f'Count carbon atoms in {n} molecules '
            'of methane (CH4).',
            n,
        ),
        (
            f'A synthetic plant study has {n} trays '
            'with 8 seedlings each. Find total seedlings.',
            8 * n,
        ),
        (
            f'A synthetic animal study has {n} groups '
            'of 4 animals each. Find total animals.',
            4 * n,
        ),
    )

    return templates[topic]


def generate_question_bank(
    seed: int = 2026
) -> list[Question]:

    rng = Random(seed)
    bank = []

    for topic in range(len(TOPICS)):

        for i in range(QUESTIONS_PER_TOPIC):

            g = topic * QUESTIONS_PER_TOPIC + i

            text, answer = make_item(topic, i + 1)

            options = [
                str(answer + offset)
                for offset in (0, 1, 2, 3)
            ]

            rng.shuffle(options)

            question = Question(
                question_id=f'Q{g + 1:04d}',
                topic_id=f'T{topic + 1:02d}',
                setter_id=f'S{g % SETTER_COUNT + 1:02d}',
                text=text,
                options=tuple(options),
                correct_option=options.index(str(answer)),
                difficulty=DIFFICULTIES[
                    i % len(DIFFICULTIES)
                ],
            )

            bank.append(question)

    validate_question_bank(bank)

    return bank


def validate_question_bank(
    bank: list[Question]
) -> None:

    def require(condition: bool, message: str) -> None:
        if not condition:
            raise ValueError(message)

    # Check total questions
    require(
        len(bank) == TOTAL_QUESTIONS,
        'Incorrect bank size'
    )

    # Check question IDs
    require(
        {q.question_id for q in bank} == {
            f'Q{i:04d}'
            for i in range(1, TOTAL_QUESTIONS + 1)
        },
        'Invalid or duplicate question IDs'
    )

    # Check topic distribution
    require(
        Counter(q.topic_id for q in bank) == {
            f'T{i:02d}': QUESTIONS_PER_TOPIC
            for i in range(1, len(TOPICS) + 1)
        },
        'Incorrect topic counts'
    )

    # Check setter distribution
    require(
        Counter(q.setter_id for q in bank) == {
            f'S{i:02d}': QUESTIONS_PER_SETTER
            for i in range(1, SETTER_COUNT + 1)
        },
        'Incorrect setter counts'
    )

    # Check unique question content
    require(
        len({q.text for q in bank}) == len(bank),
        'Duplicate question text'
    )

    # Validate individual questions
    for q in bank:

        require(
            q.marks == 1,
            'Incorrect marks'
        )

        require(
            q.difficulty in DIFFICULTIES,
            'Invalid difficulty'
        )

        require(
            len(q.options) == 4
            and len(set(q.options)) == 4,
            'Invalid options'
        )

        require(
            0 <= q.correct_option < 4,
            'Invalid answer index'
        )

    # Ensure balanced topic-difficulty groups
    groups = Counter(
        (q.topic_id, q.difficulty)
        for q in bank
    )

    require(
        all(
            groups[f'T{t:02d}', b] in (33, 34)
            for t in range(1, len(TOPICS) + 1)
            for b in DIFFICULTIES
        ),
        'Unbalanced topic-difficulty groups'
    )


if __name__ == '__main__':

    bank = generate_question_bank()

    print('GHOST ASSEMBLY | SYNTHETIC DATA ONLY')

    print('Questions:', len(bank))

    print(
        'Topics:',
        len({q.topic_id for q in bank})
    )

    print(
        'Questions per topic:',
        sorted(set(
            Counter(q.topic_id for q in bank).values()
        ))
    )

    print(
        'Setters:',
        len({q.setter_id for q in bank})
    )

    print(
        'Questions per setter:',
        sorted(set(
            Counter(q.setter_id for q in bank).values()
        ))
    )

    print(
        'Difficulty range:',
        min(q.difficulty for q in bank),
        'to',
        max(q.difficulty for q in bank)
    )

    print('Validation: PASSED')
