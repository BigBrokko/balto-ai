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
                embedding BLOB NOT NULL,
                until_event_id INTEGER NOT NULL DEFAULT 0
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
                excitement FLOAT NOT NULL,
                x INTEGER,
                y INTEGER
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
                read BOOL NOT NULL DEFAULT 0,
                answered BOOL NOT NULL DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS people (
                name TEXT PRIMARY KEY,
                summary TEXT NOT NULL DEFAULT '',
                times_talked INTEGER NOT NULL DEFAULT 0,
                first_seen_day INTEGER NOT NULL,
                last_seen_day INTEGER NOT NULL,
                last_seen_tick INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                source TEXT NOT NULL,
                text TEXT,
                summary TEXT,
                rating INTEGER,
                embedding BLOB NOT NULL,
                fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                read_at DATETIME
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS interests (
                topic TEXT PRIMARY KEY,
                weight REAL NOT NULL,
                embedding BLOB NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS wants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT NOT NULL,
                action TEXT NOT NULL,
                about TEXT,
                about_embedding BLOB,
                target INTEGER NOT NULL,
                progress INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'active',
                day INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS wishes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                wish_date TEXT NOT NULL,
                day INTEGER NOT NULL,
                tick INTEGER NOT NULL,
                interest TEXT NOT NULL,
                capability TEXT NOT NULL,
                wish TEXT NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                note TEXT,
                granted_at DATETIME,
                noticed BOOL NOT NULL DEFAULT 0
            )
        """)
        if add_column_if_missing(conn, "message_board", "answered", "BOOL NOT NULL DEFAULT 0"):
            conn.execute("UPDATE message_board SET answered = read")
        add_column_if_missing(conn, "reflections", "until_event_id", "INTEGER NOT NULL DEFAULT 0")
        add_column_if_missing(conn, "simulation_state", "x", "INTEGER")
        add_column_if_missing(conn, "simulation_state", "y", "INTEGER")


def add_column_if_missing(connection: sqlite3.Connection, table: str, column: str, definition: str) -> bool:
    columns = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
    if column in columns:
        return False
    connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
    return True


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


def store_reflection(text: str, tick: int, day: int, importance: int, until_event_id: int):
    embedding = embed_text(text)
    with db_lock, conn:
        conn.execute(
            """
            INSERT INTO reflections (day, tick, text, importance, embedding, until_event_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (day, tick, text, importance, to_blob(embedding), until_event_id),
        )


def last_reflected_event_id() -> int:
    with db_lock:
        row = conn.execute("SELECT COALESCE(MAX(until_event_id), 0) FROM reflections").fetchone()
    return int(row[0])


def load_events_since(event_id: int, limit: int = 1000) -> list[dict]:
    with db_lock:
        rows = conn.execute(
            """
            SELECT id, event_data AS text, importance FROM events
            WHERE id > ?
            ORDER BY id ASC
            LIMIT ?
            """,
            (event_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def load_reflections(limit: int = 100) -> list[dict]:
    with db_lock:
        rows = conn.execute(
            """
            SELECT text, importance, tick, day, embedding
            FROM reflections
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [{**dict(row), "embedding": from_blob(row["embedding"])} for row in rows]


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
            INSERT INTO simulation_state (tick, day, mood, energy, fullness, hydration, excitement, x, y)
            VALUES (:tick, :day, :mood, :energy, :fullness, :hydration, :excitement, :x, :y)
            """,
            state,
        )


def load_state() -> dict:
    with db_lock:
        row = conn.execute("""
            SELECT tick, day, mood, energy, fullness, hydration, excitement, x, y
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


def load_open_conversations() -> list[dict]:
    with db_lock:
        rows = conn.execute(
            """
            SELECT id, timestamp, day, tick, user, message FROM message_board
            WHERE read = 1 AND answered = 0 AND user != 'Balto'
            ORDER BY id ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def set_conversation_answered(user: str):
    with db_lock, conn:
        conn.execute(
            "UPDATE message_board SET answered = 1 WHERE user = ? AND read = 1 AND answered = 0",
            (user,),
        )


def load_chat_with(user: str, limit: int = 6) -> list[dict]:
    mention = "@" + user.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + " %"
    with db_lock:
        rows = conn.execute(
            """
            SELECT id, user, message FROM message_board
            WHERE user = ? OR (user = 'Balto' AND message LIKE ? ESCAPE '\\')
            ORDER BY id DESC
            LIMIT ?
            """,
            (user, mention, limit),
        ).fetchall()
    return [dict(row) for row in reversed(rows)]


def set_message_to_seen(ids: tuple[int, ...]):
    if not ids:
        return
    placeholders = ", ".join("?" for _ in ids)
    with db_lock, conn:
        conn.execute(
            f"UPDATE message_board SET read = 1 WHERE id IN ({placeholders})",
            tuple(ids),
        )


# ---------- people ----------

def load_person(name: str) -> dict | None:
    with db_lock:
        row = conn.execute(
            """
            SELECT name, summary, times_talked, first_seen_day, last_seen_day, last_seen_tick
            FROM people WHERE name = ?
            """,
            (name,),
        ).fetchone()
    return dict(row) if row else None


def save_person(name: str, summary: str, day: int, tick: int):
    with db_lock, conn:
        conn.execute(
            """
            INSERT INTO people (name, summary, times_talked, first_seen_day, last_seen_day, last_seen_tick)
            VALUES (?, ?, 1, ?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                summary = excluded.summary,
                times_talked = times_talked + 1,
                last_seen_day = excluded.last_seen_day,
                last_seen_tick = excluded.last_seen_tick
            """,
            (name, summary, day, day, tick),
        )


def load_people(limit: int = 3) -> list[dict]:
    with db_lock:
        rows = conn.execute(
            """
            SELECT name, summary FROM people
            ORDER BY last_seen_day DESC, last_seen_tick DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


# ---------- wants ----------

def _want(row: sqlite3.Row) -> dict:
    want = dict(row)
    want["about_embedding"] = from_blob(row["about_embedding"]) if row["about_embedding"] else None
    return want


def add_want(description: str, action: str, about: str | None, target: int, day: int, about_embedding: list[float] | None):
    with db_lock, conn:
        conn.execute(
            """
            INSERT INTO wants (description, action, about, about_embedding, target, day)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (description, action, about, to_blob(about_embedding) if about_embedding else None, target, day),
        )


def load_active_wants() -> list[dict]:
    with db_lock:
        rows = conn.execute("SELECT * FROM wants WHERE status = 'active' ORDER BY id").fetchall()
    return [_want(row) for row in rows]


def load_wants_of_day(day: int) -> list[dict]:
    with db_lock:
        rows = conn.execute("SELECT * FROM wants WHERE day = ? ORDER BY id", (day,)).fetchall()
    return [_want(row) for row in rows]


def update_want(want_id: int, progress: int, status: str):
    with db_lock, conn:
        conn.execute("UPDATE wants SET progress = ?, status = ? WHERE id = ?", (progress, status, want_id))


def expire_wants(before_day: int) -> list[str]:
    with db_lock, conn:
        rows = conn.execute(
            "SELECT description FROM wants WHERE status = 'active' AND day < ?", (before_day,)
        ).fetchall()
        conn.execute("UPDATE wants SET status = 'expired' WHERE status = 'active' AND day < ?", (before_day,))
    return [row["description"] for row in rows]


# ---------- articles ----------

def article_exists(url: str) -> bool:
    with db_lock:
        row = conn.execute("SELECT 1 FROM articles WHERE url = ?", (url,)).fetchone()
    return row is not None


def add_article(url: str, title: str, source: str, text: str) -> bool:
    if article_exists(url):
        return False
    embedding = embed_text(title)
    with db_lock, conn:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO articles (url, title, source, text, embedding)
            VALUES (?, ?, ?, ?, ?)
            """,
            (url, title, source, text, to_blob(embedding)),
        )
    return cur.rowcount == 1


def save_requested_article(url: str, title: str, source: str, text: str) -> dict:
    add_article(url, title, source, text)
    with db_lock, conn:
        conn.execute("UPDATE articles SET text = ?, read_at = NULL WHERE url = ?", (text, url))
        row = conn.execute(
            "SELECT id, url, title, source, text, embedding FROM articles WHERE url = ?", (url,)
        ).fetchone()
    return {**dict(row), "embedding": from_blob(row["embedding"])}


def load_unread_articles(limit: int = 50) -> list[dict]:
    with db_lock:
        rows = conn.execute(
            """
            SELECT id, url, title, source, text, embedding FROM articles
            WHERE read_at IS NULL AND text IS NOT NULL
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [{**dict(row), "embedding": from_blob(row["embedding"])} for row in rows]


def mark_article_read(article_id: int, summary: str, rating: int):
    with db_lock, conn:
        conn.execute(
            """
            UPDATE articles
            SET summary = ?, rating = ?, text = NULL, read_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (summary, rating, article_id),
        )


# ---------- interests ----------

def load_interests() -> list[dict]:
    with db_lock:
        rows = conn.execute("SELECT topic, weight, embedding FROM interests ORDER BY weight DESC").fetchall()
    return [{**dict(row), "embedding": from_blob(row["embedding"])} for row in rows]


def save_interest(topic: str, weight: float, embedding: list[float]):
    with db_lock, conn:
        conn.execute(
            """
            INSERT INTO interests (topic, weight, embedding) VALUES (?, ?, ?)
            ON CONFLICT(topic) DO UPDATE SET weight = excluded.weight
            """,
            (topic, weight, to_blob(embedding)),
        )


# ---------- wishes ----------

def add_wish(wish_date: str, day: int, tick: int, interest: str, capability: str, wish: str, reason: str):
    with db_lock, conn:
        conn.execute(
            """
            INSERT INTO wishes (wish_date, day, tick, interest, capability, wish, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (wish_date, day, tick, interest, capability, wish, reason),
        )


def has_wish_on(wish_date: str) -> bool:
    with db_lock:
        row = conn.execute("SELECT 1 FROM wishes WHERE wish_date = ?", (wish_date,)).fetchone()
    return row is not None


def load_wishes(limit: int = 50) -> list[dict]:
    with db_lock:
        rows = conn.execute("SELECT * FROM wishes ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]


def grant_wish(wish_id: int, note: str | None = None) -> bool:
    with db_lock, conn:
        cur = conn.execute(
            """
            UPDATE wishes SET status = 'granted', note = ?, granted_at = CURRENT_TIMESTAMP, noticed = 0
            WHERE id = ? AND status = 'open'
            """,
            (note, wish_id),
        )
    return cur.rowcount == 1


def load_unnoticed_grants() -> list[dict]:
    with db_lock:
        rows = conn.execute("SELECT * FROM wishes WHERE status = 'granted' AND noticed = 0 ORDER BY id").fetchall()
    return [dict(row) for row in rows]


def set_wish_noticed(wish_id: int):
    with db_lock, conn:
        conn.execute("UPDATE wishes SET noticed = 1 WHERE id = ?", (wish_id,))


if __name__ == "__main__":
    init_db()
    save_state({"tick": 123, "day": 456, "mood": 78.9, "energy": 12.3,
                "fullness": 45.6, "hydration": 78.9, "excitement": 12.3})
    print(load_state())