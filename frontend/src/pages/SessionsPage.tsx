import { useState } from "react";
import { RepAngleChart, RepScoreChart, ViolationBar } from "@/components/RepChart";
import { useSessionDetail, useSessions } from "@/hooks/useSessions";

function formatTs(t: number): string {
  return new Date(t * 1000).toLocaleString();
}

export function SessionsPage() {
  const { sessions, loading, error, refresh } = useSessions();
  const [selected, setSelected] = useState<string | null>(null);
  const { detail } = useSessionDetail(selected);

  return (
    <div className="max-w-7xl mx-auto p-4 space-y-4">
      <div className="bg-panel border border-border rounded overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-border">
          <h2 className="font-semibold">세션 목록</h2>
          <button
            onClick={refresh}
            className="text-xs px-3 py-1 bg-neutral-800 hover:bg-neutral-700 rounded"
          >
            새로고침
          </button>
        </div>
        {error && <div className="p-3 text-red-400 text-sm">{error}</div>}
        {loading && <div className="p-3 text-neutral-500 text-sm">불러오는 중…</div>}
        <table className="w-full text-sm">
          <thead className="bg-neutral-800 text-neutral-400">
            <tr>
              <th className="text-left px-4 py-2">시각</th>
              <th className="text-left px-4 py-2">운동</th>
              <th className="text-right px-4 py-2">Reps</th>
              <th className="text-right px-4 py-2">평균 점수</th>
              <th className="text-right px-4 py-2">평균 시간</th>
            </tr>
          </thead>
          <tbody>
            {sessions.map((s) => {
              const active = s.file === selected;
              return (
                <tr
                  key={s.file}
                  onClick={() => setSelected(s.file)}
                  className={`cursor-pointer border-t border-border ${active ? "bg-neutral-800" : "hover:bg-neutral-800/50"}`}
                >
                  <td className="px-4 py-2">{formatTs(s.started_at)}</td>
                  <td className="px-4 py-2">{s.exercise}</td>
                  <td className="px-4 py-2 text-right font-mono">{s.summary?.total_reps ?? 0}</td>
                  <td className="px-4 py-2 text-right font-mono">{s.summary?.avg_score ?? "-"}</td>
                  <td className="px-4 py-2 text-right font-mono">
                    {s.summary?.avg_duration_s != null ? `${s.summary.avg_duration_s}s` : "-"}
                  </td>
                </tr>
              );
            })}
            {sessions.length === 0 && !loading && (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-neutral-500">
                  저장된 세션이 없습니다
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {detail && (
        <div className="bg-panel border border-border rounded p-4 space-y-4">
          <div className="flex justify-between items-baseline">
            <h2 className="font-semibold text-lg">
              {detail.exercise} — {formatTs(detail.started_at)}
            </h2>
            <div className="text-sm text-neutral-400">
              {detail.summary && (
                <>
                  {detail.summary.total_reps} reps · 평균 {detail.summary.avg_score}점 · 평균{" "}
                  {detail.summary.avg_duration_s}s
                </>
              )}
            </div>
          </div>

          <div>
            <div className="text-xs text-neutral-500 mb-1">점수 추이</div>
            <RepScoreChart reps={detail.reps} />
          </div>

          <div>
            <div className="text-xs text-neutral-500 mb-1">각도 범위 (min/max)</div>
            <RepAngleChart reps={detail.reps} />
          </div>

          <div>
            <div className="text-xs text-neutral-500 mb-1">위반 빈도</div>
            <ViolationBar counts={detail.summary?.violation_counts ?? {}} />
          </div>
        </div>
      )}
    </div>
  );
}
