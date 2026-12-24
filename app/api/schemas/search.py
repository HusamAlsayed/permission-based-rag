from typing import Self

from pydantic import Field

from app.api.schemas.base import Label, QueryText, RequestModel, ResponseModel
from app.domain.documents import SearchHit


class SearchRequest(RequestModel):
    query: QueryText
    category: Label | None = Field(default=None, examples=["engineering"])
    limit: int | None = Field(default=None, ge=1, examples=[10])


class SearchResult(ResponseModel):
    score: float = Field(examples=[0.9234])
    doc_id: str = Field(examples=["eng-rollout-001"])
    title: str = Field(examples=["Engineering playbook"])
    category: str = Field(examples=["engineering"])
    tags: list[str] = Field(examples=[["api", "rollout"]])
    chunk_index: int = Field(examples=[2])
    text: str = Field(examples=["Announce deprecations one release before removal."])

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
    results: list[SearchResult] = Field(
        examples=[
            [
                {
                    "score": 0.9234,
                    "doc_id": "eng-rollout-001",
                    "title": "Engineering playbook",
                    "category": "engineering",
                    "tags": ["api", "rollout"],
                    "chunk_index": 2,
                    "text": "Announce deprecations one release before removal.",
                }
            ]
        ]
    )
