
"""GHOST PAPER | PHANTOM Demonstration Server."""

import os
import secrets
import math
from time import perf_counter

from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Depends, Response, HTTPException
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



from pathlib import Path
from tempfile import TemporaryDirectory

from backend.generation.api_router import build_generation_snapshot, create_generation_router
from backend.generation.question_bank import generate_question_bank
from backend.generation.base_papers import generate_base_papers
from backend.generation.variants import generate_variants
from backend.generation.signed_dna import build_signed_registry
from backend.generation.forensic_adapter import build_forensic_snapshot

from backend.generation.integration import (
    external_paper_id,
    prepare_initial_batch
)

from backend.forensics.team_bridge import (
    build_team_forensic_engines,
    make_investigator_authorizer
)

from backend.monitoring.sentinel import SentinelService

from backend.monitoring.event_schema import (
    SecurityEvent,
    EventType,
    EventOutcome
)
from backend.monitoring.security_audit_bridge import SecurityAuditBridge
from backend.audit.time_machine import TimeMachine
from backend.audit.trusted_checkpoint import TrustedCheckpointProvider

from backend.phoenix.demo_startup import prepare_demo_proposal

from backend.phoenix.release_batch import (
    prepare_recovery_batch,
    check_recovery_window
)
from backend.forensics.api_router import create_forensic_router
from backend.forensics.case_registry import ForensicCaseRegistry
from backend.forensics.phoenix_bridge import PhoenixCaseService
from backend.forensics.team_bridge import make_role_principal_authorizer


