from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import load_config, load_integration_secrets
from tests.conftest import CONFIG_PATH


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("port: 8000", 'port: "8000"', "server.port"),
        ("port: 8000", "port: 8000\n  prot: 1", "server.prot"),
        ("url: null", "url: http://localhost:6333", "exactly one of path or url"),
        ("overlap: 80", "overlap: 500", "overlap must be smaller"),
        ("[documents.read]", "[documents.fly]", "permissions.roles.support.actions"),
    ],
)
def test_bad_config_stops_startup(tmp_path: Path, old: str, new: str, message: str) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(CONFIG_PATH.read_text().replace(old, new))
    with pytest.raises(ValidationError, match=message):
        load_config(path)


def test_load_integration_secrets_uses_optional_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JIRA_TOKEN", "jira")
    monkeypatch.setenv("JIRA_BASE_URL", "https://example.atlassian.net")
    monkeypatch.setenv("JIRA_EMAIL", "dev@example.com")
    monkeypatch.setenv("GITHUB_TOKEN", "gh")
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/repo")

    secrets = load_integration_secrets()

    assert secrets.jira_token == "jira"
    assert secrets.jira_base_url == "https://example.atlassian.net"
    assert secrets.jira_email == "dev@example.com"
    assert secrets.github_token == "gh"
    assert secrets.github_repository == "owner/repo"


def test_load_config_allows_auth_store_env_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTH_DB_HOST", "host.docker.internal")
    monkeypatch.setenv("AUTH_DB_PORT", "15432")
    monkeypatch.setenv("AUTH_DB_NAME", "rag_auth_dev")
    monkeypatch.setenv("AUTH_DB_USER", "rag_auth_dev")

    config = load_config(CONFIG_PATH)

    assert config.auth_store.host == "host.docker.internal"
    assert config.auth_store.port == 15432
    assert config.auth_store.database == "rag_auth_dev"
    assert config.auth_store.user == "rag_auth_dev"


def test_load_config_allows_telemetry_env_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TELEMETRY_TRACES_URL", "http://tempo:4318/v1/traces")
    monkeypatch.setenv("TELEMETRY_LOGS_URL", "http://loki:3100/otlp/v1/logs")

    telemetry = load_config(CONFIG_PATH).telemetry

    assert telemetry.traces_url == "http://tempo:4318/v1/traces"
    assert telemetry.logs_url == "http://loki:3100/otlp/v1/logs"


def test_load_config_rejects_non_integer_auth_db_port(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTH_DB_PORT", "invalid")

    with pytest.raises(RuntimeError, match="AUTH_DB_PORT must be an integer"):
        load_config(CONFIG_PATH)
