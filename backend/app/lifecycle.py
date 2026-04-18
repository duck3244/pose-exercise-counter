from __future__ import annotations

import threading
from pathlib import Path
from typing import Optional, Union

from backend.app.pipeline import BACKEND_ROOT, PROJECT_ROOT, ExercisePipeline


class PipelineManager:
    """
    단일 사용자 가정. 프로세스 전체에서 ExercisePipeline 인스턴스 하나를 관리.
    start/stop/switch 원자성을 보장하고, 외부에서는 지연 None 안전하게 접근.
    """

    def __init__(self) -> None:
        self._pipeline: Optional[ExercisePipeline] = None
        self._lock = threading.Lock()
        self._current_source: Optional[Union[str, int]] = None

    @property
    def pipeline(self) -> Optional[ExercisePipeline]:
        return self._pipeline

    def start(
        self,
        exercise: str,
        source: Union[str, int] = 0,
        calibration_s: float = 3.0,
    ) -> None:
        with self._lock:
            if self._pipeline is not None:
                raise RuntimeError("pipeline already running")
            ex_path = BACKEND_ROOT / "configs" / "exercises" / f"{exercise}.yaml"
            if not ex_path.exists():
                raise FileNotFoundError(f"Exercise config not found: {ex_path}")
            self._pipeline = ExercisePipeline(
                exercise=exercise,
                source=source,
                calibration_s=calibration_s,
            )
            self._pipeline.start()
            self._current_source = source

    def stop(self) -> Optional[Path]:
        with self._lock:
            if self._pipeline is None:
                return None
            p = self._pipeline
            self._pipeline = None
            self._current_source = None
        log_dir = PROJECT_ROOT / "logs"
        before = {f.name for f in log_dir.glob("session_*.json")} if log_dir.exists() else set()
        p.stop()
        if not log_dir.exists():
            return None
        new_files = [f for f in log_dir.glob("session_*.json") if f.name not in before]
        if not new_files:
            return None
        return max(new_files, key=lambda f: f.stat().st_mtime)

    def switch(self, exercise: str) -> int:
        with self._lock:
            if self._pipeline is None:
                raise RuntimeError("pipeline not running")
            self._pipeline.swap_exercise(exercise)
            return self._pipeline.counter.count

    def status(self) -> dict:
        with self._lock:
            if self._pipeline is None:
                return {"running": False, "exercise": None, "source": None}
            return {
                "running": True,
                "exercise": self._pipeline.counter.config.name,
                "source": str(self._current_source) if self._current_source is not None else None,
            }

    def snapshot(self) -> Optional[dict]:
        p = self._pipeline
        return p.snapshot_state() if p is not None else None

    def latest_jpeg(self) -> Optional[bytes]:
        p = self._pipeline
        return p.get_jpeg() if p is not None else None


manager = PipelineManager()
