"use client";

import { createContext, useContext, useEffect, useState } from "react";

export type BrainSnapshot = {
  active: string | null;
  trace: string[];
  last_trace: string[];
  focus: string | null;
  conversation_with: string | null;
  decision: { action: string; reason: string } | null;
  article?: { title: string; source: string; url: string } | null;
  world?: WorldSnapshot;
};

export type WorldSnapshot = {
  x: number;
  y: number;
  facing: "left" | "right";
  pose: string;
  speech: string | null;
  ball?: { x: number; y: number };
  steps?: [number, number][];
};

export type SimState = {
  tick: number;
  day: number;
  ticks_in_day?: number;
  stats: Record<string, number>; // waarden 0–100
  brain?: BrainSnapshot;
};

type Simulation = {
  state: SimState | null;
  connected: boolean;
};

export const SimulationContext = createContext<Simulation>({ state: null, connected: false });

export function useSimulation() {
  return useContext(SimulationContext);
}

function getWsUrl() {
  if (process.env.NEXT_PUBLIC_WS_URL) return process.env.NEXT_PUBLIC_WS_URL;
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.hostname}:8001/ws`;
}

export default function SimulationProvider({ children }: { children: React.ReactNode }) {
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

  return <SimulationContext.Provider value={{ state, connected }}>{children}</SimulationContext.Provider>;
}
