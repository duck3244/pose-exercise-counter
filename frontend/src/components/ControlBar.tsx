import { useState } from "react";
import { useApp } from "@/context/AppContext";

const WEBCAM_VALUE = "0";

export function ControlBar() {
  const { exercises, videos, refreshVideos, status, start, stop, switchExercise } = useApp();
  const [selected, setSelected] = useState<string>("squat");
  const [source, setSource] = useState<string>(WEBCAM_VALUE);
  const [busy, setBusy] = useState(false);

  const onPrimary = async () => {
    setBusy(true);
    try {
      if (status.running) {
        if (status.exercise !== selected) {
          await switchExercise(selected);
        } else {
          await stop();
        }
      } else {
        await start(selected, source);
      }
    } finally {
      setBusy(false);
    }
  };

  const onStop = async () => {
    setBusy(true);
    try {
      await stop();
    } finally {
      setBusy(false);
    }
  };

  const primaryLabel = !status.running
    ? "시작"
    : status.exercise !== selected
      ? `${selected}로 전환`
      : "정지";

  return (
    <div className="bg-panel border border-border rounded p-3 flex flex-wrap gap-3 items-center">
      <label className="text-sm text-neutral-400">운동</label>
      <select
        className="bg-neutral-800 border border-border rounded px-3 py-1.5 text-sm"
        value={selected}
        onChange={(e) => setSelected(e.target.value)}
      >
        {exercises.map((ex) => (
          <option key={ex.name} value={ex.name}>
            {ex.name}
          </option>
        ))}
      </select>

      <label className="text-sm text-neutral-400 ml-2">소스</label>
      <select
        className="bg-neutral-800 border border-border rounded px-3 py-1.5 text-sm disabled:opacity-50"
        value={source}
        onChange={(e) => setSource(e.target.value)}
        disabled={status.running}
      >
        <option value={WEBCAM_VALUE}>웹캠 (0)</option>
        {videos.map((v) => (
          <option key={v.file} value={`videos/${v.file}`}>
            📁 {v.file} ({(v.size_bytes / (1024 * 1024)).toFixed(1)}MB)
          </option>
        ))}
      </select>
      <button
        onClick={() => void refreshVideos()}
        disabled={status.running}
        className="text-xs px-2 py-1 bg-neutral-800 hover:bg-neutral-700 rounded disabled:opacity-50"
        title="videos/ 폴더 재스캔"
      >
        ↻
      </button>

      <button
        onClick={onPrimary}
        disabled={busy}
        className="px-4 py-1.5 bg-accent text-black font-semibold rounded text-sm disabled:opacity-50"
      >
        {primaryLabel}
      </button>
      {status.running && status.exercise !== selected && (
        <button
          onClick={onStop}
          disabled={busy}
          className="px-4 py-1.5 bg-red-500 text-white font-semibold rounded text-sm disabled:opacity-50"
        >
          정지
        </button>
      )}
      <div className="ml-auto text-xs text-neutral-500 font-mono">
        {status.running ? `● ${status.exercise} · ${status.source ?? "?"}` : "○ idle"}
      </div>
    </div>
  );
}
