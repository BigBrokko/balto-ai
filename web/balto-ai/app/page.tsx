import { Suspense } from "react";
import { connection } from "next/server";
import { getLatestEvents, getLatestMessages } from "@/lib/db";
import EventsPanel from "@/components/EventsPanel";
import StatsPanel from "@/components/StatsPanel";
import MessageBoard from "@/components/MessageBoard";
import BrainPanel from "@/components/BrainPanel";
import SimulationProvider from "@/components/SimulationProvider";

export default function Home() {
  return (
    <SimulationProvider>
      <main className="grid h-screen grid-cols-1 gap-4 p-4 md:grid-cols-2">
        <div className="flex min-h-0 flex-col gap-4">
          <BrainPanel />
          <Suspense fallback={<PanelSkeleton title="Events" />}>
            <Events />
          </Suspense>
        </div>
        <div className="flex min-h-0 flex-col gap-4">
          <StatsPanel />
          <Suspense fallback={<PanelSkeleton title="Prikbord" />}>
            <Messages />
          </Suspense>
        </div>
      </main>
    </SimulationProvider>
  );
}

async function Events() {
  await connection();
  const events = getLatestEvents();
  return <EventsPanel initialEvents={events} />;
}

async function Messages() {
  await connection();
  const messages = getLatestMessages();
  return <MessageBoard initialMessages={messages} />;
}

function PanelSkeleton({ title }: { title: string }) {
  return (
    <section className="rounded-lg border-2 border-black p-4">
      <h2 className="font-bold">{title}</h2>
      <p className="mt-4 text-sm text-gray-500">Laden…</p>
    </section>
  );
}