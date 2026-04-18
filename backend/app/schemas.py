from __future__ import annotations

from typing import Literal, Optional, Union

from pydantic import BaseModel, Field


class RepScoreOut(BaseModel):
    total: float
    angle: float
    tempo: float
    rules: float


class ViolationOut(BaseModel):
    id: str
    desc: str
    severity: str


class LiveSnapshot(BaseModel):
    exercise: str
    count: int
    state: str
    angle: Optional[float] = None
    fps: float
    last_score: Optional[RepScoreOut] = None
    violations: list[ViolationOut] = Field(default_factory=list)
    locked_track_id: Optional[int] = None
    calibrating: bool = False
    calibration_progress: float = 0.0


class ExerciseInfo(BaseModel):
    name: str
    angle_key: str
    up_threshold: float
    down_threshold: float
    hysteresis: float
    min_rep_duration_s: float


class VideoInfo(BaseModel):
    file: str
    size_bytes: int
    modified_at: float


class ControlStartRequest(BaseModel):
    exercise: str
    source: Union[str, int] = 0
    calibration_s: float = 3.0


class ControlSwitchRequest(BaseModel):
    exercise: str


class ControlStatus(BaseModel):
    running: bool
    exercise: Optional[str] = None
    source: Optional[str] = None


class ControlStartResponse(BaseModel):
    running: bool
    exercise: str


class ControlStopResponse(BaseModel):
    running: bool
    saved_log: Optional[str] = None


class ControlSwitchResponse(BaseModel):
    exercise: str
    count: int


class RepRecordOut(BaseModel):
    rep_index: int
    duration_s: float
    min_angle: float
    max_angle: float
    score_total: float
    score_angle: float
    score_tempo: float
    score_rules: float
    violations: list[dict]
    timestamp: float


class SessionSummary(BaseModel):
    total_reps: int
    avg_score: Optional[float] = None
    avg_duration_s: Optional[float] = None
    violation_counts: dict[str, int] = Field(default_factory=dict)


class SessionListItem(BaseModel):
    file: str
    exercise: str
    started_at: float
    summary: Optional[SessionSummary] = None


class SessionDetail(BaseModel):
    exercise: str
    started_at: float
    ended_at: Optional[float] = None
    calibration: Optional[dict] = None
    meta: dict = Field(default_factory=dict)
    summary: Optional[SessionSummary] = None
    reps: list[RepRecordOut] = Field(default_factory=list)
