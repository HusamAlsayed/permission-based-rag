import uuid
from collections.abc import Sequence
from datetime import datetime

from pydantic import BaseModel
from qdrant_client import QdrantClient, models

from app.config import VectorStoreConfig
from app.domain.access import RoleName, Visibility
from app.domain.documents import Chunk, DocumentId, SearchHit, Vector

# Arbitrary but fixed: chunk ids must be stable so that an update overwrites in place.
_POINT_NAMESPACE = uuid.UUID("5b0c8a52-6d0e-4a55-9b5a-0f6f5d1f7c11")


class ChunkPayload(BaseModel):
    """What is stored next to each vector."""

    doc_id: str
    chunk_index: int
    title: str
    category: str
    text: str
    tags: list[str]
    allowed_roles: list[str]
    updated_at: datetime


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

    def document_exists(self, doc_id: DocumentId, visibility: Visibility) -> bool:
        conditions = [_match("doc_id", doc_id), *_visibility_conditions(visibility)]
        result = self._client.count(
            self._collection, count_filter=models.Filter(must=conditions), exact=True
        )
        return result.count > 0

    def replace_document(
        self, doc_id: DocumentId, chunks: Sequence[Chunk], vectors: Sequence[Vector]
    ) -> None:
        points = [
            models.PointStruct(
                id=str(uuid.uuid5(_POINT_NAMESPACE, f"{doc_id}/{chunk.index}")),
                vector=vector,
                payload=_to_payload(chunk).model_dump(mode="json"),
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

    def delete_document(self, doc_id: DocumentId) -> None:
        self._delete([_match("doc_id", doc_id)])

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
            with_payload=True,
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
            return
        self._client.create_collection(
            self._collection,
            vectors_config=models.VectorParams(size=dimension, distance=models.Distance.COSINE),
        )
        if create_indexes:
            keyword = models.PayloadSchemaType.KEYWORD
            integer = models.PayloadSchemaType.INTEGER
            for name in ("allowed_roles", "doc_id", "category"):
                self._client.create_payload_index(self._collection, name, keyword)
            self._client.create_payload_index(self._collection, "chunk_index", integer)


def _match(key: str, value: str) -> models.Condition:
    return models.FieldCondition(key=key, match=models.MatchValue(value=value))


def _visibility_conditions(visibility: Visibility) -> list[models.Condition]:
    if visibility.unrestricted:
        return []
    # True when the document's role list and the caller's roles share an entry.
    roles = models.MatchAny(any=[str(role) for role in sorted(visibility.roles)])
    return [models.FieldCondition(key="allowed_roles", match=roles)]


def _to_payload(chunk: Chunk) -> ChunkPayload:
    return ChunkPayload(
        doc_id=chunk.doc_id,
        chunk_index=chunk.index,
        title=chunk.title,
        category=chunk.category,
        text=chunk.text,
        tags=list(chunk.tags),
        allowed_roles=[str(role) for role in sorted(chunk.allowed_roles)],
        updated_at=chunk.updated_at,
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
