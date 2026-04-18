from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from backend.core.counter.rules import Violation
from backend.core.counter.scorer import RepScore
from backend.core.counter.state_machine import RepEvent
from backend.core.io.calibration import CalibrationResult


@dataclass
class RepRecord:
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


@dataclass
class SessionLog:
    exercise: str
    started_at: float = field(default_factory=time.time)
    ended_at: Optional[float] = None
    calibration: Optional[dict] = None
    reps: list[RepRecord] = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    def set_calibration(self, cal: Optional[CalibrationResult]) -> None:
        self.calibration = asdict(cal) if cal is not None else None

    def add_rep(self, event: RepEvent, score: RepScore, violations: list[Violation]) -> None:
        self.reps.append(
            RepRecord(
                rep_index=event.rep_index,
                duration_s=round(event.duration_s, 3),
                min_angle=round(event.min_angle, 2),
                max_angle=round(event.max_angle, 2),
                score_total=score.total,
                score_angle=score.angle,
                score_tempo=score.tempo,
                score_rules=score.rules,
                violations=[asdict(v) for v in violations],
                timestamp=time.time(),
            )
        )

    def close(self) -> None:
        self.ended_at = time.time()

    def summary(self) -> dict:
        if not self.reps:
            return {"total_reps": 0, "avg_score": None}
        avg = sum(r.score_total for r in self.reps) / len(self.reps)
        return {
            "total_reps": len(self.reps),
            "avg_score": round(avg, 2),
            "avg_duration_s": round(sum(r.duration_s for r in self.reps) / len(self.reps), 2),
            "violation_counts": self._violation_counts(),
        }

    def _violation_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for r in self.reps:
            for v in r.violations:
                counts[v["rule_id"]] = counts.get(v["rule_id"], 0) + 1
        return counts

    def save(self, directory: str | Path) -> Path:
        d = Path(directory)
        d.mkdir(parents=True, exist_ok=True)
        ts = datetime.fromtimestamp(self.started_at).strftime("%Y%m%d_%H%M%S")
        path = d / f"session_{self.exercise}_{ts}.json"
        payload = {
            "exercise": self.exercise,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "calibration": self.calibration,
            "meta": self.meta,
            "summary": self.summary(),
            "reps": [asdict(r) for r in self.reps],
        }
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return path
