from collections.abc import Sequence
from datetime import timedelta
from pathlib import Path
from typing import Protocol

import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient

from app.adapters.in_memory_identity_store import InMemoryIdentityStore
from app.adapters.jwt_authenticator import JWTAuthenticator
from app.adapters.pillow_photo_processor import PillowPhotoProcessor
from app.adapters.qdrant_store import QdrantChunkStore
from app.api.server import new_api
from app.config import Config, PermissionsConfig, RoleConfig, load_config
from app.domain.access import Action, Principal, RoleName, UserId
from app.domain.documents import GeneratedAnswer, SearchHit, SourceCitation, Vector
from app.main import new_services

type Headers = dict[str, str]

DIMENSION = 64
TEAMS = [RoleName(f"team-{n}") for n in range(12)]
CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"


class Login(Protocol):
    def __call__(self, *roles: str) -> Headers: ...


class FakeEmbedder:
    """Bag of words: texts that share words are similar. Never zero, so always searchable."""

    def embed_passages(self, texts: Sequence[str]) -> list[Vector]:
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text: str) -> Vector:
        vector = [0.01] * DIMENSION
        for word in text.lower().split():
            vector[sum(word.encode()) % DIMENSION] += 1.0
        return vector


class RecordingGenerator:
    """Stands in for the LLM and remembers exactly which text it was given."""

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def generate(self, question: str, sources: Sequence[SearchHit]) -> GeneratedAnswer:
        self.calls.append([hit.chunk.text for hit in sources])
        return GeneratedAnswer(
            text="an answer",
            citations=(SourceCitation(source_index=0, cited_text="a quote"),),
            truncated=False,
        )


@pytest.fixture
def config() -> Config:
    """The real config.yaml, with twelve teams plus read-only and admin roles."""
    everything = frozenset(Action)
    roles = {team: RoleConfig(actions=everything) for team in TEAMS}
    roles[RoleName("reader")] = RoleConfig(actions=frozenset({Action.READ_DOCUMENTS}))
    roles[RoleName("admin")] = RoleConfig(actions=everything, all_documents=True)
    return load_config(CONFIG_PATH).model_copy(
        update={"permissions": PermissionsConfig(roles=roles)}
    )


@pytest.fixture
def authenticator(config: Config) -> JWTAuthenticator:
    return JWTAuthenticator(config.auth, "test-secret-" * 4)


@pytest.fixture
def generator() -> RecordingGenerator:
    return RecordingGenerator()


@pytest.fixture
def qdrant() -> QdrantClient:
    return QdrantClient(":memory:")


@pytest.fixture
def client(
    config: Config,
    authenticator: JWTAuthenticator,
    generator: RecordingGenerator,
    qdrant: QdrantClient,
) -> TestClient:
    store = QdrantChunkStore(qdrant, "documents", DIMENSION, create_indexes=False)
    services = new_services(
        config=config,
        authenticator=authenticator,
        issuer=authenticator,
        identity_store=InMemoryIdentityStore(),
        photo_processor=PillowPhotoProcessor(),
        store=store,
        embedder=FakeEmbedder(),
        generator=generator,
    )
    return TestClient(new_api(services), raise_server_exceptions=False)


@pytest.fixture
def login(authenticator: JWTAuthenticator) -> Login:
    def _login(*roles: str) -> Headers:
        principal = Principal(UserId("someone"), frozenset(RoleName(r) for r in roles))
        return {"Authorization": f"Bearer {authenticator.issue(principal, timedelta(minutes=5))}"}

    return _login
