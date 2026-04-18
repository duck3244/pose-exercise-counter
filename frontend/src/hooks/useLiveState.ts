import { useEffect, useRef, useState } from "react";
import type { LiveSnapshot } from "@/api/types";

export function useLiveState(): LiveSnapshot | null {
  const [snap, setSnap] = useState<LiveSnapshot | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let closed = false;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;

    const connect = () => {
      const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
      const ws = new WebSocket(`${proto}//${window.location.host}/ws`);
      wsRef.current = ws;

      ws.onmessage = (ev) => {
        try {
          const data = JSON.parse(ev.data);
          if (data && typeof data.exercise === "string") {
            setSnap(data as LiveSnapshot);
          } else if (data && data.running === false) {
            setSnap(null);
          }
        } catch {
          /* ignore */
        }
      };

      ws.onclose = () => {
        if (closed) return;
        reconnectTimer = setTimeout(connect, 1000);
      };
    };

    connect();

    return () => {
      closed = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      wsRef.current?.close();
    };
  }, []);

  return snap;
}
