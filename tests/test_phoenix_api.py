
"""Phoenix Recovery API tests using synthetic exam data."""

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
from backend.phoenix.api_router import (
    build_reviewed_recovery,
    create_phoenix_router,
)


STATUS_URL = "/api/v1/phoenix/status"
PROPOSE_URL = "/api/v1/phoenix/propose"

HEADERS = {
    "Authorization": "Bearer synthetic-authority"
}


@pytest.fixture(scope="module")
def exam_data():

    bank = generate_question_bank(seed=2026)

    bases, reserve = generate_base_papers(
        bank, seed=2026
    )

    papers = generate_variants(
        bank, bases, reserve, seed=2027
    )

    return bank, bases, reserve, papers


@pytest.fixture(scope="module")
def recovery_result(exam_data):

    bank, bases, reserve, papers = exam_data

    compromised_id = papers[0].questions[0].question_id

    result = build_reviewed_recovery(
        bank=bank,
        bases=bases,
        reserve=reserve,
        papers=papers,
        reviewed_question_ids=[compromised_id],
        clock=lambda: -3600,
    )

    return compromised_id, result


def mock_authority(
    authorization: str | None = Header(default=None),
):

    if authorization is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
        )

    if authorization != "Bearer synthetic-authority":
        raise HTTPException(
            status_code=403,
            detail="Access denied",
        )

    return {"role": "AUTHORITY"}


@pytest.fixture
def client(recovery_result):

    _, recovery = recovery_result

    def status_provider(principal):

        return {
            "status": "READY",
            "active_revision": 1,
            "pending_proposal_id": None,
            "affected_papers": None,
        }

    def propose_for_case(case_id, principal):

        if case_id != "CASE-001":
            return None

        return {
            "proposal_id": "PROP-001",
            "case_id": case_id,
            "status": recovery["status"],
            "affected_papers": recovery["affected_count"],
            "fairness_passed": recovery["fairness"]["passed"],
            "activation_performed": False,
        }

    app = FastAPI()

    app.include_router(
        create_phoenix_router(
            status_provider=status_provider,
            propose_for_case=propose_for_case,
            authorize_status=mock_authority,
            authorize_proposal=mock_authority,
        )
    )

    return TestClient(app)


def test_recovery_status(client):

    response = client.get(
        STATUS_URL,
        headers=HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "READY"
    assert response.json()["active_revision"] == 1


def test_authorized_proposal(client):

    response = client.post(
        PROPOSE_URL,
        headers=HEADERS,
        json={"case_id": "CASE-001"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "PENDING_AUTHORIZATION"
    assert data["affected_papers"] > 0
    assert data["fairness_passed"] is True
    assert data["activation_performed"] is False

    assert "proposed_papers" not in data
    assert "answer_keys" not in data

    print("\nPHOENIX API RESPONSE:")
    print(data)


@pytest.mark.parametrize(
    "method,url",
    [
        ("GET", STATUS_URL),
        ("POST", PROPOSE_URL),
    ],
)
def test_missing_authentication(client, method, url):

    kwargs = {}

    if method == "POST":
        kwargs["json"] = {"case_id": "CASE-001"}

    response = client.request(method, url, **kwargs)

    assert response.status_code == 401


@pytest.mark.parametrize(
    "method,url",
    [
        ("GET", STATUS_URL),
        ("POST", PROPOSE_URL),
    ],
)
def test_unauthorized_access(client, method, url):

    kwargs = {
        "headers": {
            "Authorization": "Bearer unauthorized"
        }
    }

    if method == "POST":
        kwargs["json"] = {"case_id": "CASE-001"}

    response = client.request(method, url, **kwargs)

    assert response.status_code == 403


def test_unknown_case(client):

    response = client.post(
        PROPOSE_URL,
        headers=HEADERS,
        json={"case_id": "UNKNOWN"},
    )

    assert response.status_code == 409


def test_direct_question_submission_rejected(client):

    response = client.post(
        PROPOSE_URL,
        headers=HEADERS,
        json={
            "case_id": "CASE-001",
            "compromised_question_ids": ["Q001"],
        },
    )

    assert response.status_code == 422


def test_empty_case_rejected(client):

    response = client.post(
        PROPOSE_URL,
        headers=HEADERS,
        json={"case_id": ""},
    )

    assert response.status_code == 422


def test_unavailable_recovery_state():

    app = FastAPI()

    app.include_router(
        create_phoenix_router(
            status_provider=lambda principal: None,
            propose_for_case=lambda case, principal: None,
            authorize_status=mock_authority,
            authorize_proposal=mock_authority,
        )
    )

    client = TestClient(app)

    response = client.get(
        STATUS_URL,
        headers=HEADERS,
    )

    assert response.status_code == 503


def test_actual_recovery_constraints(recovery_result):

    compromised_id, result = recovery_result

    recovered = result["proposed_papers"]

    assert len(recovered) == 500
    assert result["affected_count"] > 0
    assert result["fairness"]["passed"]

    assert all(
        len(p.questions) == 90
        for p in recovered
    )

    assert all(
        q.question_id != compromised_id
        for p in recovered
        for q in p.questions
    )

    print("\nPHOENIX RECOVERY VALIDATION:")
    print("Recovered collection:", len(recovered))
    print("Affected papers:", result["affected_count"])
    print("Compromised question removal: PASSED")
    print("Fairness validation: PASSED")


def test_unknown_reviewed_question(exam_data):

    bank, bases, reserve, papers = exam_data

    with pytest.raises(ValueError):

        build_reviewed_recovery(
            bank=bank,
            bases=bases,
            reserve=reserve,
            papers=papers,
            reviewed_question_ids=["UNKNOWN-QUESTION"],
            clock=lambda: -3600,
        )


def test_empty_reviewed_evidence(exam_data):

    bank, bases, reserve, papers = exam_data

    with pytest.raises(ValueError):

        build_reviewed_recovery(
            bank=bank,
            bases=bases,
            reserve=reserve,
            papers=papers,
            reviewed_question_ids=[],
            clock=lambda: -3600,
        )
