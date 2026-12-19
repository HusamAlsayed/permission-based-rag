"""Read Jira stories and open GitHub pull requests with env-based tokens."""

import argparse
import base64
import json
from collections.abc import Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from app.config import IntegrationSecrets, load_integration_secrets


def _request_json(
    method: str,
    url: str,
    *,
    headers: Mapping[str, str],
    payload: Mapping[str, object] | None = None,
) -> dict[str, object]:
    data: bytes | None = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    request = Request(url=url, method=method, headers=dict(headers), data=data)
    try:
        with urlopen(request, timeout=30) as response:
            raw = response.read().decode("utf-8")
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{method} {url} failed with {exc.code}: {body}") from exc
    except URLError as exc:
        raise RuntimeError(f"{method} {url} failed: {exc.reason}") from exc
    parsed: object = json.loads(raw)
    if not isinstance(parsed, dict):
        raise RuntimeError(f"{method} {url} returned a non-object JSON payload")
    return parsed


def _require_secret(value: str | None, env_name: str, action: str) -> str:
    if value is None:
        raise RuntimeError(f"{action} requires {env_name} to be set")
    return value


def _jira_headers(secrets: IntegrationSecrets) -> dict[str, str]:
    token = _require_secret(secrets.jira_token, "JIRA_TOKEN", "Reading a Jira story")
    headers = {"Accept": "application/json"}
    if secrets.jira_email is not None:
        credentials = base64.b64encode(f"{secrets.jira_email}:{token}".encode()).decode("utf-8")
        headers["Authorization"] = f"Basic {credentials}"
    else:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def read_jira_story(issue_key: str, secrets: IntegrationSecrets) -> dict[str, object]:
    base_url = _require_secret(secrets.jira_base_url, "JIRA_BASE_URL", "Reading a Jira story")
    response = _request_json(
        "GET",
        (
            f"{base_url.rstrip('/')}/rest/api/3/issue/{quote(issue_key)}"
            "?fields=summary,status,description"
        ),
        headers=_jira_headers(secrets),
    )
    fields = response.get("fields")
    if not isinstance(fields, dict):
        raise RuntimeError("Jira response did not contain fields")
    summary = fields.get("summary")
    status = fields.get("status")
    status_name = ""
    if isinstance(status, dict):
        status_value = status.get("name")
        if isinstance(status_value, str):
            status_name = status_value
    return {
        "key": response.get("key"),
        "summary": summary,
        "status": status_name,
        "description": fields.get("description"),
        "browse_url": f"{base_url.rstrip('/')}/browse/{quote(issue_key)}",
    }


def create_github_pr(
    *,
    repo: str | None,
    title: str,
    head: str,
    base: str,
    body: str,
    draft: bool,
    secrets: IntegrationSecrets,
) -> dict[str, object]:
    token = _require_secret(secrets.github_token, "GITHUB_TOKEN", "Creating a GitHub pull request")
    resolved_repo = repo or _require_secret(
        secrets.github_repository, "GITHUB_REPOSITORY", "Creating a GitHub pull request"
    )
    response = _request_json(
        "POST",
        f"https://api.github.com/repos/{resolved_repo}/pulls",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        payload={"title": title, "head": head, "base": base, "body": body, "draft": draft},
    )
    return {
        "number": response.get("number"),
        "url": response.get("html_url"),
        "state": response.get("state"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)

    jira = subcommands.add_parser("jira-story", help="read one Jira story")
    jira.add_argument("--issue", required=True, help="story key, e.g. PROJ-123")

    github = subcommands.add_parser("github-pr", help="create a GitHub pull request")
    github.add_argument("--repo", help="owner/repo; defaults to GITHUB_REPOSITORY")
    github.add_argument("--title", required=True)
    github.add_argument("--head", required=True, help="source branch name")
    github.add_argument("--base", default="main", help="target branch name")
    github.add_argument("--body", default="")
    github.add_argument("--draft", action="store_true")

    args = parser.parse_args()
    secrets = load_integration_secrets()

    command = args.command
    if command == "jira-story":
        print(json.dumps(read_jira_story(args.issue, secrets), indent=2))
        return
    if command == "github-pr":
        print(
            json.dumps(
                create_github_pr(
                    repo=args.repo,
                    title=args.title,
                    head=args.head,
                    base=args.base,
                    body=args.body,
                    draft=args.draft,
                    secrets=secrets,
                ),
                indent=2,
            )
        )
        return
    raise RuntimeError(f"Unknown command: {command}")


if __name__ == "__main__":
    main()