def build_demo(
    release_seconds=180,
    clock=None,
    *,
    phoenix_demo=False,
    advance_to_assignment=None
):
    """Initialize a synthetic examination environment."""

    if phoenix_demo:

        if not 1801 <= release_seconds <= 21600:
            raise ValueError(
                "Phoenix requires an open recovery preparation window"
            )

    elif not 10 <= release_seconds <= 1800:
        raise ValueError("Invalid release countdown")

    if phoenix_demo and clock is None:

        from time import monotonic

        anchor = [datetime.now(timezone.utc)]
        started = [monotonic()]

        def clock():

            return anchor[0] + timedelta(
                seconds=monotonic() - started[0]
            )

        def advance_to_assignment(release_at):

            anchor[0] = max(
                clock(),
                release_at - timedelta(minutes=29)
            )

            started[0] = monotonic()

        print(
            "Phoenix synthetic simulation clock enabled.",
            flush=True
        )

    elif phoenix_demo and advance_to_assignment is None:

        raise ValueError(
            "Custom Phoenix clock requires explicit phase transition"
        )

    else:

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


    print("Generating synthetic question bank...", flush=True)
    generation_start = perf_counter()
    bank = generate_question_bank()

    print("Generating base papers...", flush=True)
    bases, reserve = generate_base_papers(bank)

    print("Generating 500 paper variants...", flush=True)
    variants = generate_variants(bank, bases, reserve)

    print("Signing Paper DNA registry...", flush=True)

    exam_id = "GHOST-PAPER-DEMO-001"

    phoenix_proposal = None

    phoenix_status = {
        "status": "DISABLED"
    }

    if phoenix_demo:

        release_at = (
            clock().replace(microsecond=0)
            + timedelta(seconds=release_seconds)
        )

        def recovery_clock():

            return int(
                (clock() - release_at).total_seconds()
            )

        check_recovery_window(recovery_clock)

        print(
            "Preparing authorized synthetic Phoenix proposal...",
            flush=True
        )

        phoenix_proposal = prepare_demo_proposal(
            bank,
            bases,
            reserve,
            variants,
            exam_id
        )

        variants = phoenix_proposal["papers"]

        check_recovery_window(recovery_clock)

    generation_snapshot = build_generation_snapshot(
        bank, bases, reserve, variants,
        generation_seconds=perf_counter() - generation_start,
    )

    dna_key = Ed25519PrivateKey.generate()

    registry = build_signed_registry(
        variants,
        exam_id,
        dna_key
    )

    snapshot = build_forensic_snapshot(
        registry,
        exam_id,
        dna_key.public_key()
    )

    print("Initializing forensic engines...", flush=True)

    engines = build_team_forensic_engines(
        bank,
        variants,
        external_paper_id
    )

    assert len(engines.question_bank) == 3000
    assert len(engines.paper_registry) == 500
    assert engines.paper_versions == snapshot["paper_versions"]

    expected = {
        p["paper_id"]: (
            set(p["question_ids"]),
            p["base_family_id"]
        )
        for p in snapshot["papers"]
    }

    actual = {
        p.paper_id: (
            set(p.question_ids),
            p.base_family_id
        )
        for p in engines.paper_registry
    }

    assert actual == expected

    print("Signed forensic registry verified.", flush=True)


    if not phoenix_demo:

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

    def make_release_engine(release_context):

        return SecureReleaseEngine(
            identity,
            {
                name: key.public_key()
                for name, key in trustee_keys.items()
            },
            release_context,
            time_service
        )

    if phoenix_demo:

        batch = prepare_recovery_batch(
            approval=phoenix_proposal["approval"],
            signature=phoenix_proposal["signature"],
            authority_public_key=(
                phoenix_proposal["authority_public_key"]
            ),
            current_revision=version,
            clock=recovery_clock,
            make_release_engine=make_release_engine,
            master_secret=master_secret,
            epoch_key=epoch_key,
            vault=GhostVault,
            blackout=BlackoutMode
        )

        if batch["status"] != "PREPARED_NOT_ACTIVE":
            raise ValueError("Unexpected recovery batch status")

        if batch["paper_versions"] != engines.paper_versions:
            raise ValueError("Recovery forensic version mismatch")

        context = batch["context"]
        version = batch["release_revision"]
        engine = batch["release_engine"]
        packages = batch["packages"]
        wrapped_keys = batch["wrapped_keys"]

        phoenix_status = {
            "status": "INITIALIZED_FROM_AUTHORIZED_DEMO_BATCH",
            "approval": "SIMULATED_AUTHORITY_SIGNATURE",
            "release_revision": version,
            "affected_count": batch["affected_count"],
            "paper_count": batch["paper_count"]
        }

        print("Phoenix recovery batch verified.", flush=True)
        print("Release revision:", version)
        print("Affected papers:", batch["affected_count"])

    else:

        engine = make_release_engine(context)

        packages, wrapped_keys = prepare_initial_batch(
            papers=variants,
            context=context,
            release_engine=engine,
            master_secret=master_secret,
            epoch_key=epoch_key,
            vault=GhostVault,
            blackout=BlackoutMode
        )

    assert len(packages) == 500
    assert set(packages) == set(wrapped_keys)

    print("500 encrypted paper packages ready.", flush=True)

    if phoenix_demo:

        check_recovery_window(recovery_clock)

        print(
            "Phoenix preparation completed before assignment window.",
            flush=True
        )

        advance_to_assignment(release_at)

        if not (
            release_at - timedelta(minutes=30)
            <= clock() < release_at
        ):
            raise PermissionError(
                "Invalid simulated assignment phase"
            )

        print(
            "Synthetic clock advanced to assignment phase.",
            flush=True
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

    app.include_router(create_generation_router(
        snapshot_provider=lambda: generation_snapshot,
        authorize=make_investigator_authorizer(identity, Role.AUDITOR),
    ))

    runtime_directory = TemporaryDirectory(
        prefix="phantom-integration-"
    )

    app.state.runtime_directory = runtime_directory

    db_path = (
        Path(runtime_directory.name)
        / "security_events.db"
    )

    audit_store = GhostAuditStore(db_path)
    sentinel = SentinelService(db_path)

    if phoenix_demo:

        sentinel.record_event(
            SecurityEvent(
                timestamp=datetime.now(timezone.utc),
                event_type=EventType.PHOENIX_RECOVERY_PREPARED,
                actor_id="PHOENIX_DEMO",
                actor_role="system",
                outcome=EventOutcome.SUCCESS,
                description=(
                    "Synthetic authority-approved recovery batch "
                    "initialized before assignment. "
                    f"Release revision: {version}. "
                    f"Affected papers: {phoenix_status['affected_count']}. "
                    "Authority signature and examination clock simulated."
                )
            )
        )

    log_id = "PHANTOM-" + secrets.token_hex(16)

    time_machine = TimeMachine(
        db_path,
        log_id=log_id
    )

    app.state.audit_database_path = db_path
    app.state.audit_log_id = log_id

    checkpoint_path = os.getenv("GHOST_AUDIT_CHECKPOINT")
    public_key_path = os.getenv("GHOST_AUDIT_PUBLIC_KEY")
    fingerprint = os.getenv("GHOST_AUDIT_KEY_FINGERPRINT")

    checkpoint_provider = None

    configuration = (
        checkpoint_path,
        public_key_path,
        fingerprint
    )

    if any(configuration):

        if not all(configuration):
            raise ValueError(
                "Incomplete trusted checkpoint configuration"
            )

        checkpoint_provider = TrustedCheckpointProvider(
            checkpoint_path,
            public_key_path,
            fingerprint
        )

        print("Trusted checkpoint provider enabled.")

    else:

        print("Trusted checkpoint provider not configured.")

    print("Audit database:", db_path)
    print("Audit log ID:", log_id)


    audit_bridge = SecurityAuditBridge(
        audit_store,
        sentinel
    )

    install_security_audit(
        app,
        identity,
        engine,
        audit_bridge
    )

    case_registry = ForensicCaseRegistry()

    app.state.forensic_case_registry = case_registry

    auditor_authorizer = make_role_principal_authorizer(
        identity,
        Role.AUDITOR
    )

    def authenticated_reviewer(
        principal=Depends(auditor_authorizer)
    ):
        return principal.username

    app.include_router(
        create_forensic_router(
            sentinel=sentinel,
            engines=engines,
            time_machine=time_machine,
            authorize=make_investigator_authorizer(
                identity,
                Role.AUDITOR
            ),
            checkpoint_provider=checkpoint_provider,
            summary_path="/security/forensic-summary",
            case_registry=case_registry,
            reviewer_authorize=authenticated_reviewer
        )
    )

    def recovery_clock():
        return math.floor(
            (clock() - release_at).total_seconds()
        )

    phoenix_service = PhoenixCaseService(
        registry=case_registry,
        bank=bank,
        bases=bases,
        reserve=reserve,
        papers=variants,
        clock=recovery_clock
    )

    phoenix_service.active_revision = version
    app.state.phoenix_service = phoenix_service

    def audited_recovery_proposal(case_id, principal):

        case = case_registry.get(case_id)

        def record(event_type, outcome, description):

            sentinel.record_event(
                SecurityEvent(
                    event_type=event_type,
                    actor_id=principal.username,
                    actor_role="AUTHORITY",
                    resource_id=case.case_id if case else None,
                    outcome=outcome,
                    description=description
                )
            )

        try:

            result = phoenix_service.propose(
                case_id,
                principal
            )

        except HTTPException as error:

            if error.status_code == 409:

                record(
                    EventType.PHOENIX_PROPOSAL_DENIED,
                    EventOutcome.DENIED,
                    "Recovery proposal rejected by policy."
                )

            raise

        if result is None:

            record(
                EventType.PHOENIX_PROPOSAL_DENIED,
                EventOutcome.DENIED,
                "Reviewed recovery case unavailable."
            )

        elif result["status"] == "PENDING_AUTHORIZATION":

            audit_store.record_event(
                actor_id=principal.username,
                actor_role=principal.role.value,
                event_type="PHOENIX_PROPOSAL_PREPARED",
                risk_level="MEDIUM",
                reason="Pending proposal " + result["proposal_id"],
                status="SUCCESS"
            )

            record(
                EventType.PHOENIX_PROPOSAL_PREPARED,
                EventOutcome.SUCCESS,
                "Pending recovery proposal returned. "
                "No paper activation performed."
            )

        return result

    print("Security audit bridge connected.", flush=True)
    print("Forensic API routes registered.", flush=True)

    phoenix_authorizer = make_investigator_authorizer(
        identity,
        Role.AUDITOR
    )

    @app.get(
        "/api/phoenix/status",
        dependencies=[Depends(phoenix_authorizer)]
    )
    def get_phoenix_status(response: Response):

        response.headers["Cache-Control"] = "no-store"

        return {
            **phoenix_status,
            "release_revision": version,
            "execution_mode": (
                "SYNTHETIC_STARTUP"
                if phoenix_demo else "DISABLED"
            ),
            "live_execution_supported": False
        }

    @app.get("/")
    def system_status():

        return {
            "project": "GHOST PAPER",
            "protocol": "PHANTOM",
            "version": "1.0.0",
            "environment": "DEMONSTRATION",
            "status": "OPERATIONAL",
            "encrypted_packages": len(packages),
            "release_revision": version,
            "phoenix_recovery": phoenix_status,
            "assigned_centres": assignment.get_status()[
                "assigned_centres"
            ],
            "scheduled_release": release_at.isoformat()
        }

    from backend.phoenix.lifecycle import install_phoenix_lifecycle

    install_phoenix_lifecycle(
        app, identity, bank, bases, reserve,
        variants, engines, release_at,
        clock, audit_store, version,
        case_registry=case_registry,
        phoenix_service=phoenix_service,
        sentinel=sentinel,
        propose_for_case=audited_recovery_proposal
    )

    print("Phoenix lifecycle registered.", flush=True)

    return app, credentials, release_at


def create_app():

    phoenix_demo = (
        os.getenv("GHOST_PHOENIX_DEMO", "0") == "1"
    )

    seconds = int(
        os.getenv(
            "GHOST_DEMO_RELEASE_SECONDS",
            "3600" if phoenix_demo else "180"
        )
    )

    app, credentials, release_at = build_demo(
        seconds,
        phoenix_demo=phoenix_demo
    )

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
