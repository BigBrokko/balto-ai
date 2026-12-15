"use client";

import { useSimulation } from "@/components/SimulationProvider";
import WorldCanvas, { clock } from "@/components/WorldCanvas";

export default function WorldPanel() {
  const { state, connected } = useSimulation();

  return (
    <section className="flex flex-col rounded-lg border-2 border-black p-4">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="font-bold">Balto&apos;s garden</h2>
        <span className={`text-xs ${connected ? "text-green-600" : "text-red-600"}`}>
          {connected ? `● day ${state?.day ?? "-"} · ${clock(state)}` : "● offline"}
        </span>
      </div>
      <WorldCanvas className="h-auto w-full rounded border-2 border-black bg-green-700" />
    </section>
  );
}
