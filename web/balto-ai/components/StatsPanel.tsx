"use client";

import { useSimulation } from "@/components/SimulationProvider";

export default function StatsPanel() {
  const { state, connected } = useSimulation();

  return (
    <section className="flex flex-col rounded-lg border-2 border-black p-4">
      <div className="mb-6 flex items-center justify-between">
        <h2 className="font-bold">Stats</h2>
        <span className={`text-xs ${connected ? "text-green-600" : "text-red-600"}`}>
          {connected ? `● dag ${state?.day ?? "-"} · tick ${state?.tick ?? "-"}` : "● geen verbinding"}
        </span>
      </div>

      <div className="grid grid-cols-[6rem_1fr] items-center gap-x-3 gap-y-2">
        {Object.entries(state?.stats ?? {}).map(([name, value]) => {
          const pct = Math.max(0, Math.min(100, value));
          return (
            <div key={name} className="contents">
              <span className="font-semibold">{name}</span>
              <div className="h-3 overflow-hidden rounded border-2 border-black">
                <div
                  className="h-full bg-green-500 transition-[width] duration-200"
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}