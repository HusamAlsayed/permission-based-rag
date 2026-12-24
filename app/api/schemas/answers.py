from typing import Self

from pydantic import Field

from app.api.schemas.base import Label, QueryText, RequestModel, ResponseModel
from app.services.answers import Answer


class AnswerRequest(RequestModel):
    question: QueryText = Field(
        description="A question, or a description of content to write.",
        examples=["Draft a rollout checklist for a breaking API change."],
    )
    category: Label | None = Field(default=None, examples=["engineering"])


class CitationBody(ResponseModel):
    doc_id: str = Field(examples=["eng-rollout-001"])
    title: str = Field(examples=["Engineering playbook"])
    chunk_index: int = Field(examples=[2])
    cited_text: str = Field(examples=["Announce deprecations one release before removal."])


class AnswerResponse(ResponseModel):
    answer: str = Field(examples=["Start with an RFC, then announce deprecation in release notes."])
    citations: list[CitationBody] = Field(
        examples=[
            [
                {
                    "doc_id": "eng-rollout-001",
                    "title": "Engineering playbook",
                    "chunk_index": 2,
                    "cited_text": "Announce deprecations one release before removal.",
                }
            ]
        ]
    )
    truncated: bool = Field(
        description="True if the answer was cut off at llm.max_tokens.", examples=[False]
    )

    @classmethod
    def from_domain(cls, answer: Answer) -> Self:
        return cls(
            answer=answer.text,
            citations=[
                CitationBody(
                    doc_id=c.chunk.doc_id,
                    title=c.chunk.title,
                    chunk_index=c.chunk.index,
                    cited_text=c.cited_text,
                )
                for c in answer.citations
            ],
            truncated=answer.truncated,
        )
