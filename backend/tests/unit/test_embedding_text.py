from app.retrieval.embedding_text import (
    MAX_DESCRIPTION_CHARS,
    build_embedding_text,
    embedding_text_hash,
)


def test_text_orders_title_location_description() -> None:
    text = build_embedding_text("Backend  Engineer", "Berlin, Germany", "Build   APIs.")
    assert text == "Backend Engineer\nBerlin, Germany\nBuild APIs."


def test_empty_location_is_omitted() -> None:
    assert build_embedding_text("Designer", "  ", "Draw.") == "Designer\nDraw."


def test_description_is_truncated() -> None:
    text = build_embedding_text("T", "", "x" * (MAX_DESCRIPTION_CHARS + 500))
    assert text == "T\n" + "x" * MAX_DESCRIPTION_CHARS


def test_hash_is_stable_and_sensitive_to_content() -> None:
    value = embedding_text_hash("abc")
    assert value == embedding_text_hash("abc")
    assert value != embedding_text_hash("abd")
    assert len(value) == 64
