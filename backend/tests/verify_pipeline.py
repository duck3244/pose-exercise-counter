from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import yaml

from backend.core.counter.rep_counter import ExerciseConfig, RepCounter
from backend.core.counter.rules import evaluate_rules, parse_rules
from backend.core.counter.scorer import ScoringConfig, score_rep
from backend.core.features.angles import compute_all
from backend.core.io.camera import VideoSource
from backend.core.io.session_log import SessionLog
from backend.core.pose.detector import PoseDetector
from backend.core.pose.smoother import KeypointSmoother


def run(video: str, exercise: str = "squat", max_frames: int | None = None, save_log: bool = False) -> dict:
    app_cfg = yaml.safe_load((ROOT / "configs" / "app.yaml").read_text())
    ex_cfg = yaml.safe_load((ROOT / "configs" / "exercises" / f"{exercise}.yaml").read_text())

    detector = PoseDetector(weights=str(ROOT / app_cfg["model"]["weights"]))
    smoother = KeypointSmoother(
        min_cutoff=app_cfg["smoothing"]["min_cutoff"],
        beta=app_cfg["smoothing"]["beta"],
        d_cutoff=app_cfg["smoothing"]["d_cutoff"],
        conf_min=app_cfg["runtime"]["keypoint_conf_min"],
    )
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
    s_cfg = ex_cfg.get("scoring", {})
    scoring = ScoringConfig(
        angle_target_min=float(s_cfg.get("angle_target_min", ex_cfg["down_threshold"])),
        angle_target_max=float(s_cfg.get("angle_target_max", ex_cfg["up_threshold"])),
        tempo_target_s=float(s_cfg.get("tempo_target_s", 2.0)),
        tempo_tolerance_s=float(s_cfg.get("tempo_tolerance_s", 0.8)),
    )

    session = SessionLog(exercise=ex_cfg["name"])
    conf_min = app_cfg["runtime"]["keypoint_conf_min"]
    frames = detected = primary_found = 0
    angle_samples: list[float] = []
    t0 = time.monotonic()
    total_infer = 0.0

    with VideoSource(video) as cam:
        for frame in cam.frames():
            frames += 1
            ti = time.monotonic()
            persons = detector.infer(frame)
            total_infer += time.monotonic() - ti
            if persons:
                detected += 1
            primary = PoseDetector.pick_primary(persons, frame.shape)
            if primary is None:
                continue
            primary_found += 1
            kps = smoother.smooth(primary.keypoints, primary.confidences)
            angles = compute_all(kps, primary.confidences, conf_min=conf_min)
            a = angles.get(counter.config.angle_key, float("nan"))
            if not math.isnan(a):
                angle_samples.append(a)
            event = counter.update(angles)
            if event is not None:
                violations = evaluate_rules(rules, event, angles)
                sc = score_rep(event, violations, scoring)
                session.add_rep(event, sc, violations)
            if max_frames and frames >= max_frames:
                break

    session.close()
    total_s = time.monotonic() - t0
    log_path = None
    if save_log and counter.count > 0:
        log_path = str(session.save(ROOT / "logs"))

    return {
        "video": video,
        "exercise": exercise,
        "frames": frames,
        "detection_rate": round(detected / max(1, frames), 3),
        "primary_found": primary_found,
        "avg_infer_ms": round(1000.0 * total_infer / max(1, frames), 2),
        "pipeline_fps": round(frames / max(1e-6, total_s), 1),
        "angle_avg": round(sum(angle_samples) / max(1, len(angle_samples)), 2),
        "angle_min": round(min(angle_samples), 2) if angle_samples else None,
        "angle_max": round(max(angle_samples), 2) if angle_samples else None,
        "reps_counted": counter.count,
        "session_summary": session.summary(),
        "log_path": log_path,
        "reps": [
            {
                "i": r.rep_index,
                "score": r.score_total,
                "min_a": r.min_angle,
                "max_a": r.max_angle,
                "violations": [v["rule_id"] for v in r.violations],
            }
            for r in session.reps
        ],
    }


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--video", required=True)
    p.add_argument("--exercise", default="squat")
    p.add_argument("--max-frames", type=int, default=None)
    p.add_argument("--save-log", action="store_true")
    args = p.parse_args()
    import json

    print(json.dumps(run(args.video, args.exercise, args.max_frames, args.save_log), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
