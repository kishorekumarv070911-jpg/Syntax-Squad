from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    application: str
    version: str
    status: Literal["online", "degraded"]
    database: Literal["connected", "unavailable"]
    environment: Literal["development"]


class ExaminationSpecification(BaseModel):
    total_centres: int
    online_centres: int
    offline_centres: int
    total_questions: int
    total_topics: int
    total_setters: int
    total_papers: int
    questions_per_paper: int
    max_score_spread: float
    total_trustees: int
    required_approvals: int
    max_offline_payload_bytes: int
    data_type: Literal["specification"]