from __future__ import annotations

from typing import Optional

import numpy as np


class COCO:
    NOSE = 0
    L_EYE, R_EYE = 1, 2
    L_EAR, R_EAR = 3, 4
    L_SHOULDER, R_SHOULDER = 5, 6
    L_ELBOW, R_ELBOW = 7, 8
    L_WRIST, R_WRIST = 9, 10
    L_HIP, R_HIP = 11, 12
    L_KNEE, R_KNEE = 13, 14
    L_ANKLE, R_ANKLE = 15, 16


def angle_deg(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    ba = a - b
    bc = c - b
    na = np.linalg.norm(ba)
    nc = np.linalg.norm(bc)
    if na < 1e-6 or nc < 1e-6:
        return float("nan")
    cos_ = np.clip(np.dot(ba, bc) / (na * nc), -1.0, 1.0)
    return float(np.degrees(np.arccos(cos_)))


def _side_angle(kps: np.ndarray, confs: np.ndarray, a: int, b: int, c: int, conf_min: float) -> float:
    if min(confs[a], confs[b], confs[c]) < conf_min:
        return float("nan")
    return angle_deg(kps[a], kps[b], kps[c])


def knee_angle(kps: np.ndarray, confs: np.ndarray, conf_min: float = 0.3) -> float:
    left = _side_angle(kps, confs, COCO.L_HIP, COCO.L_KNEE, COCO.L_ANKLE, conf_min)
    right = _side_angle(kps, confs, COCO.R_HIP, COCO.R_KNEE, COCO.R_ANKLE, conf_min)
    return _avg(left, right)


def hip_angle(kps: np.ndarray, confs: np.ndarray, conf_min: float = 0.3) -> float:
    left = _side_angle(kps, confs, COCO.L_SHOULDER, COCO.L_HIP, COCO.L_KNEE, conf_min)
    right = _side_angle(kps, confs, COCO.R_SHOULDER, COCO.R_HIP, COCO.R_KNEE, conf_min)
    return _avg(left, right)


def elbow_angle(kps: np.ndarray, confs: np.ndarray, conf_min: float = 0.3) -> float:
    left = _side_angle(kps, confs, COCO.L_SHOULDER, COCO.L_ELBOW, COCO.L_WRIST, conf_min)
    right = _side_angle(kps, confs, COCO.R_SHOULDER, COCO.R_ELBOW, COCO.R_WRIST, conf_min)
    return _avg(left, right)


def torso_tilt_deg(kps: np.ndarray, confs: np.ndarray, conf_min: float = 0.3) -> float:
    if min(confs[COCO.L_SHOULDER], confs[COCO.R_SHOULDER], confs[COCO.L_HIP], confs[COCO.R_HIP]) < conf_min:
        return float("nan")
    shoulder = (kps[COCO.L_SHOULDER] + kps[COCO.R_SHOULDER]) / 2.0
    hip = (kps[COCO.L_HIP] + kps[COCO.R_HIP]) / 2.0
    v = shoulder - hip
    if np.linalg.norm(v) < 1e-6:
        return float("nan")
    vertical = np.array([0.0, -1.0])
    cos_ = np.clip(np.dot(v, vertical) / np.linalg.norm(v), -1.0, 1.0)
    return float(np.degrees(np.arccos(cos_)))


def _avg(a: float, b: float) -> float:
    va = not np.isnan(a)
    vb = not np.isnan(b)
    if va and vb:
        return (a + b) / 2.0
    if va:
        return a
    if vb:
        return b
    return float("nan")


def compute_all(kps: np.ndarray, confs: np.ndarray, conf_min: float = 0.3) -> dict[str, float]:
    return {
        "knee": knee_angle(kps, confs, conf_min),
        "hip": hip_angle(kps, confs, conf_min),
        "elbow": elbow_angle(kps, confs, conf_min),
        "torso_tilt": torso_tilt_deg(kps, confs, conf_min),
    }
