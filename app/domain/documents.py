from dataclasses import dataclass
from datetime import datetime
from typing import NewType

from app.domain.access import RoleName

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
