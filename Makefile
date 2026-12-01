.PHONY: help up down install run migrate migration test lint fmt typecheck check ingest

BACKEND := backend
SOURCE ?= greenhouse
COMPANY ?=

help: ## list available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

up: ## start local Postgres (pgvector) in Docker
	docker compose up -d db

down: ## stop local services
	docker compose down

install: ## install backend dependencies including the dev group
	cd $(BACKEND) && uv sync

run: ## run the API on http://localhost:7860 with reload
	cd $(BACKEND) && uv run uvicorn app.main:create_app --factory --reload --port 7860

migrate: ## apply all migrations to the database in DATABASE_URL
	cd $(BACKEND) && uv run alembic upgrade head

migration: ## create a migration from model changes: make migration m="describe change"
	cd $(BACKEND) && uv run alembic revision --autogenerate -m "$(m)"

test: ## run the test suite (integration tests need TEST_DATABASE_URL)
	cd $(BACKEND) && uv run pytest

lint: ## ruff lint and format check
	cd $(BACKEND) && uv run ruff check . && uv run ruff format --check .

fmt: ## auto-fix lint issues and format code
	cd $(BACKEND) && uv run ruff check --fix . && uv run ruff format .

typecheck: ## mypy in strict mode
	cd $(BACKEND) && uv run mypy app tests

check: lint typecheck test ## everything CI runs before a merge

ingest: ## sync jobs from an ATS source (make ingest SOURCE=greenhouse COMPANY=ag1)
	cd $(BACKEND) && uv run python -m app.ingestion.cli sync --source $(SOURCE) $(if $(COMPANY),--company $(COMPANY),)

.PHONY: extract
extract:
	cd backend && uv run python -m app.extraction.cli extract

embed:
	cd backend && uv run python -m app.retrieval.cli embed
