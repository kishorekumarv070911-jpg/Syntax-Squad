from backend.api.demo_server import create_app
from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

from backend import config
from backend.database import check_database
from backend.models import (
    HealthResponse,
    ExaminationSpecification,
)


app = FastAPI(
    title=config.APP_NAME,
    version=config.APP_VERSION,
    description=(
        "Synthetic examination security ecosystem "
        "for the GHOST PAPER hackathon project."
    ),
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=False,
        allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.get("/")
def root():
    return {
        "project": config.APP_NAME,
        "message": "GHOST PAPER backend is running",
    }


@app.get(
    "/api/v1/health",
    response_model=HealthResponse
)
def health(response: Response):
    database_connected = check_database()

    if not database_connected:
        response.status_code = 503

    return {
        "application": config.APP_NAME,
        "version": config.APP_VERSION,
        "status": (
            "online" if database_connected else "degraded"
        ),
        "database": (
            "connected"
            if database_connected
            else "unavailable"
        ),
        "environment": "development",
    }


@app.get(
    "/api/v1/specification",
    response_model=ExaminationSpecification
)
def examination_specification():
    return {
        "total_centres": config.TOTAL_CENTRES,
        "online_centres": config.ONLINE_CENTRES,
        "offline_centres": config.OFFLINE_CENTRES,
        "total_questions": config.TOTAL_QUESTIONS,
        "total_topics": config.TOTAL_TOPICS,
        "total_setters": config.TOTAL_SETTERS,
        "total_papers": config.TOTAL_PAPERS,
        "questions_per_paper": config.QUESTIONS_PER_PAPER,
        "max_score_spread": config.MAX_SCORE_SPREAD,
        "total_trustees": config.TOTAL_TRUSTEES,
        "required_approvals": config.REQUIRED_APPROVALS,
        "max_offline_payload_bytes":
            config.MAX_OFFLINE_PAYLOAD_BYTES,
        "data_type": "specification",
    }

# Initialize PHANTOM synthetic security environment.
create_app(app=app)
