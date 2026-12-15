import sqlite3

import pytest

from core.db import add_column_if_missing, embed_text, from_blob, to_blob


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

def test_add_column_if_missing_is_safe_to_repeat():
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE message_board (id INTEGER PRIMARY KEY, user TEXT)")

    assert add_column_if_missing(connection, "message_board", "answered", "BOOL NOT NULL DEFAULT 0") is True
    assert add_column_if_missing(connection, "message_board", "answered", "BOOL NOT NULL DEFAULT 0") is False

    columns = [row[1] for row in connection.execute("PRAGMA table_info(message_board)")]
    assert columns == ["id", "user", "answered"]
