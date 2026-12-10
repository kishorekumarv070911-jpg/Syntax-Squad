# Ghost Bait Runtime Integration

## Endpoints

GET /api/security/canaries

Lists isolated synthetic decoy resources.

POST /api/security/canaries/simulate

Request body:

{
    "resource_id": "ID_FROM_CANARY_LIST"
}

Both endpoints require auditor authentication.

## Expected Behaviour

- Valid synthetic decoy interaction generates a HIGH-risk alert.
- Unknown decoy identifiers return HTTP 404.
- Missing authentication returns HTTP 401.
- Unauthorized roles return HTTP 403.
- Alerts appear in GET /api/security/alerts.
- Events appear in GET /api/audit/timeline.

## Security Design

Simulation uses a fixed synthetic actor identity.
Clients cannot supply arbitrary actor identities.
No real examination resources are accessed.
Existing investigator access controls are inherited.

## Regression Results

121 tests passed.
0 failures.
1 non-blocking Starlette deprecation warning.
Execution time: 48.77 seconds.

## Limitations

Ghost Bait is a controlled synthetic demonstration,
not a deployed real-world intrusion detection trap.
Final merged application testing remains required.
