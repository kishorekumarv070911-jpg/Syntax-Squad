# GHOST PAPER — PHANTOM Protocol

# Student 3 — Cybersecurity and Forensic Intelligence

## 1. Contribution Overview

Role: Cybersecurity and Forensic Intelligence Engineer

Branch: feature/leak-intelligence

Repository:
https://github.com/kishorekumarv070911-jpg/Syntax-Squad

Status: Core implementation completed and locally tested.
Combined team integration pending.

Latest implementation commit: b0747b9

Automated tests passed: 116

## 2. Implemented Features

### Feature 15 — Ghost Sentinel

Security event monitoring and risk classification.

Capabilities:

- Persistent security event storage using SQLite.
- Automatic security alert generation.
- LOW, MEDIUM and HIGH risk classification.
- Repeated authentication failure detection.
- Premature access violation monitoring.
- Cross-centre access violation monitoring.
- Trustee approval failure monitoring.
- Investigation status management.
- Security dashboard summary.

### Feature 16 — Ghost Bait

Synthetic decoy resource monitoring.

Capabilities:

- Controlled decoy resource registry.
- Simulated unauthorized interaction detection.
- Automatic high-risk security alerts.
- Persistent investigation evidence.
- Authorized interaction handling.

Demonstration uses synthetic decoys only.

### Feature 17 — AI Leak Detective

Question identification using hybrid text similarity.

Technologies:

- Character-level TF-IDF.
- Cosine similarity.
- RapidFuzz string similarity.
- Unicode and whitespace normalization.

Scoring:

TF-IDF contribution: 70%
Fuzzy matching contribution: 30%

Classification:

- MATCHED
- UNCERTAIN
- UNMATCHED

Supports 20 to 90 submitted questions per investigation.

Similarity scores are not statistical probabilities.

### Feature 18 — Ghost Ambiguity Engine

Evaluates competing possible leak-source hypotheses.

Supported hypotheses:

- Single examination paper.
- Two-paper mixture.
- Three-paper mixture.
- Setter-memory hypothesis.
- Possible fabricated content.

Investigation verdicts include:

- SUPPORTED
- AMBIGUOUS
- INCONCLUSIVE

The engine reports supporting evidence and uncertainty.

A source hypothesis is not proof of misconduct.
Mixture searches are limited to 40 candidate papers.

### Feature 19 — Leak Blast Radius

Calculates potential examination exposure.

Capabilities:

- Affected paper identification.
- Unaffected paper identification.
- Per-paper exposure percentage.
- Maximum and average exposure.
- Shared question exposure.
- Possible and confirmed exposure separation.
- Reviewed question IDs for Phoenix recovery.

No automatic recovery authorization is provided.

### Feature 20 — Ghost Witness and Time Machine

Tamper-evident event auditing and incident reconstruction.

Technologies:

- SHA-256 hash chaining.
- Ed25519 signed checkpoints.
- Chronological event reconstruction.

Capabilities:

- Checkpoint creation.
- Checkpoint signature verification.
- Modified event detection.
- Missing event detection.
- Unverified event-tail identification.
- Actor and centre filtering.
- Time-range filtering.
- Incident risk reconstruction.

Integrity guarantees depend on independently preserved
checkpoints and trusted signing-key custody.

## 3. Module Structure

backend/
monitoring/
event_schema.py
event_store.py
risk_engine.py
sentinel.py
canary.py

    forensics/
        forensic_schema.py
        text_normalizer.py
        leak_detector.py
        ambiguity_engine.py
        blast_radius.py
        integration.py
        api_router.py
        benchmark.py
        team_bridge.py

    audit/
        ghost_witness.py
        time_machine.py

tests/
test_forensics.py

docs/
student3-progress.md
student3-handover.md

## 4. Core Python Interfaces

### Security Monitoring

SentinelService(db_path)

Methods:

- record_event(event)
- get_alert(alert_id)
- list_alerts(risk_level=None)
- update_alert_status(...)
- get_summary()

CanaryService(sentinel)

Methods:

- list_decoys()
- get_decoy(resource_id)
- simulate_interaction(...)

### Forensic Intelligence

LeakDetector(question_bank)

- match_question(submitted_text)
- analyze_leak(submitted_questions)

AmbiguityEngine(question_bank, papers)

- analyze(leak_report)

BlastRadiusEngine(papers)

- analyze(leak_report, reviewed_question_ids=None)

