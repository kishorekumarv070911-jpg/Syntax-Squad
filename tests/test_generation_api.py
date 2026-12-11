
"""Generation dashboard API integration tests."""

from time import perf_counter

import pytest

from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

from backend.generation.question_bank import (
    generate_question_bank,
)
from backend.generation.base_papers import (
    generate_base_papers,
)
from backend.generation.variants import (
    generate_variants,
)
from backend.generation.api_router import (
    build_generation_snapshot,
    create_generation_router,
)


ENDPOINTS = [
    ("/api/v1/generation/status", "status"),
    ("/api/v1/generation/statistics", "statistics"),
    ("/api/v1/fairness/report", "fairness"),
    ("/api/v1/papers/validation", "validation"),
]


@pytest.fixture(scope="module")
def snapshot():

    start = perf_counter()

    bank = generate_question_bank(seed=2026)

    bases, reserve = generate_base_papers(
        bank, seed=2026
    )

    papers = generate_variants(
        bank, bases, reserve, seed=2027
    )

    elapsed = perf_counter() - start

    return build_generation_snapshot(
        bank,
        bases,
        reserve,
        papers,
        generation_seconds=elapsed,
    )


def mock_authorizer(
    authorization: str | None = Header(default=None),
):
    """Simulated authorization for API tests only."""

    if authorization is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
        )

    if authorization != "Bearer synthetic-test-token":
        raise HTTPException(
            status_code=403,
            detail="Access denied",
        )


@pytest.fixture
def client(snapshot):

    app = FastAPI()

    app.include_router(
        create_generation_router(
            snapshot_provider=lambda: snapshot,
            authorize=mock_authorizer,
        )
    )

    return TestClient(app)


HEADERS = {
    "Authorization": "Bearer synthetic-test-token"
}


@pytest.mark.parametrize("endpoint,key", ENDPOINTS)
def test_authorized_response(
    client, snapshot, endpoint, key
):

    response = client.get(
        endpoint,
        headers=HEADERS,
    )

    assert response.status_code == 200
    assert response.json() == snapshot[key]


@pytest.mark.parametrize("endpoint,key", ENDPOINTS)
def test_missing_authentication(
    client, endpoint, key
):

    response = client.get(endpoint)

    assert response.status_code == 401


@pytest.mark.parametrize("endpoint,key", ENDPOINTS)
def test_unauthorized_access(
    client, endpoint, key
):

    response = client.get(
        endpoint,
        headers={
            "Authorization": "Bearer invalid"
        },
    )

    assert response.status_code == 403


@pytest.mark.parametrize("endpoint,key", ENDPOINTS)
def test_unavailable_snapshot(endpoint, key):

    app = FastAPI()

    app.include_router(
        create_generation_router(
            snapshot_provider=lambda: None,
            authorize=mock_authorizer,
        )
    )

    client = TestClient(app)

    response = client.get(
        endpoint,
        headers=HEADERS,
    )

    assert response.status_code == 503


def test_generation_constraints(snapshot):

    assert snapshot["validation"]["passed"]
    assert snapshot["validation"]["valid_papers"] == 500
    assert snapshot["validation"]["invalid_papers"] == 0

    assert snapshot["statistics"]["total_questions"] == 3000
    assert snapshot["statistics"]["unique_variants"] == 500

    assert snapshot["fairness"]["passed"]
    assert snapshot["fairness"]["maximum_spread"] <= 0.5

    assert snapshot["status"]["generation_time_seconds"] > 0
