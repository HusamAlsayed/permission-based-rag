from typing import Self

from pydantic import Field

from app.api.schemas.base import Label, QueryText, RequestModel, ResponseModel
from app.services.answers import Answer


class AnswerRequest(RequestModel):
    question: QueryText = Field(description="A question, or a description of content to write.")
    category: Label | None = None


class CitationBody(ResponseModel):
    doc_id: str
    title: str
    chunk_index: int
    cited_text: str


class AnswerResponse(ResponseModel):
    answer: str
    citations: list[CitationBody]
    truncated: bool = Field(description="True if the answer was cut off at llm.max_tokens.")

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
