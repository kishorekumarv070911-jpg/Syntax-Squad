import secrets

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.generation.question_bank import generate_question_bank
from backend.generation.base_papers import generate_base_papers
from backend.generation.variants import generate_variants

from backend.security.authentication import Role
from backend.security.ownership import GhostOwnership

from backend.forensics.case_registry import ForensicCaseRegistry
from backend.forensics.phoenix_bridge import PhoenixCaseService
from backend.forensics.team_bridge import make_role_principal_authorizer

from backend.phoenix.api_router import create_phoenix_router


def test_successful_reviewed_recovery():

    bank = generate_question_bank(seed=2026)

    bases, reserve = generate_base_papers(
        bank, seed=2026
    )

    papers = generate_variants(
        bank, bases, reserve, seed=2027
    )

    compromised_id = (
        papers[0].questions[0].question_id
    )

    registry = ForensicCaseRegistry()

    case = registry.create([compromised_id])

    # Explicit synthetic test clock.
    offset = [-3600]

    service = PhoenixCaseService(
        registry=registry,
        bank=bank,
        bases=bases,
        reserve=reserve,
        papers=papers,
        clock=lambda: offset[0]
    )

    identity = GhostOwnership()

    password = secrets.token_urlsafe(24)

    identity.create_user(
        "authority",
        password,
        Role.AUTHORITY
    )

    token = identity.login(
        "authority",
        password
    )

    authorize = make_role_principal_authorizer(
        identity,
        Role.AUTHORITY
    )

    app = FastAPI()

    app.include_router(
        create_phoenix_router(
            status_provider=service.status,
            propose_for_case=service.propose,
            authorize_status=authorize,
            authorize_proposal=authorize
        )
    )

    headers = {
        "Authorization": "Bearer " + token
    }

    payload = {
        "case_id": case.case_id
    }

    url = "/api/v1/phoenix/propose"

    with TestClient(app) as client:

        response = client.post(
            url,
            headers=headers,
            json=payload
        )

        assert response.status_code == 409

        print("Unreviewed evidence rejected: PASSED")

        # Controlled synthetic reviewer fixture.
        registry.review(
            case.case_id,
            [compromised_id],
            "synthetic-auditor"
        )

        response = client.post(
            url,
            headers=headers,
            json=payload
        )

        assert response.status_code == 200, response.text

        result = response.json()

        assert result["status"] == "PENDING_AUTHORIZATION"
        assert result["affected_papers"] > 0
        assert result["fairness_passed"] is True
        assert result["activation_performed"] is False

        assert "proposed_papers" not in result
        assert "answer_keys" not in result

        print("Reviewed recovery proposal: PASSED")
        print("Affected papers:", result["affected_papers"])
        print("Fairness validation: PASSED")
        print("Automatic activation prevented: PASSED")

        response = client.post(
            url,
            headers=headers,
            json=payload
        )

        assert response.status_code == 200

        assert response.json()["proposal_id"] == (
            result["proposal_id"]
        )

        print("Duplicate proposal prevention: PASSED")

        another_case = registry.create(
            [compromised_id]
        )

        registry.review(
            another_case.case_id,
            [compromised_id],
            "synthetic-auditor"
        )

        response = client.post(
            url,
            headers=headers,
            json={"case_id": another_case.case_id}
        )

        assert response.status_code == 409

        print("Conflicting proposal rejected: PASSED")

        offset[0] = -1800

        response = client.post(
            url,
            headers=headers,
            json=payload
        )

        assert response.status_code == 409

        print("Recovery deadline enforced: PASSED")

        response = client.get(
            "/api/v1/phoenix/status",
            headers=headers
        )

        assert response.status_code == 200

        status = response.json()

        assert status["active_revision"] == 1

        assert status["status"] == (
            "PENDING_AUTHORIZATION"
        )

        print("Active examination papers unchanged: PASSED")
