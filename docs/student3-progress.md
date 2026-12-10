# GHOST PAPER — Module Progress

Student: Student 3
Assigned role: Cybersecurity and Forensic Intelligence Engineer
Git branch: feature/leak-intelligence
Project repository: Syntax-Squad

## Completed features

No functional features implemented yet.
Development environment setup completed.

## Files created or modified

- backend/monitoring/**init**.py
- backend/forensics/**init**.py
- backend/audit/**init**.py
- tests/test_forensics.py
- docs/student3-progress.md
- docs/student3-handover.md

## Dependencies installed

- Python 3.12.4
- FastAPI
- Uvicorn
- NumPy
- SciPy
- Scikit-learn
- RapidFuzz
- Cryptography
- Pytest
- HTTPX

## Completed API routes

None.

## Automated tests executed

None yet.

## Actual test results

Dependency imports and pip check reported successful
by developer. Automated module testing pending.

## Current errors or blockers

- PowerShell activation blocked; using venv Python directly.
- Local Git exclusions configured.
- Shared requirements.txt pending.
- Shared API contract pending confirmation.

## Dependencies on other students

- Student 1: Question bank and Paper DNA registry.
- Student 2: Authorized security events.
- Student 4: Shared API contract and dashboard integration.

## Remaining tasks

- [ ] Security event schema
- [ ] Ghost Sentinel
- [ ] Ghost Bait
- [ ] AI Leak Detective
- [ ] Ghost Ambiguity Engine
- [ ] Leak Blast Radius
- [ ] Ghost Witness and Time Machine
- [ ] Synthetic forensic benchmarks
- [ ] Automated testing
- [ ] API integration
- [ ] Final handover

## Next development step

Implement the security event schema and event logging.

## Important architecture decisions

- Use synthetic examination data only.
- Restrict development to Student 3 modules.
- Use explainable risk classification.
- Never automatically accuse individuals.
- Report forensic uncertainty.
- Keep decoys separate from genuine examination workflows.
- Never commit credentials or private keys.

## Latest tested Git commit

No functional module commit tested yet.

## Milestone 1 - Security Event Logging

Date: 10 December 2026
Status: Completed and tested

### Implemented components

- Security event schema
- Security alert schema
- Unique event identifiers
- Timezone-aware timestamps
- Persistent SQLite event storage
- Actor-based event filtering
- Duplicate event rejection
- Parameterized SQL queries

### Files implemented

- backend/monitoring/event_schema.py
- backend/monitoring/event_store.py
- tests/test_forensics.py

### Actual automated test results

Total tests: 9
Passed: 9
Failed: 0
Execution time: 0.43 seconds

### Verified dependency versions

- Python: 3.12.4
- FastAPI: 0.166.0
- Uvicorn: 0.56.0
- NumPy: 2.5.5
- SciPy: 1.18.1
- Scikit-learn: 1.10.0
- RapidFuzz: 3.14.7
- Cryptography: 51.0.1
- Pytest: 9.2.0
- Pydantic: 2.14.4
- HTTPX: 0.29.0

### Current limitations

- Risk classification is not implemented yet.
- Persistent storage is not yet tamper-evident.
- Shared API contract requires team confirmation.
- Security event ingestion requires authentication.
- Dependency versions require team coordination.

### Next development step

Implement Ghost Sentinel risk classification engine.

## Milestone 2 - Ghost Sentinel

Date: 10 December 2026
Status: Core service implemented and tested

### Completed functionality

- Explainable LOW, MEDIUM and HIGH risk classification.
- Repeated authentication failure detection.
- Repeated trustee approval failure detection.
- Premature examination access alert classification.
- Cross-centre access alert classification.
- Automatic security alert generation.
- Persistent SQLite alert storage.
- Atomic event and alert transactions.
- Risk-based alert filtering.
- Investigation status management.
- Dashboard summary statistics.
- Duplicate event prevention.

### Files created or modified

- backend/monitoring/risk_engine.py
- backend/monitoring/sentinel.py
- tests/test_forensics.py
- docs/student3-progress.md

### Actual automated test results

Total tests: 26
Passed: 26
Failed: 0
Execution time: 1.30 seconds

### Previous verified commit

5c4ec50

### Current limitations

- Risk classification uses predefined demonstration rules.
- Real-world detection accuracy has not been established.
- Authenticated API integration is pending.
- Investigation updates require authorization.
- Tamper-evident audit integration is pending.
- High-risk alerts do not establish individual guilt.

### Estimated overall progress

30% completed.
70% remaining.

### Next development step

Implement Ghost Bait using isolated synthetic decoy
resources in the authorized local demonstration.

## Milestone 3 - Ghost Bait Canary Tripwire

Date: 10 December 2026
Status: Local simulation implemented and tested

### Completed functionality

- Registry of three isolated synthetic decoy resources.
- Simulated unauthorized interaction detection.
- CANARY_TRIGGERED security event generation.
- Automatic HIGH risk alert classification.
- Persistent canary alerts through Ghost Sentinel.
- Authorized interaction handling.
- Unknown decoy resource rejection.

### Files created or modified

- backend/monitoring/canary.py
- tests/test_forensics.py
- docs/student3-progress.md

### Actual automated test results

Total tests: 31
Passed: 31
Failed: 0
Execution time: 1.38 seconds

### Previous verified GitHub commit

499f298

### Current limitations

- Canary interactions are explicitly simulated.
- No external surveillance or file monitoring.
- No genuine examination data in decoy resources.
- Authenticated API integration is pending.
- Simulated authorization must not replace actual
  backend authorization.
- High-risk alerts are not proof of individual guilt.

### Estimated overall progress

40% completed.
60% remaining.

### Next development step

Implement AI Leak Detective using character n-gram
TF-IDF and RapidFuzz text similarity.

Coordinate question bank format with Student 1.

## Milestone 4 - AI Leak Detective

Date: 10 December 2026
Status: Core matching engine implemented and tested

### Completed functionality

- Character n-gram TF-IDF matching.
- RapidFuzz text similarity.
- Combined weighted similarity scoring.
- Unicode and whitespace normalization.
- Exact and modified question matching.
- Top three candidate question reporting.
- Question-level ambiguity detection.
- MATCHED, UNCERTAIN and UNMATCHED classification.
- Processing of 20 to 90 submitted questions.
- Unique matched question ID extraction.
- Duplicate question ID rejection.
- Invalid evidence size rejection.

### Files created or modified

- backend/forensics/forensic_schema.py
- backend/forensics/text_normalizer.py
- backend/forensics/leak_detector.py
- tests/test_forensics.py
- docs/student3-progress.md

### Actual automated test results

Total tests: 43
Passed: 43
Failed: 0
Execution time: 3.50 seconds

### Previous verified GitHub commit

d23c535

### Algorithm configuration

- TF-IDF weight: 0.70
- RapidFuzz weight: 0.30
- Character n-gram range: 2 to 5
- Match threshold: 0.78
- Uncertain threshold: 0.55
- Minimum candidate margin: 0.07

### Current limitations

- Tested using a small synthetic question bank.
- Full 3000-question benchmark pending.
- Similarity scores are not calibrated probabilities.
- Robustness to 10% word edits requires benchmarking.
- Robustness to 20% fabricated content requires benchmarking.
- Student 1 question bank integration pending.
- Investigator authorization pending.
- Document-level source attribution not implemented yet.
- Unmatched questions are not necessarily fabricated.

### Estimated overall progress

55% completed.
45% remaining.

### Next development step

Implement Ghost Ambiguity Engine for single-paper,
mixed-paper, setter-memory and fabricated-content
hypotheses with uncertainty reporting.

## Milestone 5 - Ghost Ambiguity Engine

Date: 10 December 2026
Status: Core attribution engine implemented and tested

### Completed functionality

- Single-paper source attribution.
- Two-paper mixture hypothesis evaluation.
- Three-paper mixture hypothesis evaluation.
- Setter-memory hypothesis evaluation.
- Possible fabricated-content assessment.
- Evidence coverage calculation.
- Candidate support scoring.
- Complexity penalty for mixed-source hypotheses.
- Exclusive evidence calculation.
- Top five candidate source reporting.
- Candidate score margin calculation.
- SUPPORTED, AMBIGUOUS and INCONCLUSIVE verdicts.
- Uncertainty reporting.
- Duplicate evidence handling.
- Shared base-question ambiguity detection.
- Invalid question ID rejection.

### Files created or modified

- backend/forensics/ambiguity_engine.py
- tests/test_forensics.py
- docs/student3-progress.md

### Actual automated test results

Total tests: 53
Passed: 53
Failed: 0
Execution time: 3.37 seconds

### Previous verified GitHub commit

0d6092b

### Algorithm configuration

- Complexity penalty: 0.08
- Minimum unique evidence: 5
- Minimum evidence coverage: 0.75
- Minimum candidate margin: 0.08
- Maximum mixture candidate pool: 40
- Minimum exclusive evidence per source: 2

### Current limitations

- Tested using small synthetic fixtures.
- Full 500-paper attribution benchmark pending.
- Mixture search is limited to 40 candidate papers.
- Support scores are not calibrated probabilities.
- Unmatched content does not prove fabrication.
- Setter overlap does not prove setter involvement.
- Shared base questions may cause ambiguity.
- Paper DNA integration with Student 1 is pending.
- All findings require authorized investigator review.

### Estimated overall progress

65% completed.
35% remaining.

### Next development step

Implement Leak Blast Radius Engine to calculate
affected examination papers, exposed question counts,
exposure percentages and reviewed recovery inputs
for the Phoenix Protocol.

## Milestone 6 - Leak Blast Radius Engine

Date: 10 December 2026
Status: Core engine implemented and tested

### Completed functionality

- Examination paper exposure analysis.
- Affected and unaffected paper counts.
- Per-paper exposure percentage calculation.
- Overall affected paper percentage.
- Maximum and average exposure calculation.
- Shared question exposure detection.
- Unique exposed question identification.
- Possible and confirmed exposure separation.
- Reviewed question IDs for Phoenix recovery.
- Duplicate evidence handling.
- Invalid paper registry rejection.
- Prevention of automatic recovery.

### Files created or modified

- backend/forensics/blast_radius.py
- tests/test_forensics.py
- docs/student3-progress.md

### Actual automated test results

Total tests: 63
Passed: 63
Failed: 0
Execution time: 3.37 seconds

### Previous verified GitHub commit

0266a88

### Current limitations

- Tested using synthetic paper fixtures.
- Full 500-paper integration is pending.
- Investigator authentication is pending.
- Paper registry version verification is pending.
- Phoenix recovery integration is pending.
- Possible exposure does not prove document origin.
- Recovery requires authorized investigator review.
- No matched exposure does not guarantee security.

### Estimated overall progress

75% completed.
25% remaining.

### Next development step

Implement Ghost Witness using tamper-evident
audit logs and digitally signed checkpoints.

Implement Time Machine for chronological
security incident reconstruction.

## Milestone 7 - Ghost Witness

Date: 10 December 2026
Status: Core audit verification implemented and tested

### Completed functionality

- SHA-256 security event hash chaining.
- Canonical JSON serialization.
- Ed25519 digitally signed audit checkpoints.
- Independent public-key signature verification.
- Modified security record detection.
- Missing security record detection.
- Incorrect verification key rejection.
- Audit log identity verification.
- Checkpoint serialization and restoration.
- Previous checkpoint verification.
- Verified prefix and unverified tail reporting.

### Files created or modified

- backend/audit/ghost_witness.py
- tests/test_forensics.py
- docs/student3-progress.md

### Actual automated test results

Total tests: 72
Passed: 72
Failed: 0
Execution time: 4.36 seconds

### Previous verified GitHub commit

b294af3

### Cryptographic mechanisms

- SHA-256
- Ed25519 digital signatures
- Canonical JSON serialization

### Current limitations

- Audit integrity is tamper-evident, not tamper-proof.
- Independent checkpoint storage is pending.
- Trusted public-key provisioning is pending.
- Secure signing-key custody is pending.
- New records after a checkpoint remain unverified.
- Investigation status changes are not yet protected.
- Checkpoint timestamps do not establish trusted time.
- Verification requires the latest trusted checkpoint
  to detect rollback.
- Tests use temporary synthetic databases and keys.

### Estimated overall progress

82% completed.
18% remaining.

### Next development step

Implement Time Machine for chronological incident
reconstruction, event filtering and investigation
timeline generation.

## Milestone 8 - Ghost Time Machine

Date: 10 December 2026
Status: Core incident reconstruction implemented and tested

### Completed functionality

- Chronological security incident reconstruction.
- Actor-based event filtering.
- Examination centre filtering.
- Event type filtering.
- Time-range filtering.
- Security risk level reconstruction.
- Risk distribution calculation.
- Incident duration calculation.
- Cryptographically verified timeline entries.
- Unverified record identification.
- Failed checkpoint verification reporting.
- Single-snapshot audit verification.
- Invalid time filter rejection.
- Empty database handling.

### Files created or modified

- backend/audit/time_machine.py
- tests/test_forensics.py
- docs/student3-progress.md

### Actual automated test results

Total tests: 83
Passed: 83
Failed: 0
Execution time: 5.28 seconds

### Previous verified GitHub commit

f35200b

### Assigned core features completed

15. Ghost Sentinel
16. Ghost Bait
17. AI Leak Detective
18. Ghost Ambiguity Engine
19. Leak Blast Radius
20. Ghost Witness and Time Machine

### Current limitations

- Recorded timestamps are not independently trusted.
- Risk levels are reconstructed using current rules.
- Temporal correlation does not establish guilt.
- Independent checkpoint storage is pending.
- Investigator authentication is pending.
- Shared API integration is pending.
- Full-scale forensic benchmarks are pending.
- Investigation status changes are not audited yet.
- Tests currently use synthetic data.

### Estimated overall progress

88% completed.
12% remaining.

### Next development step

Implement FastAPI integration endpoints, validate
the shared API contract, perform full-scale forensic
benchmarks and prepare team handover documentation.

## Milestone 9 - Forensic Integration Adapter

Date: 10 December 2026
Status: Integration adapter implemented and locally tested

### Completed functionality

- Student 1 question schema compatibility.
- Student 1 paper variant schema compatibility.
- Question bank conversion.
- Paper registry conversion.
- Paper version metadata preservation.
- Answer key exclusion from forensic records.
- Centralized forensic engine initialization.
- Complete forensic analysis pipeline.
- Duplicate paper and question rejection.
- Invalid paper version rejection.
- Unknown question ID rejection.
- Empty input rejection.

### Files created or modified

- backend/forensics/integration.py
- tests/test_forensics.py
- docs/student3-progress.md

### Actual automated test results

Total tests: 92
Passed: 92
Failed: 0
Execution time: 5.02 seconds

### Previous verified GitHub commit

ce93bd5

### Student 1 inspected commit

034c327

### Current limitations

- Integration tests use synthetic compatible objects.
- Actual generated question bank integration is pending.
- Actual 500-paper registry validation is pending.
- Cryptographic paper version verification is pending.
- Student 4 API contract is unavailable.
- Investigator authentication is pending.
- Phoenix recovery integration is pending.
- Full-scale forensic benchmarks are pending.

### Estimated overall progress

90% completed.
10% remaining.

### Next development step

Implement protected FastAPI integration endpoints
for the Ghost Command Centre dashboard.

## Milestone 10 - FastAPI Integration Router

Date: 10 December 2026
Status: API router implemented and locally tested

### Completed functionality

- Reusable FastAPI integration router.
- Default-deny investigator authorization.
- Invalid authorization rejection.
- Security summary endpoint.
- Security alerts endpoint.
- Combined forensic analysis endpoint.
- Incident timeline endpoint.
- Audit verification endpoint.
- Submitted question validation.
- Sensitive question text exclusion.
- Answer key exclusion.
- Cache-Control protection for successful responses.
- Server-provided audit checkpoint verification.
- Missing checkpoint handling.
- Prevention of automatic recovery authorization.

### Available API endpoints

GET /api/security/summary
GET /api/security/alerts
POST /api/forensics/analyze
GET /api/audit/timeline
GET /api/audit/verify

### Files created or modified

- backend/forensics/api_router.py
- tests/test_forensics.py
- docs/student3-progress.md

### Actual automated test results

Total tests: 104
Passed: 104
Failed: 0
Warnings: 1
Execution time: 6.67 seconds

### Warning

StarletteDeprecationWarning concerning the HTTP
testing client. No test failures were reported.

### Previous verified GitHub commit

be79420

### Current limitations

- Actual team authentication integration is pending.
- Authorization dependencies used in tests are
  strictly for automated testing.
- Shared API contract compatibility is pending.
- Independent checkpoint storage is pending.
- Request rate limiting is pending.
- Full-scale forensic benchmarks are pending.
- Actual Student 1 generated data integration is pending.
- Phoenix recovery authorization remains separate.

### Estimated overall progress

94% completed.
6% remaining.

### Next development step

Perform full-scale forensic benchmarking using
3000 synthetic questions and 500 examination papers.
Measure matching accuracy, false positives,
source attribution, exposure calculation and
execution time.

## Milestone 11 - Full-Scale Forensic Benchmark

Date: 10 December 2026
Status: Implemented, tested and benchmarked

### Benchmark configuration

- Random seed: 2026
- Synthetic question bank: 3000 questions
- Examination paper variants: 500
- Base paper families: 15
- Synthetic setters: 40
- Investigation scenarios: 7
- Submitted questions: 280
- Genuine submissions: 216
- Decoy submissions: 64

### Actual benchmark results

- Matching precision: 100%
- Matching recall: 100%
- Decoy false-positive rate: 0%
- Correct question IDs: 216
- Incorrect question IDs: 0
- False-positive decoy matches: 0
- Uncertain submissions: 35
- Unmatched submissions: 29
- Correct top-ranked sources: 5/5 applicable scenarios
- Affected-paper Jaccard similarity: 100% in all scenarios
- Unauthorized recovery inputs: 0

### Execution performance

- Engine initialization: 0.705 seconds
- Total analysis time: 4.835 seconds
- Average scenario time: 0.691 seconds
- Maximum scenario time: 1.5016 seconds
- Minimum scenario time: 0.233 seconds

### Actual automated test results

Total tests: 107
Passed: 107
Failed: 0
Warnings: 1
Execution time: 7.57 seconds

### Files created or modified

- backend/forensics/benchmark.py
- tests/test_forensics.py
- docs/student3-progress.md

### Previous verified GitHub commit

2292b3d

### Current limitations

- Results are from an independent synthetic benchmark.
- Actual Student 1 generated papers are not tested yet.
- Question modifications use controlled substitutions.
- Repeated decoy content across scenarios is possible.
- Real-world forensic accuracy is not established.
- Mixture searches are limited to 40 candidate papers.
- Paper fairness and setter limits are not validated.
- Source support scores are not probabilities.
- Actual team authentication is pending.
- Independent checkpoint storage is pending.
- Phoenix recovery integration is pending.

### Estimated overall progress

97% completed.
3% remaining.

### Next development step

Integrate with the other team members, verify shared
interfaces, execute combined system tests and prepare
final Student 3 handover documentation.

## Milestone 12 - Team Integration Bridge

Date: 10 December 2026
Status: Integration bridge implemented and locally tested

### Completed functionality

- Student 1 paper ID conversion compatibility.
- Internal to external paper ID mapping.
- Paper version metadata preservation.
- Duplicate external ID rejection.
- Invalid external ID rejection.
- Student 2 identity interface compatibility.
- Bearer token authentication dependency.
- Auditor-only forensic API authorization.
- Missing session rejection.
- Invalid session rejection.
- Unauthorized role rejection.
- Revoked session rejection.
- Default-deny authorization preservation.

### Files created or modified

- backend/forensics/team_bridge.py
- tests/test_forensics.py
- docs/student3-progress.md

### Actual automated test results

Total tests: 116
Passed: 116
Failed: 0
Warnings: 1
Latest execution time: 7.36 seconds

### Previous verified GitHub commit

78846c0

### Inspected teammate commits

Student 1: 4265870
Student 2: bc09c53

### Full-scale synthetic benchmark results

Question bank: 3000
Paper variants: 500
Investigation scenarios: 7
Submitted questions: 280
Matching precision: 100%
Matching recall: 100%
Decoy false-positive rate: 0%
Affected-paper Jaccard similarity: 100%
Total analysis time: 4.835 seconds

### Current limitations

- Bridge tests use synthetic identity fixtures.
- Actual combined team testing remains pending.
- Student 4 central application registration is pending.
- Independent audit checkpoint storage is pending.
- Actual generated paper integration is pending.
- Security event ingestion integration is pending.
- Auditor-only authorization requires team confirmation.
- Benchmark results do not establish real-world accuracy.

### Estimated individual progress

98% completed.

### Next development step

Complete Student 3 handover documentation,
provide integration instructions to Student 4,
and perform combined system verification.
