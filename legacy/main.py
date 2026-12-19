from datetime import datetime, timezone
from typing import List, Optional
import uuid

from fastapi import FastAPI, HTTPException
from fastembed import TextEmbedding
from pydantic import BaseModel, Field
from qdrant_client import QdrantClient, models

COLLECTION_NAME = "best_practices"
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
QDRANT_PATH = "./qdrant_data"

app = FastAPI(title="Technical Best Practices RAG MVP")

# Initialize local persistent Qdrant and FastEmbed model once at startup
client = QdrantClient(path=QDRANT_PATH)
embedder = TextEmbedding(model_name=EMBEDDING_MODEL)
vector_size = client.get_embedding_size(EMBEDDING_MODEL)

if not client.collection_exists(COLLECTION_NAME):
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=models.VectorParams(
            size=vector_size,
            distance=models.Distance.COSINE,
        ),
    )


# --- Schemas ---

class DocumentCreate(BaseModel):
    doc_id: Optional[str] = Field(default=None, description="Optional custom ID; generated if omitted")
    title: str
    category: str  # e.g., "python", "postgres", "security", "api"
    content: str
    tags: List[str] = []


class DocumentUpdate(BaseModel):
    title: str
    category: str
    content: str
    tags: List[str] = []


class SearchRequest(BaseModel):
    query: str
    category: Optional[str] = None
    limit: int = Field(default=5, ge=1, le=20)


# --- Helpers ---

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 80) -> List[str]:
    """Simple character-based chunker with overlap so context is not split abruptly."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: List[str] = []
    step = max(1, chunk_size - overlap)
    for start in range(0, len(cleaned), step):
        part = cleaned[start : start + chunk_size].strip()
        if part:
            chunks.append(part)
        if start + chunk_size >= len(cleaned):
            break
    return chunks


def delete_doc_chunks(doc_id: str) -> None:
    """Delete all vector points belonging to a logical doc_id."""
    client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="doc_id",
                        match=models.MatchValue(value=doc_id),
                    )
                ]
            )
        ),
        wait=True,
    )


def upsert_doc_chunks(doc_id: str, title: str, category: str, content: str, tags: List[str]) -> int:
    """Embed chunks and upsert them into Qdrant."""
    chunks = chunk_text(content)
    if not chunks:
        raise HTTPException(status_code=400, detail="Document content cannot be empty.")

    vectors = [vec.tolist() for vec in embedder.passage_embed(chunks)]
    now_iso = datetime.now(timezone.utc).isoformat()

    points = [
        models.PointStruct(
            id=str(uuid.uuid4()),
            vector=vec,
            payload={
                "doc_id": doc_id,
                "title": title,
                "category": category.lower(),
                "tags": [t.lower() for t in tags],
                "chunk_index": idx,
                "text": chunk,
                "updated_at": now_iso,
            },
        )
        for idx, (chunk, vec) in enumerate(zip(chunks, vectors))
    ]

    client.upsert(collection_name=COLLECTION_NAME, points=points, wait=True)
    return len(points)


# --- Endpoints ---

@app.post("/documents", status_code=201)
def create_document(doc: DocumentCreate):
    doc_id = doc.doc_id or str(uuid.uuid4())
    # If doc_id already exists, replace cleanly rather than duplicating chunks
    delete_doc_chunks(doc_id)
    chunk_count = upsert_doc_chunks(doc_id, doc.title, doc.category, doc.content, doc.tags)
    return {"doc_id": doc_id, "chunks_indexed": chunk_count}


@app.put("/documents/{doc_id}")
def update_document(doc_id: str, doc: DocumentUpdate):
    delete_doc_chunks(doc_id)
    chunk_count = upsert_doc_chunks(doc_id, doc.title, doc.category, doc.content, doc.tags)
    return {"doc_id": doc_id, "chunks_indexed": chunk_count, "status": "updated"}


@app.delete("/documents/{doc_id}")
def delete_document(doc_id: str):
    delete_doc_chunks(doc_id)
    return {"doc_id": doc_id, "status": "deleted"}


@app.post("/search")
def search_documents(req: SearchRequest):
    query_vec = next(embedder.query_embed([req.query])).tolist()

    query_filter = None
    if req.category:
        query_filter = models.Filter(
            must=[
                models.FieldCondition(
                    key="category",
                    match=models.MatchValue(value=req.category.lower()),
                )
            ]
        )

    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vec,
        query_filter=query_filter,
        limit=req.limit,
    ).points

    return {
        "query": req.query,
        "results": [
            {
                "score": round(hit.score, 4),
                "doc_id": hit.payload.get("doc_id"),
                "title": hit.payload.get("title"),
                "category": hit.payload.get("category"),
                "tags": hit.payload.get("tags"),
                "chunk_index": hit.payload.get("chunk_index"),
                "text": hit.payload.get("text"),
            }
            for hit in results
        ],
    }