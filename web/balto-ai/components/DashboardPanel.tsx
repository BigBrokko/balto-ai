"use client";

import { useEffect, useState } from "react";
import type { Dashboard, Wish } from "@/lib/db";
import Panel, { Meter, PanelHeading } from "@/components/Panel";
import { useSimulation } from "@/components/SimulationProvider";
import WantsList from "@/components/WantsList";

export default function DashboardPanel({ initial }: { initial: Dashboard }) {
  const { state } = useSimulation();
  const [data, setData] = useState(initial);

  useEffect(() => {
    const id = setInterval(async () => {
      try {
        const res = await fetch("/api/dashboard", { cache: "no-store" });
        if (res.ok) setData(await res.json());
      } catch {}
    }, 15000);
    return () => clearInterval(id);
  }, []);

  return (
    <Panel title="Dashboard">
      <p className="text-sm text-soft">
        When one of Balto&apos;s interests gets strong, he asks his owner for something new. At most once a day.
      </p>

      <PanelHeading>Wishes</PanelHeading>
      {data.wishes.length ? (
        <ul className="space-y-2.5">
          {data.wishes.map((wish) => (
            <WishCard key={wish.id} wish={wish} />
          ))}
        </ul>
      ) : (
        <p className="text-sm text-soft">No wishes yet. Balto needs a strong interest first.</p>
      )}

      <PanelHeading>Interests</PanelHeading>
      {data.interests.length ? (
        <div className="space-y-2">
          {data.interests.map((interest) => (
            <Meter key={interest.topic} label={interest.topic} value={interest.weight * 100} color="#8257d6" />
          ))}
        </div>
      ) : (
        <p className="text-sm text-soft">No interests yet. Balto discovers them by reading.</p>
      )}

      <PanelHeading>Today&apos;s wants</PanelHeading>
      <WantsList wants={state?.brain?.wants} />
    </Panel>
  );
}

function WishCard({ wish }: { wish: Wish }) {
  const granted = wish.status === "granted";
  return (
    <li className={`px-3.5 py-3 ${granted ? "bg-butter" : "bg-blossom"}`}>
      <div className="mb-1 flex items-center justify-between gap-3">
        <span className="font-bold">{wish.capability}</span>
        <span className="bg-ink px-2 text-sm font-semibold text-white">{granted ? "Granted" : "Asked"}</span>
      </div>
      <p>“{wish.wish}”</p>
      <p className="mt-1.5 text-sm text-soft">{wish.reason}</p>
      {wish.note && <p className="mt-1.5 text-sm font-semibold">Owner: {wish.note}</p>}
      <p className="mt-1.5 text-sm text-soft">
        Because he loves {wish.interest}, {wish.wish_date}
      </p>
    </li>
  );
}
