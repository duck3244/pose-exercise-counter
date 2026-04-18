from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from backend.core.features.angles import COCO


@dataclass
class CalibrationResult:
    body_height_px: float
    shoulder_width_px: float
    hip_width_px: float
    standing_knee_angle: float
    samples: int


@dataclass
class Calibrator:
    duration_s: float = 5.0
    conf_min: float = 0.4
    _started_at: Optional[float] = None
    _heights: list[float] = field(default_factory=list)
    _shoulders: list[float] = field(default_factory=list)
    _hips: list[float] = field(default_factory=list)
    _knee_angles: list[float] = field(default_factory=list)
    _result: Optional[CalibrationResult] = None

    def start(self) -> None:
        self._started_at = time.monotonic()
        self._heights.clear()
        self._shoulders.clear()
        self._hips.clear()
        self._knee_angles.clear()
        self._result = None

    @property
    def elapsed(self) -> float:
        if self._started_at is None:
            return 0.0
        return time.monotonic() - self._started_at

    @property
    def progress(self) -> float:
        if self._started_at is None or self.duration_s <= 0:
            return 0.0
        return min(1.0, self.elapsed / self.duration_s)

    @property
    def done(self) -> bool:
        return self._result is not None

    @property
    def result(self) -> Optional[CalibrationResult]:
        return self._result

    def feed(self, kps: np.ndarray, confs: np.ndarray, knee_angle: float) -> None:
        if self._started_at is None or self._result is not None:
            return
        ok = all(
            confs[i] >= self.conf_min
            for i in (COCO.NOSE, COCO.L_SHOULDER, COCO.R_SHOULDER, COCO.L_HIP, COCO.R_HIP, COCO.L_ANKLE, COCO.R_ANKLE)
        )
        if ok:
            head_y = kps[COCO.NOSE, 1]
            foot_y = (kps[COCO.L_ANKLE, 1] + kps[COCO.R_ANKLE, 1]) / 2.0
            body_h = abs(foot_y - head_y)
            sw = float(np.linalg.norm(kps[COCO.L_SHOULDER] - kps[COCO.R_SHOULDER]))
            hw = float(np.linalg.norm(kps[COCO.L_HIP] - kps[COCO.R_HIP]))
            if body_h > 10 and sw > 5 and hw > 5:
                self._heights.append(float(body_h))
                self._shoulders.append(sw)
                self._hips.append(hw)
                if knee_angle == knee_angle:
                    self._knee_angles.append(knee_angle)
        if self.elapsed >= self.duration_s and len(self._heights) >= 10:
            self._finalize()

    def _finalize(self) -> None:
        self._result = CalibrationResult(
            body_height_px=float(np.median(self._heights)),
            shoulder_width_px=float(np.median(self._shoulders)),
            hip_width_px=float(np.median(self._hips)),
            standing_knee_angle=float(np.median(self._knee_angles)) if self._knee_angles else float("nan"),
            samples=len(self._heights),
        )
