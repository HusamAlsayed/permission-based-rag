from typing import Self

from pydantic import Field

from app.api.schemas.base import Label, QueryText, RequestModel, ResponseModel
from app.domain.documents import SearchHit


class SearchRequest(RequestModel):
    query: QueryText
    category: Label | None = None
    limit: int | None = Field(default=None, ge=1)


class SearchResult(ResponseModel):
    score: float
    doc_id: str
    title: str
    category: str
    tags: list[str]
    chunk_index: int
    text: str

    @classmethod
    def from_domain(cls, hit: SearchHit) -> Self:
        return cls(
            score=round(hit.score, 4),
            doc_id=hit.chunk.doc_id,
            title=hit.chunk.title,
            category=hit.chunk.category,
            tags=list(hit.chunk.tags),
            chunk_index=hit.chunk.index,
            text=hit.chunk.text,
        )


class SearchResponse(ResponseModel):
    results: list[SearchResult]
