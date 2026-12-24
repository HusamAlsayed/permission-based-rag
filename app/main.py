"""Composition root: the one place where concrete implementations are chosen."""

import logging

import anthropic
from fastapi import FastAPI

from app.adapters.anthropic_generator import AnthropicAnswerGenerator
from app.adapters.fastembed_embedder import FastEmbedEmbedder
from app.adapters.jwt_authenticator import JWTAuthenticator
from app.adapters.postgres_identity_store import PostgresIdentityStore
from app.adapters.qdrant_store import QdrantChunkStore, new_qdrant_client
from app.api.deps import Services
from app.api.server import new_api
from app.config import Config, PermissionsConfig, load_config, load_secrets
from app.domain.access import AccessPolicy, RolePolicy
from app.domain.ports import (
    AnswerGenerator,
    Authenticator,
    ChunkStore,
    Embedder,
    IdentityStore,
    TokenIssuer,
)
from app.services.answers import AnswerService
from app.services.auth import AuthService
from app.services.documents import DocumentService
from app.services.search import SearchService
from app.telemetry import setup_telemetry


def create_app() -> FastAPI:
    config = load_config()
    secrets = load_secrets()
    authenticator = JWTAuthenticator(config.auth, secrets.jwt_secret)
    logging.basicConfig(
        level=config.server.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    shutdown_telemetry = setup_telemetry(config.telemetry)
    embedder = FastEmbedEmbedder(config.embedding)
    store = QdrantChunkStore(
        new_qdrant_client(config.vector_store, secrets.qdrant_api_key),
        config.vector_store.collection,
        embedder.dimension,
        # The embedded store has no indexes; a server needs them to filter quickly.
        create_indexes=config.vector_store.url is not None,
    )
    services = new_services(
        config=config,
        authenticator=authenticator,
        issuer=authenticator,
        identity_store=PostgresIdentityStore(
            host=config.auth_store.host,
            port=config.auth_store.port,
            database=config.auth_store.database,
            user=config.auth_store.user,
            password=secrets.auth_db_password,
        ),
        store=store,
        embedder=embedder,
        generator=AnthropicAnswerGenerator(
            config.llm,
            anthropic.Anthropic(
                timeout=config.llm.timeout_seconds,
                # Spans carry metadata only, never prompts, and our trace ids stay with us.
                open_telemetry={
                    "propagation": False,
                    "traces": {"content_mode": "metadata_only"},
                },
            ),
        ),
    )
    return new_api(services, on_shutdown=shutdown_telemetry)


def new_services(
    config: Config,
    authenticator: Authenticator,
    issuer: TokenIssuer,
    identity_store: IdentityStore,
    store: ChunkStore,
    embedder: Embedder,
    generator: AnswerGenerator,
) -> Services:
    policy = new_access_policy(config.permissions)
    search = SearchService(policy, store, embedder, config.retrieval)
    return Services(
        authenticator=authenticator,
        auth=AuthService(
            store=identity_store,
            issuer=issuer,
            known_roles=frozenset(policy.known_roles()),
        ),
        documents=DocumentService(policy, store, embedder, config.chunking, identity_store),
        search=search,
        answers=AnswerService(search, generator),
    )


def new_access_policy(config: PermissionsConfig) -> AccessPolicy:
    return AccessPolicy(
        {
            name: RolePolicy(actions=role.actions, all_documents=role.all_documents)
            for name, role in config.roles.items()
        }
    )
