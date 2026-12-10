# GHOST PAPER - Trusted Audit Checkpoint Integration

## Overview

Ghost Witness verifies audit history using a SHA-256
hash chain and Ed25519 digital signatures.

The verification API does not automatically create,
replace, or sign checkpoints.

## Implementation

- Independent checkpoint signing CLI
- Password-encrypted Ed25519 private key
- Trusted public key fingerprint verification
- Externally preserved signed checkpoints
- Unique audit log identity for every demo session
- Previous checkpoint verification before extension
- Atomic checkpoint file replacement

## Demonstration Setup

Create two external directories outside the repository.

One directory belongs to the independent audit custodian.
The other contains the public key and published checkpoint.

The private signing key must never be provided to
the backend or committed to Git.

### 1. Generate signing keys

Run as the audit custodian:

python -m backend.audit.trusted_checkpoint init --private-key CUSTODIAN/private.pem --public-key PUBLISHED/public.pem

Record the displayed public key fingerprint through
a separately trusted channel.

### 2. Configure the backend

Set these environment variables in PowerShell:

$env:GHOST_AUDIT_CHECKPOINT = "PUBLISHED/checkpoint.json"
$env:GHOST_AUDIT_PUBLIC_KEY = "PUBLISHED/public.pem"
$env:GHOST_AUDIT_KEY_FINGERPRINT = "TRUSTED_FINGERPRINT"
$env:GHOST_DEMO_RELEASE_SECONDS = "1800"

Replace all placeholder paths and the fingerprint
with their actual values.

Start the integrated backend:

python -m uvicorn backend.api.integrated_demo:create_app --factory --host 127.0.0.1 --port 8000

The server prints the current audit database path
and unique audit log identity.

### 3. Generate audit events

Authenticate using synthetic demonstration credentials.

Successful login events are recorded in the audit log.

### 4. Independently sign the checkpoint

In a separate custodian terminal:

python -m backend.audit.trusted_checkpoint sign --database "CURRENT_DATABASE_PATH" --log-id "CURRENT_LOG_ID" --private-key "CUSTODIAN/private.pem" --checkpoint "CUSTODIAN/checkpoint.json"

Preserve the signed checkpoint independently.

Publish a copy of the checkpoint to the backend's
configured checkpoint location.

Keep an independent copy of the latest checkpoint
and verify its identity before any subsequent signing.

### 5. Verify the checkpoint

Authenticate as an auditor and request:

GET /api/audit/verify

Include the auditor bearer token.

Expected successful result:

- HTTP 200
- valid: true
- status: VERIFIED

If newer records exist, the status is VERIFIED_PREFIX.
Those newer records are not yet independently verified.

## Verification Behaviour

VERIFIED:
All current records match the preserved signed checkpoint.

VERIFIED_PREFIX:
Checkpointed records match, but newer records remain
unverified.

INVALID_SIGNATURE:
The checkpoint signature is invalid.

INTEGRITY_MISMATCH:
Checkpointed audit records no longer match.

MISSING_RECORDS:
Previously checkpointed records are missing.

LOG_ID_MISMATCH:
The checkpoint belongs to another audit log.

HTTP 503:
No usable trusted checkpoint is configured.

## Automated Test Results

Command:

python -m pytest tests/test_forensics.py tests/test_trusted_checkpoint.py -q --tb=short

Results:

117 passed
0 failed
1 non-blocking Starlette deprecation warning
Execution time: 19.75 seconds

Verified scenarios:

- Incorrect public key fingerprint rejection
- Missing checkpoint rejection
- Successful signed checkpoint verification
- No automatic re-signing during verification
- Verified-prefix detection
- Invalid signature rejection
- Modified audit record detection
- Refusal to re-sign corrupted checkpointed history

## Trust Assumptions and Limitations

Independent custody requires the signing private key,
latest checkpoint, and trusted fingerprint to be
protected separately from the application.

Running both processes under the same operating
system account demonstrates the workflow but does
not establish independent security boundaries.

The custodian must retain the latest checkpoint to
prevent rollback to an older valid checkpoint.

The initial checkpoint requires a trusted baseline.
A signature cannot prove that events were truthful
or complete before they were first checkpointed.

The checkpoint covers Student 3's canonical Sentinel
event history, not every database table.

Checkpoint creation time is not independently
trusted timestamp evidence.

The demonstration database is temporary.
Restarting the backend creates a new audit log identity.

The complete final application still requires
integration testing after this branch is merged.

## Phoenix Recovery

The tested unified backend does not expose a
dedicated Phoenix Recovery execution endpoint.

Forensic analysis returns recovery_authorized: false.
Recovery execution requires separate authorization
and integration with Student 1.
