import pytest

from core.db import embed_text, from_blob, to_blob


def test_blob_roundtrip():
    original = [0.1, -0.5, 0.123456789, 1.0, 0.0, -2.5e-5]
    restored = from_blob(to_blob(original))

    assert len(restored) == len(original)
    assert restored == pytest.approx(original, rel=1e-6)


@pytest.mark.skipif(True, reason="Heeft een draaiende Ollama nodig")
def test_embedding_roundtrip():
    text = "Balto ging een stukje wandelen in het park."
    embedding = embed_text(text)
    restored = from_blob(to_blob(embedding))

    assert len(restored) == len(embedding)
    assert restored == pytest.approx(embedding, rel=1e-6)