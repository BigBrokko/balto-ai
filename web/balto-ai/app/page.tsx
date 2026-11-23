import { Suspense } from "react";
import { connection } from "next/server";
import { getLatestEvents } from "@/lib/db";
import EventsPanel from "@/components/EventsPanel";
import StatsPanel from "@/components/StatsPanel";

export default function Home() {
  return (
    <main className="grid h-screen grid-cols-1 gap-4 p-4 md:grid-cols-2">
      <Suspense fallback={<PanelSkeleton title="Events" />}>
        <Events />
      </Suspense>
      <StatsPanel />
    </main>
  );
}

async function Events() {
  await connection(); // markeert dit deel als dynamisch, dus bij elk verzoek opnieuw
  const events = getLatestEvents();
  return <EventsPanel initialEvents={events} />;
}

function PanelSkeleton({ title }: { title: string }) {
  return (
    <section className="rounded-lg border-2 border-black p-4">
      <h2 className="font-bold">{title}</h2>
      <p className="mt-4 text-sm text-gray-500">Laden…</p>
    </section>
  );
}