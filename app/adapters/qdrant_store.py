import uuid
from collections.abc import Sequence
from datetime import datetime

from pydantic import BaseModel
from qdrant_client import QdrantClient, models

from app.config import VectorStoreConfig
from app.domain.access import RoleName, UserId, Visibility
from app.domain.documents import (
    Chunk,
    DocumentFilter,
    DocumentId,
    DocumentInfo,
    DocumentPage,
    SearchHit,
    StoredDocument,
    Vector,
)
from app.telemetry import span

# Arbitrary but fixed: chunk ids must be stable so that an update overwrites in place.
_POINT_NAMESPACE = uuid.UUID("5b0c8a52-6d0e-4a55-9b5a-0f6f5d1f7c11")

# More writers than this are cut off, the ones with the fewest documents first.
_MAX_WRITERS = 1000

# Points read per request when titles are matched here rather than by Qdrant.
_TITLE_SCAN_BATCH = 256


class DocumentPayload(BaseModel):
    """The part of a payload that describes the document. The same on each of its chunks."""

    doc_id: str
    title: str
    category: str
    tags: list[str]
    allowed_roles: list[str]
    updated_at: datetime
    writer: str | None = None


class ChunkPayload(DocumentPayload):
    """What is stored next to each vector."""

    chunk_index: int
    text: str
    # The whole document, on its first chunk only.
    content: str | None = None


def new_qdrant_client(config: VectorStoreConfig, api_key: str | None) -> QdrantClient:
    if config.url is not None:
        return QdrantClient(url=config.url, api_key=api_key)
    return QdrantClient(path=config.path)


