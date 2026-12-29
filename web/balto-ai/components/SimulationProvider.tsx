"use client";

import { createContext, useContext, useEffect, useState, useSyncExternalStore } from "react";

export type BrainSnapshot = {
  active: string | null;
  trace: string[];
  last_trace: string[];
  focus: string | null;
  conversation_with: string | null;
  decision: { action: string; reason: string } | null;
  article?: { title: string; source: string; url: string } | null;
  last_article?: { title: string; source: string; url: string } | null;
  want?: string | null;
  wants?: Want[];
  world?: WorldSnapshot;
};

export type Want = {
  description: string;
  progress: number;
  target: number;
  status: "active" | "done" | "expired";
};

export type WorldSnapshot = {
  x: number;
  y: number;
  facing: "left" | "right";
  pose: string;
  speech: string | null;
  ball?: { x: number; y: number };
  steps?: [number, number][];
  celebrating?: boolean;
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

const OFFLINE: Simulation = { state: null, connected: false };

export const SimulationContext = createContext<Simulation>(OFFLINE);

const subscribe = () => () => {};

// Panelen in een Suspense-grens worden later gehydrateerd dan de eerste live data binnenkomt.
// Tot dan moeten ze hetzelfde tonen als de server.
export function useSimulation() {
  const simulation = useContext(SimulationContext);
  const hydrated = useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
  return hydrated ? simulation : OFFLINE;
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
