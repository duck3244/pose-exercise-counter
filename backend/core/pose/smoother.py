from __future__ import annotations

import math
import time
from typing import Optional

import numpy as np


def _alpha(cutoff: float, dt: float) -> float:
    tau = 1.0 / (2.0 * math.pi * cutoff)
    return 1.0 / (1.0 + tau / dt)


class _OneEuroScalar:
    def __init__(self, min_cutoff: float, beta: float, d_cutoff: float):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.x_prev: Optional[float] = None
        self.dx_prev: float = 0.0
        self.t_prev: Optional[float] = None

    def __call__(self, x: float, t: float) -> float:
        if self.t_prev is None or self.x_prev is None:
            self.t_prev = t
            self.x_prev = x
            return x
        dt = max(1e-6, t - self.t_prev)
        dx = (x - self.x_prev) / dt
        a_d = _alpha(self.d_cutoff, dt)
        dx_hat = a_d * dx + (1 - a_d) * self.dx_prev
        cutoff = self.min_cutoff + self.beta * abs(dx_hat)
        a = _alpha(cutoff, dt)
        x_hat = a * x + (1 - a) * self.x_prev
        self.x_prev = x_hat
        self.dx_prev = dx_hat
        self.t_prev = t
        return x_hat


class KeypointSmoother:
    def __init__(
        self,
        num_keypoints: int = 17,
        min_cutoff: float = 1.0,
        beta: float = 0.007,
        d_cutoff: float = 1.0,
        conf_min: float = 0.3,
    ):
        self.num_keypoints = num_keypoints
        self.conf_min = conf_min
        self._fx = [_OneEuroScalar(min_cutoff, beta, d_cutoff) for _ in range(num_keypoints)]
        self._fy = [_OneEuroScalar(min_cutoff, beta, d_cutoff) for _ in range(num_keypoints)]
        self._last: np.ndarray = np.zeros((num_keypoints, 2), dtype=np.float32)
        self._seen = np.zeros(num_keypoints, dtype=bool)

    def smooth(self, keypoints: np.ndarray, confidences: np.ndarray) -> np.ndarray:
        t = time.monotonic()
        out = np.zeros_like(keypoints, dtype=np.float32)
        for i in range(self.num_keypoints):
            if confidences[i] < self.conf_min:
                if self._seen[i]:
                    out[i] = self._last[i]
                else:
                    out[i] = keypoints[i]
                continue
            sx = self._fx[i](float(keypoints[i, 0]), t)
            sy = self._fy[i](float(keypoints[i, 1]), t)
            out[i, 0] = sx
            out[i, 1] = sy
            self._last[i, 0] = sx
            self._last[i, 1] = sy
            self._seen[i] = True
        return out
