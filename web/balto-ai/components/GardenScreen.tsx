"use client";

import { useEffect, useState, type ReactNode } from "react";
import { useSimulation } from "@/components/SimulationProvider";
import Snow from "@/components/Snow";
import WorldCanvas, { clock } from "@/components/WorldCanvas";
import { useChristmas } from "@/lib/season";

type PanelId = "chat" | "brain" | "stats" | "dashboard";

const BUTTONS: { id: PanelId; icon: string; label: string }[] = [
  { id: "chat", icon: "💬", label: "Chat" },
  { id: "brain", icon: "🧠", label: "Brain" },
  { id: "stats", icon: "📊", label: "Stats" },
  { id: "dashboard", icon: "🎁", label: "Dashboard" },
];

export default function GardenScreen(panels: Record<PanelId, ReactNode>) {
  const { state, connected } = useSimulation();
  const [open, setOpen] = useState<PanelId | null>(null);
  const christmas = useChristmas();

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <main className={`relative h-screen w-screen overflow-hidden ${christmas ? "bg-[#24435c]" : "bg-[#6caa52]"}`}>
      <WorldCanvas className="h-full w-full object-contain" christmas={christmas} />
      {christmas && <Snow />}

      <div className="absolute left-4 top-4 rounded-full border-2 border-black bg-white px-4 py-2 text-sm font-semibold shadow-md">
        <span className={connected ? "text-green-600" : "text-red-600"}>●</span>{" "}
        {connected ? `${christmas ? "🎄 " : ""}Day ${state?.day ?? "-"} · ${clock(state)}` : "Offline"}
      </div>

      <nav className="absolute right-4 top-4 flex gap-2 sm:gap-3" aria-label="Panels">
        {BUTTONS.map(({ id, icon, label }) => (
          <button
            key={id}
            type="button"
            onClick={() => setOpen(open === id ? null : id)}
            aria-pressed={open === id}
            aria-label={label}
            title={label}
            className={`flex h-11 w-11 items-center justify-center rounded-full border-2 border-black text-2xl sm:h-12 sm:w-12 shadow-md transition hover:scale-105 ${
              open === id ? "bg-amber-300" : "bg-white"
            }`}
          >
            {icon}
          </button>
        ))}
      </nav>

      {BUTTONS.map(({ id }) => (
        <div
          key={id}
          hidden={open !== id}
          className={`absolute right-4 top-20 flex max-h-[calc(100vh-6rem)] w-[min(26rem,calc(100vw-2rem))] flex-col overflow-y-auto rounded-lg bg-white shadow-xl ${
            id === "chat" ? "h-[min(40rem,calc(100vh-6rem))]" : ""
          }`}
        >
          {panels[id]}
        </div>
      ))}
    </main>
  );
}
