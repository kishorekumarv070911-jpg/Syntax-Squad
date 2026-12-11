# GHOST PAPER — PHANTOM Protocol

## Project Overview

GHOST PAPER is a synthetic examination security
ecosystem designed to improve examination security,
mathematical fairness, secure distribution,
leak investigation and recovery.

## Core Objectives

- Prevent premature examination paper disclosure.
- Generate 500 distinct examination papers.
- Maintain mathematical fairness using 1PL IRT.
- Support online and offline examination centres.
- Investigate leaks with uncertainty reporting.
- Enable validated question replacement and recovery.
- Provide centralized examination security monitoring.

## Technology Stack

- Python 3.12
- FastAPI
- React
- Vite
- Tailwind CSS
- SQLite
- NumPy
- SciPy
- Cryptography
- Scikit-learn
- RapidFuzz
- Recharts
- Pytest

## Team Responsibilities

Student 1:
Paper generation, fairness, Paper DNA and Phoenix.

Student 2:
Cryptography, identity and secure distribution.

Student 3:
Monitoring, forensic investigation and audit.

Student 4:
Command Centre, frontend, shared backend,
integration and testing.

## Development Branches

main
feature/paper-engine
feature/secure-release
feature/leak-intelligence
feature/command-centre

## Windows Backend Setup

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

## Start Backend

    .\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload

## Backend Address

http://127.0.0.1:8000

## API Documentation

http://127.0.0.1:8000/docs

## Run Automated Tests

    .\.venv\Scripts\python.exe -m pytest tests/test_integration.py -v

## Current Development Status

- Initial FastAPI backend implemented.
- SQLite connectivity implemented.
- Examination specification endpoint implemented.
- Four initial automated tests passed.
- One test warning pending inspection.
- Shared API contract drafted.
- Frontend development pending.
- Security module integration pending.

## Security Notice

This project uses synthetic examination data.

The current scaffold does not establish that all
security requirements have been implemented.

The final prototype will document its trust assumptions,
simulation boundaries and verification results.

No production credentials, encryption keys or confidential
examination papers should be committed to this repository.