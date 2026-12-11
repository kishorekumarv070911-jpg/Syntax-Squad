# GHOST PAPER - PHANTOM Security API Handover

## Final regression results

- 344 tests passed
- 0 failures
- 1 library deprecation warning
- Duration: 419.05 seconds
- Frontend production build passed

## Security coverage

- Authentication and role-based access
- AES-256-GCM encryption
- 3-of-5 trustee authorization
- Premature release prevention
- Blind and verifiable assignment
- Cross-centre access prevention
- Online QR credential: 180 bytes
- Offline release token: 200 bytes
- Authorized paper retrieval
- Application-level ownership management

## API connection

Base URL: http://127.0.0.1:8000/api

Protected endpoints require an Authorization Bearer header.

POST /auth/login accepts username and password.

GET /trustees/status and GET /release/status allow
authority, trustee, centre_admin and auditor roles.

POST /release/qr accepts centre_id and requires authority.

POST /release/authorize accepts qr_token and requires
centre_admin.

GET /ownership/status requires authority.

POST /ownership/revoke accepts username and requires authority.

POST /ownership/transfer requires authority.

POST /auth/logout invalidates the active session.

Typical errors:
- 401: Missing or invalid authentication
- 403: Access or paper release denied
- 400: Invalid centre credential request
- 404: Account not found
- 422: Request validation failed

## Captured API examples

Examples below were captured from an isolated synthetic
demo. Credentials and QR contents have been redacted.

## POST /auth/login

```json
{
  "protocol": "PHANTOM",
  "access_token": "<REDACTED>",
  "token_type": "bearer",
  "expires_in": 1800,
  "username": "authority",
  "role": "authority",
  "centre_id": null,
  "status": "AUTHENTICATED"
}
```

## GET /trustees/status

```json
{
  "total_trustees": 5,
  "required_approvals": 3,
  "approval_count": 3,
  "approved_trustees": [
    "TR01",
    "TR02",
    "TR03"
  ],
  "authorized": true
}
```

## GET /release/status

```json
{
  "protocol": "PHANTOM",
  "version": "1.0",
  "trustees": {
    "total_trustees": 5,
    "required_approvals": 3,
    "approval_count": 3,
    "approved_trustees": [
      "TR01",
      "TR02",
      "TR03"
    ],
    "authorized": true
  },
  "shares_received": 3,
  "shares_required": 3,
  "time_lock": {
    "scheduled_release": "2026-12-10T22:28:31+00:00",
    "time_reached": false
  },
  "policy_satisfied": false,
  "status": "LOCKED"
}
```

## GET /ownership/status

```json
{
  "protocol": "PHANTOM",
  "developer_access_locked": false,
  "active_accounts": 10,
  "revoked_accounts": 0,
  "active_developers": 1,
  "status": "DEVELOPMENT_MODE"
}
```

## POST /release/qr

```json
{
  "centre_id": "C001",
  "qr_token": "<REDACTED>",
  "size_bytes": 180,
  "status": "ISSUED",
  "qr_png_base64": "<BASE64_PNG>"
}
```

## POST /release/authorize - verification summary

```json
{
  "http_status": 200,
  "content_type": "application/octet-stream",
  "paper_id": "P0110",
  "version": 1,
  "question_count": 90,
  "response_bytes": 12581
}
```

The authorized release endpoint returns paper bytes,
not the verification summary above.

## Prototype limitations

- Synthetic examination data only.
- National-scale centre distribution is simulated.
- Offline token delivery between separate devices
  is not integrated.
- Trustee approval and time infrastructure are simulated.
- Phoenix Recovery prepares an isolated replacement batch;
  live activation is not implemented.
- Ownership revocation is in memory and resets on restart.
- No production infrastructure access revocation.
- A passing test suite is not a production security audit.
- Generation authorization router integration remains
  outside this branch's implemented API.
