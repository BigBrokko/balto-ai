import type { Want } from "@/components/SimulationProvider";

export default function WantsList({ wants }: { wants?: Want[] }) {
  if (!wants?.length) {
    return <p className="text-sm text-gray-500">No wants yet. Balto makes plans when he wakes up.</p>;
  }

  return (
    <ul className="space-y-2">
      {wants.map((want) => {
        const done = want.status === "done";
        return (
          <li key={want.description} className="text-sm">
            <div className="mb-1 flex items-center gap-2">
              <span>{done ? "✅" : "🎯"}</span>
              <span className={`flex-1 ${done ? "text-gray-500 line-through" : ""}`}>{want.description}</span>
              <span className="text-xs text-gray-500">
                {want.progress}/{want.target}
              </span>
            </div>
            <div className="h-2 overflow-hidden rounded border-2 border-black">
              <div
                className={`h-full transition-[width] duration-300 ${done ? "bg-amber-400" : "bg-sky-500"}`}
                style={{ width: `${Math.min(100, (want.progress / want.target) * 100)}%` }}
              />
            </div>
          </li>
        );
      })}
    </ul>
  );
}
