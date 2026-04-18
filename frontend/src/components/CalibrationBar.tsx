import type { LiveSnapshot } from "@/api/types";

export function CalibrationBar({ live }: { live: LiveSnapshot | null }) {
  if (!live?.calibrating) return null;
  const pct = Math.round(live.calibration_progress * 100);
  return (
    <div className="bg-panel border border-border rounded p-3">
      <div className="flex justify-between text-sm mb-2">
        <span className="text-neutral-400">캘리브레이션 중</span>
        <span className="font-mono">{pct}%</span>
      </div>
      <div className="h-2 bg-neutral-800 rounded overflow-hidden">
        <div className="h-full bg-accent transition-all" style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
