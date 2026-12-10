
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

from backend.generation.question_bank import generate_question_bank
from backend.generation.ghost_assembly import assemble_and_seal
from backend.generation.integration import prepare_initial_batch
from backend.generation.integration import external_paper_id
from backend.forensics.team_bridge import build_team_forensic_engines
from backend.forensics.team_bridge import make_investigator_authorizer
from backend.forensics.api_router import create_forensic_router
from backend.monitoring.sentinel import SentinelService
from backend.audit.time_machine import TimeMachine
from pathlib import Path
from threading import Lock
from fastapi import Depends, HTTPException, Response



def build_demo(release_seconds=180, clock=None, app=None):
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

    master_secret = GhostVault.generate_key()
    epoch_key = GhostVault.generate_key()

    shares = GhostSecretSharing.split(master_secret)

    batch = {}

    def load_forensic_bank():
        questions = generate_question_bank(
            seed=secrets.randbits(128)
        )
        batch["questions"] = questions
        return questions

    def seal_generated_batch(papers):
        batch["forensic_engines"] = build_team_forensic_engines(
            batch.pop("questions"),
            papers,
            external_paper_id
        )
        print("Ghost Forensic Intelligence: INITIALIZED")


        release_at = (
            clock().replace(microsecond=0)
            + timedelta(seconds=release_seconds)
        )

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

        packages, wrapped_keys = prepare_initial_batch(
            papers=papers,
            context=context,
            release_engine=engine,
            master_secret=master_secret,
            epoch_key=epoch_key,
            vault=GhostVault,
            blackout=BlackoutMode
        )

        assert len(packages) == 500
        assert len(wrapped_keys) == 500

        batch.update({
            "release_at": release_at,
            "engine": engine,
            "packages": packages,
            "wrapped_keys": wrapped_keys
        })

    print("Generating synthetic examination papers...")

    # Demonstration-only simulated assembly authorization.
    assembly_metrics = assemble_and_seal(
        clock=lambda: -6 * 60 * 60,
        authorize=lambda: True,
        load_bank=load_forensic_bank,
        seal_batch=seal_generated_batch
    )

    release_at = batch["release_at"]
    engine = batch["engine"]
    packages = batch["packages"]
    wrapped_keys = batch["wrapped_keys"]

    expires_at = release_at + timedelta(hours=3)

    print("Ghost Assembly:", assembly_metrics["status"])
    print("Generated papers:", assembly_metrics["paper_count"])
    print("IRT fairness:", assembly_metrics["fairness_passed"])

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

    status_path = "/" if app is None else "/api/demo/status"

    app = app if app is not None else FastAPI(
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

    # Isolated forensic database for this demonstration.
    log_id = "GHOST-" + secrets.token_hex(8)

    db_path = (
        Path.home()
        / ".ghost-paper-demo"
        / f"{log_id}.db"
    )

    db_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    sentinel = SentinelService(db_path)

    time_machine = TimeMachine(
        db_path,
        log_id=log_id
    )

    witness = time_machine.witness

    checkpoint_key = Ed25519PrivateKey.generate()

    checkpoint = witness.create_checkpoint(
        checkpoint_key
    )

    checkpoint_lock = Lock()

    def checkpoint_provider():
        with checkpoint_lock:
            return checkpoint, checkpoint_key.public_key()

    investigator = make_investigator_authorizer(
        identity,
        Role.AUDITOR
    )

    install_security_audit(
        app,
        identity,
        engine,
        audit_store,
        sentinel=sentinel
    )

    app.include_router(
        create_forensic_router(
            sentinel=sentinel,
            engines=batch["forensic_engines"],
            time_machine=time_machine,
            authorize=investigator,
            checkpoint_provider=checkpoint_provider,
            summary_path="/forensics/summary"
        )
    )

    @app.post(
        "/api/audit/checkpoint",
        tags=["Ghost Witness"],
        dependencies=[Depends(investigator)]
    )
    def create_audit_checkpoint(response: Response):
        nonlocal checkpoint

        response.headers["Cache-Control"] = "no-store"

        with checkpoint_lock:
            try:
                checkpoint = witness.create_checkpoint(
                    checkpoint_key,
                    previous_checkpoint=checkpoint
                )
            except ValueError:
                raise HTTPException(
                    status_code=409,
                    detail="Previous checkpoint integrity failed.",
                    headers={"Cache-Control": "no-store"}
                ) from None

            return checkpoint

    print("Ghost Sentinel: INITIALIZED")
    print("Ghost Witness: INITIALIZED")
    print("Time Machine: INITIALIZED")
    print("Forensic APIs: REGISTERED")

    @app.get(status_path)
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
            "scheduled_release": release_at.isoformat(),
            "generation": {
                "status": assembly_metrics["status"],
                "paper_count": int(assembly_metrics["paper_count"]),
                "question_count": len(
                    batch["forensic_engines"].question_bank
                ),
                "fairness_passed": bool(
                    assembly_metrics["fairness_passed"]
                ),
                "maximum_spread": float(
                    assembly_metrics["maximum_spread"]
                ),
                "simulated_assembly": True
            }
        }

    return app, credentials, release_at


def create_app(app=None):

    seconds = int(
        os.getenv("GHOST_DEMO_RELEASE_SECONDS", "180")
    )

    app, credentials, release_at = build_demo(seconds, app=app)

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
