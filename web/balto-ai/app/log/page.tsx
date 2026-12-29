import type { Metadata } from "next";
import { Suspense } from "react";
import BrainPanel from "@/components/BrainPanel";
import { Events, Messages, PanelSkeleton } from "@/components/ServerPanels";
import SimulationProvider from "@/components/SimulationProvider";
import StatsPanel from "@/components/StatsPanel";
import WorldPanel from "@/components/WorldPanel";

export const metadata: Metadata = {
  title: "Balto · Log",
};

export default function Log() {
  return (
    <SimulationProvider>
      <main className="grid min-h-screen grid-cols-1 gap-7 bg-[#b9e2ec] p-5 pb-8 xl:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <div className="flex min-w-0 flex-col gap-7">
          <WorldPanel />
          <div className="grid gap-7 lg:grid-cols-2">
            <BrainPanel />
            <div className="flex h-[40rem] min-h-0">
              <Suspense fallback={<PanelSkeleton title="Events" />}>
                <Events />
              </Suspense>
            </div>
          </div>
        </div>
        <div className="flex min-w-0 flex-col gap-7">
          <StatsPanel />
          <div className="flex min-h-[32rem] flex-1">
            <Suspense fallback={<PanelSkeleton title="Chat" />}>
              <Messages />
            </Suspense>
          </div>
        </div>
      </main>
    </SimulationProvider>
  );
}
