# GHOST PAPER — Shared API Contract

Version: 1.0-draft
Project: GHOST PAPER — PHANTOM Protocol
Integration Lead: Student 4
Status: Pending team approval

## 1. Common Backend

Base URL:
http://127.0.0.1:8000

API Prefix:
/api/v1

Data Format:
JSON

Backend:
FastAPI

Frontend:
React + Vite + Tailwind CSS

Database:
SQLite

## 2. Implemented Common APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | / | Backend information |
| GET | /api/v1/health | Backend and database health |
| GET | /api/v1/specification | Examination requirements |

These endpoints are implemented in backend/main.py.

## 3. Student 1 — Paper Engine

Proposed endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/v1/generation/status | Generation progress |
| GET | /api/v1/generation/statistics | Question bank statistics |
| GET | /api/v1/fairness/report | IRT validation results |
| GET | /api/v1/papers/validation | Paper constraint validation |
| GET | /api/v1/phoenix/status | Recovery status |
| POST | /api/v1/phoenix/propose | Authorized recovery proposal |

Expected information:

- Total questions generated
- Total base papers generated
- Total variants generated
- Valid and invalid paper counts
- Expected-score spreads at -1, 0 and +1
- Topic quota validation
- Setter quota validation
- Recovery proposal and validation status

## 4. Student 2 — Security and Distribution

Proposed endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/v1/auth/login | Authentication |
| GET | /api/v1/auth/me | Current authenticated user |
| GET | /api/v1/security/status | Security status |
| GET | /api/v1/trustees/status | Trustee approval status |
| POST | /api/v1/trustees/approve | Authorized approval |
| GET | /api/v1/release/status | Examination release status |
| GET | /api/v1/assignment/verify | Assignment verification |
| GET | /api/v1/centres/me | Authenticated centre details |
| GET | /api/v1/offline/token | Authorized offline release token |
| GET | /api/v1/access/status | Access management status |

Expected information:

- Authenticated role
- Trustee approval count
- Independent time authorization status
- Centre authentication status
- Assignment validation
- Offline payload byte count
- Release eligibility
- Ownership and access status

No API may expose encryption keys or unauthorized plaintext.

## 5. Student 3 — Monitoring and Forensics

Proposed endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/v1/monitoring/status | Monitoring status |
| GET | /api/v1/monitoring/alerts | Security alert feed |
| POST | /api/v1/forensics/analyze | Authorized evidence analysis |
| GET | /api/v1/forensics/cases | Investigation summaries |
| GET | /api/v1/audit/events | Authorized audit event feed |
| GET | /api/v1/audit/verify | Audit integrity verification |

Expected information:

- Risk level
- Alert explanation
- Investigation status
- Matching evidence
- Candidate sources
- Attribution uncertainty
- Potentially affected papers
- Audit verification results

Forensic results must not be presented as proof of guilt.

## 6. Student 4 — Command Centre

Responsibilities:

- FastAPI application integration
- Shared configuration
- Shared database coordination
- React frontend
- Dashboard and navigation
- API connectivity
- Integration testing
- Documentation

## 7. Common Response Rules

- Use consistent snake_case JSON field names.
- Use unique identifiers for centres, papers and cases.
- Use ISO 8601 timestamps with timezone information.
- Clearly distinguish specification targets from actual results.
- Clearly label simulated or mock data.
- Never report unexecuted tests as passed.
- Missing or unavailable results must not be reported as zero.
- Sensitive information must not be returned to unauthorized users.

## 8. HTTP Status Codes

200 - Successful request
201 - Resource created
400 - Invalid request
401 - Authentication required
403 - Access denied
404 - Resource not found
409 - State conflict
422 - Validation error
500 - Internal server error
503 - Service unavailable

## 9. Security Requirements

- Backend-enforced authentication and authorization.
- Minimum three approvals from five trustees.
- Independent examination time authorization.
- Centre-specific access restrictions.
- No premature paper decryption.
- Offline encoded payload must not exceed 200 bytes.
- Verifiable one-to-one paper assignments.
- Synthetic examination data only.
- No secrets or private papers committed to GitHub.

## 10. Examination Timeline

T-6 hours:
Generate, validate and encrypt papers.

T-30 minutes:
Blind assignment and preparation.

T:
Authorized examination release.

The demonstration uses an explicitly simulated clock.

## 11. Integration Rules

- Each student owns their assigned backend modules.
- Student 4 registers module routers in backend/main.py.
- Database table ownership must be agreed before migration.
- Module owners must provide endpoint documentation.
- Module owners must provide example JSON responses.
- All integration conflicts must be coordinated.
- Temporary mock data must be clearly labelled.

## 12. Contract Status

Common foundation endpoints: Implemented.

Student 1, 2 and 3 endpoints: Proposed.

Authentication details, response schemas and database
schemas require agreement with the respective module owners.