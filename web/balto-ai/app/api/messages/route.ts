import { connection } from "next/server";
import { getLatestMessages } from "@/lib/db";

const API_URL = process.env.API_URL ?? "http://localhost:8001";
const MAX_NAME = 30;
const MAX_MESSAGE = 500;

export async function GET() {
  await connection();
  return Response.json(getLatestMessages());
}

export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return Response.json({ error: "Ongeldige JSON" }, { status: 400 });
  }

  const { user, message } = (body ?? {}) as { user?: unknown; message?: unknown };
  const name = typeof user === "string" && user.trim() ? user.trim() : "anoniem";
  const text = typeof message === "string" ? message.trim() : "";

  if (!text) return Response.json({ error: "Bericht mag niet leeg zijn" }, { status: 400 });
  if (name.length > MAX_NAME || text.length > MAX_MESSAGE) {
    return Response.json({ error: "Naam of bericht is te lang" }, { status: 400 });
  }

  try {
    const res = await fetch(`${API_URL}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user: name, message: text }),
      cache: "no-store",
    });
    if (!res.ok) {
      return Response.json({ error: `API gaf ${res.status}` }, { status: 502 });
    }
    return Response.json(await res.json(), { status: 201 });
  } catch {
    return Response.json({ error: "Balto's API is niet bereikbaar" }, { status: 502 });
  }
}