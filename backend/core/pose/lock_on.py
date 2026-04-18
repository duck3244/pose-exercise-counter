from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

from backend.core.pose.detector import PoseDetector, PoseResult


@dataclass
class SubjectLockOn:
    lost_timeout_s: float = 2.0
    _locked_id: Optional[int] = None
    _last_seen: float = 0.0

    def select(self, persons: list[PoseResult], frame_shape: tuple[int, int]) -> Optional[PoseResult]:
        if not persons:
            return None
        now = time.monotonic()

        if self._locked_id is not None:
            for p in persons:
                if p.track_id == self._locked_id:
                    self._last_seen = now
                    return p
            if now - self._last_seen > self.lost_timeout_s:
                self._locked_id = None
            else:
                return None

        primary = PoseDetector.pick_primary(persons, frame_shape)
        if primary is not None and primary.track_id is not None:
            self._locked_id = primary.track_id
            self._last_seen = now
        return primary

    @property
    def locked_id(self) -> Optional[int]:
        return self._locked_id

    def reset(self) -> None:
        self._locked_id = None
        self._last_seen = 0.0
