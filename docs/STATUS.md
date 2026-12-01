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

## Step 4: Job Ingestion — Greenhouse
- [x] Probed Greenhouse API and saved raw AG1 and Stripe fixtures
- [x] Added validated company board configuration
- [x] Implemented source-agnostic normalized job model
- [x] Implemented content hashing and deduplication keys
- [x] Implemented idempotent persistence and safe expiry
- [x] Implemented HTTP client with timeout, User-Agent, retries and backoff
- [x] Implemented strict Greenhouse parser with HTML-to-text extraction
- [x] Added fixture-based parser and HTTP client tests
- [x] Implemented ingestion CLI with source and company filters
- [x] Added Makefile ingestion target
- [x] Verified live AG1 sync: 10 jobs inserted; second run: 10 unchanged
- [x] Verified live Stripe sync: 768 jobs inserted; second run: 768 unchanged
- [x] Verified database counts: 778 active jobs across both boards, zero expired
- [x] Verified ingestion quality gates: Ruff, formatting, mypy and 59 tests passing
- [ ] Implement Lever source
- [ ] Implement Ashby source

## Step 5: Structured Extraction
- [x] Implemented rule-based extraction for work mode, employment type, seniority, salary, experience and locations
- [x] Added literal evidence strings for extracted classifications and experience
- [x] Added database evidence columns and biconditional constraints
- [x] Added extraction versioning and reset when source job content changes
- [x] Implemented transactional extraction service and CLI
- [x] Added unit and integration tests for extraction, evidence integrity, idempotency, version bumps, changed jobs and failure isolation
- [x] Verified live extraction: 778 selected, 778 written, zero failures
- [x] Verified second run: zero jobs selected
- [x] Verified evidence-integrity query: zero non-literal evidence strings
- [x] Audited a 50-job sample: four seniority false positives involving Product Manager titles
- [x] Verified quality gates: Ruff, formatting, mypy and 108 tests passing
- [ ] Refine seniority rules to distinguish job function from management seniority

## Not Started
- Retrieval
- Memory
- Agent
- Explanations
- Frontend
- Evaluation

## Current Status
- Steps 0–5 completed, with seniority refinement recorded as a follow-up.
- Greenhouse ingestion: 778 active jobs across AG1 and Stripe.
- Structured extraction: 778 jobs processed, zero failures and zero pending jobs.
- Second extraction run confirmed idempotency.
- Evidence integrity check: zero non-literal evidence strings.
- Manual 50-job audit: four seniority false positives; no observed errors in the other audited fields.
- Backend suite: 108 tests passed; Ruff, formatting and mypy checks passed.
- Lever and Ashby ingestion remain pending.
