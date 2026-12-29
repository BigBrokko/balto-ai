"use client";

import { useEffect, useRef, useState } from "react";
import Panel from "@/components/Panel";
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
    <Panel title="Events" className="min-h-0 flex-1">
      <div ref={scrollRef} className="flex min-h-0 flex-1 flex-col overflow-y-auto">
        <ul className="mt-auto space-y-2">
            {ordered.map((e) => (
            <li
                key={e.id}
                className={`px-3.5 py-2.5 ${importanceStyle(e.importance)}`}
            >
                <div className="mb-1 flex items-center gap-2 text-sm text-soft">
                  <span>
                    day {e.day}
                    {e.tick !== null && `, tick ${e.tick}`}
                  </span>
                  <span className="bg-white px-1.5 font-semibold text-ink">
                    {e.event_type}
                  </span>
                  <span className="ml-auto font-semibold" title="Importance">
                    {e.importance}/10
                  </span>
                </div>
                <p>{formatEventData(e.event_data)}</p>
            </li>
            ))}
        </ul>
      </div>
    </Panel>
  );
}

function importanceStyle(importance: number) {
  if (importance >= 8) return "bg-blossom";
  if (importance >= 5) return "bg-butter";
  return "bg-sky";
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