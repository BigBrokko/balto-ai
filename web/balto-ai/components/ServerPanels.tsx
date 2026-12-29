import { connection } from "next/server";
import { getDashboard, getLatestEvents, getLatestMessages } from "@/lib/db";
import DashboardPanel from "@/components/DashboardPanel";
import EventsPanel from "@/components/EventsPanel";
import MessageBoard from "@/components/MessageBoard";
import Panel from "@/components/Panel";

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
    <Panel title={title}>
      <p className="text-sm text-soft">Loading…</p>
    </Panel>
  );
}
