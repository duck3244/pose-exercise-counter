import type { LiveSnapshot } from "@/api/types";

function Row({ label, value }: { label: string; value: string | number | null | undefined }) {
  return (
    <div className="flex justify-between py-1.5 border-b border-neutral-800 text-sm">
      <span className="text-neutral-400">{label}</span>
      <span className="font-mono text-neutral-100">{value ?? "-"}</span>
    </div>
  );
}

export function StatsPanel({ live }: { live: LiveSnapshot | null }) {
  const score = live?.last_score;
  return (
    <div className="bg-panel border border-border rounded p-4">
      <div className="text-center py-4">
        <div className="text-6xl font-bold text-accent font-mono">{live?.count ?? 0}</div>
        <div className="text-xs text-neutral-500 mt-1">REPS</div>
      </div>
      <Row label="Exercise" value={live?.exercise} />
      <Row label="State" value={live?.state} />
      <Row label="Angle" value={live?.angle != null ? `${live.angle.toFixed(1)}°` : "-"} />
      <Row label="FPS" value={live?.fps != null ? live.fps.toFixed(1) : "-"} />
      <Row label="Track ID" value={live?.locked_track_id} />
      {score && (
        <div className="mt-3 p-3 bg-neutral-800 rounded">
          <div className="text-center text-2xl font-bold text-yellow-400">
            {score.total.toFixed(0)}
          </div>
          <div className="flex justify-around text-xs text-neutral-400 mt-1">
            <span>각도 {score.angle.toFixed(0)}</span>
            <span>템포 {score.tempo.toFixed(0)}</span>
            <span>규칙 {score.rules.toFixed(0)}</span>
          </div>
        </div>
      )}
    </div>
  );
}
