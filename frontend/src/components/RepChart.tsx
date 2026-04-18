import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { RepRecord } from "@/api/types";

export function RepScoreChart({ reps }: { reps: RepRecord[] }) {
  const data = reps.map((r) => ({
    rep: r.rep_index,
    total: r.score_total,
    angle: r.score_angle,
    tempo: r.score_tempo,
    rules: r.score_rules,
  }));
  return (
    <div className="h-64">
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 10, right: 20, bottom: 5, left: 0 }}>
          <CartesianGrid stroke="#333" strokeDasharray="3 3" />
          <XAxis dataKey="rep" stroke="#888" />
          <YAxis domain={[0, 100]} stroke="#888" />
          <Tooltip contentStyle={{ background: "#1a1a1a", border: "1px solid #333" }} />
          <Legend />
          <Line type="monotone" dataKey="total" stroke="#22c55e" strokeWidth={2} dot={false} />
          <Line type="monotone" dataKey="angle" stroke="#60a5fa" dot={false} />
          <Line type="monotone" dataKey="tempo" stroke="#fbbf24" dot={false} />
          <Line type="monotone" dataKey="rules" stroke="#f87171" dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function RepAngleChart({ reps }: { reps: RepRecord[] }) {
  const data = reps.map((r) => ({
    rep: r.rep_index,
    min: r.min_angle,
    max: r.max_angle,
    range: r.max_angle - r.min_angle,
  }));
  return (
    <div className="h-64">
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 10, right: 20, bottom: 5, left: 0 }}>
          <CartesianGrid stroke="#333" strokeDasharray="3 3" />
          <XAxis dataKey="rep" stroke="#888" />
          <YAxis stroke="#888" />
          <Tooltip contentStyle={{ background: "#1a1a1a", border: "1px solid #333" }} />
          <Legend />
          <Line type="monotone" dataKey="min" stroke="#f87171" dot={{ r: 3 }} />
          <Line type="monotone" dataKey="max" stroke="#60a5fa" dot={{ r: 3 }} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ViolationBar({ counts }: { counts: Record<string, number> }) {
  const data = Object.entries(counts).map(([id, n]) => ({ id, count: n }));
  if (data.length === 0) {
    return <div className="text-sm text-neutral-500 p-4">위반 사항 없음</div>;
  }
  return (
    <div className="h-48">
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 10, right: 20, bottom: 5, left: 0 }}>
          <CartesianGrid stroke="#333" strokeDasharray="3 3" />
          <XAxis dataKey="id" stroke="#888" />
          <YAxis stroke="#888" allowDecimals={false} />
          <Tooltip contentStyle={{ background: "#1a1a1a", border: "1px solid #333" }} />
          <Bar dataKey="count" fill="#fb923c" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
