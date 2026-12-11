from datetime import datetime, timedelta, timezone

import pytest

from fastapi.testclient import TestClient

from backend.api.integrated_demo import build_demo


def test_phoenix_recovery_window_rejected():

    with pytest.raises(ValueError):

        build_demo(
            release_seconds=1800,
            phoenix_demo=True
        )


def test_phoenix_startup_recovery(tmp_path, monkeypatch):

    for key in (
        "GHOST_AUDIT_CHECKPOINT",
        "GHOST_AUDIT_PUBLIC_KEY",
        "GHOST_AUDIT_KEY_FINGERPRINT"
    ):
        monkeypatch.delenv(key, raising=False)

    current = [datetime.now(timezone.utc)]

    app, credentials, release_at = build_demo(
        release_seconds=3600,
        clock=lambda: current[0],
        phoenix_demo=True,
        advance_to_assignment=lambda release_at: current.__setitem__(
            0,
            release_at - timedelta(minutes=29)
        )
    )

    with TestClient(app) as client:

        status = client.get("/").json()

        phoenix = status["phoenix_recovery"]

        assert status["encrypted_packages"] == 500
        assert status["release_revision"] == 2
        assert phoenix["paper_count"] == 500
        assert phoenix["affected_count"] > 0

        assert phoenix["status"] == (
            "INITIALIZED_FROM_AUTHORIZED_DEMO_BATCH"
        )

        print("500 recovered encrypted packages: VERIFIED")
        print("Release revision 2: VERIFIED")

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

        authority = login("authority")
        centre = login("admin001")
        other_centre = login("admin002")
        auditor = login("auditor")

        response = client.get("/api/phoenix/status")
        assert response.status_code == 401

        response = client.get(
            "/api/phoenix/status",
            headers=centre
        )
        assert response.status_code == 403

        response = client.get(
            "/api/phoenix/status",
            headers=auditor
        )
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"

        recovery = response.json()

        assert recovery["release_revision"] == 2
        assert recovery["paper_count"] == 500
        assert recovery["affected_count"] > 0
        assert recovery["live_execution_supported"] is False

        print("Phoenix status API: VERIFIED")
        print("Phoenix status access control: PASSED")

        from backend.monitoring.event_store import EventStore
        from backend.monitoring.event_schema import EventType

        store = EventStore(app.state.audit_database_path)

        events = store.list_events()

        recovery_events = [
            event for event in events
            if event.event_type ==
                EventType.PHOENIX_RECOVERY_PREPARED
        ]

        assert len(recovery_events) == 1
        assert recovery_events[0].actor_id == "PHOENIX_DEMO"

        print("Phoenix audit evidence: VERIFIED")


        response = client.post(
            "/api/release/qr",
            headers=authority,
            json={"centre_id": "C001"}
        )

        assert response.status_code == 200
        assert response.json()["size_bytes"] <= 200

        payload = {
            "qr_token": response.json()["qr_token"]
        }

        response = client.post(
            "/api/release/authorize",
            headers=centre,
            json=payload
        )

        assert response.status_code == 403

        print("Premature recovered-paper release: DENIED")

        current[0] = release_at + timedelta(seconds=1)

        response = client.post(
            "/api/release/authorize",
            headers=other_centre,
            json=payload
        )

        assert response.status_code == 403

        print("Cross-centre release: DENIED")

        response = client.post(
            "/api/release/authorize",
            headers=centre,
            json=payload
        )

        assert response.status_code == 200

        paper = response.json()

        assert paper["version"] == 2
        assert paper["paper_version"] in (1, 2)
        assert len(paper["questions"]) == 90

        print("Authorized recovered-batch release: PASSED")
        print("90-question examination paper: VERIFIED")

    print("PHOENIX STARTUP INTEGRATION PASSED")
