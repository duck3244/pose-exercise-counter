from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
import yaml

from backend.core.counter.rep_counter import ExerciseConfig, RepCounter
from backend.core.counter.rules import evaluate_rules, parse_rules
from backend.core.counter.scorer import RepScore, ScoringConfig, score_rep
from backend.core.features.angles import compute_all, knee_angle
from backend.core.feedback.overlay import (
    draw_calibration,
    draw_panel,
    draw_rep_flash,
    draw_skeleton,
    draw_violations,
)
from backend.core.io.calibration import Calibrator
from backend.core.io.camera import VideoSource
from backend.core.io.preprocess import Letterbox, LetterboxConfig
from backend.core.io.session_log import SessionLog
from backend.core.pose.detector import PoseDetector
from backend.core.pose.lock_on import SubjectLockOn
from backend.core.pose.smoother import KeypointSmoother

BACKEND_ROOT = Path(__file__).resolve().parent.parent   # backend/
PROJECT_ROOT = BACKEND_ROOT.parent                       # project root
ROOT = BACKEND_ROOT                                      # configs/models lookup base


@dataclass
class PipelineState:
    exercise: str = "squat"
    count: int = 0
    state: str = "START"
    angle: float = float("nan")
    fps: float = 0.0
    last_score: Optional[RepScore] = None
    violations: list = field(default_factory=list)
    locked_track_id: Optional[int] = None
    calibrating: bool = False
    calibration_progress: float = 0.0


