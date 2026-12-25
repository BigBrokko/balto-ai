import { connection } from "next/server";
import { getDashboard } from "@/lib/db";

export async function GET() {
  await connection();
  return Response.json(getDashboard());
}
