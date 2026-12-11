
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class MatchStatus(str, Enum):

    MATCHED = "MATCHED"
    UNCERTAIN = "UNCERTAIN"
    UNMATCHED = "UNMATCHED"


class QuestionRecord(BaseModel):

    model_config = ConfigDict(extra="forbid", frozen=True)

    question_id: str = Field(min_length=1)
    topic_id: str = Field(min_length=1)
    setter_id: str = Field(min_length=1)
    text: str = Field(min_length=3)


class MatchCandidate(BaseModel):

    question_id: str
    topic_id: str
    setter_id: str
    original_text: str

    tfidf_score: float = Field(ge=0, le=1)
    fuzzy_score: float = Field(ge=0, le=1)
    similarity_score: float = Field(ge=0, le=1)


class QuestionMatch(BaseModel):

    submitted_text: str

    status: MatchStatus

    matched_question_id: str | None = None

    similarity_score: float = Field(ge=0, le=1)

    score_margin: float = Field(ge=0, le=1)

    candidates: list[MatchCandidate]

    reason: str


class LeakAnalysisReport(BaseModel):

    total_questions: int

    matched_count: int

    uncertain_count: int

    unmatched_count: int

    match_rate: float

    matched_question_ids: list[str]

    results: list[QuestionMatch]

    limitations: list[str]
