from datetime import UTC, datetime

from app.config import ChunkingConfig
from app.domain.access import AccessPolicy, Action, Principal, Visibility
from app.domain.documents import Chunk, Document, DocumentId
from app.domain.ports import ChunkStore, Embedder
from app.errors import AlreadyExistsError, FieldViolation, InvalidArgumentError, NotFoundError
from app.services.chunking import chunk_text


class DocumentService:
    def __init__(
        self,
        policy: AccessPolicy,
        store: ChunkStore,
        embedder: Embedder,
        chunking: ChunkingConfig,
    ) -> None:
        self._policy = policy
        self._store = store
        self._embedder = embedder
        self._chunking = chunking

    def create(self, principal: Principal, document: Document) -> int:
        """Index a new document and return its number of chunks."""
        self._policy.authorize(principal, Action.WRITE_DOCUMENTS)
        self._validate_roles(document)
        # Checked against all documents, so nobody overwrites one they cannot see.
        if self._store.document_exists(document.doc_id, Visibility.everything()):
            raise AlreadyExistsError(f"document {document.doc_id!r} already exists")
        return self._index(document)

    def update(self, principal: Principal, document: Document) -> int:
        """Replace a document, permissions included, and return its number of chunks."""
        self._require_writable(principal, document.doc_id)
        self._validate_roles(document)
        return self._index(document)

    def delete(self, principal: Principal, doc_id: DocumentId) -> None:
        self._require_writable(principal, doc_id)
        self._store.delete_document(doc_id)

    def _require_writable(self, principal: Principal, doc_id: DocumentId) -> None:
        visibility = self._policy.authorize(principal, Action.WRITE_DOCUMENTS)
        if not self._store.document_exists(doc_id, visibility):
            # Same answer for "missing" and "not yours", so ids cannot be probed.
            raise NotFoundError(f"document {doc_id!r} does not exist or is not yours to change")

    def _validate_roles(self, document: Document) -> None:
        unknown = sorted(r for r in document.allowed_roles if not self._policy.is_known(r))
        if unknown:
            known = ", ".join(self._policy.known_roles())
            raise InvalidArgumentError(
                [
                    FieldViolation("allowed_roles", f"unknown role {role!r}; known roles: {known}")
                    for role in unknown
                ]
            )

    def _index(self, document: Document) -> int:
        updated_at = datetime.now(UTC)
        texts = chunk_text(document.content, self._chunking.size, self._chunking.overlap)
        chunks = [
            Chunk(
                doc_id=document.doc_id,
                index=index,
                title=document.title,
                category=document.category,
                text=text,
                tags=document.tags,
                allowed_roles=document.allowed_roles,
                updated_at=updated_at,
            )
            for index, text in enumerate(texts)
        ]
        vectors = self._embedder.embed_passages(texts)
        self._store.replace_document(document.doc_id, chunks, vectors)
        return len(chunks)
