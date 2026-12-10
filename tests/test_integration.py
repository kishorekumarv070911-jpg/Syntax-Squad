from fastapi.testclient import TestClient

from backend import database
from backend.main import app


client = TestClient(app)


def test_root():
    response = client.get("/")

    assert response.status_code == 200
    assert "GHOST PAPER" in response.json()["project"]


def test_health(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database, "RUNTIME_DIR", tmp_path
    )
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "test.db"
    )

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "online"
    assert response.json()["database"] == "connected"


def test_examination_specification():
    response = client.get("/api/v1/specification")

    assert response.status_code == 200

    data = response.json()

    assert data["total_centres"] == 500
    assert data["online_centres"] == 400
    assert data["offline_centres"] == 100

    assert (
        data["online_centres"] +
        data["offline_centres"] == data["total_centres"]
    )

    assert data["total_questions"] == 3000
    assert data["total_papers"] == 500
    assert data["questions_per_paper"] == 90
    assert data["max_score_spread"] == 0.5
    assert data["required_approvals"] == 3
    assert data["max_offline_payload_bytes"] == 200
    assert data["data_type"] == "specification"


def test_database_failure(monkeypatch):
    monkeypatch.setattr(
        "backend.main.check_database",
        lambda: False
    )

    response = client.get("/api/v1/health")

    assert response.status_code == 503
    assert response.json()["status"] == "degraded"