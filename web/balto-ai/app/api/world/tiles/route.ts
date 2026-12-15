import { connection } from "next/server";

const API_URL = process.env.API_URL ?? "http://localhost:8001";

export async function GET() {
  await connection();
  try {
    const res = await fetch(`${API_URL}/world/tiles.png`, { cache: "no-store" });
    if (!res.ok) return new Response(null, { status: 502 });
    return new Response(await res.arrayBuffer(), { headers: { "Content-Type": "image/png" } });
  } catch {
    return new Response(null, { status: 502 });
  }
}
