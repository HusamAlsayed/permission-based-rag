-include .env
export

# The dev container sets PY to its own interpreter.
PY ?= .venv/bin/python
BASE ?= main

.PHONY: install run dev auth-db-up auth-db-down auth-db-migrate token jira-story github-pr openapi openapi-check fmt lint types test check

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

check: lint types test  ## everything that must pass before a commit
