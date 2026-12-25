"""Interfaces the services depend on. Implementations live in app/adapters.

Protocols work like Go interfaces: an adapter satisfies one by having the right methods.
"""

import uuid
from collections.abc import Collection, Mapping, Sequence
from datetime import timedelta
from typing import Protocol

from app.domain.access import Principal, UserId, Visibility
from app.domain.documents import (
    Chunk,
    DocumentFilter,
    DocumentId,
    DocumentPage,
    GeneratedAnswer,
    SearchHit,
    StoredDocument,
    Vector,
)
from app.domain.identity import Invitation, UserAccount


class Authenticator(Protocol):
    def authenticate(self, token: str) -> Principal: ...


class TokenIssuer(Protocol):
    def issue(self, principal: Principal, lifetime: timedelta) -> str: ...


class Embedder(Protocol):
    def embed_passages(self, texts: Sequence[str]) -> list[Vector]: ...

    def embed_query(self, text: str) -> Vector: ...


class ChunkStore(Protocol):
    def document_exists(self, doc_id: DocumentId, visibility: Visibility) -> bool: ...

    def get_document(self, doc_id: DocumentId, visibility: Visibility) -> StoredDocument | None: ...

    def list_documents(
        self,
        visibility: Visibility,
        document_filter: DocumentFilter,
        limit: int,
        cursor: uuid.UUID | None,
    ) -> DocumentPage: ...

    def list_writers(self, visibility: Visibility) -> list[UserId]: ...

    def replace_document(
        self, document: StoredDocument, chunks: Sequence[Chunk], vectors: Sequence[Vector]
    ) -> None: ...

    def delete_document(self, doc_id: DocumentId) -> None: ...

    def search(
        self, vector: Vector, visibility: Visibility, category: str | None, limit: int
    ) -> list[SearchHit]: ...


class AnswerGenerator(Protocol):
    def generate(self, question: str, sources: Sequence[SearchHit]) -> GeneratedAnswer: ...


class IdentityStore(Protocol):
    def save_invitation(self, invitation: Invitation) -> None: ...

    def consume_invitation(self, token: str) -> Invitation | None: ...

    def save_user(self, account: UserAccount) -> None: ...

    def get_user_by_email(self, email: str) -> UserAccount | None: ...

    def get_full_names(self, user_ids: Collection[UserId]) -> Mapping[UserId, str]: ...

    def get_user(self, user_id: UserId) -> UserAccount | None: ...

    def update_profile(
        self, user_id: UserId, *, full_name: str, password_hash: str | None
    ) -> UserAccount | None:
        """Change only these fields; None keeps the password. Returns None for an unknown user."""
        ...
