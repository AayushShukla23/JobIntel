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

## Step 7: Embeddings and Hybrid Retrieval
- [x] Added FastEmbed adapter using BAAI/bge-small-en-v1.5 (384 dimensions)
- [x] Implemented embedding text generation and SHA-256 change detection
- [x] Implemented idempotent embedding backfill with batch commits
- [x] Implemented full-text and dense retrieval using pgvector cosine distance
- [x] Implemented reciprocal rank fusion (RRF, k=60) over top-50 retrieval legs
- [x] Added retrieval search CLI and Makefile embed target
- [x] Verified live backfill: 843 examined, 843 embedded, zero missing
- [x] Verified idempotency: second run selected 0 and wrote 0
- [x] Verified database dimensions: 384, one embedding model, zero incorrect dimensions
- [x] Verified three hybrid-search smoke checks (observed, not measured)
- [x] Verified integration tests and full backend suite: 148 passed

### Retrieval observations
- `payments infrastructure`: results included both FTS and dense ranks.
- `robotics hardware`: results came from the dense leg.
- `python backend postgres`: results came from the dense leg.
- These are qualitative smoke checks, not retrieval-quality measurements.


## Not Started
- Memory
- Agent
- Explanations
- Frontend
- Evaluation

## Current Status
- Steps 0–5 and Step 7 completed.
- Greenhouse ingestion: 778 active jobs across AG1 and Stripe.
- Lever ingestion: 65 additional active jobs; total active jobs: 843.
- Structured extraction: 778 jobs processed under version 2, zero failures and zero pending jobs.
- Retrieval: 843 active jobs embedded using BAAI/bge-small-en-v1.5 (384 dimensions); zero missing embeddings.
- Embedding backfill idempotency confirmed: second run selected 0 and wrote 0.
- Current live seniority distribution: intern 20, manager_plus 55, senior 28, staff_plus 58, unknown 682.
- Historical seniority comparison from the Step 7 plan: 286 before version 2 correction to 131 after correction, primarily because bare "Manager" titles are no longer classified. The current live query reports 161 classified jobs; this difference has not yet been reconciled.
- Level 1 volume: 843 of 10,000 active jobs (8.4%). Level 1 is not complete.
- Hybrid-search smoke checks executed for three queries; observations only, not measured relevance.
- Backend suite: 148 tests passed; Ruff, formatting and mypy checks passed.
- Memory, Agent, Explanations, Frontend and Evaluation remain pending.
