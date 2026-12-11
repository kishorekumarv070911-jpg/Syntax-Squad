
from dataclasses import dataclass

from .forensic_schema import QuestionRecord

from .leak_detector import LeakDetector

from .ambiguity_engine import (
    AmbiguityEngine,
    PaperRecord,
)

from .blast_radius import BlastRadiusEngine


def adapt_question_bank(questions):

    return [

        QuestionRecord(

            question_id=question.question_id,

            topic_id=question.topic_id,

            setter_id=question.setter_id,

            text=question.text
        )

        for question in questions
    ]


def adapt_paper_registry(variants):

    return [

        PaperRecord(

            paper_id=paper.paper_id,

            base_family_id=paper.base_id,

            question_ids=[

                question.question_id

                for question in paper.questions
            ]
        )

        for paper in variants
    ]


@dataclass
class ForensicEngines:

    question_bank: list[QuestionRecord]

    paper_registry: list[PaperRecord]

    paper_versions: dict[str, int]

    leak_detector: LeakDetector

    ambiguity_engine: AmbiguityEngine

    blast_radius: BlastRadiusEngine


def build_forensic_engines(
    questions,
    variants
) -> ForensicEngines:

    questions = list(questions)

    variants = list(variants)

    if not questions:

        raise ValueError(
            "Question bank cannot be empty."
        )

    if not variants:

        raise ValueError(
            "Paper registry cannot be empty."
        )

    question_bank = adapt_question_bank(
        questions
    )

    paper_registry = adapt_paper_registry(
        variants
    )

    paper_versions = {}

    for paper in variants:

        if paper.paper_id in paper_versions:

            raise ValueError(
                "Duplicate paper ID or multiple "
                "versions of the same paper."
            )

        if (
            type(paper.version) is not int
            or paper.version < 1
        ):

            raise ValueError(
                "Invalid paper version."
            )

        paper_versions[paper.paper_id] = (
            paper.version
        )

    ambiguity_engine = AmbiguityEngine(

        question_bank,

        paper_registry
    )

    leak_detector = LeakDetector(
        question_bank
    )

    blast_radius = BlastRadiusEngine(
        paper_registry
    )

    return ForensicEngines(

        question_bank=question_bank,

        paper_registry=paper_registry,

        paper_versions=paper_versions,

        leak_detector=leak_detector,

        ambiguity_engine=ambiguity_engine,

        blast_radius=blast_radius
    )
