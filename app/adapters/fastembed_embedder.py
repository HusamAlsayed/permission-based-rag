from collections.abc import Sequence

from fastembed import TextEmbedding

from app.config import EmbeddingConfig
from app.domain.documents import Vector
from app.telemetry import span


class FastEmbedEmbedder:
    def __init__(self, config: EmbeddingConfig) -> None:
        self._model = TextEmbedding(model_name=config.model, cache_dir=config.cache_dir)
        self.dimension = TextEmbedding.get_embedding_size(config.model)

    @span("fastembed.embed_passages")
    def embed_passages(self, texts: Sequence[str]) -> list[Vector]:
        return [[float(x) for x in vector] for vector in self._model.passage_embed(texts)]

    @span("fastembed.embed_query")
    def embed_query(self, text: str) -> Vector:
        return [float(x) for x in next(iter(self._model.query_embed(text)))]
