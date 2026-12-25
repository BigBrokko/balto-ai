import { Suspense } from "react";
import BrainPanel from "@/components/BrainPanel";
import GardenScreen from "@/components/GardenScreen";
import { Dashboard, Messages, PanelSkeleton } from "@/components/ServerPanels";
import SimulationProvider from "@/components/SimulationProvider";
import StatsPanel from "@/components/StatsPanel";

export default function Home() {
  return (
    <SimulationProvider>
      <GardenScreen
        chat={
          <Suspense fallback={<PanelSkeleton title="Chat" />}>
            <Messages />
          </Suspense>
        }
        brain={<BrainPanel />}
        stats={<StatsPanel />}
        dashboard={
          <Suspense fallback={<PanelSkeleton title="Dashboard" />}>
            <Dashboard />
          </Suspense>
        }
      />
    </SimulationProvider>
  );
}
