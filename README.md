# Best Practices RAG

Question answering and content generation over documents, limited to what each user may see.

## Run

```bash
make install
cp .env.example .env    # then set RAG_JWT_SECRET
make auth-db-up
make auth-db-migrate
make run                # API docs at http://127.0.0.1:8000/docs
make openapi            # regenerate openapi.json from current endpoints
make token USER_ID=alice ROLES=engineering
make jira-story ISSUE_KEY=PROJ-123
make github-pr REPO=owner/repo TITLE="My change" HEAD=feature/my-change
make lint               # run formatting/lint checks
make test               # run tests
make check              # format, lint, types, tests; backend and frontend
```

The web interface lives in `frontend/` and needs Node 26:

```bash
make web-install
make web-dev            # http://localhost:5173, sends /v1 to the API on port 8000
```

See [frontend/README.md](frontend/README.md), also for how to create the first administrator.

## Dev container

Open the folder in VS Code and choose **Reopen in Container**. Dependencies are
installed into the container's `/home/vscode/.venv`, which the VS Code Python
extension and `make` targets use automatically. Create `.env` as above; port
8000 (API) and 5173 (frontend) are forwarded.

To pass Jira/GitHub tokens into the container, copy
`.devcontainer/devcontainer.env.example` to `.devcontainer/devcontainer.env`
and set `JIRA_BASE_URL`, `JIRA_TOKEN`, and `GITHUB_TOKEN` (plus optional
`JIRA_EMAIL` and `GITHUB_REPOSITORY`).

For Postgres connectivity from the devcontainer, set
`AUTH_DB_HOST=host.docker.internal` in `.devcontainer/devcontainer.env`.

Use the integration CLI directly if needed:

```bash
python -m app.cli.work_item jira-story --issue PROJ-123
python -m app.cli.work_item github-pr --repo owner/repo --title "My change" --head feature/my-change
```

## Copilot skill

This repository includes a custom skill at
`.github/skills/deliver-story/SKILL.md`.

Use it to deliver a Jira story end-to-end in an isolated worktree, including
`make check` validation and an independent reviewer feedback loop.

## Layout

| Path | Contents | Go equivalent |
|---|---|---|
| `config.yaml`, `app/config.py` | All settings, and their types | config struct |
| `app/main.py` | Wires everything together | `cmd/server/main.go` |
| `app/domain/` | Types, permission rules, interfaces (`ports.py`) | `internal/domain` |
| `app/services/` | Use cases; no HTTP, no vendor SDKs | `internal/service` |
| `app/adapters/` | Qdrant, embeddings, Claude, JWT | `internal/adapter` |
| `app/api/routes/`, `app/api/schemas/` | One file per resource: endpoints, request/response types | handlers, DTOs |
| `app/api/error_handlers.py` | Every error becomes one JSON shape | error interceptor |
| `app/errors.py` | Error types, named after gRPC codes | `status`, `errdetails` |

To add an endpoint: a schema file, a service method, a route file, one line in
`app/api/server.py`. Then run `make openapi web-api` to update the contract and the
frontend's types.

Document endpoints, besides create, update and delete:
- `GET /v1/documents`: the documents the caller may read, all of them for an administrator.
  Filters: `writer` (user id of the creator), `from_date` and `to_date` (last update, inclusive,
  UTC), `tags` (repeatable, all must match), `search` (in the title). Pages with `limit` and
  `page_token`.
- `GET /v1/documents/{doc_id}`: one document with its full text.
- `GET /v1/writers`: id and name of everyone who wrote a document the caller may read, for the
  `writer` filter.

Documents indexed before these endpoints existed have no `writer` and no `content` (both
`null`). Updating one with `PUT` stores its content; its writer stays unknown.

Authentication endpoints:
- `POST /v1/auth/invitations` (admin only): invite a user with a position/role.
- `POST /v1/auth/reset-password`: consume invitation token and set password.
- `POST /v1/auth/login`: exchange credentials for an access token.
- `GET /v1/auth/profile`: the caller's email, full name and roles.
- `PUT /v1/auth/profile`: change the caller's `full_name` and, with `current_password` and
  `new_password`, their password. The email cannot be changed. Access tokens issued before a
  password change stay valid until they expire.

Auth invitation/user state is persisted in Postgres configured by
`auth_store` in `config.yaml`. Use `make auth-db-up` and
`make auth-db-migrate` before running the API locally. You can override
`auth_store` connection fields with env vars (`AUTH_DB_HOST`, `AUTH_DB_PORT`,
`AUTH_DB_NAME`, `AUTH_DB_USER`) when needed.

## Permissions

- Every document lists `allowed_roles`. Roles and their actions are defined in `config.yaml`.
- The caller's roles come from a signed JWT (`sub`, `roles`, `iss`, `aud`, `exp`).
- The filter runs inside the Qdrant query. The LLM only ever receives permitted text.
- Changing or deleting a document needs a role that has `documents.write` and is listed on it.
- Anyone with `documents.write` may share a document with any role.

## Monitoring

The API sends traces to Tempo and logs to Loki, and Grafana shows both.

```bash
# set GRAFANA_ADMIN_PASSWORD in .env
make monitoring-up      # Grafana at http://localhost:3000, user admin
```

The **RAG endpoints** dashboard shows requests, failures and durations, and filters by endpoint,
user and client IP. Filter by a user or an IP to follow a caller from one endpoint to the next.
Open a request to see its trace.

- Every request is logged with its endpoint, status, duration, user id and client IP. Document
  text, questions, passwords and tokens are not logged. Exception details go to the log only.
- Traces and logs are kept for 10 days: `monitoring/tempo.yaml` and `monitoring/loki.yaml`.
- Above `telemetry.max_traces_per_second` in `config.yaml`, further traces are dropped. The log
  still has every request.
- After adding an endpoint, add its route to the `endpoint` variable in
  `monitoring/grafana/dashboards/endpoints.json`; a test checks this.
- To add a step to the traces, use `span` from `app/telemetry.py`:

  ```python
  with span("rerank", candidates=len(hits)):  # or @span("rerank") on a non-async function
      ...
  ```

- A caller that sends a `traceparent` header has its requests joined into one trace.
- Behind a proxy, set `FORWARDED_ALLOW_IPS` to the proxy's address. Otherwise the client IP is
  the proxy's.
- In the dev container, set `TELEMETRY_TRACES_URL` and `TELEMETRY_LOGS_URL` as in
  `.devcontainer/devcontainer.env.example`. With Docker Engine on Linux, also publish the Tempo
  and Loki ports on the Docker bridge address: `host.docker.internal` cannot reach `127.0.0.1`.
- To run without monitoring, set `telemetry.enabled` to `false`.

## Errors

```json
{"error": {"code": 400, "status": "INVALID_ARGUMENT", "message": "request validation failed",
  "field_violations": [{"field": "tags[1]", "description": "Input should be a valid string"}]}}
```

Request bodies are strict: unknown fields, missing fields and wrong types are rejected before
the endpoint runs.