### Audit Intelligence

GhostWitness(db_path)

- create_checkpoint(private_key, previous_checkpoint=None)
- verify_checkpoint(checkpoint, public_key)

TimeMachine(db_path)

- reconstruct(...)

### Integration

build_forensic_engines(questions, variants)

build_team_forensic_engines(
questions,
variants,
paper_id_mapper
)

make_investigator_authorizer(
identity,
auditor_role
)

create_forensic_router(
sentinel,
engines,
time_machine,
authorize,
checkpoint_provider
)

## 5. Student 1 Integration

Compatible with the inspected paper-engine schemas.

Required question attributes:

- question_id
- topic_id
- setter_id
- text

Required paper attributes:

- paper_id
- base_id
- version
- questions

Answer keys are not required by the forensic adapter.

Paper identifier conversion:

P001 becomes P0001.
P002 becomes P0002.
P500 becomes P0500.

Use Student 1's external_paper_id function to maintain
consistent identifiers across the application.

The forensic engines must be rebuilt or updated when
Phoenix recovery changes the active paper registry.

Actual Student 1 generated data integration remains
to be verified.

## 6. Student 2 Integration

The forensic authorization bridge uses the existing
Student 2 identity service.

Required identity methods:

- authenticate(token)
- require_role(token, allowed_roles)

Proposed permitted role:

Role.AUDITOR

Authorization outcomes:

- Missing session: HTTP 401
- Invalid session: HTTP 401
- Expired session: HTTP 401
- Unauthorized role: HTTP 403
- Authenticated auditor: Access permitted

Use the same identity instance as the central
security API gateway.

Do not create a separate session database.

Auditor-only access is a proposed policy that
requires team confirmation.

## 7. Student 4 Integration Instructions

The central FastAPI application should register
the Student 3 forensic router.

Required imports:

    from backend.monitoring.sentinel import SentinelService

    from backend.audit.time_machine import TimeMachine

    from backend.forensics.team_bridge import (
        build_team_forensic_engines,
        make_investigator_authorizer,
    )

    from backend.forensics.api_router import (
        create_forensic_router,
    )

    from backend.generation.integration import (
        external_paper_id,
    )

    from backend.security.authentication import Role

Example registration:

    sentinel = SentinelService(db_path)

    time_machine = TimeMachine(db_path)

    engines = build_team_forensic_engines(
        questions,
        variants,
        external_paper_id
    )

    authorize = make_investigator_authorizer(
        identity,
        Role.AUDITOR
    )

    forensic_router = create_forensic_router(
        sentinel=sentinel,
        engines=engines,
        time_machine=time_machine,
        authorize=authorize,
        checkpoint_provider=checkpoint_provider
    )

    app.include_router(forensic_router)

The example assumes the central application has
already initialized:

- app
- db_path
- questions
- variants
- identity
- checkpoint_provider

Use synthetic question data during the hackathon.

The sentinel and time machine must use the same
persistent security event database.

The identity instance must be the existing
Student 2 identity service.

The checkpoint provider must return a trusted
checkpoint and verification public key.

If trusted checkpoint storage is unavailable,
set checkpoint_provider=None.

Never send checkpoint signing keys to the frontend.

## 8. Available REST API Endpoints

All endpoints require investigator authorization
when the authentication bridge is connected.

### GET /api/security/summary

Returns:

- Security event summary.
- Alert counts.
- Risk classification summary.

### GET /api/security/alerts

Optional query parameter:

risk_level=HIGH

Returns recorded security alerts.

### POST /api/forensics/analyze

Request body:

    {
        "submitted_questions": [
            "Synthetic question text"
        ]
    }

The example array must be expanded to contain
between 20 and 90 valid question strings.

Returns:

- leak_analysis
- attribution
- blast_radius
- paper_versions
- recovery_authorized

Successful analysis responses exclude original
question text and answer keys.

Recovery authorization remains false.

### GET /api/audit/timeline

Optional query parameters:

- actor_id
- centre_id
- event_type
- start_time
- end_time

Returns the filtered incident timeline and
available integrity verification information.

### GET /api/audit/verify

Returns checkpoint verification status.

Returns HTTP 503 if no trusted checkpoint
provider has been configured.

## 9. Security Event Integration

Student 2 and Student 4 should connect trusted
server-side security events to SentinelService.

Supported event categories include:

