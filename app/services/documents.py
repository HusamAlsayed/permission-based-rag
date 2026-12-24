import uuid
from datetime import UTC, datetime

from app.config import ChunkingConfig
from app.domain.access import AccessPolicy, Action, Principal, UserId, Visibility
from app.domain.documents import (
    Chunk,
    Document,
    DocumentFilter,
    DocumentId,
    DocumentInfo,
    DocumentPage,
    StoredDocument,
    Writer,
)
from app.domain.ports import ChunkStore, Embedder, IdentityStore
from app.errors import AlreadyExistsError, FieldViolation, InvalidArgumentError, NotFoundError
from app.services.chunking import chunk_text


class DocumentService:
    def __init__(
        self,
        policy: AccessPolicy,
        store: ChunkStore,
        embedder: Embedder,
        chunking: ChunkingConfig,
        identities: IdentityStore,
    ) -> None:
        self._policy = policy
        self._store = store
        self._embedder = embedder
        self._chunking = chunking
        self._identities = identities

    def get(self, principal: Principal, doc_id: DocumentId) -> StoredDocument:
        visibility = self._policy.authorize(principal, Action.READ_DOCUMENTS)
        document = self._store.get_document(doc_id, visibility)
        if document is None:
            # Same answer for "missing" and "not shared with you", so ids cannot be probed.
            raise NotFoundError(f"document {doc_id!r} does not exist or is not shared with you")
        return document

    def list(
        self,
        principal: Principal,
        document_filter: DocumentFilter,
        limit: int,
        cursor: uuid.UUID | None,
    ) -> DocumentPage:
        """Return one page of the documents the caller may read: all of them for an admin."""
        visibility = self._policy.authorize(principal, Action.READ_DOCUMENTS)
        start, end = document_filter.updated_from, document_filter.updated_to
        if start is not None and end is not None and start > end:
            raise InvalidArgumentError([FieldViolation("from_date", "must not be after to_date")])
        return self._store.list_documents(visibility, document_filter, limit, cursor)

    def writers(self, principal: Principal) -> tuple[Writer, ...]:
        """Return who wrote the documents the caller may read. Other users are not revealed."""
        visibility = self._policy.authorize(principal, Action.READ_DOCUMENTS)
        user_ids = self._store.list_writers(visibility)
        names = self._identities.get_full_names(user_ids)
        writers = [Writer(user_id, names.get(user_id)) for user_id in user_ids]
        return tuple(
            sorted(writers, key=lambda w: ((w.full_name or w.user_id).casefold(), w.user_id))
        )

    def create(self, principal: Principal, document: Document) -> int:
        """Index a new document and return its number of chunks."""
        self._policy.authorize(principal, Action.WRITE_DOCUMENTS)
        self._validate_roles(document)
        # Checked against all documents, so nobody overwrites one they cannot see.
        if self._store.document_exists(document.doc_id, Visibility.everything()):
            raise AlreadyExistsError(f"document {document.doc_id!r} already exists")
        return self._index(document, writer=principal.user_id)

    def update(self, principal: Principal, document: Document) -> int:
        """Replace a document, permissions included, and return its number of chunks."""
        visibility = self._require_writable(principal, document.doc_id)
        self._validate_roles(document)
        current = self._store.get_document(document.doc_id, visibility)
        return self._index(document, writer=current.info.writer if current is not None else None)

    def delete(self, principal: Principal, doc_id: DocumentId) -> None:
        self._require_writable(principal, doc_id)
        self._store.delete_document(doc_id)

    def _require_writable(self, principal: Principal, doc_id: DocumentId) -> Visibility:
        visibility = self._policy.authorize(principal, Action.WRITE_DOCUMENTS)
        # Any chunk will do, so a document that lost its first one can still be repaired.
        if not self._store.document_exists(doc_id, visibility):
            # Same answer for "missing" and "not yours", so ids cannot be probed.
            raise NotFoundError(f"document {doc_id!r} does not exist or is not yours to change")
        return visibility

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

    def _index(self, document: Document, writer: UserId | None) -> int:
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
        info = DocumentInfo(
            doc_id=document.doc_id,
            title=document.title,
            category=document.category,
            tags=document.tags,
            allowed_roles=document.allowed_roles,
            updated_at=updated_at,
            writer=writer,
        )
        self._store.replace_document(StoredDocument(info, document.content), chunks, vectors)
        return len(chunks)
