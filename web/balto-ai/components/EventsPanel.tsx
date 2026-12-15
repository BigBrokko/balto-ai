"use client";

import { useEffect, useRef, useState } from "react";
import type { SimEvent } from "@/lib/db";

export default function EventsPanel({ initialEvents }: { initialEvents: SimEvent[] }) {
  const [events, setEvents] = useState(initialEvents);
  const scrollRef = useRef<HTMLDivElement>(null);

  // Elke 2 seconden nieuwe events ophalen
  useEffect(() => {
    const id = setInterval(async () => {
      try {
        const res = await fetch("/api/events", { cache: "no-store" });
        if (res.ok) setEvents(await res.json());
      } catch {
        // server even niet bereikbaar: volgende ronde opnieuw
      }
    }, 2000);
    return () => clearInterval(id);
  }, []);

  // Automatisch naar beneden scrollen bij nieuwe events
  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [events]);

  const ordered = [...events].reverse(); // oudste boven, nieuwste onder

  return (
    <section className="flex min-h-0 flex-1 flex-col rounded-lg border-2 border-black p-4">
      <h2 className="mb-4 font-bold">Events</h2>

      <div ref={scrollRef} className="flex min-h-0 flex-1 flex-col overflow-y-auto">
        <ul className="mt-auto space-y-2">
            {ordered.map((e) => (
            <li
                key={e.id}
                className={`rounded border-2 px-3 py-2 ${importanceStyle(e.importance)}`}
            >
                <div className="mb-1 flex items-center gap-2 text-xs text-gray-500">
                  <span>dag {e.day}</span>
                  {e.tick !== null && <span>· tick {e.tick}</span>}
                  <span className="rounded bg-gray-100 px-1.5 py-0.5 font-medium text-gray-700">
                    {e.event_type}
                  </span>
                  <span className="ml-auto">★ {e.importance}</span>
                </div>
                <p>{formatEventData(e.event_data)}</p>
            </li>
            ))}
        </ul>
      </div>
    </section>
  );
}

function importanceStyle(importance: number) {
  if (importance >= 8) return "border-red-500 bg-red-50";
  if (importance >= 5) return "border-amber-500 bg-amber-50";
  return "border-black";
}

// event_data kan platte tekst zijn of een JSON-string
function formatEventData(raw: string) {
  try {
    const data = JSON.parse(raw);
    if (typeof data === "string") return data;
    return data.description ?? data.text ?? JSON.stringify(data);
  } catch {
    return raw;
  }
}