class ExercisePipeline:
    def __init__(
        self,
        exercise: str,
        source: int | str = 0,
        app_config_path: Path = ROOT / "configs" / "app.yaml",
        use_tracker: bool = True,
        calibration_s: float = 3.0,
        letterbox: bool = True,
    ):
        self.app_cfg = yaml.safe_load(app_config_path.read_text())
        ex_path = ROOT / "configs" / "exercises" / f"{exercise}.yaml"
        self.ex_cfg = yaml.safe_load(ex_path.read_text())

        self.detector = PoseDetector(
            weights=str(ROOT / self.app_cfg["model"]["weights"]),
            conf_threshold=self.app_cfg["model"]["conf_threshold"],
            iou_threshold=self.app_cfg["model"]["iou_threshold"],
            imgsz=self.app_cfg["model"]["imgsz"],
            device=self.app_cfg["model"].get("device", "auto"),
        )
        self.smoother = KeypointSmoother(
            min_cutoff=self.app_cfg["smoothing"]["min_cutoff"],
            beta=self.app_cfg["smoothing"]["beta"],
            d_cutoff=self.app_cfg["smoothing"]["d_cutoff"],
            conf_min=self.app_cfg["runtime"]["keypoint_conf_min"],
        )
        self.counter = RepCounter(
            config=ExerciseConfig(
                name=self.ex_cfg["name"],
                angle_key=self.ex_cfg["angle_key"],
                up_threshold=self.ex_cfg["up_threshold"],
                down_threshold=self.ex_cfg["down_threshold"],
                hysteresis=self.ex_cfg.get("hysteresis", 10.0),
                min_rep_duration_s=self.ex_cfg.get("min_rep_duration_s", 0.5),
            )
        )
        self.rules = parse_rules(self.ex_cfg.get("form_rules", []))
        s = self.ex_cfg.get("scoring", {})
        self.scoring = ScoringConfig(
            angle_target_min=float(s.get("angle_target_min", self.ex_cfg["down_threshold"])),
            angle_target_max=float(s.get("angle_target_max", self.ex_cfg["up_threshold"])),
            tempo_target_s=float(s.get("tempo_target_s", 2.0)),
            tempo_tolerance_s=float(s.get("tempo_tolerance_s", 0.8)),
        )
        self.lock_on = SubjectLockOn() if use_tracker else None
        self.letterbox = Letterbox(LetterboxConfig(
            target_width=self.app_cfg["camera"]["width"],
            target_height=self.app_cfg["camera"]["height"],
        )) if letterbox else None
        self.calibrator = Calibrator(duration_s=calibration_s) if calibration_s > 0 else None
        if self.calibrator is not None:
            self.calibrator.start()
        self.session = SessionLog(exercise=self.ex_cfg["name"], meta={"source": str(source)})

        self.source = source
        self.use_tracker = use_tracker
        self.conf_min = self.app_cfg["runtime"]["keypoint_conf_min"]

        self.state = PipelineState(exercise=self.ex_cfg["name"])
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._latest_jpeg: Optional[bytes] = None

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        self.session.close()
        if self.counter.count > 0:
            self.session.save(PROJECT_ROOT / "logs")

    def _run(self) -> None:
        cam = VideoSource(self.source, self.app_cfg["camera"]["width"], self.app_cfg["camera"]["height"])
        last_t = time.monotonic()
        fps_ema = 0.0
        flash_until = 0.0
        viol_until = 0.0
        latest_violations = []

        try:
            for frame in cam.frames():
                if self._stop.is_set():
                    break
                if self.letterbox is not None:
                    frame = self.letterbox.apply(frame)

                persons = self.detector.infer(frame, use_tracker=self.use_tracker)
                if self.lock_on is not None:
                    primary = self.lock_on.select(persons, frame.shape)
                else:
                    primary = PoseDetector.pick_primary(persons, frame.shape)

                angle_value = float("nan")
                angles: dict[str, float] = {}

                if primary is not None:
                    kps = self.smoother.smooth(primary.keypoints, primary.confidences)
                    angles = compute_all(kps, primary.confidences, conf_min=self.conf_min)
                    angle_value = angles.get(self.counter.config.angle_key, float("nan"))

                    if self.calibrator is not None and not self.calibrator.done:
                        self.calibrator.feed(kps, primary.confidences, knee_angle(kps, primary.confidences, self.conf_min))
                    else:
                        event = self.counter.update(angles)
                        if event is not None:
                            violations = evaluate_rules(self.rules, event, angles)
                            rep_score = score_rep(event, violations, self.scoring)
                            self.session.add_rep(event, rep_score, violations)
                            with self._lock:
                                self.state.last_score = rep_score
                            latest_violations = violations
                            viol_until = time.monotonic() + 3.0
                            flash_until = time.monotonic() + 0.6
                    draw_skeleton(frame, kps, primary.confidences, conf_min=self.conf_min)

                now = time.monotonic()
                dt = max(1e-6, now - last_t)
                last_t = now
                fps = 1.0 / dt
                fps_ema = fps if fps_ema == 0 else 0.9 * fps_ema + 0.1 * fps

                if self.calibrator is not None and not self.calibrator.done:
                    draw_calibration(frame, self.calibrator.progress)
                    if self.calibrator.done:
                        self.session.set_calibration(self.calibrator.result)
                else:
                    draw_panel(
                        frame,
                        exercise=self.counter.config.name,
                        count=self.counter.count,
                        state=self.counter.state,
                        angle=angle_value,
                        fps=fps_ema,
                        last_score=self.state.last_score,
                    )
                    if now < flash_until:
                        draw_rep_flash(frame, self.counter.count)
                    if now < viol_until and latest_violations:
                        draw_violations(frame, latest_violations)

                ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                if ok:
                    with self._lock:
                        self._latest_jpeg = buf.tobytes()
                        self.state.count = self.counter.count
                        self.state.state = self.counter.state
                        self.state.angle = angle_value
                        self.state.fps = fps_ema
                        self.state.violations = [
                            {"id": v.rule_id, "desc": v.description, "severity": v.severity}
                            for v in latest_violations
                        ] if now < viol_until else []
                        self.state.locked_track_id = self.lock_on.locked_id if self.lock_on else None
                        self.state.calibrating = self.calibrator is not None and not self.calibrator.done
                        self.state.calibration_progress = self.calibrator.progress if self.calibrator else 1.0
        finally:
            cam.release()

    def swap_exercise(self, exercise: str) -> None:
        """러닝 중 운동 전환. 모델/카메라/스무더 재사용, rep 카운트 0부터 시작."""
        ex_path = ROOT / "configs" / "exercises" / f"{exercise}.yaml"
        if not ex_path.exists():
            raise FileNotFoundError(f"Exercise config not found: {ex_path}")
        new_ex_cfg = yaml.safe_load(ex_path.read_text())

        with self._lock:
            if self.counter.count > 0:
                self.session.close()
                self.session.save(PROJECT_ROOT / "logs")

            self.ex_cfg = new_ex_cfg
            self.counter = RepCounter(
                config=ExerciseConfig(
                    name=new_ex_cfg["name"],
                    angle_key=new_ex_cfg["angle_key"],
                    up_threshold=new_ex_cfg["up_threshold"],
                    down_threshold=new_ex_cfg["down_threshold"],
                    hysteresis=new_ex_cfg.get("hysteresis", 10.0),
                    min_rep_duration_s=new_ex_cfg.get("min_rep_duration_s", 0.5),
                )
            )
            self.rules = parse_rules(new_ex_cfg.get("form_rules", []))
            s = new_ex_cfg.get("scoring", {})
            self.scoring = ScoringConfig(
                angle_target_min=float(s.get("angle_target_min", new_ex_cfg["down_threshold"])),
                angle_target_max=float(s.get("angle_target_max", new_ex_cfg["up_threshold"])),
                tempo_target_s=float(s.get("tempo_target_s", 2.0)),
                tempo_tolerance_s=float(s.get("tempo_tolerance_s", 0.8)),
            )
            self.session = SessionLog(exercise=new_ex_cfg["name"], meta={"source": str(self.source)})
            self.state.exercise = new_ex_cfg["name"]
            self.state.count = 0
            self.state.last_score = None
            self.state.violations = []

    def get_jpeg(self) -> Optional[bytes]:
        with self._lock:
            return self._latest_jpeg

    def snapshot_state(self) -> dict:
        with self._lock:
            s = self.state
            return {
                "exercise": s.exercise,
                "count": s.count,
                "state": s.state,
                "angle": None if s.angle != s.angle else round(s.angle, 2),
                "fps": round(s.fps, 1),
                "last_score": {
                    "total": s.last_score.total,
                    "angle": s.last_score.angle,
                    "tempo": s.last_score.tempo,
                    "rules": s.last_score.rules,
                } if s.last_score else None,
                "violations": s.violations,
                "locked_track_id": s.locked_track_id,
                "calibrating": s.calibrating,
                "calibration_progress": round(s.calibration_progress, 2),
            }
