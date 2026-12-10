
import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.security_routes import build_security_router
from backend.api.security_audit import install_security_audit
from backend.security.audit_store import GhostAuditStore

from test_secure_release import setup_release
from test_release_manager import setup_manager


@pytest.fixture
def setup_audit(setup_manager, tmp_path):

    data = setup_manager

    store = GhostAuditStore(
        tmp_path / "audit_test.db"
    )

    app = FastAPI()

    app.include_router(
        build_security_router(
            data["identity"],
            data["engine"],
            data["manager"]
        )
    )

    install_security_audit(
        app,
        data["identity"],
        data["engine"],
        store
    )

    return TestClient(app), data, store


def test_premature_access_alert(setup_audit):

    client, data, store = setup_audit

    response = client.post(
        "/api/release/authorize",
        headers={
            "Authorization":
                f"Bearer {data['centre_token']}"
        },
        json={
            "qr_token": data["qr_token"]
        }
    )

    assert response.status_code == 403

    event = store.get_events(limit=1)[0]

    assert event["actor_id"] == "C001"
    assert event["actor_role"] == "centre_admin"
    assert event["event_type"] == "PREMATURE_ACCESS_ATTEMPT"
    assert event["risk_level"] == "HIGH"
    assert event["status"] == "DENIED"


def test_failed_login_logged(setup_audit):

    client, data, store = setup_audit

    response = client.post(
        "/api/auth/login",
        json={
            "username": "unknown",
            "password": "invalid-test-password"
        }
    )

    assert response.status_code == 401

    event = store.get_events(limit=1)[0]

    assert event["event_type"] == "LOGIN_DENIED"
    assert event["status"] == "DENIED"


def test_unauthorized_audit_access(setup_audit):

    client, data, store = setup_audit

    response = client.get(
        "/api/security/events",
        headers={
            "Authorization":
                f"Bearer {data['centre_token']}"
        }
    )

    assert response.status_code == 403


def test_authority_audit_access(setup_audit):

    client, data, store = setup_audit

    response = client.get(
        "/api/security/events",
        headers={
            "Authorization":
                f"Bearer {data['authority_token']}"
        }
    )

    assert response.status_code == 200
