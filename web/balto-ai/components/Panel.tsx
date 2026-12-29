import type { ReactNode } from "react";

export default function Panel({ title, status, className = "", children }: { title: string; status?: ReactNode; className?: string; children: ReactNode }) {
  return (
    <section className={`pixel-frame flex min-w-0 flex-col bg-white px-5 pb-5 pt-4 leading-snug [--lift:8px] ${className}`}>
      <div className="mb-3.5 flex items-baseline justify-between gap-3">
        <h2 className="font-pixel text-[1.75rem] font-semibold leading-tight">{title}</h2>
        {status && <span className="text-sm font-semibold">{status}</span>}
      </div>
      {children}
    </section>
  );
}

export function PanelHeading({ children }: { children: ReactNode }) {
  return <h3 className="mb-2.5 mt-6 font-pixel text-xl font-semibold leading-tight first:mt-0">{children}</h3>;
}

export function Connection({ connected, children }: { connected: boolean; children: ReactNode }) {
  return <span className={connected ? "text-leaf-dark" : "text-berry"}>{connected ? children : "Offline"}</span>;
}

const CELLS = 10;

// value: 0-100
export function Meter({ label, value, color }: { label: string; value: number; color: string }) {
  const amount = Math.max(0, Math.min(100, Math.round(value)));
  const filled = Math.round((amount / 100) * CELLS);
  return (
    <div className="grid grid-cols-[6.5rem_1fr] items-center gap-x-3">
      <span className="truncate font-semibold" title={label}>
        {label}
      </span>
      <div role="meter" aria-label={label} aria-valuenow={amount} aria-valuemin={0} aria-valuemax={100} title={`${amount}`} className="flex gap-[3px]">
        {Array.from({ length: CELLS }, (_, i) => (
          <span key={i} className="h-4 flex-1 bg-empty" style={i < filled ? { backgroundColor: color } : undefined} />
        ))}
      </div>
    </div>
  );
}
