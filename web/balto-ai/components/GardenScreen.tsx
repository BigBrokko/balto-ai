"use client";

import { useEffect, useState, type ReactNode } from "react";
import PixelIcon from "@/components/PixelIcon";
import { useSimulation } from "@/components/SimulationProvider";
import Snow from "@/components/Snow";
import WorldCanvas, { clock, darkness } from "@/components/WorldCanvas";
import { GROUND, NIGHT } from "@/lib/garden";
import { useChristmas } from "@/lib/season";

type PanelId = "chat" | "brain" | "stats" | "dashboard";

const BUTTONS: { id: PanelId; label: string }[] = [
  { id: "chat", label: "Chat" },
  { id: "brain", label: "Brain" },
  { id: "stats", label: "Stats" },
  { id: "dashboard", label: "Dashboard" },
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

  const ground = christmas ? GROUND.christmas : GROUND.summer;
  const night = Math.round(darkness(state) * 100);

  return (
    <main
      className="relative flex h-dvh w-screen items-center justify-center overflow-hidden"
      style={{ backgroundColor: `color-mix(in srgb, ${NIGHT} ${night}%, ${ground})` }}
    >
      <WorldCanvas className="w-[min(100vw,150dvh)] shrink-0" christmas={christmas} />
      {christmas && <Snow />}

      <div className="pixel-frame absolute left-5 top-5 flex h-10 items-center gap-2.5 bg-white px-4 font-bold tabular-nums [--lift:4px]">
        <span className={`h-3 w-3 ${connected ? "bg-leaf" : "bg-berry"}`} aria-hidden="true" />
        {connected ? (
          <span>
            <span className="max-sm:hidden">Day {state?.day ?? "-"}, </span>
            {clock(state)}
          </span>
        ) : (
          "Offline"
        )}
      </div>

      <nav className="absolute right-5 top-5 flex gap-4 sm:gap-5" aria-label="Panels">
        {BUTTONS.map(({ id, label }) => (
          <button
            key={id}
            type="button"
            onClick={() => setOpen(open === id ? null : id)}
            aria-pressed={open === id}
            aria-label={label}
            title={label}
            className={`pixel-frame flex h-10 w-10 items-center justify-center sm:h-11 sm:w-11 ${
              open === id ? "translate-y-1 bg-sun [--lift:0px]" : "bg-white [--lift:4px] hover:bg-butter"
            }`}
          >
            <PixelIcon name={id} />
          </button>
        ))}
      </nav>

      {BUTTONS.map(({ id }) => (
        <div
          key={id}
          hidden={open !== id}
          className={`absolute right-4 top-[5.25rem] max-h-[calc(100dvh-6rem)] w-[min(26rem,calc(100vw-2rem))] flex-col overflow-y-auto p-1 pb-3 ${
            open === id ? "flex" : ""
          } ${id === "chat" ? "h-[min(40rem,calc(100dvh-6rem))]" : ""}`}
        >
          {panels[id]}
        </div>
      ))}
    </main>
  );
}
