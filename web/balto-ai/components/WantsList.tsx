import type { Want } from "@/components/SimulationProvider";

const MAX_BLOCKS = 6;

export default function WantsList({ wants }: { wants?: Want[] }) {
  if (!wants?.length) {
    return <p className="text-sm text-soft">No wants yet. Balto makes plans when he wakes up.</p>;
  }

  return (
    <ul className="space-y-2">
      {wants.map((want) => {
        const done = want.status === "done";
        return (
          <li key={want.description} className="flex items-center gap-3">
            <span className={`flex-1 ${done ? "text-soft line-through" : ""}`}>{want.description}</span>
            {want.target <= MAX_BLOCKS ? (
              <span role="img" aria-label={`${want.progress} of ${want.target} done`} className="flex gap-1">
                {Array.from({ length: want.target }, (_, i) => (
                  <span key={i} className={`h-4 w-4 border-3 border-ink ${i < want.progress ? "bg-leaf" : "bg-white"}`} />
                ))}
              </span>
            ) : (
              <span className="text-sm font-semibold text-soft">
                {want.progress}/{want.target}
              </span>
            )}
          </li>
        );
      })}
    </ul>
  );
}
