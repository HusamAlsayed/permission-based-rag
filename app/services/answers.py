import logging
from dataclasses import dataclass

from app.domain.access import Principal
from app.domain.documents import Chunk
from app.domain.ports import AnswerGenerator
from app.services.search import SearchService

logger = logging.getLogger(__name__)

NO_SOURCES_ANSWER = "I found nothing about this in the documents available to you."


@dataclass(frozen=True, slots=True)
class Citation:
    chunk: Chunk
    cited_text: str


@dataclass(frozen=True, slots=True)
class Answer:
    text: str
    citations: tuple[Citation, ...]
    truncated: bool


class AnswerService:
    def __init__(self, search: SearchService, generator: AnswerGenerator) -> None:
        self._search = search
        self._generator = generator

    def answer(self, principal: Principal, question: str, category: str | None) -> Answer:
        # Permissions are enforced here, before generation: the LLM never receives text
        # the caller may not read, so no prompt can make it reveal any.
        sources = self._search.retrieve_context(principal, question, category)
        logger.info(
            "answer user=%s sources=%s",
            principal.user_id,
            sorted({hit.chunk.doc_id for hit in sources}),
        )
        if not sources:
            return Answer(text=NO_SOURCES_ANSWER, citations=(), truncated=False)
        generated = self._generator.generate(question, sources)
        return Answer(
            text=generated.text,
            citations=tuple(
                Citation(chunk=sources[c.source_index].chunk, cited_text=c.cited_text)
                for c in generated.citations
            ),
            truncated=generated.truncated,
        )
