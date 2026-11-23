"use client";

import { useEffect, useState } from "react";

type SimState = {
  tick: number;
  day: number;
  stats: Record<string, number>; // waarden 0–100
};

function getWsUrl() {
  if (process.env.NEXT_PUBLIC_WS_URL) return process.env.NEXT_PUBLIC_WS_URL;
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.hostname}:8001/ws`;
}

export default function StatsPanel() {
  const [state, setState] = useState<SimState | null>(null);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    let ws: WebSocket;
    let retry: ReturnType<typeof setTimeout>;
    let stopped = false;

    const connect = () => {
      ws = new WebSocket(getWsUrl());
      ws.onopen = () => setConnected(true);
      ws.onmessage = (e) => setState(JSON.parse(e.data));
      ws.onclose = () => {
        setConnected(false);
        if (!stopped) retry = setTimeout(connect, 2000); // opnieuw verbinden
      };
    };

    connect();
    return () => {
      stopped = true;
      clearTimeout(retry);
      ws.close();
    };
  }, []);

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