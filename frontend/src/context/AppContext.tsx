import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api } from "@/api/client";
import type { ControlStatus, ExerciseInfo, LiveSnapshot, VideoInfo } from "@/api/types";
import { useLiveState } from "@/hooks/useLiveState";

interface AppContextValue {
  exercises: ExerciseInfo[];
  videos: VideoInfo[];
  refreshVideos: () => Promise<void>;
  status: ControlStatus;
  live: LiveSnapshot | null;
  refreshStatus: () => Promise<void>;
  start: (exercise: string, source?: string | number, calibrationS?: number) => Promise<void>;
  stop: () => Promise<string | null>;
  switchExercise: (exercise: string) => Promise<void>;
  error: string | null;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [exercises, setExercises] = useState<ExerciseInfo[]>([]);
  const [videos, setVideos] = useState<VideoInfo[]>([]);
  const [status, setStatus] = useState<ControlStatus>({ running: false, exercise: null, source: null });
  const [error, setError] = useState<string | null>(null);
  const live = useLiveState();

  const refreshStatus = useCallback(async () => {
    try {
      setStatus(await api.getStatus());
    } catch (e) {
      setError(String(e));
    }
  }, []);

  const refreshVideos = useCallback(async () => {
    try {
      setVideos(await api.listVideos());
    } catch (e) {
      setError(String(e));
    }
  }, []);

  useEffect(() => {
    api
      .getExercises()
      .then(setExercises)
      .catch((e) => setError(String(e)));
    refreshStatus();
    refreshVideos();
  }, [refreshStatus, refreshVideos]);

  const start = useCallback(
    async (exercise: string, source: string | number = 0, calibrationS = 3.0) => {
      setError(null);
      try {
        await api.start({ exercise, source, calibration_s: calibrationS });
        await refreshStatus();
      } catch (e) {
        setError(String(e));
        throw e;
      }
    },
    [refreshStatus],
  );

  const stop = useCallback(async () => {
    setError(null);
    try {
      const res = await api.stop();
      await refreshStatus();
      return res.saved_log;
    } catch (e) {
      setError(String(e));
      throw e;
    }
  }, [refreshStatus]);

  const switchExercise = useCallback(
    async (exercise: string) => {
      setError(null);
      try {
        await api.switch(exercise);
        await refreshStatus();
      } catch (e) {
        setError(String(e));
        throw e;
      }
    },
    [refreshStatus],
  );

  const value = useMemo<AppContextValue>(
    () => ({
      exercises,
      videos,
      refreshVideos,
      status,
      live,
      refreshStatus,
      start,
      stop,
      switchExercise,
      error,
    }),
    [exercises, videos, refreshVideos, status, live, refreshStatus, start, stop, switchExercise, error],
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used within AppProvider");
  return ctx;
}
