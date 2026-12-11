import hashlib

from fastapi.testclient import TestClient

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from backend.api.integrated_demo import build_demo
from backend.audit.ghost_witness import GhostWitness


def test_central_trusted_checkpoint(monkeypatch, tmp_path):

    # Temporary synthetic test signing key.
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key()

    public_path = tmp_path / "public.pem"
    checkpoint_path = tmp_path / "checkpoint.json"

    public_path.write_bytes(
        public_key.public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo
        )
    )

    fingerprint = hashlib.sha256(
        public_key.public_bytes(
            serialization.Encoding.Raw,
            serialization.PublicFormat.Raw
        )
    ).hexdigest()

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

    app, credentials, _ = build_demo()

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

        url = "/api/audit/verify"

        assert client.get(url).status_code == 401

        assert client.get(
            url, headers=authority
        ).status_code == 403

        assert client.get(
            url, headers=auditor
        ).status_code == 503

        print("Audit authentication: PASSED")
        print("Missing checkpoint rejected: PASSED")

        service = app.state.phoenix_service

        submitted = []

        for question in service.papers[0].questions[:20]:

            text = (
                getattr(question, "text", None)
                or getattr(question, "question_text", None)
            )

            assert isinstance(text, str)
            submitted.append(text)

        response = client.post(
            "/api/forensics/analyze",
            headers=auditor,
            json={"submitted_questions": submitted}
        )

        assert response.status_code == 200

        analysis = response.json()

        case_id = analysis["case_id"]

        matched = analysis[
            "leak_analysis"
        ]["matched_question_ids"]

        response = client.post(
            f"/api/forensics/cases/{case_id}/review",
            headers=auditor,
            json={
                "reviewed_question_ids": matched[:1]
            }
        )

        assert response.status_code == 200

        response = client.post(
            "/api/v1/phoenix/propose",
            headers=authority,
            json={"case_id": case_id}
        )

        assert response.status_code == 409

        witness = GhostWitness(
            app.state.audit_database_path,
            log_id=app.state.audit_log_id
        )

        checkpoint = witness.create_checkpoint(
            private_key
        )

        checkpoint_path.write_text(
            checkpoint.model_dump_json(),
            encoding="utf-8"
        )

        response = client.get(
            url, headers=auditor
        )

        assert response.status_code == 200

        result = response.json()

        assert result["valid"] is True
        assert result["status"] == "VERIFIED"
        assert result["unverified_tail"] == 0

        assert result["verified_records"] == (
            result["current_records"]
        )

        assert result["verified_records"] >= 5

        print("Signed central checkpoint: PASSED")
        print("Verified records:", result["verified_records"])

        # Generate another legitimate synthetic audit event.
        response = client.post(
            "/api/v1/phoenix/propose",
            headers=authority,
            json={"case_id": case_id}
        )

        assert response.status_code == 409

        response = client.get(
            url, headers=auditor
        )

        assert response.status_code == 200

        result = response.json()

        assert result["status"] == "VERIFIED_PREFIX"
        assert result["unverified_tail"] > 0

        print("Signed prefix verification: PASSED")
        print("Unverified new events:", result["unverified_tail"])
