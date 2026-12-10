
from itertools import combinations

from pydantic import BaseModel, ConfigDict, Field

from .forensic_schema import (
    QuestionRecord,
    LeakAnalysisReport,
)


class PaperRecord(BaseModel):

    model_config = ConfigDict(extra="forbid")

    paper_id: str = Field(min_length=1)

    question_ids: list[str]

    base_family_id: str | None = None


class SourceCandidate(BaseModel):

    hypothesis: str

    source_ids: list[str]

    matched_question_ids: list[str]

    matched_count: int

    coverage: float

    support_score: float

    exclusive_counts: dict[str, int]


class AttributionReport(BaseModel):

    verdict: str

    uncertainty: str

    unique_matched_questions: int

    candidate_margin: float

    top_candidates: list[SourceCandidate]

    best_by_hypothesis: dict[
        str, SourceCandidate | None
    ]

    unmatched_fraction: float

    fabrication_assessment: str

    search_limited: bool

    reasons: list[str]

    limitations: list[str]


class AmbiguityEngine:

    COMPLEXITY_PENALTY = 0.08

    MIN_EVIDENCE = 5

    MIN_COVERAGE = 0.75

    MIN_MARGIN = 0.08

    MAX_MIXTURE_POOL = 40

    MIN_EXCLUSIVE_EVIDENCE = 2


    def __init__(
        self,
        question_bank: list[QuestionRecord],
        papers: list[PaperRecord]
    ):

        if not question_bank:

            raise ValueError(
                "Question bank cannot be empty."
            )

        self.bank = {
            question.question_id: question
            for question in question_bank
        }

        if len(self.bank) != len(question_bank):

            raise ValueError(
                "Duplicate question IDs."
            )

        self.papers = {}

        self.setters = {}

        for question in question_bank:

            self.setters.setdefault(
                question.setter_id,
                set()
            ).add(question.question_id)

        for paper in papers:

            if paper.paper_id in self.papers:

                raise ValueError(
                    "Duplicate paper ID."
                )

            ids = set(paper.question_ids)

            if len(ids) != len(paper.question_ids):

                raise ValueError(
                    "Duplicate questions in paper."
                )

            if not ids:

                raise ValueError(
                    "Paper cannot be empty."
                )

            if not ids.issubset(self.bank):

                raise ValueError(
                    "Paper contains unknown question IDs."
                )

            self.papers[paper.paper_id] = ids


    def build_candidate(
        self,
        hypothesis: str,
        sources: list[tuple[str, set[str]]],
        evidence: set[str]
    ) -> SourceCandidate:

        combined = set()

        for source_id, question_ids in sources:

            combined.update(question_ids)

        matched = evidence.intersection(combined)

        coverage = (
            len(matched) / len(evidence)
            if evidence else 0.0
        )

        penalty = self.COMPLEXITY_PENALTY * (
            len(sources) - 1
        )

        support_score = max(
            0.0,
            coverage - penalty
        )

        exclusive_counts = {}

        for index, (source_id, ids) in enumerate(
            sources
        ):

            other_ids = set()

            for other_index, (_, other) in enumerate(
                sources
            ):

                if other_index != index:

                    other_ids.update(other)

            exclusive = (
                evidence.intersection(ids)
                - other_ids
            )

            exclusive_counts[source_id] = len(
                exclusive
            )

        return SourceCandidate(

            hypothesis=hypothesis,

            source_ids=[
                source_id
                for source_id, _ in sources
            ],

            matched_question_ids=sorted(matched),

            matched_count=len(matched),

            coverage=round(coverage, 6),

            support_score=round(
                support_score, 6
            ),

            exclusive_counts=exclusive_counts
        )


    def analyze(
        self,
        leak_report: LeakAnalysisReport
    ) -> AttributionReport:

        evidence = set(
            leak_report.matched_question_ids
        )

        if not evidence.issubset(self.bank):

            raise ValueError(
                "Evidence contains unknown question IDs."
            )

        candidates = []

        paper_overlaps = []

        for paper_id, ids in self.papers.items():

            overlap = evidence.intersection(ids)

            if not overlap:

                continue

            paper_overlaps.append(
                (paper_id, overlap)
            )

            candidates.append(

                self.build_candidate(

                    "SINGLE_PAPER",

                    [(paper_id, overlap)],

                    evidence
                )
            )

        paper_overlaps.sort(

            key=lambda item: (
                -len(item[1]),
                item[0]
            )
        )

        mixture_pool = [

            item for item in paper_overlaps

            if len(item[1]) >=
            self.MIN_EXCLUSIVE_EVIDENCE
        ]

        search_limited = (
            len(mixture_pool)
            > self.MAX_MIXTURE_POOL
        )

        mixture_pool = mixture_pool[
            :self.MAX_MIXTURE_POOL
        ]

        for size, hypothesis in [

            (2, "TWO_PAPER_MIXTURE"),

            (3, "THREE_PAPER_MIXTURE")
        ]:

            for group in combinations(
                mixture_pool,
                size
            ):

                candidate = self.build_candidate(
                    hypothesis,
                    list(group),
                    evidence
                )

                if all(

                    count >=
                    self.MIN_EXCLUSIVE_EVIDENCE

                    for count in
                    candidate.exclusive_counts.values()
                ):

                    candidates.append(candidate)

        for setter_id, ids in self.setters.items():

            overlap = evidence.intersection(ids)

            if not overlap:

                continue

            candidates.append(

                self.build_candidate(

                    "SETTER_MEMORY",

                    [(setter_id, overlap)],

                    evidence
                )
            )

        candidates.sort(

            key=lambda candidate: (

                -candidate.support_score,

                -candidate.coverage,

                candidate.hypothesis,

                candidate.source_ids
            )
        )

        best_by_hypothesis = {}

        for hypothesis in [

            "SINGLE_PAPER",

            "TWO_PAPER_MIXTURE",

            "THREE_PAPER_MIXTURE",

            "SETTER_MEMORY"
        ]:

            best_by_hypothesis[hypothesis] = next(

                (
                    candidate
                    for candidate in candidates
                    if candidate.hypothesis
                    == hypothesis
                ),

                None
            )

        unmatched_fraction = (

            leak_report.unmatched_count
            / leak_report.total_questions

            if leak_report.total_questions
            else 0.0
        )

        nonmatch_fraction = (

            (
                leak_report.unmatched_count
                + leak_report.uncertain_count
            )
            / leak_report.total_questions

            if leak_report.total_questions
            else 0.0
        )

        fabrication_assessment = (
            "POSSIBLE_UNVERIFIED"
            if leak_report.unmatched_count > 0
            else "NO_UNMATCHED_EVIDENCE"
        )

        best = (
            candidates[0]
            if candidates else None
        )

        second = (
            candidates[1]
            if len(candidates) > 1
            else None
        )

        margin = 0.0

        if best is not None:

            margin = best.support_score - (

                second.support_score
                if second else 0.0
            )

        reasons = []

        if len(evidence) < self.MIN_EVIDENCE:

            verdict = "INCONCLUSIVE"

            uncertainty = "HIGH"

            reasons.append(
                "Insufficient unique matched questions."
            )

        elif (
            best is None
            or best.coverage < self.MIN_COVERAGE
        ):

            verdict = "INCONCLUSIVE"

            uncertainty = "HIGH"

            reasons.append(
                "No candidate explains enough evidence."
            )

        elif nonmatch_fraction > 0.35:

            verdict = "INCONCLUSIVE"

            uncertainty = "HIGH"

            reasons.append(
                "A large fraction of evidence remains "
                "unmatched or uncertain."
            )

        elif margin < self.MIN_MARGIN:

            verdict = "AMBIGUOUS"

            uncertainty = "HIGH"

            reasons.append(
                "Multiple source hypotheses have "
                "similar support scores."
            )

        elif search_limited:

            verdict = "AMBIGUOUS"

            uncertainty = "HIGH"

            reasons.append(
                "Mixture search was limited to the "
                "highest-overlap candidate papers."
            )

        else:

            verdict = "SUPPORTED"

            uncertainty = (

                "MEDIUM"

                if nonmatch_fraction > 0.10

                else "LOW"
            )

            reasons.append(
                "The leading hypothesis explains "
                "substantial evidence and is separated "
                "from the evaluated alternatives."
            )

        return AttributionReport(

            verdict=verdict,

            uncertainty=uncertainty,

            unique_matched_questions=len(evidence),

            candidate_margin=round(
                margin, 6
            ),

            top_candidates=candidates[:5],

            best_by_hypothesis=best_by_hypothesis,

            unmatched_fraction=round(
                unmatched_fraction, 6
            ),

            fabrication_assessment=(
                fabrication_assessment
            ),

            search_limited=search_limited,

            reasons=reasons,

            limitations=[

                "Support scores are heuristic scores, "
                "not calibrated probabilities.",

                "Shared base questions can make "
                "paper attribution ambiguous.",

                "Repeated question submissions do "
                "not increase unique evidence.",

                "Unmatched questions do not prove "
                "fabrication.",

                "Setter overlap does not establish "
                "setter involvement.",

                "Mixture search is limited to at most "
                "40 overlapping papers.",

                "Document source attribution is "
                "not proof of individual guilt.",

                "All findings require authorized "
                "investigator review."
            ]
        )
