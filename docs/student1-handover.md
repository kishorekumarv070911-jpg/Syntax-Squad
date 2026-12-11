


## Final Mathematical Engine Handover

### Developer Role
Student 1 - Mathematical Intelligence Engineer

### Project
GHOST PAPER - PHANTOM Protocol
Team Syntax Squad

### Implemented Modules

1. backend/generation/question_bank.py
   - Synthetic question bank generation
   - Question bank validation

2. backend/generation/base_papers.py
   - 15 disjoint base papers
   - 1,650 reserve questions

3. backend/generation/variants.py
   - 500 distinct examination papers
   - Difficulty-matched replacements
   - Topic and setter constraints

4. backend/fairness/irt.py
   - IRT expected-score calculation
   - Fairness validation

5. backend/generation/paper_dna.py
   - SHA-256 paper fingerprints
   - Question-to-paper indexing

6. backend/generation/ghost_assembly.py
   - Time-controlled assembly
   - Authorization callback
   - Encryption handoff

7. backend/generation/secure_bank.py
   - AES-256-GCM question bank encryption

8. backend/generation/integration.py
   - Security integration adapter
   - Paper ID conversion
   - Encrypted package preparation

9. backend/generation/signed_dna.py
   - Ed25519 signed Paper DNA
   - Digital signature verification

10. backend/phoenix/recovery.py
    - Compromised question replacement
    - Fairness revalidation
    - Paper version management

11. backend/phoenix/authorization.py
    - Recovery manifest generation
    - Authority signature verification

### Verified Results

- Question bank: 3,000 questions
- Base papers: 15
- Reserve questions: 1,650
- Unique examination papers: 500
- Questions per paper: 90
- Questions per topic: 9
- Maximum questions per setter: 6
- Observed maximum IRT spread: 0.0

### Automated Testing

Latest individual tests:
73 passed in 9.70 seconds.

Earlier combined Student 1 and Student 2 tests:
178 passed in 143.09 seconds.

Full authorization integration test:
1 passed in 4.41 seconds.

All 500 encrypted examination papers were
successfully decrypted and integrity-verified
in a controlled test environment.

### Integration Requirements

Student 2:
- Secure assembly authorization
- Release revision management
- Recovery activation and old version revocation
- Secure key management

Student 3:
- Consume Paper DNA registry
- Map matched question IDs to affected papers
- Pass confirmed compromised IDs to Phoenix
- Report uncertainty without unsupported attribution

Student 4:
- Connect backend interfaces to FastAPI
- Display generation and fairness statistics
- Display recovery approval status
- Integrate the command centre dashboard
- Conduct final end-to-end testing

### Important Limitations

- Examination clock is simulated in testing.
- Assembly authorization requires deployment integration.
- Recovery approval does not automatically activate papers.
- Internal paper IDs use P001 to P500.
- External release IDs use P0001 to P0500.
- Individual paper versions and examination release
  revisions must be managed separately.
- Base and reserve state must be securely retained.
- Question contents, answer keys, private keys and
  trustee secrets must not be publicly exposed.
- Full forensic and website integration remains pending.

## Final Cross-Module Verification

Individual automated tests: 86 passed.

Student 3 Forensic Integration:
- 3 tests passed in 1.90 seconds.
- 3,000 synthetic questions processed.
- 500 forensic paper records verified.
- Complete paper identification: Passed.
- Shared evidence ambiguity: Passed.
- Insufficient evidence handling: Passed.

Student 2 Phoenix Integration:
- 1 test passed in 7.40 seconds.
- Original papers: 500.
- Affected papers: 32.
- Compromised question removal: Passed.
- Recovery fairness: Passed.
- Authority approval: Verified.
- New release revision: 2.
- Encrypted recovery packages: 500.
- Trustee approvals: 3/5.
- Premature release: Rejected.
- Verified recovered papers: 500.

Individual development: Completed.
Integration readiness: Ready.

Pending shared responsibilities:
- Central FastAPI integration.
- Frontend connectivity.
- Secure release revision activation.
- Previous release revocation.
- Final combined application testing.

## Generation Dashboard API Integration

### Actual Generation Benchmark

- Total questions: 3,000
- Total topics: 10
- Questions per topic: 300
- Total setters: 40
- Questions per setter: 75
- Base papers: 15
- Base questions: 1,350
- Reserve questions: 1,650
- Generated variants: 500
- Unique variants: 500
- Questions per paper: 90
- Valid papers: 500
- Invalid papers: 0
- Maximum setter contribution: 5 (allowed maximum: 6)
- Question replacements per variant: 12–15
- Generation execution time: 1.033038 seconds
- Mathematical validation checks: 21/21 passed

Benchmark uses synthetic data with fixed seeds. Execution time excludes encryption and distribution.

### IRT Fairness Results

| Ability | Expected Score | Score Spread |
|---|---:|---:|
| -1 | 31.043923 | 0.0 |
| 0 | 45.000000 | 0.0 |
| +1 | 58.956077 | 0.0 |

Allowed maximum spread: 0.5 marks.

Fairness validation: PASSED under the synthetic difficulty model.

### Implemented API Endpoints

| Method | Endpoint | Snapshot Key |
|---|---|---|
| GET | /api/v1/generation/status | status |
| GET | /api/v1/generation/statistics | statistics |
| GET | /api/v1/fairness/report | fairness |
| GET | /api/v1/papers/validation | validation |

### Integration Files

- backend/generation/api_router.py
- tests/test_generation_api.py

### Security

- Read-only aggregate dashboard endpoints.
- Authorization dependency required.
- No examination question text or answer keys exposed.
- HTTP 503 returned when generation results are unavailable.
- Shared identity service must be connected by Student 4.

### Integration Responsibilities

Student 4 must register the generation router in the central FastAPI application and provide the existing examination generation snapshot and shared authorization dependency.

API tests use simulated authorization. Central application authorization and frontend connectivity require combined verification.

Phoenix endpoints are outside this generation API milestone.

## Phoenix Recovery REST API

### Implemented Endpoints

- GET /api/v1/phoenix/status
- POST /api/v1/phoenix/propose

### Implementation Files

- backend/phoenix/api_router.py
- tests/test_phoenix_api.py

### Integration Functions

- build_reviewed_recovery()
- create_phoenix_router()

### Recovery Proposal Request

```json
{
    "case_id": "CASE-001"
}
```

### Example Recovery Proposal Response

```json
{
    "proposal_id": "PROP-001",
    "case_id": "CASE-001",
    "status": "PENDING_AUTHORIZATION",
    "affected_papers": 32,
    "fairness_passed": true,
    "activation_performed": false
}
```

The affected paper count depends on the reviewed evidence.

### Security Controls

- Authorization required for both endpoints.
- Recovery proposals use reviewed forensic evidence.
- Direct submission of compromised question IDs is rejected.
- Recovery preparation window enforced by the recovery helper.
- Examination questions and answer keys excluded from API responses.
- Automatic activation is disabled.

### Central Integration Requirements

Register the Phoenix router using the shared examination state, reviewed case provider and authorization dependencies.

Secure revision activation, previous release invalidation and persistent proposal storage remain central integration responsibilities.

API tests use simulated authorization and case lookup.
