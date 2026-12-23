"use client";

import { useSimulation } from "@/components/SimulationProvider";

export default function StatsPanel() {
  const { state, connected } = useSimulation();

  return (
    <section className="flex flex-col rounded-lg border-2 border-black p-4">
      <div className="mb-6 flex items-center justify-between">
        <h2 className="font-bold">Stats</h2>
        <span className={`text-xs ${connected ? "text-green-600" : "text-red-600"}`}>
          {connected ? `● day ${state?.day ?? "-"} · tick ${state?.tick ?? "-"}` : "● offline"}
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

      <h3 className="mb-2 mt-6 font-bold">Today&apos;s wants</h3>
      {state?.brain?.wants?.length ? (
        <ul className="space-y-2">
          {state.brain.wants.map((want) => {
            const done = want.status === "done";
            return (
              <li key={want.description} className="text-sm">
                <div className="mb-1 flex items-center gap-2">
                  <span>{done ? "✅" : "🎯"}</span>
                  <span className={`flex-1 ${done ? "text-gray-500 line-through" : ""}`}>{want.description}</span>
                  <span className="text-xs text-gray-500">
                    {want.progress}/{want.target}
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded border-2 border-black">
                  <div
                    className={`h-full transition-[width] duration-300 ${done ? "bg-amber-400" : "bg-sky-500"}`}
                    style={{ width: `${Math.min(100, (want.progress / want.target) * 100)}%` }}
                  />
                </div>
              </li>
            );
          })}
        </ul>
      ) : (
        <p className="text-sm text-gray-500">No wants yet. Balto makes plans when he wakes up.</p>
      )}
    </section>
  );
}