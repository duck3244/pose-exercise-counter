from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional

STATE_START = "START"
STATE_MIDDLE = "MIDDLE"
STATE_END = "END"


@dataclass
class RepEvent:
    rep_index: int
    duration_s: float
    min_angle: float
    max_angle: float
    reached_end: bool = True


@dataclass
class ExerciseStateMachine:
    up_threshold: float
    down_threshold: float
    hysteresis: float = 10.0
    min_rep_duration_s: float = 0.5
    require_end_phase: bool = True

    state: str = STATE_START
    reps: int = 0
    _cycle_min: float = field(default=float("inf"))
    _cycle_max: float = field(default=float("-inf"))
    _start_entered_at: Optional[float] = None
    _end_entered_at: Optional[float] = None
    _passed_middle: bool = False

    def update(self, angle: float) -> Optional[RepEvent]:
        if angle != angle:
            return None

        self._cycle_min = min(self._cycle_min, angle)
        self._cycle_max = max(self._cycle_max, angle)
        now = time.monotonic()

        mid_hi = self.up_threshold - self.hysteresis
        mid_lo = self.down_threshold + self.hysteresis

        if self.state == STATE_START:
            if self._start_entered_at is None:
                self._start_entered_at = now
            if angle < mid_hi:
                self.state = STATE_MIDDLE
            return None

        if self.state == STATE_MIDDLE:
            if angle < self.down_threshold - self.hysteresis / 2.0:
                self.state = STATE_END
                self._end_entered_at = now
                self._passed_middle = True
                return None
            if angle > self.up_threshold + self.hysteresis / 2.0:
                if self._passed_middle:
                    return self._complete_rep(now)
                self._abort_cycle(now)
            return None

        if self.state == STATE_END:
            if angle > self.up_threshold + self.hysteresis / 2.0:
                return self._complete_rep(now)
            if angle > mid_lo:
                self.state = STATE_MIDDLE
            return None

        return None

    def _complete_rep(self, now: float) -> Optional[RepEvent]:
        start_t = self._start_entered_at or self._end_entered_at or now
        dur = now - start_t
        valid_motion = self._passed_middle and (not self.require_end_phase or self._end_entered_at is not None)
        if dur < self.min_rep_duration_s or not valid_motion:
            self._reset_cycle(now)
            return None
        self.reps += 1
        event = RepEvent(
            rep_index=self.reps,
            duration_s=dur,
            min_angle=self._cycle_min,
            max_angle=self._cycle_max,
            reached_end=self._passed_middle,
        )
        self._reset_cycle(now)
        return event

    def _abort_cycle(self, now: float) -> None:
        self._reset_cycle(now)

    def _reset_cycle(self, now: Optional[float] = None) -> None:
        self._cycle_min = float("inf")
        self._cycle_max = float("-inf")
        self._end_entered_at = None
        self._passed_middle = False
        self._start_entered_at = now
        self.state = STATE_START

    def reset(self) -> None:
        self.state = STATE_START
        self.reps = 0
        self._reset_cycle(None)
