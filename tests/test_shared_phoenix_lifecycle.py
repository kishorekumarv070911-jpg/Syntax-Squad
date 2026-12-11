from fastapi.testclient import TestClient

from backend.api.integrated_demo import build_demo


def test_shared_phoenix_lifecycle(monkeypatch):

    for name in (
        "GHOST_AUDIT_CHECKPOINT",
        "GHOST_AUDIT_PUBLIC_KEY",
        "GHOST_AUDIT_KEY_FINGERPRINT",
    ):
        monkeypatch.delenv(name, raising=False)

    app, credentials, _ = build_demo()

    service = app.state.phoenix_service
    registry = app.state.forensic_case_registry

    assert service.registry is registry

    submitted = [
        getattr(q, "text", None)
        or getattr(q, "question_text", None)
        for q in service.papers[0].questions[:20]
    ]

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

        auditor = login("auditor")
        authority = login("authority")

        response = client.post(
            "/api/forensics/analyze",
            headers=auditor,
            json={"submitted_questions": submitted}
        )

        assert response.status_code == 200

        analysis = response.json()
        first_case = analysis["case_id"]

        matched = analysis[
            "leak_analysis"
        ]["matched_question_ids"]

        assert matched

        response = client.post(
            f"/api/forensics/cases/{first_case}/review",
            headers=auditor,
            json={"reviewed_question_ids": matched[:1]}
        )

        assert response.status_code == 200

        print("Forensic review endpoint: PASSED")

        response = client.post(
            "/api/v1/phoenix/review",
            headers=auditor,
            json={
                "submitted_questions": submitted,
                "reviewed_question_ids": matched[:1]
            }
        )

        assert response.status_code == 200, response.text

        second_case = response.json()["case_id"]

        assert second_case != first_case
        assert registry.get_reviewed(second_case) is not None

        print("Phoenix review endpoint: PASSED")

        response = client.get(
            f"/api/forensics/cases/{second_case}",
            headers=auditor
        )

        assert response.status_code == 200
        assert response.json()["status"] == "REVIEWED"

        print("Shared forensic registry: PASSED")

        response = client.get(
            "/api/v1/phoenix/lifecycle",
            headers=auditor
        )

        assert response.status_code == 200

        lifecycle = response.json()

        assert lifecycle["reviewed_cases"] == 2
        assert lifecycle["activation_available"] is False
        assert lifecycle["recovery_window_open"] is False

        print("Shared lifecycle state: PASSED")

        for case_id in (first_case, second_case):

            response = client.post(
                "/api/v1/phoenix/propose",
                headers=authority,
                json={"case_id": case_id}
            )

            assert response.status_code == 409

            assert response.json()["detail"] == (
                "Phoenix recovery window is closed"
            )

        print("Both reviewed cases recognized: PASSED")
        print("Recovery deadline enforcement: PASSED")

        response = client.get(
            "/api/v1/phoenix/status",
            headers=authority
        )

        assert response.status_code == 200
        assert response.json()["active_revision"] == 1
        assert response.json()["pending_proposal_id"] is None

        print("Active examination revision protected: PASSED")
