from fastapi.testclient import TestClient

from backend.api.integrated_demo import build_demo


def test_phoenix_runtime_authorization(monkeypatch):

    for name in (
        "GHOST_AUDIT_CHECKPOINT",
        "GHOST_AUDIT_PUBLIC_KEY",
        "GHOST_AUDIT_KEY_FINGERPRINT",
    ):
        monkeypatch.delenv(name, raising=False)

    app, credentials, _ = build_demo(
        release_seconds=180
    )

    registry = app.state.forensic_case_registry
    service = app.state.phoenix_service

    question_id = (
        service.papers[0].questions[0].question_id
    )

    case = registry.create([question_id])

    status_url = "/api/v1/phoenix/status"
    propose_url = "/api/v1/phoenix/propose"

    payload = {"case_id": case.case_id}

    with TestClient(app) as client:

        def login(username):

            response = client.post(
                "/api/auth/login",
                json={
                    "username": username,
                    "password": credentials[username]
                }
            )

            assert response.status_code == 200

            return {
                "Authorization":
                    "Bearer " + response.json()["access_token"]
            }

        assert client.get(
            status_url
        ).status_code == 401

        assert client.post(
            propose_url,
            json=payload
        ).status_code == 401

        print("Missing authentication rejected: PASSED")

        for username in (
            "developer",
            "admin001",
            "auditor"
        ):

            headers = login(username)

            expected_status = (
                200 if username == "auditor" else 403
            )

            assert client.get(
                status_url,
                headers=headers
            ).status_code == expected_status

            assert client.post(
                propose_url,
                headers=headers,
                json=payload
            ).status_code == 403

        print("Unauthorized roles rejected: PASSED")

        authority = login("authority")
        auditor = login("auditor")

        response = client.get(
            status_url,
            headers=authority
        )

        assert response.status_code == 200
        assert response.json()["active_revision"] == 1

        print("Authority status access: PASSED")

        response = client.post(
            propose_url,
            headers=authority,
            json={"case_id": "UNKNOWN-CASE"}
        )

        assert response.status_code == 409

        print("Unknown case rejected: PASSED")

        response = client.post(
            propose_url,
            headers=authority,
            json=payload
        )

        assert response.status_code == 409

        print("Unreviewed evidence rejected: PASSED")

        response = client.post(
            propose_url,
            headers=authority,
            json={
                **payload,
                "compromised_question_ids": [
                    question_id
                ]
            }
        )

        assert response.status_code == 422

        print("Direct question submission rejected: PASSED")

        response = client.post(
            f"/api/forensics/cases/{case.case_id}/review",
            headers=auditor,
            json={
                "reviewed_question_ids": [question_id]
            }
        )

        assert response.status_code == 200
        assert response.json()["recovery_authorized"] is False

        print("Authenticated evidence review: PASSED")

        response = client.post(
            propose_url,
            headers=authority,
            json=payload
        )

        assert response.status_code == 409

        assert response.json()["detail"] == (
            "Phoenix recovery window is closed"
        )

        print("Late recovery prevented: PASSED")

        response = client.get(
            status_url,
            headers=authority
        )

        assert response.json()["active_revision"] == 1

        assert response.json()["pending_proposal_id"] is None

        print("Active paper revision unchanged: PASSED")
