from fastapi.testclient import TestClient
from backend.api.integrated_demo import build_demo


def test_generation_router_uses_unified_identity_and_papers():
    app, credentials, _ = build_demo(180)
    with TestClient(app) as client:
        path = "/api/v1/generation/status"
        assert client.get(path).status_code == 401
        login = client.post("/api/auth/login", json={"username": "auditor", "password": credentials["auditor"]})
        assert login.status_code == 200
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}
        status = client.get(path, headers=headers)
        assert status.status_code == 200
        assert status.json()["total_variants"] == 500
        assert status.json()["total_questions"] == 3000
        stats = client.get("/api/v1/generation/statistics", headers=headers)
        assert stats.status_code == 200
        assert stats.json()["unique_variants"] == 500
        fairness = client.get("/api/v1/fairness/report", headers=headers)
        assert fairness.status_code == 200
        assert fairness.json()["maximum_spread"] <= 0.5
        validation = client.get("/api/v1/papers/validation", headers=headers)
        assert validation.status_code == 200
        assert validation.json()["passed"] is True
        dev = client.post("/api/auth/login", json={"username": "developer", "password": credentials["developer"]})
        assert dev.status_code == 200
        assert client.get(path, headers={"Authorization": "Bearer " + dev.json()["access_token"]}).status_code == 403
