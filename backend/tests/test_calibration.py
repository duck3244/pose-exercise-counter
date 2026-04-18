import time

import numpy as np

from backend.core.features.angles import COCO
from backend.core.io.calibration import Calibrator


def _standing_kps():
    kps = np.zeros((17, 2), dtype=np.float32)
    kps[COCO.NOSE] = [320, 80]
    kps[COCO.L_SHOULDER] = [290, 150]
    kps[COCO.R_SHOULDER] = [350, 150]
    kps[COCO.L_HIP] = [300, 300]
    kps[COCO.R_HIP] = [340, 300]
    kps[COCO.L_KNEE] = [300, 420]
    kps[COCO.R_KNEE] = [340, 420]
    kps[COCO.L_ANKLE] = [300, 540]
    kps[COCO.R_ANKLE] = [340, 540]
    confs = np.full(17, 0.9, dtype=np.float32)
    return kps, confs


def test_calibrator_collects_and_finalizes():
    cal = Calibrator(duration_s=0.2, conf_min=0.4)
    cal.start()
    kps, confs = _standing_kps()
    deadline = time.monotonic() + 0.4
    while time.monotonic() < deadline:
        cal.feed(kps, confs, knee_angle=175.0)
        time.sleep(0.01)
    assert cal.done
    r = cal.result
    assert r is not None
    assert r.body_height_px > 400
    assert r.samples >= 10
    assert abs(r.standing_knee_angle - 175.0) < 0.1


def test_ignores_low_confidence():
    cal = Calibrator(duration_s=0.1)
    cal.start()
    kps, _ = _standing_kps()
    low_confs = np.full(17, 0.1, dtype=np.float32)
    for _ in range(50):
        cal.feed(kps, low_confs, knee_angle=175.0)
    time.sleep(0.15)
    cal.feed(kps, low_confs, knee_angle=175.0)
    assert not cal.done
