from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class LetterboxConfig:
    target_width: int = 1280
    target_height: int = 720
    pad_color: tuple[int, int, int] = (0, 0, 0)


@dataclass
class Letterbox:
    config: LetterboxConfig = None

    def __post_init__(self):
        if self.config is None:
            self.config = LetterboxConfig()

    def apply(self, frame: np.ndarray) -> np.ndarray:
        h, w = frame.shape[:2]
        tw, th = self.config.target_width, self.config.target_height
        if w == tw and h == th:
            return frame
        scale = min(tw / w, th / h)
        new_w = int(round(w * scale))
        new_h = int(round(h * scale))
        resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        out = np.full((th, tw, 3), self.config.pad_color, dtype=frame.dtype)
        x = (tw - new_w) // 2
        y = (th - new_h) // 2
        out[y:y + new_h, x:x + new_w] = resized
        return out


def downscale_if_larger(frame: np.ndarray, max_long_side: int) -> np.ndarray:
    h, w = frame.shape[:2]
    long_side = max(h, w)
    if long_side <= max_long_side:
        return frame
    scale = max_long_side / long_side
    new_w = int(round(w * scale))
    new_h = int(round(h * scale))
    return cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
