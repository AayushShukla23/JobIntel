import pytest

from app.retrieval.embedder import EmbeddingError, check_vectors
from app.retrieval.search import MAX_QUERY_CHARS, QueryError, normalise_query, to_vector_literal


def test_normalise_query_collapses_whitespace() -> None:
    assert normalise_query("  remote   python \n backend ") == "remote python backend"


@pytest.mark.parametrize("raw", ["", "   "])
def test_empty_query_is_rejected(raw: str) -> None:
    with pytest.raises(QueryError):
        normalise_query(raw)


def test_overlong_query_is_rejected() -> None:
    with pytest.raises(QueryError):
        normalise_query("a" * (MAX_QUERY_CHARS + 1))


def test_vector_literal_format() -> None:
    assert to_vector_literal([0.5, -0.25]) == "[0.50000000,-0.25000000]"


def test_check_vectors_accepts_matching_shape() -> None:
    assert check_vectors([[1.0, 2.0]], expected_count=1, dimension=2) == [[1.0, 2.0]]


def test_check_vectors_rejects_wrong_count() -> None:
    with pytest.raises(EmbeddingError):
        check_vectors([[1.0, 2.0]], expected_count=2, dimension=2)


def test_check_vectors_rejects_wrong_dimension() -> None:
    with pytest.raises(EmbeddingError):
        check_vectors([[1.0]], expected_count=1, dimension=2)
