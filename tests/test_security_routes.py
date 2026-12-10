
import pytest
import secrets

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.security.authentication import Role
from backend.api.security_routes import build_security_router

from test_secure_release import setup_release

from test_release_manager import (
    setup_manager,
    authorize,
    PAPER
)


@pytest.fixture
def setup_api(setup_manager):

    data = setup_manager

    app = FastAPI(title="GHOST PAPER")

    app.include_router(
        build_security_router(
            data["identity"],
            data["engine"],
            data["manager"]
        )
    )

    return TestClient(app), data


def headers(token):

    return {
        "Authorization": f"Bearer {token}"
    }


def test_valid_login(setup_api):

    client, data = setup_api

    password = secrets.token_urlsafe(24)

    data["identity"].create_user(
        "auditor01",
        password,
        Role.AUDITOR
    )

    response = client.post(
        "/api/auth/login",
        json={
            "username": "auditor01",
            "password": password
        }
    )

    assert response.status_code == 200
    assert response.json()["role"] == "auditor"
    assert "access_token" in response.json()


def test_invalid_login(setup_api):

    client, data = setup_api

    response = client.post(
        "/api/auth/login",
        json={
            "username": "unknown",
            "password": "invalid"
        }
    )

    assert response.status_code == 401


def test_unauthenticated_request(setup_api):

    client, data = setup_api

    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_centre_identity(setup_api):

    client, data = setup_api

    response = client.get(
        "/api/auth/me",
        headers=headers(data["centre_token"])
    )

    assert response.status_code == 200
    assert response.json()["centre_id"] == "C001"


def test_release_status(setup_api):

    client, data = setup_api

    response = client.get(
        "/api/release/status",
        headers=headers(data["authority_token"])
    )

    assert response.status_code == 200
    assert response.json()["status"] == "LOCKED"


def test_early_release_denied(setup_api):

    client, data = setup_api

    response = client.post(
        "/api/release/authorize",
        headers=headers(data["centre_token"]),
        json={"qr_token": data["qr_token"]}
    )

    assert response.status_code == 403


def test_successful_release(setup_api):

    client, data = setup_api

    authorize(data)

    response = client.post(
        "/api/release/authorize",
        headers=headers(data["centre_token"]),
        json={"qr_token": data["qr_token"]}
    )

    assert response.status_code == 200
    assert response.content == PAPER
    assert response.headers["cache-control"] == "no-store"


def test_unauthorized_qr_issuance(setup_api):

    client, data = setup_api

    response = client.post(
        "/api/release/qr",
        headers=headers(data["centre_token"]),
        json={"centre_id": "C002"}
    )

    assert response.status_code == 403


def test_revocation_blocks_session(setup_api):

    client, data = setup_api

    response = client.post(
        "/api/ownership/revoke",
        headers=headers(data["authority_token"]),
        json={"username": "admin001"}
    )

    assert response.status_code == 200

    response = client.get(
        "/api/auth/me",
        headers=headers(data["centre_token"])
    )

    assert response.status_code == 401


def test_logout(setup_api):

    client, data = setup_api

    response = client.post(
        "/api/auth/logout",
        headers=headers(data["centre_token"])
    )

    assert response.status_code == 200

    response = client.get(
        "/api/auth/me",
        headers=headers(data["centre_token"])
    )

    assert response.status_code == 401
