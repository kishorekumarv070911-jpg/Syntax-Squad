
"""GHOST PAPER | PHANTOM Demonstration Server."""

import os
import secrets

from datetime import datetime, timedelta, timezone

from fastapi import FastAPI
from backend.security.audit_store import GhostAuditStore
from backend.api.security_audit import install_security_audit

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey
)

from backend.security.authentication import Role
from backend.security.ownership import GhostOwnership
from backend.security.encryption import GhostVault
from backend.security.secret_sharing import GhostSecretSharing
from backend.security.time_lock import TrustedTimeService
from backend.security.secure_release import SecureReleaseEngine

from backend.release.blind_assignment import BlindAssignment
from backend.release.verifiable_assignment import VerifiableAssignment
from backend.release.release_manager import ReleaseManager

from backend.offline.blackout_mode import BlackoutMode
from backend.api.security_routes import build_security_router


def build_demo(release_seconds=180, clock=None):
    """Initialize a synthetic examination environment."""

    if not 10 <= release_seconds <= 1800:
        raise ValueError("Invalid release countdown")

    clock = clock or (
        lambda: datetime.now(timezone.utc)
    )

    context = b"GHOST-PAPER-DEMO-001|version:1"
    version = 1

    identity = GhostOwnership()

    credentials = {}

    def register(username, role, centre_id=None):

        password = secrets.token_urlsafe(18)

        identity.create_user(
            username,
            password,
            role,
            centre_id
        )

        credentials[username] = password

    register("authority", Role.AUTHORITY)
    register("admin001", Role.CENTRE_ADMIN, "C001")
    register("admin002", Role.CENTRE_ADMIN, "C002")
    register("auditor", Role.AUDITOR)
    register("developer", Role.DEVELOPER)

    trustee_keys = {}

    for i in range(1, 6):

        trustee_id = f"TR{i:02d}"

        register(trustee_id, Role.TRUSTEE)

        trustee_keys[trustee_id] = (
            Ed25519PrivateKey.generate()
        )

    release_at = (
        clock().replace(microsecond=0)
        + timedelta(seconds=release_seconds)
    )

    expires_at = release_at + timedelta(hours=3)

    master_secret = GhostVault.generate_key()
    epoch_key = GhostVault.generate_key()

    shares = GhostSecretSharing.split(master_secret)

    time_service = TrustedTimeService(
        release_at,
        epoch_key,
        clock=clock
    )

    engine = SecureReleaseEngine(
        identity,
        {
            name: key.public_key()
            for name, key in trustee_keys.items()
        },
        context,
        time_service
    )

    packages = {}
    wrapped_keys = {}

    # Generate 500 independent encrypted demo packages.

    for i in range(1, 501):

        paper_id = f"P{i:04d}"

        paper_key = GhostVault.generate_key()

        plaintext = (
            "GHOST PAPER | PHANTOM PROTOCOL\n"
            f"Paper ID: {paper_id}\n"
            "Version: 1\n"
            "SYNTHETIC DEMONSTRATION PAPER\n"
        ).encode("utf-8")

        packages[paper_id] = BlackoutMode.prepare_package(
            plaintext,
            paper_id,
            version,
            context,
            paper_key
        )

        wrapped_keys[paper_id] = engine.seal_for_setup(
            paper_key,
            master_secret,
            epoch_key
        )

    assignment = BlindAssignment(
        release_at,
        clock=clock
    )

    assignment.generate(list(packages))

    assignment_key = Ed25519PrivateKey.generate()

    verifier = VerifiableAssignment(
        assignment,
        context,
        assignment_key
    )

    # Simulate three independent trustee submissions.
    # This is demonstration-only key custody.

    for share in shares[:3]:

        trustee_id = share.trustee_id

        token = identity.login(
            trustee_id,
            credentials[trustee_id]
        )

        key = trustee_keys[trustee_id]

        engine.submit_share(
            token,
            share,
            key.sign(engine.approval_message),
            key.sign(engine.share_message(share))
        )

        identity.logout(token)

    manager = ReleaseManager(
        identity=identity,
        engine=engine,
        assignment=assignment,
        verifier=verifier,
        assignment_public_key=assignment_key.public_key(),
        qr_signing_key=Ed25519PrivateKey.generate(),
        context=context,
        version=version,
        packages=packages,
        wrapped_keys=wrapped_keys,
        expires_at=expires_at,
        clock=clock
    )

    app = FastAPI(
        title="GHOST PAPER - PHANTOM Protocol",
        description=(
            "Secure Examination Distribution System. "
            "Synthetic demonstration environment only."
        ),
        version="1.0.0"
    )

    app.include_router(
        build_security_router(
            identity,
            engine,
            manager
        )
    )
    audit_store = GhostAuditStore()

    install_security_audit(
        app,
        identity,
        engine,
        audit_store
    )

    @app.get("/")
    def system_status():

        return {
            "project": "GHOST PAPER",
            "protocol": "PHANTOM",
            "version": "1.0.0",
            "environment": "DEMONSTRATION",
            "status": "OPERATIONAL",
            "encrypted_packages": len(packages),
            "assigned_centres": assignment.get_status()[
                "assigned_centres"
            ],
            "scheduled_release": release_at.isoformat()
        }

    return app, credentials, release_at


def create_app():

    seconds = int(
        os.getenv("GHOST_DEMO_RELEASE_SECONDS", "180")
    )

    app, credentials, release_at = build_demo(seconds)

    print("\n" + "=" * 55)
    print(" GHOST PAPER | PHANTOM PROTOCOL")
    print(" SECURE EXAMINATION DISTRIBUTION SYSTEM")
    print("=" * 55)

    print("Environment: SYNTHETIC DEMO")
    print("Encrypted packages: 500")
    print("Assigned centres: 500")
    print("Simulated trustee approvals: 3/5")
    print("Release time UTC:", release_at.isoformat())

    print("\nTEMPORARY LOCAL DEMO CREDENTIALS")

    for username in [
        "authority",
        "admin001",
        "admin002",
        "auditor",
        "developer"
    ]:
        print(f"{username}: {credentials[username]}")

    print("\nAPI: http://127.0.0.1:8000")
    print("Documentation: http://127.0.0.1:8000/docs")
    print("=" * 55 + "\n")

    return app
