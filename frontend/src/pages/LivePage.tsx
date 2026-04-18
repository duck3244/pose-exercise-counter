import { CalibrationBar } from "@/components/CalibrationBar";
import { ControlBar } from "@/components/ControlBar";
import { StatsPanel } from "@/components/StatsPanel";
import { VideoStream } from "@/components/VideoStream";
import { ViolationList } from "@/components/ViolationList";
import { useApp } from "@/context/AppContext";

export function LivePage() {
  const { status, live, error } = useApp();

  return (
    <div className="max-w-7xl mx-auto p-4 space-y-4">
      <ControlBar />
      {error && <div className="bg-red-900/30 border border-red-500 text-red-200 text-sm p-3 rounded">{error}</div>}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 space-y-4">
          <VideoStream running={status.running} />
          <CalibrationBar live={live} />
        </div>
        <div className="space-y-4">
          <StatsPanel live={live} />
          <ViolationList violations={live?.violations ?? []} />
        </div>
      </div>
    </div>
  );
}