- LOGIN_SUCCESS
- LOGIN_FAILED
- PAPER_ACCESS_REQUEST
- PREMATURE_ACCESS_DENIED
- CROSS_CENTRE_ACCESS_DENIED
- TRUSTEE_APPROVAL_SUCCESS
- TRUSTEE_APPROVAL_FAILED
- RELEASE_SUCCESS
- RELEASE_DENIED
- CANARY_TRIGGERED
- LOG_INTEGRITY_FAILURE

Events should be emitted from trusted backend
operations, not arbitrary frontend claims.

Never record:

- Passwords.
- Authentication tokens.
- Encryption keys.
- Trustee secret shares.
- Examination answer keys.
- Unreleased examination question text.

Actual security event ingestion is pending
combined team integration.

## 10. Phoenix Recovery Integration

The blast radius report distinguishes between
possible and reviewed compromised questions.

Only reviewed question IDs may be forwarded
to the recovery workflow.

The forensic API does not authorize replacement
of examination papers automatically.

Required workflow:

1. Analyze submitted synthetic evidence.
2. Identify possible exposed questions.
3. Perform authorized evidence review.
4. Confirm compromised question IDs.
5. Pass approved IDs to Phoenix recovery.
6. Update the active paper registry.
7. Rebuild forensic engines.
8. Record authorized recovery events.

The complete Phoenix integration requires
combined team verification.

## 11. Automated Testing

Latest actual results:

Total tests: 116
Passed: 116
Failed: 0
Warnings: 1
Execution time: 7.36 seconds

The warning concerns the FastAPI/Starlette HTTP
testing client and is not a test failure.

Windows PowerShell command:

    .\.venv\Scripts\python.exe -m pytest tests/test_forensics.py -q

## 12. Full-Scale Benchmark Results

Random seed: 2026

Question bank: 3000 synthetic questions
Examination papers: 500 variants
Base paper families: 15
Setters: 40
Investigation scenarios: 7

Submitted items: 280
Genuine questions: 216
Decoy questions: 64

Correct question IDs: 216
Incorrect question IDs: 0
False-positive decoy matches: 0

Matching precision: 100%
Matching recall: 100%
Decoy false-positive rate: 0%

Correct leading source hypotheses: 5/5
applicable scenarios.

Affected-paper Jaccard similarity:
100% across all seven scenarios.

Unauthorized recovery inputs: 0

Engine initialization: 0.705 seconds
Total analysis time: 4.835 seconds
Average scenario time: 0.691 seconds
Maximum scenario time: 1.5016 seconds

Benchmark command:

    .\.venv\Scripts\python.exe -m backend.forensics.benchmark

Results apply only to the controlled synthetic
benchmark and do not establish real-world
forensic accuracy.

## 13. Security Limitations and Trust Assumptions

- Actual combined team testing is pending.
- Bridge authorization tests use synthetic identities.
- Independent checkpoint storage is pending.
- Audit timestamps are not independently trusted.
- Uncheckpointed event tails are not verified.
- Investigation status updates are not protected
  by the existing event hash chain.
- Request rate limiting is pending.
- Validation error responses require sensitive
  input redaction before production deployment.
- Secure transport and deployment hardening
  are required outside the local demonstration.
- Source attribution scores are not probabilities.
- Mixture searches use a bounded candidate set.
- Benchmark paper fairness was not validated.
- Actual Student 1 generated data remains untested.
- Forensic access to real unreleased examination
  content requires an independently controlled
  trusted environment and explicit authorization.

## 14. Suggested Judge Demonstration

Stage 1:
Demonstrate simulated security violations and
automatic Ghost Sentinel alerts.

Stage 2:
Demonstrate a synthetic Ghost Bait interaction.

Stage 3:
Submit a controlled synthetic leak containing
genuine, modified and fabricated questions.

Stage 4:
Display ranked source hypotheses and explicit
investigation uncertainty.

Stage 5:
Display the potential examination blast radius.

Stage 6:
Demonstrate signed audit checkpoint verification
and incident timeline reconstruction.

Stage 7:
Present measured benchmark results and explain
the security assumptions and limitations.

## 15. Final Status

All six assigned cybersecurity features:
Implemented and locally tested.

Integration bridge:
Implemented and locally tested.

Automated tests:
116 passed.

Synthetic benchmarking:
Completed.

Individual implementation:
Ready for team handover.

Combined application integration:
Pending verification.

Production readiness:
Not established.
