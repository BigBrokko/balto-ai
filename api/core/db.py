import os
import sqlite3
import struct
import threading

import ollama

DB_PATH = os.getenv("DB_PATH", "sim.db")
os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)

conn = sqlite3.connect(DB_PATH, check_same_thread=False)
conn.row_factory = sqlite3.Row
conn.execute("PRAGMA journal_mode=WAL")
conn.execute("PRAGMA busy_timeout = 5000")

# Eén slot voor de hele database: er mag maar één thread tegelijk bij
db_lock = threading.Lock()


def init_db():
    with db_lock, conn:
        conn.execute("""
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
        conn.execute("""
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
        conn.execute("""
            CREATE TABLE IF NOT EXISTS simulation_state (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                tick INTEGER NOT NULL,
                day INTEGER NOT NULL,
                mood FLOAT NOT NULL,
                energy FLOAT NOT NULL,
                fullness FLOAT NOT NULL,
                hydration FLOAT NOT NULL,
                excitement FLOAT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS message_board (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                day INTEGER NOT NULL,
                tick INTEGER NOT NULL,
                user TEXT NOT NULL,
                message TEXT NOT NULL,
                read BOOL NOT NULL DEFAULT 0
            )
        """)


# ---------- embeddings ----------

def embed_text(text: str) -> list[float]:
    output = ollama.embeddings(model="nomic-embed-text", prompt=text)
    return output.embedding


def to_blob(values: list[float]) -> bytes:
    return struct.pack(f"{len(values)}f", *values)


def from_blob(blob: bytes) -> list[float]:
    return list(struct.unpack(f"{len(blob) // 4}f", blob))


# ---------- events & reflections ----------

def store_event(text: str, tick: int, day: int, importance: int):
    embedding = embed_text(text)  # traag (Ollama), dus BUITEN het slot
    with db_lock, conn:
        conn.execute(
            """
            INSERT INTO events (day, tick, event_type, importance, event_data, embedding)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (day, tick, "event", importance, text, to_blob(embedding)),
        )


def store_reflection(text: str, tick: int, day: int, importance: int):
    embedding = embed_text(text)
    with db_lock, conn:
        conn.execute(
            """
            INSERT INTO reflections (day, tick, text, importance, embedding)
            VALUES (?, ?, ?, ?, ?)
            """,
            (day, tick, text, importance, to_blob(embedding)),
        )


def load_context() -> list[dict]:
    with db_lock:
        rows = conn.execute("""
            SELECT event_data AS text, importance FROM events
            ORDER BY id DESC
            LIMIT 100
        """).fetchall()
    return [dict(row) for row in rows]

def load_memories(limit: int = 500) -> list[dict]:
    with db_lock:
        rows = conn.execute(
            """
            SELECT event_data AS text, importance, tick, day, embedding
            FROM events
            WHERE embedding IS NOT NULL
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [{**dict(row), "embedding": from_blob(row["embedding"])} for row in rows]

# ---------- simulation state ----------

def save_state(state: dict):
    with db_lock, conn:
        conn.execute(
            """
            INSERT INTO simulation_state (tick, day, mood, energy, fullness, hydration, excitement)
            VALUES (:tick, :day, :mood, :energy, :fullness, :hydration, :excitement)
            """,
            state,
        )


def load_state() -> dict:
    with db_lock:
        row = conn.execute("""
            SELECT tick, day, mood, energy, fullness, hydration, excitement
            FROM simulation_state
            ORDER BY id DESC
            LIMIT 1
        """).fetchone()
    return dict(row) if row else {}


# ---------- message board ----------

def load_messages(limit: int = 50) -> list[dict]:
    with db_lock:
        rows = conn.execute(
            """
            SELECT id, timestamp, day, tick, user, message FROM message_board
            WHERE read = 0
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def add_message(day: int, tick: int, user: str, text: str, read: bool = False) -> dict:
    with db_lock, conn:
        cur = conn.execute(
            """
            INSERT INTO message_board (day, tick, user, message, read)
            VALUES (?, ?, ?, ?, ?)
            """,
            (day, tick, user, text, read),
        )
        row = conn.execute(
            "SELECT id, timestamp, day, tick, user, message, read FROM message_board WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
    return dict(row)


def set_message_to_seen(ids: tuple[int, ...]):
    if not ids:
        return
    placeholders = ", ".join("?" for _ in ids)
    with db_lock, conn:
        conn.execute(
            f"UPDATE message_board SET read = 1 WHERE id IN ({placeholders})",
            tuple(ids),
        )


if __name__ == "__main__":
    init_db()
    save_state({"tick": 123, "day": 456, "mood": 78.9, "energy": 12.3,
                "fullness": 45.6, "hydration": 78.9, "excitement": 12.3})
    print(load_state())