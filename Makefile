-include .env
export

# The dev container sets PY to its own interpreter.
PY ?= .venv/bin/python
BASE ?= main

.PHONY: install run dev auth-db-up auth-db-down auth-db-migrate token jira-story github-pr openapi openapi-check fmt lint types test check \
	web-install web-dev web-api web-fmt web-check

install:  ## install runtime and dev dependencies
	$(PY) -m pip install -r requirements-dev.txt

run:      ## start the server using config.yaml
	$(PY) -m app

dev:      ## start the server with auto-reload
	$(PY) -m uvicorn --factory app.main:create_app --reload --reload-dir app

auth-db-up: ## start local Postgres for auth state
	docker compose up -d postgres

auth-db-down: ## stop local Postgres for auth state
	docker compose down

auth-db-migrate: ## apply auth schema migrations
	$(PY) -m app.cli.migrate_auth_store

.PHONY: monitoring-up monitoring-down
monitoring-up: ## start Grafana, Tempo and Loki; Grafana is on http://localhost:3000
	docker compose -f docker-compose.monitoring.yml up -d

monitoring-down: ## stop Grafana, Tempo and Loki; keeps their data
	docker compose -f docker-compose.monitoring.yml down

token:    ## make token USER_ID=alice ROLES=engineering,support
	@$(PY) -m app.cli.issue_token --user "$(USER_ID)" --roles "$(ROLES)"

jira-story: ## make jira-story ISSUE_KEY=PROJ-123
	@$(PY) -m app.cli.work_item jira-story --issue "$(ISSUE_KEY)"

github-pr: ## make github-pr REPO=owner/repo TITLE=... HEAD=feature BASE=main
	@$(PY) -m app.cli.work_item github-pr --repo "$(REPO)" --title "$(TITLE)" --head "$(HEAD)" --base "$(BASE)" --body "$(BODY)"

openapi: ## regenerate openapi.json from FastAPI routes and schemas
	$(PY) -m app.cli.generate_openapi

openapi-check: ## fail if openapi.json is not in sync with current endpoints/schemas
	$(PY) -m app.cli.generate_openapi --check

fmt:      ## format and auto-fix
	$(PY) -m ruff format .
	$(PY) -m ruff check --fix .

lint:     ## run formatting/lint checks (no auto-fix)
	$(PY) -m ruff format --check .
	$(PY) -m ruff check .
	$(PY) -m app.cli.generate_openapi --check

types:
	$(PY) -m mypy

test:     ## run unit/integration tests
	$(PY) -m pytest

web-install: ## install frontend dependencies
	npm --prefix frontend ci

web-dev:  ## start the frontend with hot reload; needs a running API
	npm --prefix frontend run dev

web-api:  ## regenerate the frontend's API types from openapi.json
	npm --prefix frontend run api:generate

web-fmt:  ## format and auto-fix the frontend
	npm --prefix frontend run format

web-check: ## API types in sync, lint, types, tests and build of the frontend
	npm --prefix frontend run check

check: lint types test web-check  ## everything that must pass before a commit
