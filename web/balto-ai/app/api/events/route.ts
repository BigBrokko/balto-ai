import { connection } from "next/server";
import { getLatestEvents } from "@/lib/db";

export async function GET() {
  await connection();
  return Response.json(getLatestEvents());
}