class QdrantChunkStore:
    def __init__(
        self, client: QdrantClient, collection: str, dimension: int, *, create_indexes: bool
    ) -> None:
        self._client = client
        self._collection = collection
        self._ensure_collection(dimension, create_indexes=create_indexes)

    @span("qdrant.document_exists")
    def document_exists(self, doc_id: DocumentId, visibility: Visibility) -> bool:
        conditions = [_match("doc_id", doc_id), *_visibility_conditions(visibility)]
        result = self._client.count(
            self._collection, count_filter=models.Filter(must=conditions), exact=True
        )
        return result.count > 0

    @span("qdrant.get_document")
    def get_document(self, doc_id: DocumentId, visibility: Visibility) -> StoredDocument | None:
        conditions = [_match("doc_id", doc_id), _first_chunk(), *_visibility_conditions(visibility)]
        records, _ = self._client.scroll(
            self._collection,
            scroll_filter=models.Filter(must=conditions),
            limit=1,
            with_payload=True,
        )
        if not records:
            return None
        payload = ChunkPayload.model_validate(records[0].payload)
        return StoredDocument(info=_to_info(payload), content=payload.content)

    @span("qdrant.list_documents")
    def list_documents(
        self,
        visibility: Visibility,
        document_filter: DocumentFilter,
        limit: int,
        cursor: uuid.UUID | None,
    ) -> DocumentPage:
        """Page through documents by point id, which an update does not change."""
        # Every document has exactly one first chunk, so chunks stand for documents here.
        scroll_filter = models.Filter(
            must=[
                _first_chunk(),
                *_visibility_conditions(visibility),
                *_document_conditions(document_filter),
            ]
        )
        # Qdrant matches text differently with and without an index, so titles are compared here.
        title = (document_filter.title_contains or "").casefold()
        batch = _TITLE_SCAN_BATCH if title else limit + 1
        offset: models.ExtendedPointId | None = str(cursor) if cursor is not None else None
        documents: list[DocumentInfo] = []
        while True:
            records, next_offset = self._client.scroll(
                self._collection,
                scroll_filter=scroll_filter,
                limit=batch,
                offset=offset,
                with_payload=models.PayloadSelectorExclude(exclude=["text", "content"]),
            )
            for record in records:
                info = _to_info(DocumentPayload.model_validate(record.payload))
                if title not in info.title.casefold():
                    continue
                if len(documents) == limit:
                    return DocumentPage(tuple(documents), next_cursor=uuid.UUID(str(record.id)))
                documents.append(info)
            if next_offset is None:
                return DocumentPage(tuple(documents), next_cursor=None)
            offset = str(next_offset)

    @span("qdrant.list_writers")
    def list_writers(self, visibility: Visibility) -> list[UserId]:
        response = self._client.facet(
            self._collection,
            key="writer",
            facet_filter=models.Filter(must=[_first_chunk(), *_visibility_conditions(visibility)]),
            limit=_MAX_WRITERS,
        )
        return [UserId(str(hit.value)) for hit in response.hits]

    @span("qdrant.replace_document")
    def replace_document(
        self, document: StoredDocument, chunks: Sequence[Chunk], vectors: Sequence[Vector]
    ) -> None:
        doc_id = document.info.doc_id
        points = [
            models.PointStruct(
                id=str(uuid.uuid5(_POINT_NAMESPACE, f"{doc_id}/{chunk.index}")),
                vector=vector,
                payload=_to_payload(chunk, document).model_dump(mode="json"),
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        # Drop leftover chunks of a longer previous version first. If the upsert then
        # fails, some text is missing until a retry, but no chunk survives the update
        # with permissions that were just revoked.
        self._delete(
            [
                _match("doc_id", doc_id),
                models.FieldCondition(key="chunk_index", range=models.Range(gte=len(chunks))),
            ]
        )
        self._client.upsert(self._collection, points=points, wait=True)

    @span("qdrant.delete_document")
    def delete_document(self, doc_id: DocumentId) -> None:
        self._delete([_match("doc_id", doc_id)])

    @span("qdrant.search")
    def search(
        self, vector: Vector, visibility: Visibility, category: str | None, limit: int
    ) -> list[SearchHit]:
        conditions = _visibility_conditions(visibility)
        if category is not None:
            conditions.append(_match("category", category))
        response = self._client.query_points(
            self._collection,
            query=vector,
            query_filter=models.Filter(must=conditions),
            limit=limit,
            with_payload=models.PayloadSelectorExclude(exclude=["content"]),
        )
        return [
            SearchHit(chunk=_to_chunk(ChunkPayload.model_validate(p.payload)), score=p.score)
            for p in response.points
        ]

    def _delete(self, conditions: list[models.Condition]) -> None:
        self._client.delete(
            self._collection,
            points_selector=models.FilterSelector(filter=models.Filter(must=conditions)),
            wait=True,
        )

    def _ensure_collection(self, dimension: int, *, create_indexes: bool) -> None:
        if self._client.collection_exists(self._collection):
            vectors = self._client.get_collection(self._collection).config.params.vectors
            if not isinstance(vectors, models.VectorParams) or vectors.size != dimension:
                raise RuntimeError(
                    f"collection {self._collection!r} does not hold {dimension}-dimensional "
                    "vectors; use a new vector_store.collection after changing embedding.model"
                )
        else:
            self._client.create_collection(
                self._collection,
                vectors_config=models.VectorParams(size=dimension, distance=models.Distance.COSINE),
            )
        # Also for an existing collection, which may predate an index. Repeating is harmless.
        if create_indexes:
            schemas = {
                "allowed_roles": models.PayloadSchemaType.KEYWORD,
                "doc_id": models.PayloadSchemaType.KEYWORD,
                "category": models.PayloadSchemaType.KEYWORD,
                "writer": models.PayloadSchemaType.KEYWORD,
                "tags": models.PayloadSchemaType.KEYWORD,
                "chunk_index": models.PayloadSchemaType.INTEGER,
                "updated_at": models.PayloadSchemaType.DATETIME,
            }
            for name, schema in schemas.items():
                # Not waiting: building one on a large collection can outlast the client timeout.
                self._client.create_payload_index(self._collection, name, schema, wait=False)


def _match(key: str, value: str) -> models.Condition:
    return models.FieldCondition(key=key, match=models.MatchValue(value=value))


def _first_chunk() -> models.Condition:
    return models.FieldCondition(key="chunk_index", match=models.MatchValue(value=0))


def _document_conditions(document_filter: DocumentFilter) -> list[models.Condition]:
    conditions = [_match("tags", tag) for tag in document_filter.tags]
    if document_filter.writer is not None:
        conditions.append(_match("writer", document_filter.writer))
    if document_filter.updated_from is not None or document_filter.updated_to is not None:
        updated = models.DatetimeRange(
            gte=document_filter.updated_from, lte=document_filter.updated_to
        )
        conditions.append(models.FieldCondition(key="updated_at", range=updated))
    return conditions


def _visibility_conditions(visibility: Visibility) -> list[models.Condition]:
    if visibility.unrestricted:
        return []
    # True when the document's role list and the caller's roles share an entry.
    roles = models.MatchAny(any=[str(role) for role in sorted(visibility.roles)])
    return [models.FieldCondition(key="allowed_roles", match=roles)]


def _to_payload(chunk: Chunk, document: StoredDocument) -> ChunkPayload:
    return ChunkPayload(
        doc_id=chunk.doc_id,
        chunk_index=chunk.index,
        title=chunk.title,
        category=chunk.category,
        text=chunk.text,
        tags=list(chunk.tags),
        allowed_roles=[str(role) for role in sorted(chunk.allowed_roles)],
        updated_at=chunk.updated_at,
        writer=document.info.writer,
        content=document.content if chunk.index == 0 else None,
    )


def _to_info(payload: DocumentPayload) -> DocumentInfo:
    return DocumentInfo(
        doc_id=DocumentId(payload.doc_id),
        title=payload.title,
        category=payload.category,
        tags=tuple(payload.tags),
        allowed_roles=frozenset(RoleName(role) for role in payload.allowed_roles),
        updated_at=payload.updated_at,
        writer=UserId(payload.writer) if payload.writer is not None else None,
    )


def _to_chunk(payload: ChunkPayload) -> Chunk:
    return Chunk(
        doc_id=DocumentId(payload.doc_id),
        index=payload.chunk_index,
        title=payload.title,
        category=payload.category,
        text=payload.text,
        tags=tuple(payload.tags),
        allowed_roles=frozenset(RoleName(role) for role in payload.allowed_roles),
        updated_at=payload.updated_at,
    )
