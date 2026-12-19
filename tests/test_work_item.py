import base64

import pytest

from app.cli.work_item import create_github_pr, read_jira_story
from app.config import IntegrationSecrets


def _secrets() -> IntegrationSecrets:
    return IntegrationSecrets(
        jira_token="jira-token",
        jira_base_url="https://example.atlassian.net",
        jira_email=None,
        github_token="gh-token",
        github_repository="owner/repo",
    )


def test_read_jira_story_requires_base_url() -> None:
    secrets = _secrets()
    with pytest.raises(RuntimeError, match="JIRA_BASE_URL"):
        read_jira_story(
            "PROJ-7",
            secrets=secrets.__class__(
                jira_token=secrets.jira_token,
                jira_base_url=None,
                jira_email=secrets.jira_email,
                github_token=secrets.github_token,
                github_repository=secrets.github_repository,
            ),
        )


def test_read_jira_story_uses_basic_auth_when_email_is_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_headers: dict[str, str] = {}
    captured_url = ""

    def fake_request_json(
        method: str,
        url: str,
        *,
        headers: dict[str, str],
        payload: dict[str, object] | None = None,
    ) -> dict[str, object]:
        del method, payload
        nonlocal captured_url
        captured_url = url
        captured_headers.update(headers)
        return {
            "key": "PROJ-7",
            "fields": {
                "summary": "Story summary",
                "status": {"name": "In Progress"},
                "description": {"type": "doc"},
            },
        }

    monkeypatch.setattr("app.cli.work_item._request_json", fake_request_json)
    story = read_jira_story(
        "PROJ-7",
        IntegrationSecrets(
            jira_token="jira-token",
            jira_base_url="https://example.atlassian.net",
            jira_email="dev@example.com",
            github_token="gh-token",
            github_repository="owner/repo",
        ),
    )

    expected_basic = base64.b64encode(b"dev@example.com:jira-token").decode("utf-8")
    assert captured_headers["Authorization"] == f"Basic {expected_basic}"
    assert "/rest/api/3/issue/PROJ-7?fields=summary,status,description" in captured_url
    assert story["status"] == "In Progress"


def test_create_github_pr_uses_env_default_repo(monkeypatch: pytest.MonkeyPatch) -> None:
    captured_url = ""
    captured_payload: dict[str, object] = {}
    captured_headers: dict[str, str] = {}

    def fake_request_json(
        method: str,
        url: str,
        *,
        headers: dict[str, str],
        payload: dict[str, object] | None = None,
    ) -> dict[str, object]:
        assert method == "POST"
        nonlocal captured_url
        captured_url = url
        if payload is not None:
            captured_payload.update(payload)
        captured_headers.update(headers)
        return {"number": 12, "html_url": "https://github.com/owner/repo/pull/12", "state": "open"}

    monkeypatch.setattr("app.cli.work_item._request_json", fake_request_json)
    result = create_github_pr(
        repo=None,
        title="Add jira integration",
        head="feature/jira",
        base="main",
        body="Implements integration",
        draft=False,
        secrets=_secrets(),
    )

    assert captured_url == "https://api.github.com/repos/owner/repo/pulls"
    assert captured_payload["head"] == "feature/jira"
    assert captured_headers["Authorization"] == "Bearer gh-token"
    assert result["number"] == 12


def test_create_github_pr_requires_token() -> None:
    with pytest.raises(RuntimeError, match="GITHUB_TOKEN"):
        create_github_pr(
            repo="owner/repo",
            title="title",
            head="feature",
            base="main",
            body="",
            draft=False,
            secrets=IntegrationSecrets(
                jira_token="jira-token",
                jira_base_url="https://example.atlassian.net",
                jira_email=None,
                github_token=None,
                github_repository=None,
            ),
        )
