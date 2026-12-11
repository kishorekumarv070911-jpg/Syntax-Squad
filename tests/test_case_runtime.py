from fastapi.testclient import TestClient

from backend.api.integrated_demo import build_demo


def test_authenticated_case_review(monkeypatch):

    for name in (
        "GHOST_AUDIT_CHECKPOINT",
        "GHOST_AUDIT_PUBLIC_KEY",
        "GHOST_AUDIT_KEY_FINGERPRINT",
    ):
        monkeypatch.delenv(name, raising=False)

    app, credentials, _ = build_demo()

    registry = app.state.forensic_case_registry

    # Controlled synthetic test fixture.
    case = registry.create(["Q001", "Q002"])

    url = f"/api/forensics/cases/{case.case_id}/review"

    evidence = {
        "reviewed_question_ids": ["Q001"]
    }

    with TestClient(app) as client:

        def login(username):

            response = client.post(
                "/api/auth/login",
                json={
                    "username": username,
                    "password": credentials[username],
                }
            )

            assert response.status_code == 200

            return {
                "Authorization":
                    "Bearer " + response.json()["access_token"]
            }

        response = client.post(url, json=evidence)
        assert response.status_code == 401

        for username in (
            "developer",
            "admin001",
            "authority",
        ):
            response = client.post(
                url,
                headers=login(username),
                json=evidence
            )
            assert response.status_code == 403

        auditor = login("auditor")

        response = client.post(
            url,
            headers=auditor,
            json={
                "reviewed_question_ids": ["Q999"]
            }
        )

        assert response.status_code == 409

        response = client.post(
            url,
            headers=auditor,
            json={
                **evidence,
                "reviewed_by": "fake-reviewer"
            }
        )

        assert response.status_code == 422

        response = client.post(
            url,
            headers=auditor,
            json=evidence
        )

        assert response.status_code == 200

        result = response.json()

        assert result["status"] == "REVIEWED"
        assert result["reviewed_by"] == "auditor"
        assert result["reviewed_question_ids"] == ["Q001"]
        assert result["recovery_authorized"] is False

        response = client.post(
            url,
            headers=auditor,
            json=evidence
        )

        assert response.status_code == 409

        print("Unauthenticated access rejection: PASSED")
        print("Unauthorized role rejection: PASSED")
        print("Unrelated evidence rejection: PASSED")
        print("Fake reviewer identity rejection: PASSED")
        print("Authenticated auditor review: PASSED")
        print("Automatic recovery prevention: PASSED")
        print("Repeated review rejection: PASSED")
