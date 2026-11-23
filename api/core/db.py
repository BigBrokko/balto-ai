import os
import sqlite3
import struct

import ollama

DB_PATH = os.getenv("DB_PATH", "sim.db")
os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)

conn = sqlite3.connect(DB_PATH, check_same_thread=False)
conn.execute("PRAGMA journal_mode=WAL")
cursor = conn.cursor()



def init_db():
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            tick INTEGER NOT NULL,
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
            tick INTEGER NOT NULL,
            text TEXT NOT NULL,
            importance INTEGER NOT NULL,
            embedding BLOB NOT NULL
        )
    """)
    conn.commit()

def store_event(text: str, tick:int, day: int, importance: int):
    embedding = embed_text(text)
    cursor.execute("""
        INSERT INTO events (day, tick, event_type, importance, event_data, embedding)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (day, tick, "event", importance, text, to_blob(embedding)))
    conn.commit()

def store_reflection(text: str, tick: int, day: int, importance: int):
    embedding = embed_text(text)
    cursor.execute("""
        INSERT INTO reflections (day, tick, text, importance, embedding)
        VALUES (?, ?, ?, ?, ?)
    """, (day, tick, text, importance, to_blob(embedding)))
    conn.commit()

def embed_text(text: str) -> list[float]:
    output = ollama.embeddings(
        model="nomic-embed-text",
        prompt=text,
    )
    return output.embedding

def unembed_text(embedding: list[float]) -> str:
    output = ollama.embeddings(
        model="nomic-embed-text",
        prompt=from_blob(embedding),
    )
    return output.embedding


def to_blob(input: list) -> bytes:
    return struct.pack(f"{len(input)}f", *input)


def from_blob(blob: bytes) -> list[float]:
    return list(struct.unpack(f"{len(blob) // 4}f", blob))

if __name__ == "__main__":
    init_db()