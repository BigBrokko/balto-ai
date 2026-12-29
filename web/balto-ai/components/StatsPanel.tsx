"use client";

import Panel, { Connection, Meter, PanelHeading } from "@/components/Panel";
import { useSimulation } from "@/components/SimulationProvider";
import WantsList from "@/components/WantsList";

const COLORS: Record<string, string> = {
  mood: "#f06a93",
  energy: "#f0ad00",
  fullness: "#e07a35",
  hydration: "#2f93d2",
  excitement: "#3fae5a",
};

export default function StatsPanel() {
  const { state, connected } = useSimulation();

  return (
    <Panel title="Stats" status={<Connection connected={connected}>{`Day ${state?.day ?? "-"}, tick ${state?.tick ?? "-"}`}</Connection>}>
      <div className="space-y-2">
        {Object.entries(state?.stats ?? {}).map(([name, value]) => (
          <Meter key={name} label={name[0].toUpperCase() + name.slice(1)} value={value} color={COLORS[name.toLowerCase()] ?? "#3fae5a"} />
        ))}
      </div>
      <PanelHeading>Today&apos;s wants</PanelHeading>
      <WantsList wants={state?.brain?.wants} />
    </Panel>
  );
}
