import type {
  ControlStartRequest,
  ControlStartResponse,
  ControlStatus,
  ControlStopResponse,
  ControlSwitchResponse,
  ExerciseInfo,
  SessionDetail,
  SessionListItem,
  VideoInfo,
} from "./types";

async function http<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`${res.status} ${res.statusText}: ${body}`);
  }
  return (await res.json()) as T;
}

export const api = {
  getExercises: () => http<ExerciseInfo[]>("/api/exercises"),
  getStatus: () => http<ControlStatus>("/api/control/status"),
  start: (req: ControlStartRequest) =>
    http<ControlStartResponse>("/api/control/start", {
      method: "POST",
      body: JSON.stringify(req),
    }),
  stop: () => http<ControlStopResponse>("/api/control/stop", { method: "POST" }),
  switch: (exercise: string) =>
    http<ControlSwitchResponse>("/api/control/switch", {
      method: "POST",
      body: JSON.stringify({ exercise }),
    }),
  listSessions: () => http<SessionListItem[]>("/api/sessions"),
  getSession: (name: string) => http<SessionDetail>(`/api/sessions/${name}`),
  listVideos: () => http<VideoInfo[]>("/api/videos"),
};
