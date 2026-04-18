from __future__ import annotations

from typing import Optional

import cv2
import numpy as np

from backend.core.counter.rules import Violation
from backend.core.counter.scorer import RepScore

_SKELETON = [
    (5, 7), (7, 9), (6, 8), (8, 10),
    (5, 6), (5, 11), (6, 12), (11, 12),
    (11, 13), (13, 15), (12, 14), (14, 16),
    (0, 5), (0, 6),
]

_KP_COLOR = (0, 255, 255)
_LINE_COLOR = (0, 200, 0)
_TEXT_COLOR = (255, 255, 255)
_BG_COLOR = (0, 0, 0)
_WARN_COLOR = (0, 165, 255)


def draw_skeleton(frame: np.ndarray, kps: np.ndarray, confs: np.ndarray, conf_min: float = 0.3) -> None:
    for a, b in _SKELETON:
        if confs[a] < conf_min or confs[b] < conf_min:
            continue
        pa = tuple(kps[a].astype(int))
        pb = tuple(kps[b].astype(int))
        cv2.line(frame, pa, pb, _LINE_COLOR, 2, cv2.LINE_AA)
    for i in range(len(kps)):
        if confs[i] < conf_min:
            continue
        p = tuple(kps[i].astype(int))
        cv2.circle(frame, p, 3, _KP_COLOR, -1, cv2.LINE_AA)


def draw_panel(
    frame: np.ndarray,
    exercise: str,
    count: int,
    state: str,
    angle: float,
    fps: float,
    last_score: Optional[RepScore] = None,
) -> None:
    x0, y0 = 10, 10
    panel_w = 300
    panel_h = 180 if last_score is None else 230
    cv2.rectangle(frame, (x0, y0), (x0 + panel_w, y0 + panel_h), _BG_COLOR, -1)
    cv2.rectangle(frame, (x0, y0), (x0 + panel_w, y0 + panel_h), _LINE_COLOR, 2)

    lines = [
        f"Exercise: {exercise}",
        f"Reps: {count}",
        f"State: {state}",
        f"Angle: {angle:.1f}" if angle == angle else "Angle: --",
        f"FPS: {fps:.1f}",
    ]
    if last_score is not None:
        lines.append(
            f"Last: {last_score.total:.0f} (A:{last_score.angle:.0f} T:{last_score.tempo:.0f} R:{last_score.rules:.0f})"
        )
    for i, text in enumerate(lines):
        y = y0 + 28 + i * 26
        cv2.putText(frame, text, (x0 + 12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, _TEXT_COLOR, 1, cv2.LINE_AA)


def draw_rep_flash(frame: np.ndarray, count: int) -> None:
    h, w = frame.shape[:2]
    text = f"+{count}"
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_DUPLEX, 2.5, 3)
    cv2.putText(
        frame, text, ((w - tw) // 2, (h + th) // 2),
        cv2.FONT_HERSHEY_DUPLEX, 2.5, (0, 255, 0), 3, cv2.LINE_AA,
    )


def draw_violations(frame: np.ndarray, violations: list[Violation]) -> None:
    if not violations:
        return
    h, w = frame.shape[:2]
    y = h - 30 - (len(violations) - 1) * 34
    for v in violations:
        text = f"! {v.description}"
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
        cv2.rectangle(frame, (10, y - th - 10), (20 + tw, y + 8), _BG_COLOR, -1)
        cv2.putText(frame, text, (14, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, _WARN_COLOR, 2, cv2.LINE_AA)
        y += 34


def draw_calibration(frame: np.ndarray, progress: float) -> None:
    h, w = frame.shape[:2]
    msg = f"Calibrating... stand still ({progress * 100:.0f}%)"
    (tw, th), _ = cv2.getTextSize(msg, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
    x = (w - tw) // 2
    y = 50
    cv2.rectangle(frame, (x - 10, y - th - 10), (x + tw + 10, y + 10), _BG_COLOR, -1)
    cv2.putText(frame, msg, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2, cv2.LINE_AA)
    bar_w = 400
    bar_x = (w - bar_w) // 2
    bar_y = 70
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + 16), (60, 60, 60), -1)
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + int(bar_w * progress), bar_y + 16), (0, 255, 0), -1)
