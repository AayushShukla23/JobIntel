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

## Not Started
- Ingestion
- Retrieval
- Memory
- Agent
- Explanations
- Frontend
- Evaluation

## Current Status
- Steps 0, 1, 2 and 3 completed.
- Backend foundation and database layer committed and pushed to GitHub.
- Local PostgreSQL container is healthy.
- Database migration 0001 is applied and verified.
- All 24 tests pass; Ruff and mypy checks pass.
- API startup and endpoint checks passed.