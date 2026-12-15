import { connection } from "next/server";

const API_URL = process.env.API_URL ?? "http://localhost:8001";

export async function GET() {
  await connection();
  try {
    const res = await fetch(`${API_URL}/world`, { cache: "no-store" });
    if (!res.ok) return Response.json({ error: `API returned ${res.status}` }, { status: 502 });
    return Response.json(await res.json());
  } catch {
    return Response.json({ error: "Balto's API is unreachable" }, { status: 502 });
  }
}
