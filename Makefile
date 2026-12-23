PYTHON := uv run --locked python -m
SOURCES := app scripts tests main.py

.PHONY: help install dev db-up db-stop db-init migrate index test lint format check

help: ## Show available commands
	@awk -F ':.*## ' '/^[a-z-]+:.*## / {printf "  make %-10s %s\n", $$1, $$2}' Makefile

install: ## Install locked dependencies including development tools
	uv sync --locked

dev: ## Start FastAPI with auto-reload
	$(PYTHON) uvicorn app.main:app --reload

db-up: ## Start PostgreSQL
	docker compose up -d db

db-stop: ## Stop PostgreSQL and retain data
	docker compose stop db

db-init: ## Enable pgvector in the running Compose database
	docker compose exec -T db sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" -c "CREATE EXTENSION IF NOT EXISTS vector"'

migrate: ## Apply Alembic migrations to DATABASE_URL
	$(PYTHON) alembic upgrade head

index: ## Sync data/docs to the database, removing stale chunks
	$(PYTHON) scripts.index_documents

test: ## Run integration tests (requires PostgreSQL with pgvector)
	$(PYTHON) unittest discover -s tests -v

lint: ## Check imports, formatting and style as in CI
	$(PYTHON) isort --check-only --diff $(SOURCES)
	$(PYTHON) black --check --diff $(SOURCES)
	$(PYTHON) flake8 $(SOURCES)

format: ## Sort imports and format Python files in place
	$(PYTHON) isort $(SOURCES)
	$(PYTHON) black $(SOURCES)

check: lint test ## Run lint and tests
