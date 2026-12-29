"use client";

import Panel, { Connection } from "@/components/Panel";
import { useSimulation } from "@/components/SimulationProvider";

type BrainNode = { id: string; label: string; x: number; y: number; ai?: boolean };

const NODES: BrainNode[] = [
  { id: "decision", label: "Decision", x: 115, y: 80, ai: true },
  { id: "attention", label: "Attention", x: 200, y: 60 },
  { id: "autopilot", label: "Autopilot", x: 289, y: 82 },
  { id: "writer", label: "Writer", x: 74, y: 138, ai: true },
  { id: "feelings", label: "Feelings", x: 200, y: 146 },
  { id: "interests", label: "Interests", x: 318, y: 132 },
  { id: "reader", label: "Reader", x: 262, y: 184, ai: true },
  { id: "knowledge", label: "Knowledge", x: 92, y: 206, ai: true },
  { id: "wants", label: "Wants", x: 326, y: 200, ai: true },
  { id: "memory", label: "Memory", x: 132, y: 258 },
  { id: "actions", label: "Actions", x: 200, y: 224 },
  { id: "people", label: "People", x: 278, y: 258, ai: true },
  { id: "town", label: "The town", x: 200, y: 346 },
];

const NODE_H = 26;
const BY_ID = new Map(NODES.map((node) => [node.id, node]));

const COLORS = {
  ink: "#1f2a44",
  active: "#ffc21a",
  lit: "#d6304a",
  idle: "#ffffff",
  ai: "#3d7be0",
};

// Ovaal met trapjes als omtrek
const SHELL = (() => {
  const step = 8;
  const [cx, cy, rx, ry] = [200, 165, 178, 142];
  const right: string[] = [];
  const left: string[] = [];
  for (let y = cy - ry + 2; y < cy + ry - 2; y += step) {
    const half = Math.round((rx * Math.sqrt(Math.max(0, 1 - ((y + step / 2 - cy) / ry) ** 2))) / step) * step;
    right.push(`${cx + half},${y} ${cx + half},${y + step}`);
    left.unshift(`${cx - half},${y + step} ${cx - half},${y}`);
  }
  return [...right, ...left].join(" ");
})();

function routeOf(trace: string[]) {
  return trace.filter((id, i) => BY_ID.has(id) && id !== trace[i - 1]);
}

function pointsOf(ids: string[]) {
  return ids.map((id) => `${BY_ID.get(id)!.x},${BY_ID.get(id)!.y}`).join(" ");
}

export default function BrainPanel() {
  const { state, connected } = useSimulation();
  const brain = state?.brain;
  const active = brain?.active ?? null;
  const route = routeOf(active ? brain?.trace ?? [] : brain?.last_trace ?? []);
  const reachedTown = route.includes("actions");
  const lit = new Set(reachedTown ? [...route, "town"] : route);
  const focus = brain?.focus?.split("\n")[0];
  const shownArticle = brain?.article ?? brain?.last_article;

  return (
    <Panel
      title="Brain"
      status={
        <Connection connected={connected}>
          {active ? `${BY_ID.get(active)?.label ?? active} is thinking…` : "Waiting for the next tick"}
        </Connection>
      }
    >
      <svg viewBox="0 20 400 344" className="mx-auto h-auto w-full max-w-md" role="img" aria-label="Balto's brain" shapeRendering="crispEdges">
        <polygon points={SHELL} fill="#eaf4f8" stroke={COLORS.ink} strokeWidth={4} />
        <line x1={200} y1={307} x2={200} y2={346 - NODE_H / 2} stroke={COLORS.ink} strokeWidth={4} />

        {route.length > 1 && (
          <polyline points={pointsOf(route)} fill="none" stroke={COLORS.active} strokeWidth={6} shapeRendering="auto" />
        )}
        {reachedTown && <polyline points={pointsOf(["actions", "town"])} fill="none" stroke={COLORS.active} strokeWidth={6} />}

        {NODES.map((node) => (
          <Node key={node.id} node={node} active={node.id === active} lit={lit.has(node.id)} />
        ))}
      </svg>

      <dl className="mt-2.5 grid grid-cols-[6rem_1fr] gap-x-3 gap-y-1">
        <dt className="font-bold">Focus</dt>
        <dd className="truncate">{focus ?? "None"}</dd>
        <dt className="font-bold">Decision</dt>
        <dd className="truncate">
          {brain?.decision ? `${brain.decision.action}, ${brain.decision.reason}` : "None"}
        </dd>
        <dt className="font-bold">Talking to</dt>
        <dd className="truncate">{brain?.conversation_with ?? "None"}</dd>
        <dt className="font-bold">Working on</dt>
        <dd className="truncate">{brain?.want ?? "None"}</dd>
        <dt className="font-bold">{brain?.article ? "Reading" : "Last read"}</dt>
        <dd className="truncate">
          {shownArticle ? (
            <a href={shownArticle.url} target="_blank" rel="noopener noreferrer" className="underline" title={shownArticle.title}>
              {shownArticle.title} ({shownArticle.source})
            </a>
          ) : (
            "None"
          )}
        </dd>
      </dl>

      <div className="mt-3.5 flex flex-wrap gap-x-4 gap-y-1.5 text-sm text-soft">
        <Legend color={COLORS.active} label="thinking now, route" />
        <Legend color={COLORS.lit} label="active this tick" />
        <Legend color={COLORS.ai} label="uses AI" />
      </div>
    </Panel>
  );
}

function Node({ node, active, lit }: { node: BrainNode; active: boolean; lit: boolean }) {
  const width = Math.round(node.label.length * 7.4 + 14);
  const x = node.x - width / 2;
  const y = node.y - NODE_H / 2;

  return (
    <g>
      {active && (
        <rect x={x - 6} y={y - 6} width={width + 12} height={NODE_H + 12} fill="none" stroke={COLORS.active} strokeWidth={4}>
          <animate attributeName="opacity" values="1;0;1" dur="1s" calcMode="discrete" repeatCount="indefinite" />
        </rect>
      )}
      <rect
        x={x}
        y={y}
        width={width}
        height={NODE_H}
        fill={active ? COLORS.active : lit ? COLORS.lit : COLORS.idle}
        stroke={COLORS.ink}
        strokeWidth={3}
      />
      {node.ai && <rect x={x + width - 7} y={y} width={7} height={7} fill={COLORS.ai} />}
      <text x={node.x} y={node.y + 5} textAnchor="middle" fill={lit && !active ? "#fff" : COLORS.ink} className="font-pixel text-[14px] font-medium">
        {node.label}
      </text>
    </g>
  );
}

function Legend({ color, label }: { color: string; label: string }) {
  return (
    <span className="flex items-center gap-1.5">
      <span className="inline-block h-3.5 w-3.5 border-2 border-ink" style={{ backgroundColor: color }} />
      {label}
    </span>
  );
}
