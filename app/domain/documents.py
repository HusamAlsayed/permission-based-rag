import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import NewType

from app.domain.access import RoleName, UserId

DocumentId = NewType("DocumentId", str)
type Vector = list[float]


@dataclass(frozen=True, slots=True)
class Document:
    doc_id: DocumentId
    title: str
    category: str
    content: str
    tags: tuple[str, ...]
    allowed_roles: frozenset[RoleName]


@dataclass(frozen=True, slots=True)
class DocumentInfo:
    """An indexed document without its text."""

    doc_id: DocumentId
    title: str
    category: str
    tags: tuple[str, ...]
    allowed_roles: frozenset[RoleName]
    updated_at: datetime
    # Who created the document. None if it was indexed before writers were recorded.
    writer: UserId | None


@dataclass(frozen=True, slots=True)
class Writer:
    user_id: UserId
    # None if there is no account with this id, such as for a token issued on the command line.
    full_name: str | None


@dataclass(frozen=True, slots=True)
class StoredDocument:
    info: DocumentInfo
    # The text as it was submitted. None if it was indexed before originals were kept.
    content: str | None


@dataclass(frozen=True, slots=True)
class DocumentFilter:
    """Conditions are combined with AND; an unset one matches every document."""

    writer: UserId | None = None
    updated_from: datetime | None = None
    updated_to: datetime | None = None
    tags: tuple[str, ...] = ()
    title_contains: str | None = None


@dataclass(frozen=True, slots=True)
class DocumentPage:
    documents: tuple[DocumentInfo, ...]
    next_cursor: uuid.UUID | None


@dataclass(frozen=True, slots=True)
class Chunk:
    """A piece of a document. Carries the document's permissions with it."""

    doc_id: DocumentId
    index: int
    title: str
    category: str
    text: str
    tags: tuple[str, ...]
    allowed_roles: frozenset[RoleName]
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class SearchHit:
    chunk: Chunk
    score: float


@dataclass(frozen=True, slots=True)
class SourceCitation:
    """A quote, and the position of the source it came from in the list given to the LLM."""

    source_index: int
    cited_text: str


@dataclass(frozen=True, slots=True)
class GeneratedAnswer:
    text: str
    citations: tuple[SourceCitation, ...]
    truncated: bool
