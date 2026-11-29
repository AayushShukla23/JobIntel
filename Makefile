.PHONY: help up down install run test lint fmt typecheck check

BACKEND := backend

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

test: ## run the test suite (live tests excluded)
	cd $(BACKEND) && uv run pytest

lint: ## ruff lint and format check
	cd $(BACKEND) && uv run ruff check . && uv run ruff format --check .

fmt: ## auto-fix lint issues and format code
	cd $(BACKEND) && uv run ruff check --fix . && uv run ruff format .

typecheck: ## mypy in strict mode
	cd $(BACKEND) && uv run mypy app tests

check: lint typecheck test ## everything CI runs before a merge
