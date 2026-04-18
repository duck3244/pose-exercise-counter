from __future__ import annotations

import argparse
import logging
import time
from pathlib import Path

import cv2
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
from backend.core.feedback.tts import AsyncTTS
from backend.core.io.calibration import Calibrator
from backend.core.io.camera import VideoSource
from backend.core.io.session_log import SessionLog
from backend.core.pose.detector import PoseDetector
from backend.core.pose.smoother import KeypointSmoother

ROOT = Path(__file__).resolve().parent           # backend/
PROJECT_ROOT = ROOT.parent                        # project root

logger = logging.getLogger(__name__)


def load_yaml(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Pose Exercise Counter (v1.0)")
    p.add_argument("--exercise", default="squat")
    p.add_argument("--source", default=None)
    p.add_argument("--app-config", default=str(ROOT / "configs" / "app.yaml"))
    p.add_argument("--no-display", action="store_true")
    p.add_argument("--no-tts", action="store_true")
    p.add_argument("--no-calibration", action="store_true")
    p.add_argument("--calibration-s", type=float, default=3.0)
    p.add_argument("--session-dir", default=str(PROJECT_ROOT / "logs"))
    return p.parse_args()


def _resolve_source(cli: str | None, app_cfg: dict) -> int | str:
    raw = cli if cli is not None else app_cfg["camera"]["source"]
    if isinstance(raw, int):
        return raw
    s = str(raw)
    return int(s) if s.isdigit() else s


def _build_scoring_config(ex_cfg: dict) -> ScoringConfig:
    s = ex_cfg.get("scoring", {})
    return ScoringConfig(
        angle_target_min=float(s.get("angle_target_min", ex_cfg["down_threshold"])),
        angle_target_max=float(s.get("angle_target_max", ex_cfg["up_threshold"])),
        tempo_target_s=float(s.get("tempo_target_s", 2.0)),
        tempo_tolerance_s=float(s.get("tempo_tolerance_s", 0.8)),
        weight_angle=float(s.get("weight_angle", 0.4)),
        weight_tempo=float(s.get("weight_tempo", 0.3)),
        weight_rules=float(s.get("weight_rules", 0.3)),
    )


def main() -> int:
    args = parse_args()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    app_cfg = load_yaml(Path(args.app_config))
    ex_path = ROOT / "configs" / "exercises" / f"{args.exercise}.yaml"
    if not ex_path.exists():
        raise FileNotFoundError(f"Exercise config not found: {ex_path}")
    ex_cfg = load_yaml(ex_path)

    detector = PoseDetector(
        weights=str(ROOT / app_cfg["model"]["weights"]),
        conf_threshold=app_cfg["model"]["conf_threshold"],
        iou_threshold=app_cfg["model"]["iou_threshold"],
        imgsz=app_cfg["model"]["imgsz"],
        device=app_cfg["model"].get("device", "auto"),
    )
    smoother = KeypointSmoother(
        min_cutoff=app_cfg["smoothing"]["min_cutoff"],
        beta=app_cfg["smoothing"]["beta"],
        d_cutoff=app_cfg["smoothing"]["d_cutoff"],
        conf_min=app_cfg["runtime"]["keypoint_conf_min"],
    ) if app_cfg["smoothing"].get("enabled", True) else None

    counter = RepCounter(
        config=ExerciseConfig(
            name=ex_cfg["name"],
            angle_key=ex_cfg["angle_key"],
            up_threshold=ex_cfg["up_threshold"],
            down_threshold=ex_cfg["down_threshold"],
            hysteresis=ex_cfg.get("hysteresis", 10.0),
            min_rep_duration_s=ex_cfg.get("min_rep_duration_s", 0.5),
        )
    )
    rules = parse_rules(ex_cfg.get("form_rules", []))
    scoring = _build_scoring_config(ex_cfg)

    tts = None if args.no_tts else AsyncTTS(cooldown_s=2.0)
    if tts is not None:
        tts.start()

    calibrator: Calibrator | None = None
    if not args.no_calibration:
        calibrator = Calibrator(duration_s=args.calibration_s)
        calibrator.start()

    session = SessionLog(exercise=ex_cfg["name"], meta={"model": app_cfg["model"]["weights"]})
    conf_min = app_cfg["runtime"]["keypoint_conf_min"]

    flash_until = 0.0
    violation_show_until = 0.0
    latest_violations = []
    latest_score: RepScore | None = None
    last_t = time.monotonic()
    fps_ema = 0.0
    source = _resolve_source(args.source, app_cfg)

    try:
        with VideoSource(source, app_cfg["camera"]["width"], app_cfg["camera"]["height"]) as cam:
            for frame in cam.frames():
                persons = detector.infer(frame)
                primary = PoseDetector.pick_primary(persons, frame.shape)
                angle_value = float("nan")
                angles: dict[str, float] = {}

                if primary is not None:
                    kps = primary.keypoints
                    confs = primary.confidences
                    if smoother is not None:
                        kps = smoother.smooth(kps, confs)
                    angles = compute_all(kps, confs, conf_min=conf_min)
                    angle_value = angles.get(counter.config.angle_key, float("nan"))

                    if calibrator is not None and not calibrator.done:
                        calibrator.feed(kps, confs, knee_angle(kps, confs, conf_min))
                    else:
                        event = counter.update(angles)
                        if event is not None:
                            violations = evaluate_rules(rules, event, angles)
                            latest_score = score_rep(event, violations, scoring)
                            session.add_rep(event, latest_score, violations)
                            latest_violations = violations
                            violation_show_until = time.monotonic() + 3.0
                            flash_until = time.monotonic() + 0.6
                            if tts is not None and tts.available:
                                tts.say(f"{counter.count}", key="rep_count")
                                for v in violations:
                                    tts.say(v.description, key=f"viol_{v.rule_id}")
                    draw_skeleton(frame, kps, confs, conf_min=conf_min)

                now = time.monotonic()
                dt = max(1e-6, now - last_t)
                last_t = now
                fps = 1.0 / dt
                fps_ema = fps if fps_ema == 0 else 0.9 * fps_ema + 0.1 * fps

                if calibrator is not None and not calibrator.done:
                    draw_calibration(frame, calibrator.progress)
                    if calibrator.done:
                        session.set_calibration(calibrator.result)
                else:
                    draw_panel(
                        frame,
                        exercise=counter.config.name,
                        count=counter.count,
                        state=counter.state,
                        angle=angle_value,
                        fps=fps_ema,
                        last_score=latest_score,
                    )
                    if now < flash_until:
                        draw_rep_flash(frame, counter.count)
                    if now < violation_show_until and latest_violations:
                        draw_violations(frame, latest_violations)

                if not args.no_display:
                    cv2.imshow("Pose Exercise Counter", frame)
                    if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                        break
    finally:
        if tts is not None:
            tts.stop()
        if not args.no_display:
            cv2.destroyAllWindows()
        session.close()
        if counter.count > 0:
            out = session.save(args.session_dir)
            logger.info("Session log saved: %s", out)
        summary = session.summary()
        logger.info("Final: %s", summary)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
