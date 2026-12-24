"""Typed view of config.yaml and of the secrets in the environment."""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.domain.access import Action, RoleName

CONFIG_PATH_ENV = "RAG_CONFIG"
DEFAULT_CONFIG_PATH = "config.yaml"
MIN_JWT_SECRET_LENGTH = 32

type NonEmptyStr = Annotated[str, StringConstraints(min_length=1)]
type RoleKey = Annotated[RoleName, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]*$")]


class ConfigSection(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class ServerConfig(ConfigSection):
    host: NonEmptyStr
    port: int = Field(ge=1, le=65535)
    log_level: Literal["debug", "info", "warning", "error"]


class AuthConfig(ConfigSection):
    issuer: NonEmptyStr
    audience: NonEmptyStr


class AuthStoreConfig(ConfigSection):
    host: NonEmptyStr
    port: int = Field(ge=1, le=65535)
    database: NonEmptyStr
    user: NonEmptyStr


class LLMConfig(ConfigSection):
    model: NonEmptyStr
    max_tokens: int = Field(ge=1)
    effort: Literal["low", "medium", "high", "xhigh", "max"]
    timeout_seconds: float = Field(gt=0)
    refusal_fallback: bool


class EmbeddingConfig(ConfigSection):
    model: NonEmptyStr
    cache_dir: NonEmptyStr


class VectorStoreConfig(ConfigSection):
    path: NonEmptyStr | None = None
    url: NonEmptyStr | None = None
    collection: NonEmptyStr

    @model_validator(mode="after")
    def _exactly_one_location(self) -> Self:
        if (self.path is None) == (self.url is None):
            raise ValueError("set exactly one of path or url")
        return self


class ChunkingConfig(ConfigSection):
    size: int = Field(ge=1)
    overlap: int = Field(ge=0)

    @model_validator(mode="after")
    def _overlap_smaller_than_size(self) -> Self:
        if self.overlap >= self.size:
            raise ValueError("overlap must be smaller than size")
        return self


class RetrievalConfig(ConfigSection):
    default_limit: int = Field(ge=1)
    max_limit: int = Field(ge=1)
    answer_chunks: int = Field(ge=1)

    @model_validator(mode="after")
    def _default_within_max(self) -> Self:
        if self.default_limit > self.max_limit:
            raise ValueError("default_limit must not exceed max_limit")
        return self


class RoleConfig(ConfigSection):
    actions: frozenset[Action] = Field(min_length=1)
    all_documents: bool = False


class PermissionsConfig(ConfigSection):
    roles: dict[RoleKey, RoleConfig] = Field(min_length=1)


class TelemetryConfig(ConfigSection):
    enabled: bool
    service_name: NonEmptyStr
    traces_url: NonEmptyStr
    logs_url: NonEmptyStr
    max_traces_per_second: int = Field(ge=1)


class Config(ConfigSection):
    server: ServerConfig
    telemetry: TelemetryConfig
    auth: AuthConfig
    auth_store: AuthStoreConfig
    llm: LLMConfig
    embedding: EmbeddingConfig
    vector_store: VectorStoreConfig
    chunking: ChunkingConfig
    retrieval: RetrievalConfig
    permissions: PermissionsConfig


@dataclass(frozen=True, slots=True)
class Secrets:
    """Anthropic credentials are absent on purpose: the SDK resolves them itself."""

    jwt_secret: str = field(repr=False)
    qdrant_api_key: str | None = field(repr=False)
    auth_db_password: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class IntegrationSecrets:
    jira_token: str | None = field(repr=False)
    jira_base_url: str | None
    jira_email: str | None
    github_token: str | None = field(repr=False)
    github_repository: str | None


def load_config(path: Path | None = None) -> Config:
    resolved = path or Path(os.environ.get(CONFIG_PATH_ENV, DEFAULT_CONFIG_PATH))
    raw: object = yaml.safe_load(resolved.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        auth_store = raw.get("auth_store")
        if isinstance(auth_store, dict):
            if host := os.environ.get("AUTH_DB_HOST"):
                auth_store["host"] = host
            if port := os.environ.get("AUTH_DB_PORT"):
                try:
                    auth_store["port"] = int(port)
                except ValueError as exc:
                    raise RuntimeError("AUTH_DB_PORT must be an integer") from exc
            if database := os.environ.get("AUTH_DB_NAME"):
                auth_store["database"] = database
            if user := os.environ.get("AUTH_DB_USER"):
                auth_store["user"] = user
        telemetry = raw.get("telemetry")
        if isinstance(telemetry, dict):
            if traces_url := os.environ.get("TELEMETRY_TRACES_URL"):
                telemetry["traces_url"] = traces_url
            if logs_url := os.environ.get("TELEMETRY_LOGS_URL"):
                telemetry["logs_url"] = logs_url
    # Strict validation accepts enums and sets only from JSON input, hence the round trip.
    return Config.model_validate_json(json.dumps(raw))


def load_secrets() -> Secrets:
    jwt_secret = os.environ.get("RAG_JWT_SECRET", "")
    if len(jwt_secret) < MIN_JWT_SECRET_LENGTH:
        raise RuntimeError(
            f"RAG_JWT_SECRET must be set to at least {MIN_JWT_SECRET_LENGTH} characters; "
            "copy .env.example to .env and see the notes there"
        )
    auth_db_password = os.environ.get("AUTH_DB_PASSWORD", "")
    if not auth_db_password:
        raise RuntimeError("AUTH_DB_PASSWORD must be set")
    return Secrets(
        jwt_secret=jwt_secret,
        qdrant_api_key=os.environ.get("QDRANT_API_KEY") or None,
        auth_db_password=auth_db_password,
    )


def load_integration_secrets() -> IntegrationSecrets:
    return IntegrationSecrets(
        jira_token=os.environ.get("JIRA_TOKEN") or None,
        jira_base_url=os.environ.get("JIRA_BASE_URL") or None,
        jira_email=os.environ.get("JIRA_EMAIL") or None,
        github_token=os.environ.get("GITHUB_TOKEN") or None,
        github_repository=os.environ.get("GITHUB_REPOSITORY") or None,
    )
