from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import cv2
import yaml

from backend.core.counter.rep_counter import ExerciseConfig, RepCounter
from backend.core.features.angles import compute_all
from backend.core.feedback.overlay import draw_panel, draw_skeleton
from backend.core.io.camera import VideoSource
from backend.core.pose.detector import PoseDetector
from backend.core.pose.smoother import KeypointSmoother


def main(video: str, out_path: str, frame_index: int = 100) -> None:
    app_cfg = yaml.safe_load((ROOT / "configs" / "app.yaml").read_text())
    ex_cfg = yaml.safe_load((ROOT / "configs" / "exercises" / "squat.yaml").read_text())

    detector = PoseDetector(weights=str(ROOT / app_cfg["model"]["weights"]))
    smoother = KeypointSmoother()
    counter = RepCounter(
        config=ExerciseConfig(
            name=ex_cfg["name"],
            angle_key=ex_cfg["angle_key"],
            up_threshold=ex_cfg["up_threshold"],
            down_threshold=ex_cfg["down_threshold"],
        )
    )

    target = None
    with VideoSource(video) as cam:
        for i, frame in enumerate(cam.frames()):
            persons = detector.infer(frame)
            primary = PoseDetector.pick_primary(persons, frame.shape)
            angle = float("nan")
            if primary is not None:
                kps = smoother.smooth(primary.keypoints, primary.confidences)
                angles = compute_all(kps, primary.confidences)
                counter.update(angles)
                angle = angles.get(counter.config.angle_key, float("nan"))
                draw_skeleton(frame, kps, primary.confidences)
            draw_panel(frame, counter.config.name, counter.count, counter.state, angle, 30.0)
            if i == frame_index:
                target = frame.copy()
                break

    if target is None:
        raise RuntimeError("Frame not reached")
    ok = cv2.imwrite(out_path, target)
    print(f"saved={ok} path={out_path} shape={target.shape}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 100)
