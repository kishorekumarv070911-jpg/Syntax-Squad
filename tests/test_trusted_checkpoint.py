import json
import secrets
import sqlite3

from contextlib import closing

import pytest

from fastapi.testclient import TestClient

from cryptography.hazmat.primitives import serialization

from backend.api.integrated_demo import build_demo

from backend.audit import trusted_checkpoint as tc


def test_trusted_checkpoint_workflow(tmp_path, monkeypatch):

    private_path = tmp_path / "signing-private.pem"
    public_path = tmp_path / "signing-public.pem"
    checkpoint_path = tmp_path / "checkpoint.json"

    password = secrets.token_urlsafe(32)

    monkeypatch.setattr(
        tc,
        "getpass",
        lambda prompt: password
    )

    tc.initialize_keys(private_path, public_path)

    public_key = serialization.load_pem_public_key(
        public_path.read_bytes()
    )

    fingerprint = tc.public_key_fingerprint(public_key)

    with pytest.raises(ValueError):

        tc.TrustedCheckpointProvider(
            checkpoint_path,
            public_path,
            "0" * 64
        )

    print("Incorrect public key fingerprint: REJECTED")

    monkeypatch.setenv(
        "GHOST_AUDIT_CHECKPOINT",
        str(checkpoint_path)
    )

    monkeypatch.setenv(
        "GHOST_AUDIT_PUBLIC_KEY",
        str(public_path)
    )

    monkeypatch.setenv(
        "GHOST_AUDIT_KEY_FINGERPRINT",
        fingerprint
    )

    app, credentials, release_at = build_demo(
        release_seconds=1800
    )

    database_path = app.state.audit_database_path
    log_id = app.state.audit_log_id

    with TestClient(app) as client:

        def login():

            response = client.post(
                "/api/auth/login",
                json={
                    "username": "auditor",
                    "password": credentials["auditor"]
                }
            )

            assert response.status_code == 200

            return {
                "Authorization":
                    "Bearer " + response.json()["access_token"]
            }

        headers = login()

        response = client.get(
            "/api/audit/verify",
            headers=headers
        )

        assert response.status_code == 503

        print("Missing checkpoint: REJECTED")

        tc.sign_checkpoint(
            database_path,
            log_id,
            private_path,
            checkpoint_path
        )

        preserved = checkpoint_path.read_bytes()

        response = client.get(
            "/api/audit/verify",
            headers=headers
        )

        assert response.status_code == 200

        result = response.json()

        assert result["valid"] is True
        assert result["status"] == "VERIFIED"

        assert checkpoint_path.read_bytes() == preserved

        print("Valid checkpoint: VERIFIED")
        print("Automatic re-signing: NOT PERFORMED")

        login()

        response = client.get(
            "/api/audit/verify",
            headers=headers
        )

        assert response.status_code == 200
        assert response.json()["status"] == "VERIFIED_PREFIX"

        print("New audit records: VERIFIED_PREFIX")

        invalid = json.loads(preserved)

        invalid["signature"] = "0" * 128

        checkpoint_path.write_text(
            json.dumps(invalid),
            encoding="utf-8"
        )

        response = client.get(
            "/api/audit/verify",
            headers=headers
        )

        assert response.status_code == 200
        assert response.json()["valid"] is False
        assert response.json()["status"] == "INVALID_SIGNATURE"

        print("Invalid signature: REJECTED")

        checkpoint_path.write_bytes(preserved)

        # Modify only the isolated synthetic test database.

        with closing(
            sqlite3.connect(database_path)
        ) as db, db:

            sequence, original = db.execute(
                "SELECT sequence, event_json "
                "FROM student3_security_events "
                "ORDER BY sequence LIMIT 1"
            ).fetchone()

            modified = json.loads(original)

            modified["description"] = (
                "Synthetic integrity test modification"
            )

            db.execute(
                "UPDATE student3_security_events "
                "SET event_json = ? WHERE sequence = ?",
                (json.dumps(modified), sequence)
            )

        response = client.get(
            "/api/audit/verify",
            headers=headers
        )

        assert response.status_code == 200
        assert response.json()["valid"] is False
        assert response.json()["status"] == "INTEGRITY_MISMATCH"

        print("Modified audit record: DETECTED")

        with pytest.raises(ValueError):

            tc.sign_checkpoint(
                database_path,
                log_id,
                private_path,
                checkpoint_path
            )

        assert checkpoint_path.read_bytes() == preserved

        print("Re-signing corrupted history: REJECTED")

    print()
    print("TRUSTED CHECKPOINT WORKFLOW PASSED")
