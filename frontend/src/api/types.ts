export interface RepScore {
  total: number;
  angle: number;
  tempo: number;
  rules: number;
}

export interface Violation {
  id: string;
  desc: string;
  severity: string;
}

export interface LiveSnapshot {
  exercise: string;
  count: number;
  state: string;
  angle: number | null;
  fps: number;
  last_score: RepScore | null;
  violations: Violation[];
  locked_track_id: number | null;
  calibrating: boolean;
  calibration_progress: number;
}

export interface ExerciseInfo {
  name: string;
  angle_key: string;
  up_threshold: number;
  down_threshold: number;
  hysteresis: number;
  min_rep_duration_s: number;
}

export interface VideoInfo {
  file: string;
  size_bytes: number;
  modified_at: number;
}

export interface ControlStatus {
  running: boolean;
  exercise: string | null;
  source: string | null;
}

export interface ControlStartRequest {
  exercise: string;
  source?: string | number;
  calibration_s?: number;
}

export interface ControlStartResponse {
  running: boolean;
  exercise: string;
}

export interface ControlStopResponse {
  running: boolean;
  saved_log: string | null;
}

export interface ControlSwitchResponse {
  exercise: string;
  count: number;
}

export interface RepRecord {
  rep_index: number;
  duration_s: number;
  min_angle: number;
  max_angle: number;
  score_total: number;
  score_angle: number;
  score_tempo: number;
  score_rules: number;
  violations: Array<Record<string, unknown>>;
  timestamp: number;
}

export interface SessionSummary {
  total_reps: number;
  avg_score: number | null;
  avg_duration_s: number | null;
  violation_counts: Record<string, number>;
}

export interface SessionListItem {
  file: string;
  exercise: string;
  started_at: number;
  summary: SessionSummary | null;
}

export interface SessionDetail {
  exercise: string;
  started_at: number;
  ended_at: number | null;
  calibration: Record<string, unknown> | null;
  meta: Record<string, unknown>;
  summary: SessionSummary | null;
  reps: RepRecord[];
}
