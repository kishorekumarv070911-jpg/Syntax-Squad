from fastapi.testclient import TestClient

from backend.api.integrated_demo import build_demo


def test_leak_to_reviewed_case(monkeypatch):

    for name in (
        "GHOST_AUDIT_CHECKPOINT",
        "GHOST_AUDIT_PUBLIC_KEY",
        "GHOST_AUDIT_KEY_FINGERPRINT",
    ):
        monkeypatch.delenv(name, raising=False)

    app, credentials, _ = build_demo()

    service = app.state.phoenix_service

    questions = service.papers[0].questions[:20]

    submitted = []

    for question in questions:

        text = (
            getattr(question, "text", None)
            or getattr(question, "question_text", None)
        )

        assert isinstance(text, str), (
            "Question text field could not be identified"
        )

        submitted.append(text)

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
            json={
                "submitted_questions": submitted
            }
        )

        assert response.status_code == 200, response.text

        result = response.json()

        matched = result["leak_analysis"]["matched_question_ids"]

        assert len(matched) > 0

        assert result["recovery_authorized"] is False

        case_id = result["case_id"]

        assert case_id is not None

        assert result["case_status"] == "PENDING_REVIEW"

        print("AI leak detection: PASSED")
        print("Matched questions:", len(matched))
        print("Automatic case creation: PASSED")

        case_url = f"/api/forensics/cases/{case_id}"

        response = client.get(
            case_url,
            headers=auditor
        )

        assert response.status_code == 200

        case = response.json()

        assert set(
            case["candidate_question_ids"]
        ) == set(matched)

        assert case["reviewed_question_ids"] == []

        print("Case evidence consistency: PASSED")

        response = client.post(
            "/api/v1/phoenix/propose",
            headers=authority,
            json={"case_id": case_id}
        )

        assert response.status_code == 409

        print("Unreviewed recovery rejected: PASSED")

        response = client.post(
            case_url + "/review",
            headers=auditor,
            json={
                "reviewed_question_ids": matched[:1]
            }
        )

        assert response.status_code == 200

        reviewed = response.json()

        assert reviewed["status"] == "REVIEWED"
        assert reviewed["reviewed_by"] == "auditor"
        assert reviewed["recovery_authorized"] is False

        print("Authenticated evidence review: PASSED")
        print("Automatic recovery prevented: PASSED")

        response = client.post(
            "/api/v1/phoenix/propose",
            headers=authority,
            json={"case_id": case_id}
        )

        assert response.status_code == 409

        assert response.json()["detail"] == (
            "Phoenix recovery window is closed"
        )

        print("Recovery time restriction: PASSED")

        response = client.get(
            "/api/security/alerts",
            headers=auditor
        )

        assert response.status_code == 200

        alerts = response.json()

        event_types = {
            alert["event_type"]
            for alert in alerts
        }

        assert "FORENSIC_CASE_CREATED" in event_types
        assert "FORENSIC_CASE_REVIEWED" in event_types
        assert "PHOENIX_PROPOSAL_DENIED" in event_types

        for alert in alerts:

            if alert["event_type"] in (
                "FORENSIC_CASE_CREATED",
                "FORENSIC_CASE_REVIEWED"
            ):
                assert alert["actor_id"] == "auditor"

            if alert["event_type"] == "PHOENIX_PROPOSAL_DENIED":
                assert alert["actor_id"] == "authority"
                assert alert["risk_level"] == "MEDIUM"

        print("Investigation audit logging: PASSED")
        print("Authenticated actor attribution: PASSED")
        print("Phoenix denial risk classification: PASSED")
