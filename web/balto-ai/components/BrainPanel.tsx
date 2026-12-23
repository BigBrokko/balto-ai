"use client";

import { useSimulation } from "@/components/SimulationProvider";

type BrainNode = {
  id: string;
  label: string;
  x: number;
  y: number;
  ai?: boolean;
  planned?: boolean;
};

const NODES: BrainNode[] = [
  { id: "decision", label: "Decision", x: 115, y: 80, ai: true },
  { id: "attention", label: "Attention", x: 200, y: 64 },
  { id: "autopilot", label: "Autopilot", x: 285, y: 80, ai: false },
  { id: "writer", label: "Writer", x: 68, y: 138, ai: true },
  { id: "feelings", label: "Feelings", x: 200, y: 150 },
  { id: "interests", label: "Interests", x: 320, y: 132, ai: false },
  { id: "reader", label: "Reader", x: 262, y: 192, ai: true },
  { id: "knowledge", label: "Knowledge", x: 82, y: 210, ai: true },
  { id: "wants", label: "Wants", x: 330, y: 205, ai: true },
  { id: "memory", label: "Memory", x: 132, y: 258 },
  { id: "actions", label: "Actions", x: 200, y: 232 },
  { id: "people", label: "People", x: 278, y: 258, ai: true },
  { id: "town", label: "The Town", x: 200, y: 340 },
];

const RADIUS = 26;
const BY_ID = new Map(NODES.map((node) => [node.id, node]));

const COLORS = {
  active: "#f59e0b",
  lit: "#ef4444",
  idle: "#ffffff",
  path: "#facc15",
  planned: "#9ca3af",
};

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
    <section className="flex flex-col rounded-lg border-2 border-black p-4">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="font-bold">Brain</h2>
        <span className={`text-xs ${connected ? "text-green-600" : "text-red-600"}`}>
          {connected ? (active ? `● ${BY_ID.get(active)?.label ?? active} is thinking…` : "● waiting for the next tick") : "● offline"}
        </span>
      </div>

      <svg viewBox="0 0 400 375" className="mx-auto h-auto w-full max-w-md" role="img" aria-label="Balto's brain">
        <ellipse cx={200} cy={165} rx={175} ry={140} fill="#f9fafb" stroke="#000" strokeWidth={3} />
        <line x1={200} y1={305} x2={200} y2={340 - RADIUS} stroke="#000" strokeWidth={3} />

        {reachedTown && (
          <polyline points={pointsOf(["actions", "town"])} fill="none" stroke={COLORS.path} strokeWidth={5} strokeLinecap="round" />
        )}

        {route.length > 1 && (
          <polyline
            points={pointsOf(route)}
            fill="none"
            stroke={COLORS.path}
            strokeWidth={5}
            strokeLinecap="round"
            strokeLinejoin="round"
            opacity={0.9}
          />
        )}

        {NODES.map((node) => {
          const isActive = node.id === active;
          const isLit = lit.has(node.id);
          const fill = node.planned ? COLORS.idle : isActive ? COLORS.active : isLit ? COLORS.lit : COLORS.idle;
          const textColor = node.planned ? COLORS.planned : isActive || isLit ? "#fff" : "#000";
          const badge = node.planned ? "later" : node.ai === true ? "AI" : node.ai === false ? "no AI" : null;

          return (
            <g key={node.id}>
              {isActive && (
                <circle cx={node.x} cy={node.y} r={RADIUS} fill="none" stroke={COLORS.active} strokeWidth={3}>
                  <animate attributeName="r" values={`${RADIUS};${RADIUS + 9};${RADIUS}`} dur="1s" repeatCount="indefinite" />
                  <animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite" />
                </circle>
              )}
              <circle
                cx={node.x}
                cy={node.y}
                r={RADIUS}
                fill={fill}
                stroke={node.planned ? COLORS.planned : "#000"}
                strokeWidth={2.5}
                strokeDasharray={node.planned ? "4 3" : undefined}
              />
              <text
                x={node.x}
                y={badge ? node.y + 1 : node.y + 3}
                textAnchor="middle"
                fontSize={node.label.length > 8 ? 7 : 8}
                fontWeight={700}
                fill={textColor}
              >
                {node.label.toUpperCase()}
              </text>
              {badge && (
                <text x={node.x} y={node.y + 11} textAnchor="middle" fontSize={6.5} fill={textColor}>
                  {badge}
                </text>
              )}
            </g>
          );
        })}
      </svg>

      <dl className="mt-2 grid grid-cols-[6rem_1fr] gap-x-3 gap-y-1 text-sm">
        <dt className="font-semibold">Focus</dt>
        <dd className="truncate">{focus ?? "—"}</dd>
        <dt className="font-semibold">Decision</dt>
        <dd className="truncate">
          {brain?.decision ? `${brain.decision.action} · ${brain.decision.reason}` : "—"}
        </dd>
        <dt className="font-semibold">Talking to</dt>
        <dd className="truncate">{brain?.conversation_with ?? "—"}</dd>
        <dt className="font-semibold">Working on</dt>
        <dd className="truncate">{brain?.want ?? "—"}</dd>
        <dt className="font-semibold">{brain?.article ? "Reading" : "Last read"}</dt>
        <dd className="truncate">
          {shownArticle ? (
            <a href={shownArticle.url} target="_blank" rel="noopener noreferrer" className="underline" title={shownArticle.title}>
              {shownArticle.title} ({shownArticle.source})
            </a>
          ) : (
            "—"
          )}
        </dd>
      </dl>

      <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-gray-600">
        <Legend color={COLORS.active} label="thinking now" />
        <Legend color={COLORS.lit} label="active this tick" />
        <Legend color={COLORS.path} label="route of the tick" />
      </div>
    </section>
  );
}

function Legend({ color, label, dashed }: { color: string; label: string; dashed?: boolean }) {
  return (
    <span className="flex items-center gap-1.5">
      <span
        className={`inline-block h-3 w-3 rounded-full border-2 ${dashed ? "border-dashed border-gray-400" : "border-black"}`}
        style={{ backgroundColor: color }}
      />
      {label}
    </span>
  );
}
