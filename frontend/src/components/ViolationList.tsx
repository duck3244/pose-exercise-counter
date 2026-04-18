import type { Violation } from "@/api/types";

export function ViolationList({ violations }: { violations: Violation[] }) {
  if (!violations?.length) return null;
  return (
    <div className="bg-panel border border-border rounded p-3">
      <div className="text-xs text-neutral-500 mb-2">FORM WARNINGS</div>
      <ul className="space-y-1">
        {violations.map((v) => (
          <li key={v.id} className="text-sm text-orange-400">
            ! {v.desc}
          </li>
        ))}
      </ul>
    </div>
  );
}
