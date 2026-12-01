# Project Status

## Step 0: Tooling
- [x] Git 2.40+
- [x] Docker
- [x] Node.js 20+
- [x] uv
- [x] Python 3.12
- [x] pre-commit
- [x] gitleaks

## Step 1: Initial Project Structure
- [x] Created full project directory structure
- [x] Created root .gitignore
- [x] Initialized Git repository on main
- [x] Created initial commit
- [x] Created GitHub repository
- [x] Connected remote origin
- [x] Pushed main branch to GitHub

## Step 2: Backend Foundation
- [x] Configured backend dependencies and development tooling
- [x] Configured Ruff, mypy and pytest
- [x] Implemented FastAPI application factory
- [x] Implemented structured error responses
- [x] Implemented request ID middleware
- [x] Implemented health endpoint
- [x] Added Makefile for common developer tasks
- [x] Configured local PostgreSQL with pgvector
- [x] Verified PostgreSQL extensions: vector, pg_trgm and pgcrypto
- [x] Verified API health endpoint (HTTP 200)
- [x] Verified 404 error handling and request ID propagation

## Infrastructure Notes
- Local PostgreSQL uses host port 5433 because another local container holds 5432.
- PostgreSQL container port remains unchanged at 5432.
- Existing containers were left untouched.

## Step 3: Database Layer
- [x] Added SQLAlchemy, Alembic, psycopg and pgvector dependencies
- [x] Implemented companies and jobs SQLAlchemy models
- [x] Created initial migration 0001 (extensions, tables, weighted full-text trigger, GIN/HNSW partial indexes)
- [x] Enforced database schema guarantees: salary requires evidence, no self-canonical job, unique source job IDs, enum vocabularies and industry confidence range
- [x] Added integration tests for migration round trip, model/migration parity and schema constraints
- [x] Verified all 24 tests pass
- [x] Verified Alembic migration and schema parity
- [x] Normalized CHECK constraint names to a single prefix in migration 0003


# Project Status

## Step 4: Greenhouse Ingestion
- [x] Implemented HTTP client with timeout, User-Agent, retries and backoff
- [x] Implemented strict Greenhouse parser with HTML-to-text extraction
- [x] Added fixture-based parser and HTTP client tests
- [x] Implemented ingestion CLI with source and company filters
- [x] Added Makefile ingestion target
- [x] Verified live AG1 sync: 10 jobs inserted; second run: 10 unchanged
- [x] Verified live Stripe sync: 768 jobs inserted; second run: 768 unchanged
- [x] Verified database counts: 778 active jobs across both boards, zero expired
- [x] Verified ingestion quality gates

## Step 5: Structured Extraction
- [x] Implemented rule-based extraction for work mode, employment type, seniority, salary, experience and locations
- [x] Added literal evidence strings for extracted classifications and experience
- [x] Added database evidence columns and biconditional constraints
- [x] Added extraction versioning and reset when source job content changes
- [x] Implemented transactional extraction service and CLI
- [x] Added unit and integration tests for extraction, evidence integrity, idempotency, version bumps, changed jobs and failure isolation
- [x] Corrected seniority rules to distinguish product-management job function from explicit management seniority
- [x] Verified version 2 live extraction: 778 selected, 778 written, zero failures
- [x] Verified second version 2 run: zero jobs selected
- [x] Verified all 778 active jobs are on extraction version 2, with zero pending
- [x] Verified experience evidence integrity: 180 values, 180 evidence records, zero mismatches
- [x] Verified classification evidence constraints in the database
- [x] Audited Product Manager titles: ordinary Product Manager roles are unknown; Staff Product Manager roles are staff_plus
- [x] Verified quality gates: Ruff, formatting, mypy and 117 tests passing

## Not Started
- Retrieval
- Memory
- Agent
- Explanations
- Frontend
- Evaluation

## Current Status
- Steps 0–5 completed.
- Greenhouse ingestion: 778 active jobs across AG1 and Stripe.
- Structured extraction: 778 jobs processed under version 2, zero failures and zero pending jobs.
- Second extraction run confirmed idempotency.
- Evidence-backed classifications: work mode 127, employment type 37, seniority 131.
- Experience: 180 extracted values with matching evidence and zero mismatches.
- Seniority correction: Product Manager alone no longer implies manager_plus; explicit leadership titles and staff-level precedence are applied.
- Backend suite: 117 tests passed; Ruff, formatting and mypy checks passed.
- Lever and Ashby ingestion remain pending.
