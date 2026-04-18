from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from backend.core.counter.state_machine import ExerciseStateMachine, RepEvent


@dataclass
class ExerciseConfig:
    name: str
    angle_key: str
    up_threshold: float
    down_threshold: float
    hysteresis: float = 10.0
    min_rep_duration_s: float = 0.5


@dataclass
class RepCounter:
    config: ExerciseConfig
    sm: ExerciseStateMachine = field(init=False)
    history: list[RepEvent] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.sm = ExerciseStateMachine(
            up_threshold=self.config.up_threshold,
            down_threshold=self.config.down_threshold,
            hysteresis=self.config.hysteresis,
            min_rep_duration_s=self.config.min_rep_duration_s,
        )

    def update(self, angles: dict[str, float]) -> Optional[RepEvent]:
        angle = angles.get(self.config.angle_key, float("nan"))
        event = self.sm.update(angle)
        if event is not None:
            self.history.append(event)
        return event

    @property
    def count(self) -> int:
        return self.sm.reps

    @property
    def state(self) -> str:
        return self.sm.state

    def reset(self) -> None:
        self.sm.reset()
        self.history.clear()
