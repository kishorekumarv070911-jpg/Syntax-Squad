
from dataclasses import asdict
from datetime import datetime
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
)

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)

from backend.monitoring.sentinel import SentinelService
from backend.monitoring.canary import CanaryService

from backend.monitoring.event_schema import (
    EventType,
    EventOutcome,
    SecurityEvent,
    RiskLevel,
)

from backend.audit.time_machine import TimeMachine

from .integration import ForensicEngines


QuestionText = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=2000
    )
]


class LeakRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    submitted_questions: list[QuestionText] = Field(
        min_length=20,
        max_length=90
    )


class ReviewRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    reviewed_question_ids: list[str] = Field(
        min_length=1,
        max_length=90
    )


class CanarySimulationRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    resource_id: str = Field(
        min_length=1,
        max_length=100
    )


def deny_access():

    return False


def create_forensic_router(
    sentinel: SentinelService,
    engines: ForensicEngines,
    time_machine: TimeMachine,
    authorize=deny_access,
    checkpoint_provider=None,
    summary_path="/security/summary",
    case_registry=None,
    reviewer_authorize=None
) -> APIRouter:

    if case_registry is not None:
        if not callable(reviewer_authorize):
            raise ValueError(
                "Authenticated reviewer dependency required"
            )

    def require_investigator(
        response: Response,
        allowed=Depends(authorize)
    ):

        if allowed is not True:

            raise HTTPException(
                status_code=403,
                detail="Investigator access required.",
                headers={
                    "Cache-Control": "no-store"
                }
            )

        response.headers["Cache-Control"] = (
            "no-store"
        )

    router = APIRouter(

        prefix="/api",

        tags=["Ghost Forensic Intelligence"],

        dependencies=[
            Depends(require_investigator)
        ]
    )


    canary = CanaryService(sentinel)

    @router.get("/security/canaries")
    def list_canaries():

        return {
            "synthetic_only": True,
            "decoys": canary.list_decoys()
        }


    @router.post("/security/canaries/simulate")
    def simulate_canary(request: CanarySimulationRequest):

        try:

            alert = canary.simulate_interaction(
                resource_id=request.resource_id,
                actor_id="SYNTHETIC_CANARY_ACTOR",
                actor_role="simulation",
                simulated_authorized=False
            )

        except (KeyError, ValueError):

            raise HTTPException(
                status_code=404,
                detail="Synthetic decoy not found."
            )

        if alert is None:

            raise HTTPException(
                status_code=404,
                detail="Synthetic decoy event unavailable."
            )

        return {
            "status": "SIMULATED_CANARY_TRIGGERED",
            "synthetic_only": True,
            "alert": alert.model_dump(mode="json")
        }


    @router.get(summary_path)
    def security_summary():

        return sentinel.get_summary()


    @router.get("/security/alerts")
    def security_alerts(
        risk_level: RiskLevel | None = None
    ):

        return sentinel.list_alerts(
            risk_level=risk_level
        )


    @router.post("/forensics/analyze")
    def analyze_leak(
        request: LeakRequest,
        reviewer=Depends(reviewer_authorize or deny_access)
    ):

        if case_registry is not None:
            if not isinstance(reviewer, str) or not reviewer.strip():
                raise HTTPException(
                    status_code=403,
                    detail="Authenticated investigator required"
                )

        leak = engines.leak_detector.analyze_leak(
            request.submitted_questions
        )

        attribution = (
            engines.ambiguity_engine.analyze(leak)
        )

        exposure = (
            engines.blast_radius.analyze(leak)
        )

        safe_results = []

        for index, result in enumerate(
            leak.results,
            start=1
        ):

            safe_results.append({

                "question_number": index,

                "status": result.status.value,

                "matched_question_id": (
                    result.matched_question_id
                ),

                "similarity_score": (
                    result.similarity_score
                ),

                "score_margin": result.score_margin,

                "reason": result.reason
            })

        case = None

        if case_registry is not None:
            if leak.matched_question_ids:
                try:
                    case = case_registry.create(
                        leak.matched_question_ids
                    )
                except RuntimeError:
                    raise HTTPException(
                        status_code=503,
                        detail="Investigation capacity reached"
                    ) from None

        if case is not None:

            sentinel.record_event(
                SecurityEvent(
                    event_type=EventType.FORENSIC_CASE_CREATED,
                    actor_id=reviewer,
                    actor_role="AUDITOR",
                    resource_id=case.case_id,
                    outcome=EventOutcome.SUCCESS,
                    description=(
                        "Synthetic forensic investigation created."
                    )
                )
            )

        return {

            **({
                "case_id": case.case_id if case else None,
                "case_status": case.status if case else None
            } if case_registry is not None else {}),

            "leak_analysis": {

                "total_questions": (
                    leak.total_questions
                ),

                "matched_count": (
                    leak.matched_count
                ),

                "uncertain_count": (
                    leak.uncertain_count
                ),

                "unmatched_count": (
                    leak.unmatched_count
                ),

                "match_rate": leak.match_rate,

                "matched_question_ids": (
                    leak.matched_question_ids
                ),

                "results": safe_results,

                "limitations": leak.limitations
            },

            "attribution": attribution.model_dump(
                mode="json"
            ),

            "blast_radius": exposure.model_dump(
                mode="json"
            ),

            "paper_versions": (
                engines.paper_versions
            ),

            "recovery_authorized": False
        }


    if case_registry is not None:

        @router.get("/forensics/cases/{case_id}")
        def get_case(case_id: str):

            case = case_registry.get(case_id)

            if case is None:
                raise HTTPException(
                    status_code=404,
                    detail="Investigation case not found"
                )

            return asdict(case)

        @router.post("/forensics/cases/{case_id}/review")
        def review_case(
            case_id: str,
            request: ReviewRequest,
            reviewer=Depends(reviewer_authorize)
        ):

            if (
                not isinstance(reviewer, str)
                or not reviewer.strip()
            ):
                raise HTTPException(
                    status_code=403,
                    detail="Authenticated reviewer required"
                )

            try:
                case = case_registry.review(
                    case_id,
                    request.reviewed_question_ids,
                    reviewer
                )

            except KeyError:
                raise HTTPException(
                    status_code=404,
                    detail="Investigation case not found"
                ) from None

            except ValueError:
                raise HTTPException(
                    status_code=409,
                    detail="Invalid evidence or case state"
                ) from None

            sentinel.record_event(
                SecurityEvent(
                    event_type=EventType.FORENSIC_CASE_REVIEWED,
                    actor_id=reviewer,
                    actor_role="AUDITOR",
                    resource_id=case.case_id,
                    outcome=EventOutcome.SUCCESS,
                    description=(
                        "Evidence reviewed by authenticated auditor. "
                        "Recovery not automatically authorized."
                    )
                )
            )

            return {
                **asdict(case),
                "recovery_authorized": False
            }

    @router.get("/audit/timeline")
    def audit_timeline(
        actor_id: str | None = None,
        centre_id: str | None = None,
        event_type: EventType | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None
    ):

        checkpoint = None

        public_key = None

        if checkpoint_provider is not None:

            trusted = checkpoint_provider()

            if trusted is not None:

                checkpoint, public_key = trusted

        try:

            return time_machine.reconstruct(

                actor_id=actor_id,

                centre_id=centre_id,

                event_type=event_type,

                start_time=start_time,

                end_time=end_time,

                checkpoint=checkpoint,

                public_key=public_key
            )

        except ValueError:

            raise HTTPException(

                status_code=422,

                detail="Invalid timeline parameters."
            )


    @router.get("/audit/verify")
    def verify_audit():

        trusted = (

            checkpoint_provider()

            if checkpoint_provider is not None

            else None
        )

        if trusted is None:

            raise HTTPException(

                status_code=503,

                detail=(
                    "Trusted audit checkpoint "
                    "is unavailable."
                )
            )

        checkpoint, public_key = trusted

        return time_machine.witness.verify_checkpoint(

            checkpoint,

            public_key
        )


    return router
