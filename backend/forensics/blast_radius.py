
from pydantic import BaseModel

from .ambiguity_engine import PaperRecord

from .forensic_schema import LeakAnalysisReport


class PaperExposure(BaseModel):

    paper_id: str

    base_family_id: str | None = None

    total_questions: int

    possible_exposed_count: int

    possible_exposure_percentage: float

    possible_exposed_question_ids: list[str]

    confirmed_exposed_count: int

    confirmed_exposure_percentage: float

    confirmed_exposed_question_ids: list[str]


class BlastRadiusReport(BaseModel):

    total_papers: int

    affected_papers: int

    unaffected_papers: int

    affected_papers_percentage: float

    confirmed_affected_papers: int

    total_unique_matched_questions: int

    total_confirmed_compromised_questions: int

    total_possible_exposed_instances: int

    maximum_exposure_percentage: float

    average_exposure_percentage: float

    paper_exposures: list[PaperExposure]

    phoenix_question_ids: list[str]

    limitations: list[str]


class BlastRadiusEngine:

    def __init__(
        self,
        papers: list[PaperRecord]
    ):

        if not papers:

            raise ValueError(
                "Paper registry cannot be empty."
            )

        self.papers = {}

        self.known_question_ids = set()

        for paper in papers:

            if paper.paper_id in self.papers:

                raise ValueError(
                    "Duplicate paper ID detected."
                )

            ids = set(paper.question_ids)

            if not ids:

                raise ValueError(
                    "Paper cannot be empty."
                )

            if len(ids) != len(paper.question_ids):

                raise ValueError(
                    "Duplicate questions in paper."
                )

            self.papers[paper.paper_id] = (
                paper.base_family_id,
                ids
            )

            self.known_question_ids.update(ids)


    def analyze(
        self,
        leak_report: LeakAnalysisReport,
        reviewed_question_ids: list[str] | None = None
    ) -> BlastRadiusReport:

        matched_ids = set(
            leak_report.matched_question_ids
        )

        confirmed_ids = set(
            reviewed_question_ids or []
        )

        if not confirmed_ids.issubset(matched_ids):

            raise ValueError(
                "Reviewed question IDs must be "
                "a subset of matched evidence."
            )

        exposures = []

        total_instances = 0

        confirmed_affected = 0

        for paper_id, (
            family_id,
            paper_questions
        ) in self.papers.items():

            possible = (
                matched_ids & paper_questions
            )

            confirmed = (
                confirmed_ids & paper_questions
            )

            if confirmed:

                confirmed_affected += 1

            if not possible:

                continue

            paper_size = len(paper_questions)

            total_instances += len(possible)

            exposures.append(

                PaperExposure(

                    paper_id=paper_id,

                    base_family_id=family_id,

                    total_questions=paper_size,

                    possible_exposed_count=len(
                        possible
                    ),

                    possible_exposure_percentage=round(
                        len(possible)
                        / paper_size * 100,
                        2
                    ),

                    possible_exposed_question_ids=sorted(
                        possible
                    ),

                    confirmed_exposed_count=len(
                        confirmed
                    ),

                    confirmed_exposure_percentage=round(
                        len(confirmed)
                        / paper_size * 100,
                        2
                    ),

                    confirmed_exposed_question_ids=sorted(
                        confirmed
                    )
                )
            )

        exposures.sort(

            key=lambda item: (

                -item.possible_exposure_percentage,

                item.paper_id
            )
        )

        total_papers = len(self.papers)

        affected = len(exposures)

        maximum = max(

            (
                item.possible_exposure_percentage
                for item in exposures
            ),

            default=0.0
        )

        average = sum(

            item.possible_exposure_percentage

            for item in exposures

        ) / total_papers

        return BlastRadiusReport(

            total_papers=total_papers,

            affected_papers=affected,

            unaffected_papers=(
                total_papers - affected
            ),

            affected_papers_percentage=round(
                affected / total_papers * 100,
                2
            ),

            confirmed_affected_papers=(
                confirmed_affected
            ),

            total_unique_matched_questions=len(
                matched_ids
            ),

            total_confirmed_compromised_questions=len(
                confirmed_ids
            ),

            total_possible_exposed_instances=(
                total_instances
            ),

            maximum_exposure_percentage=maximum,

            average_exposure_percentage=round(
                average,
                2
            ),

            paper_exposures=exposures,

            phoenix_question_ids=sorted(
                confirmed_ids
            ),

            limitations=[

                "Possible exposure is based on "
                "algorithmically matched questions.",

                "Exposure does not establish the "
                "original source of a leak.",

                "Unaffected papers have no currently "
                "matched evidence; this does not "
                "guarantee they are secure.",

                "Reviewed question IDs must come "
                "from an authorized investigator.",

                "Recovery inputs do not automatically "
                "authorize paper modification.",

                "This engine does not independently "
                "authenticate investigators.",

                "Results apply to the supplied "
                "paper registry version only."
            ]
        )
