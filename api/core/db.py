import os
import sqlite3
import struct

import ollama

DATABASE_URL = os.environ.get("DATABASE_URL", "example.db")
conn = sqlite3.connect(DATABASE_URL)

cursor = conn.cursor()


def init_db():
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            day INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            importance INTEGER NOT NULL,
            event_data TEXT NOT NULL,
            embedding BLOB
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reflections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            day INTEGER NOT NULL,
            text TEXT NOT NULL,
            importance INTEGER NOT NULL,
            embedding BLOB NOT NULL
        )
    """)
    conn.commit()

def store_event(text: str, day: int, importance: int):
    embedding = embed_text(text)
    cursor.execute("""
        INSERT INTO events (day, event_type, importance, event_data, embedding)
        VALUES (?, ?, ?, ?, ?)
    """, (day, "event", importance, text, to_blob(embedding)))
    conn.commit()

def store_reflection(text: str, day: int, importance: int):
    embedding = embed_text(text)
    cursor.execute("""
        INSERT INTO reflections (day, text, importance, embedding)
        VALUES (?, ?, ?, ?)
    """, (day, text, importance, to_blob(embedding)))
    conn.commit()

def embed_text(text: str) -> list[float]:
    output = ollama.embeddings(
        model="nomic-embed-text",
        prompt=text,
    )
    return output.embedding


def to_blob(input: list) -> bytes:
    return struct.pack(f"{len(input)}f", *input)


def from_blob(blob: bytes) -> list[float]:
    return list(struct.unpack(f"{len(blob) // 4}f", blob))
