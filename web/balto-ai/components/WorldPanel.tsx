"use client";

import Panel, { Connection } from "@/components/Panel";
import { useSimulation } from "@/components/SimulationProvider";
import WorldCanvas, { clock } from "@/components/WorldCanvas";
import { useChristmas } from "@/lib/season";

export default function WorldPanel() {
  const { state, connected } = useSimulation();
  const christmas = useChristmas();

  return (
    <Panel title="Balto's garden" status={<Connection connected={connected}>{`Day ${state?.day ?? "-"}, ${clock(state)}`}</Connection>}>
      <div className="overflow-hidden border-3 border-ink">
        <WorldCanvas className="w-full" christmas={christmas} />
      </div>
    </Panel>
  );
}
