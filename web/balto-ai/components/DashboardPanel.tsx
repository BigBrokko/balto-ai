"use client";

import { useEffect, useState } from "react";
import type { Dashboard, Wish } from "@/lib/db";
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
    <section className="flex flex-col rounded-lg border-2 border-black p-4">
      <h2 className="mb-1 font-bold">Dashboard</h2>
      <p className="mb-4 text-xs text-gray-500">
        When one of Balto&apos;s interests gets strong, he asks his owner for something new. At most once a day.
      </p>

      <h3 className="mb-2 font-bold">Wishes</h3>
      {data.wishes.length ? (
        <ul className="space-y-2">
          {data.wishes.map((wish) => (
            <WishCard key={wish.id} wish={wish} />
          ))}
        </ul>
      ) : (
        <p className="text-sm text-gray-500">No wishes yet. Balto needs a strong interest first.</p>
      )}

      <h3 className="mb-2 mt-6 font-bold">Interests</h3>
      {data.interests.length ? (
        <div className="grid grid-cols-[7rem_1fr] items-center gap-x-3 gap-y-2 text-sm">
          {data.interests.map((interest) => (
            <div key={interest.topic} className="contents">
              <span className="truncate font-semibold" title={interest.topic}>
                {interest.topic}
              </span>
              <div className="h-3 overflow-hidden rounded border-2 border-black">
                <div
                  className="h-full bg-violet-500 transition-[width] duration-300"
                  style={{ width: `${Math.round(interest.weight * 100)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      ) : (
        <p className="text-sm text-gray-500">No interests yet. Balto discovers them by reading.</p>
      )}

      <h3 className="mb-2 mt-6 font-bold">Today&apos;s wants</h3>
      <WantsList wants={state?.brain?.wants} />
    </section>
  );
}

function WishCard({ wish }: { wish: Wish }) {
  const granted = wish.status === "granted";
  return (
    <li className={`rounded border-2 border-black p-3 text-sm ${granted ? "bg-amber-50" : ""}`}>
      <div className="mb-1 flex items-center gap-2">
        <span>{granted ? "🎁" : "🙏"}</span>
        <span className="flex-1 font-semibold">{wish.capability}</span>
        <span
          className={`rounded-full border border-black px-2 text-xs font-semibold ${
            granted ? "bg-amber-300" : "bg-sky-200"
          }`}
        >
          {granted ? "Granted" : "Asked"}
        </span>
      </div>
      <p className="italic">“{wish.wish}”</p>
      <p className="mt-1 text-gray-600">{wish.reason}</p>
      {wish.note && <p className="mt-1 text-gray-600">Owner: {wish.note}</p>}
      <p className="mt-2 text-xs text-gray-500">
        Because he loves {wish.interest} · {wish.wish_date}
      </p>
    </li>
  );
}
