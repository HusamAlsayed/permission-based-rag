"""Interfaces the services depend on. Implementations live in app/adapters.

Protocols work like Go interfaces: an adapter satisfies one by having the right methods.
"""

from collections.abc import Sequence
from typing import Protocol

from app.domain.access import Principal, Visibility
from app.domain.documents import Chunk, DocumentId, GeneratedAnswer, SearchHit, Vector


class Authenticator(Protocol):
    def authenticate(self, token: str) -> Principal: ...


class Embedder(Protocol):
    def embed_passages(self, texts: Sequence[str]) -> list[Vector]: ...

    def embed_query(self, text: str) -> Vector: ...


class ChunkStore(Protocol):
    def document_exists(self, doc_id: DocumentId, visibility: Visibility) -> bool: ...

    def replace_document(
        self, doc_id: DocumentId, chunks: Sequence[Chunk], vectors: Sequence[Vector]
    ) -> None: ...

    def delete_document(self, doc_id: DocumentId) -> None: ...

    def search(
        self, vector: Vector, visibility: Visibility, category: str | None, limit: int
    ) -> list[SearchHit]: ...


class AnswerGenerator(Protocol):
    def generate(self, question: str, sources: Sequence[SearchHit]) -> GeneratedAnswer: ...
