# PHOENIX Recovery - Integrated Demonstration

## Implemented Features

- Synthetic compromised-question selection
- Mathematical recovery using Student 1's engine
- Simulated authority signature verification
- Preparation of 500 encrypted recovery packages
- Release revision management
- Updated signed Paper DNA registry
- Updated forensic engines
- Secure blind assignment
- Trustee approval verification
- Premature release prevention
- Cross-centre access prevention
- Phoenix status API
- Ghost Sentinel recovery audit evidence

## Start Phoenix Demonstration

PowerShell:

$env:GHOST_PHOENIX_DEMO = "1"
$env:GHOST_DEMO_RELEASE_SECONDS = "3600"

.\.venv\Scripts\python.exe -m uvicorn backend.api.integrated_demo:create_app --factory --host 127.0.0.1 --port 8000

Phoenix preparation begins within the permitted
recovery window.

The synthetic clock advances to T-29 minutes
after successful recovery preparation.

The original assignment and release checks remain
enabled.

## Frontend API

GET /api/phoenix/status

Authentication: Auditor bearer token.

Sample response from the tested synthetic scenario:

{
    "status": "INITIALIZED_FROM_AUTHORIZED_DEMO_BATCH",
    "approval": "SIMULATED_AUTHORITY_SIGNATURE",
    "release_revision": 2,
    "affected_count": 3,
    "paper_count": 500,
    "execution_mode": "SYNTHETIC_STARTUP",
    "live_execution_supported": false
}

The affected paper count may vary with the dataset.

## Audit Evidence

Event type: PHOENIX_RECOVERY_PREPARED

Actor: PHOENIX_DEMO

Outcome: SUCCESS

Recovery evidence is recorded in the canonical
Sentinel event history and can be included in
a separately signed Ghost Witness checkpoint.

## Return to Normal Demonstration

Remove-Item Env:GHOST_PHOENIX_DEMO -ErrorAction SilentlyContinue

$env:GHOST_DEMO_RELEASE_SECONDS = "180"

Restart the backend.

## Limitations

This is an explicitly enabled synthetic startup
recovery demonstration.

Authority signing, trustee custody and examination
clock advancement are simulated.

No dedicated live recovery execution endpoint exists.

Replacement of an already active examination batch,
revocation of previously issued QR credentials and
production authority custody are not implemented.

Independent audit checkpoint custody requires
separate configuration and access controls.

The normal demonstration mode remains available.
