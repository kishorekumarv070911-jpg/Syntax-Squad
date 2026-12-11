# GHOST PAPER - Phoenix Secure Recovery

## Student 2 - Security Implementation

Branch: feature/phoenix-secure-activation

## Implemented Features

- Secure revision lifecycle management
- Authority-signed recovery activation
- Fresh encryption keys for replacement batches
- Fresh 3-of-5 trustee authorization
- Timed assignment of 500 unique papers
- Previous revision QR rejection
- Emergency examination suspension
- Compromise-bound recovery
- Cumulative compromised question exclusion
- Single-process concurrency protection
- Revision-aware Blackout Mode
- 180-byte online QR credentials
- 200-byte offline release tokens
- Recovery management API
- Persistent SQLite security audit events
- Audit intent protection
- Release readiness validation

## New Modules

backend/release/revision_lifecycle.py
backend/api/phoenix_routes.py

## Modified Modules

backend/api/security_routes.py
backend/api/security_audit.py
tests/test_generation.py

## Management Endpoints

GET /api/phoenix/status

POST /api/phoenix/activate
Body: {"proposal_id": "approved-proposal-id"}

POST /api/phoenix/assign

POST /api/phoenix/suspend
Body: {"compromised_ids": ["question-id"]}

All management endpoints require authority authentication.

## Central Backend Integration

Construct one RevisionLifecycle instance using the
validated initial paper collection, encrypted packages,
release engine, examination schedule and trusted
provisioning configuration.

Use the same lifecycle instance for both existing
security API dependencies:

    app.include_router(
        build_security_router(
            identity, lifecycle, lifecycle
        )
    )

Register the Phoenix management router:

    app.include_router(
        build_phoenix_router(
            identity, lifecycle, resolve_proposal
        )
    )

Install the existing audit middleware once:

    install_security_audit(
        app, identity, lifecycle, audit_store
    )

The proposal resolver must return a trusted server-side
proposal containing proposed_papers, compromised_ids
and signature.

Do not expose signing keys, trustee shares, centre
keys or confidential question collections through
public endpoints.

Do not retain an alternative release route referencing
the obsolete release engine or release manager.

## Examination Schedule

Recovery activation:
T minus 6 hours to T minus 30 minutes, exclusive
of the closing boundary.

Assignment:
T minus 30 minutes until examination release time.

Paper release:
Only during the authorized examination window,
with finalized assignment, valid trustee authorization
and no active suspension.

## Verified Results

Backend regression: 345 passed, 0 failed.
Execution time: 442.59 seconds.

Phoenix end-to-end security test: passed.
Encrypted replacement packages: 500.
Unique assigned centres: 500.
Offline centres configured: 100.
Verified offline decryption: one replacement paper.
Questions recovered per tested paper: 90.

Frontend production build: passed.
Modules transformed: 2898.
Build time: 870 milliseconds.

Git whitespace validation: passed for tracked changes.

## Known Limitations

- Central running backend wiring remains outstanding.
- Phoenix dashboard currently uses a static test report.
- Lifecycle and ownership state are in memory.
- Trusted time and trustee provisioning are simulated.
- Independent external trustee custody is not deployed.
- Partial external provisioning failure recovery is
  not fully verified.
- Distributed concurrency is not implemented.
- Successive revision 3 activation is not independently
  verified.
- Clock rollback protection is not implemented.
- Physical offline delivery is not independently tested.
- Previously delivered offline tokens cannot be
  remotely revoked on disconnected devices.
- Audit storage and lifecycle changes are not a
  single atomic transaction.
- Recovery proposal repository must be supplied by
  the central integration.
- This is a tested hackathon prototype, not a
  production examination security deployment.

## Non-blocking Warnings

Backend: Starlette TestClient dependency deprecation.
Frontend: JavaScript chunk exceeds 500 kB.

## Submission Status

Student 2 security implementation and isolated
Phoenix API integration verified.
Central integration and deployment remain separate.
