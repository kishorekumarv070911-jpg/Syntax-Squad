from fastapi.testclient import TestClient

from backend.api.integrated_demo import build_demo


def test_ghost_bait_runtime(monkeypatch):

    for key in (
        "GHOST_AUDIT_CHECKPOINT",
        "GHOST_AUDIT_PUBLIC_KEY",
        "GHOST_AUDIT_KEY_FINGERPRINT"
    ):
        monkeypatch.delenv(key, raising=False)

    app, credentials, release_at = build_demo(
        release_seconds=1800
    )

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
        centre = login("admin001")

        response = client.get(
            "/api/security/canaries"
        )

        assert response.status_code == 401

        response = client.get(
            "/api/security/canaries",
            headers=centre
        )

        assert response.status_code == 403

        response = client.get(
            "/api/security/canaries",
            headers=auditor
        )

        assert response.status_code == 200

        data = response.json()

        assert data["synthetic_only"] is True

        decoys = data["decoys"]

        assert len(decoys) > 0

        resource_id = decoys[0]["resource_id"]

        print("Synthetic decoy listing: PASSED")

        payload = {
            "resource_id": resource_id
        }

        response = client.post(
            "/api/security/canaries/simulate",
            headers=centre,
            json=payload
        )

        assert response.status_code == 403

        print("Unauthorized simulation access: DENIED")

        response = client.post(
            "/api/security/canaries/simulate",
            headers=auditor,
            json={"resource_id": "INVALID-DECOY"}
        )

        assert response.status_code == 404

        print("Unknown decoy rejection: PASSED")

        response = client.post(
            "/api/security/canaries/simulate",
            headers=auditor,
            json=payload
        )

        assert response.status_code == 200

        result = response.json()

        assert result["synthetic_only"] is True

        alert = result["alert"]

        assert alert["event_type"] == "CANARY_TRIGGERED"
        assert alert["risk_level"] == "HIGH"

        print("Ghost Bait trigger: PASSED")
        print("HIGH-risk alert generation: PASSED")

        response = client.get(
            "/api/security/alerts",
            headers=auditor,
            params={"risk_level": "HIGH"}
        )

        assert response.status_code == 200

        assert any(
            item["event_id"] == alert["event_id"]
            for item in response.json()
        )

        print("Sentinel alert integration: PASSED")

        response = client.get(
            "/api/audit/timeline",
            headers=auditor,
            params={
                "event_type": "CANARY_TRIGGERED"
            }
        )

        assert response.status_code == 200

        assert alert["event_id"] in response.text

        print("Audit timeline integration: PASSED")

    print("GHOST BAIT RUNTIME INTEGRATION PASSED")
