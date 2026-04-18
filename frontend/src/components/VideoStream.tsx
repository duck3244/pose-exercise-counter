export function VideoStream({ running }: { running: boolean }) {
  if (!running) {
    return (
      <div className="aspect-video w-full bg-black border border-border rounded flex items-center justify-center text-neutral-500">
        파이프라인이 실행 중이 아닙니다
      </div>
    );
  }
  return (
    <div className="aspect-video w-full bg-black border border-border rounded overflow-hidden">
      <img src="/stream" alt="live stream" className="w-full h-full object-contain" />
    </div>
  );
}
