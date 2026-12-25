import { connection } from "next/server";
import { getDashboard, getLatestEvents, getLatestMessages } from "@/lib/db";
import DashboardPanel from "@/components/DashboardPanel";
import EventsPanel from "@/components/EventsPanel";
import MessageBoard from "@/components/MessageBoard";

export async function Events() {
  await connection();
  const events = getLatestEvents();
  return <EventsPanel initialEvents={events} />;
}

export async function Messages() {
  await connection();
  const messages = getLatestMessages();
  return <MessageBoard initialMessages={messages} />;
}

export async function Dashboard() {
  await connection();
  return <DashboardPanel initial={getDashboard()} />;
}

export function PanelSkeleton({ title }: { title: string }) {
  return (
    <section className="rounded-lg border-2 border-black p-4">
      <h2 className="font-bold">{title}</h2>
      <p className="mt-4 text-sm text-gray-500">Loading…</p>
    </section>
  );
}
