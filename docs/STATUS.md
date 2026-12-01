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


## Seniority extraction (reconciled)

Extraction version: 2 (all 843 active jobs).

| Source     | Active | Classified | Unknown |
|------------|--------|------------|---------|
| Greenhouse | 778    | 131        | 647     |
| Lever      | 65     | 30         | 35      |
| Total      | 843    | 161        | 682     |

Distribution of active jobs by seniority, with evidence counts:

| Value        | Count | Evidence observed                                              |
|--------------|-------|----------------------------------------------------------------|
| intern       | 20    | "Intern" 19, "Internship" 1                                    |
| entry        | 0     | none                                                           |
| mid          | 0     | none                                                           |
| senior       | 28    | "Senior" 26, "Sr" 1, "Sr." 1                                   |
| staff_plus   | 58    | "Staff" 54, "Principal" 4                                      |
| manager_plus | 55    | "Engineering Manager" 25, "Head of" 22, "Director" 7, "VP" 1   |
| unknown      | 682   | no evidence (by design)                                        |

Checks:
- Every classified row has literal evidence. Classified without evidence: 0.
- Every unknown row has no evidence. Unknown with evidence: 0.
- Every `manager_plus` row carries a leadership phrase. No bare "Manager" evidence was found.
- No active row carries an extraction version other than 2.

History:
- Version 1 (Step 5 live run): 286 known out of 778 Greenhouse jobs.
- Version 2 (rule correction, job-function titles such as "Product Manager" are not management seniority): 131 known out of 778 Greenhouse jobs.
- Lever added 30 known jobs, giving 161 known out of 843.
- The 155-row reduction from version 1 to version 2 is a count difference. A row-level diff between the two versions was not recorded, so the claim that every removed row was a job-function false positive is not verified. The 50-row audit covered only the four Product Manager errors.

Known limitation: the audit sample of 50 rows is too small to estimate the error rate for seniority across all rows.



## Hybrid retrieval (Step 7)

Status: code and tests complete. Retrieval quality is not measured yet.

- Embedding model: BAAI/bge-small-en-v1.5 via fastembed, 384 dimensions.
- Embedded active jobs: 843 of 843. Missing: 0. Wrong dimensions: 0. Models: 1.
- Second backfill run: examined 843, selected 0, written 0.
- Legs: full-text (websearch_to_tsquery, english) and dense (pgvector cosine distance), top 50 each, fused with reciprocal rank fusion, k = 60.
- Three smoke queries were run ("payments infrastructure", "robotics hardware", "python backend postgres"). The results are recorded as observations only. They are not relevance measurements. Relevance is measured in the labelled evaluation, which has not started.
- Reranker, exclusions, personalisation, and evaluation are not implemented.
- Backend suite: 148 passed. Ruff, formatting and mypy passed. Third-party deprecation warnings, count varies by run.



## Level 1 status

- Active jobs: 843 of 10,000 required (8.4%).
- Boards configured: Greenhouse 2 (ag1, stripe), Lever 3 (bellotalabs, doxel, hevodata).
- Level 1 is not met. The README must say the free tier handles roughly 20k to 50k jobs, not millions, once the volume is reached.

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
- Hybrid-search smoke checks executed for three queries; observations only, not measured relevance.
- Backend suite: 148 tests passed; Ruff, formatting and mypy checks passed.
- Memory, Agent, Explanations, Frontend and Evaluation remain pending.
