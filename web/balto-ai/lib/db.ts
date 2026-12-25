import Database from "better-sqlite3";
import path from "node:path";

const dbPath =
  process.env.SQLITE_PATH ?? path.join(process.cwd(), "..", "api", "sim.db");

// Pas openen bij het eerste gebruik, niet bij het importeren (anders faalt de build)
const g = globalThis as unknown as { db?: Database.Database };

function getDb() {
  if (!g.db) {
    g.db = new Database(dbPath, { fileMustExist: true });
    g.db.pragma("busy_timeout = 5000");
  }
  return g.db;
}

export type SimEvent = {
  id: number;
  timestamp: string;
  tick: number | null;
  day: number;
  event_type: string;
  importance: number;
  event_data: string;
};

export function getLatestEvents(limit = 50): SimEvent[] {
  return getDb()
    .prepare(
      `SELECT id, timestamp, tick, day, event_type, importance, event_data
       FROM events
       ORDER BY id DESC
       LIMIT ?`
    )
    .all(limit) as SimEvent[];
}

export type BoardMessage = {
  id: number;
  timestamp: string;
  day: number;
  tick: number;
  user: string;
  message: string;
};

export function getLatestMessages(limit = 50): BoardMessage[] {
  return getDb()
    .prepare(
      `SELECT id, timestamp, day, tick, user, message
       FROM message_board
       ORDER BY id DESC
       LIMIT ?`
    )
    .all(limit) as BoardMessage[];
}

export function addMessage(user: string, message: string): BoardMessage {
  const db = getDb();

  // Huidige dag/tick afleiden uit het laatste event
  const latest = db
    .prepare(`SELECT day, tick FROM events ORDER BY id DESC LIMIT 1`)
    .get() as { day: number; tick: number } | undefined;

  const info = db
    .prepare(
      `INSERT INTO message_board (day, tick, user, message)
       VALUES (?, ?, ?, ?)`
    )
    .run(latest?.day ?? 0, latest?.tick ?? 0, user, message);

  return db
    .prepare(
      `SELECT id, timestamp, day, tick, user, message
       FROM message_board WHERE id = ?`
    )
    .get(info.lastInsertRowid) as BoardMessage;
}

export type Interest = {
  topic: string;
  weight: number;
};

export type Wish = {
  id: number;
  wish_date: string;
  interest: string;
  capability: string;
  wish: string;
  reason: string;
  status: "open" | "granted";
  note: string | null;
  granted_at: string | null;
};

export type Dashboard = {
  interests: Interest[];
  wishes: Wish[];
};

export function getDashboard(): Dashboard {
  const db = getDb();
  return {
    interests: db
      .prepare(`SELECT topic, weight FROM interests ORDER BY weight DESC LIMIT 10`)
      .all() as Interest[],
    wishes: db
      .prepare(
        `SELECT id, wish_date, interest, capability, wish, reason, status, note, granted_at
         FROM wishes
         ORDER BY id DESC
         LIMIT 20`
      )
      .all() as Wish[],
  };
}

