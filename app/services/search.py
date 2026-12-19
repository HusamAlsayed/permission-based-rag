from app.config import RetrievalConfig
from app.domain.access import AccessPolicy, Action, Principal
from app.domain.documents import SearchHit
from app.domain.ports import ChunkStore, Embedder
from app.errors import FieldViolation, InvalidArgumentError


class SearchService:
    """The only path from a query to document text. Answers go through here too."""

    def __init__(
        self,
        policy: AccessPolicy,
        store: ChunkStore,
        embedder: Embedder,
        retrieval: RetrievalConfig,
    ) -> None:
        self._policy = policy
        self._store = store
        self._embedder = embedder
        self._retrieval = retrieval

    def search(
        self, principal: Principal, query: str, category: str | None, limit: int | None
    ) -> list[SearchHit]:
        if limit is not None and limit > self._retrieval.max_limit:
            raise InvalidArgumentError(
                [FieldViolation("limit", f"must be at most {self._retrieval.max_limit}")]
            )
        return self._retrieve(principal, query, category, limit or self._retrieval.default_limit)

    def retrieve_context(
        self, principal: Principal, question: str, category: str | None
    ) -> list[SearchHit]:
        return self._retrieve(principal, question, category, self._retrieval.answer_chunks)

    def _retrieve(
        self, principal: Principal, query: str, category: str | None, limit: int
    ) -> list[SearchHit]:
        visibility = self._policy.authorize(principal, Action.READ_DOCUMENTS)
        return self._store.search(self._embedder.embed_query(query), visibility, category, limit)
