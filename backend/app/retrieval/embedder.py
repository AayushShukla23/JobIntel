"""Embedding adapter. fastembed is imported only in this module.

embed_documents is used for stored jobs. embed_query is used for search queries.
Both go through check_vectors, so a wrong count or dimension fails loudly.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from fastembed import TextEmbedding

from app.models.job import EMBEDDING_DIM

EMBEDDING_MODEL_NAME = "BAAI/bge-small-en-v1.5"


class EmbeddingError(RuntimeError):
    """The embedding backend returned a result with the wrong count or dimension."""


class Embedder(Protocol):
    model_name: str
    dimension: int

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


def check_vectors(
    vectors: Sequence[Sequence[float]],
    *,
    expected_count: int,
    dimension: int,
) -> list[list[float]]:
    """Validate the shape of embedding output and return plain lists."""
    if len(vectors) != expected_count:
        raise EmbeddingError(f"expected {expected_count} vectors, got {len(vectors)}")
    for index, vector in enumerate(vectors):
        if len(vector) != dimension:
            raise EmbeddingError(
                f"vector {index} has dimension {len(vector)}, expected {dimension}"
            )
    return [list(vector) for vector in vectors]


class FastEmbedEmbedder:
    """bge-small-en-v1.5 via fastembed. The first use downloads the model (network needed once)."""

    model_name: str = EMBEDDING_MODEL_NAME
    dimension: int = EMBEDDING_DIM

    def __init__(self) -> None:
        self._model = TextEmbedding(model_name=EMBEDDING_MODEL_NAME)

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = [vector.tolist() for vector in self._model.embed(list(texts))]
        return check_vectors(vectors, expected_count=len(texts), dimension=self.dimension)

    def embed_query(self, text: str) -> list[float]:
        vectors = [vector.tolist() for vector in self._model.query_embed([text])]
        return check_vectors(vectors, expected_count=1, dimension=self.dimension)[0]
