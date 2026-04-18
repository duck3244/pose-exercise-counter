from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
from ultralytics import YOLO


@dataclass
class PoseResult:
    keypoints: np.ndarray
    confidences: np.ndarray
    bbox: Optional[np.ndarray]
    bbox_conf: float
    track_id: Optional[int] = None


class PoseDetector:
    def __init__(
        self,
        weights: str,
        conf_threshold: float = 0.5,
        iou_threshold: float = 0.5,
        imgsz: int = 640,
        device: str = "auto",
        tracker: str = "botsort.yaml",
    ):
        self.model = YOLO(weights)
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.imgsz = imgsz
        self.device = None if device == "auto" else device
        self.tracker = tracker

    def infer(self, frame: np.ndarray, use_tracker: bool = False) -> list[PoseResult]:
        if use_tracker:
            results = self.model.track(
                frame,
                conf=self.conf_threshold,
                iou=self.iou_threshold,
                imgsz=self.imgsz,
                device=self.device,
                tracker=self.tracker,
                persist=True,
                verbose=False,
            )
        else:
            results = self.model.predict(
                frame,
                conf=self.conf_threshold,
                iou=self.iou_threshold,
                imgsz=self.imgsz,
                device=self.device,
                verbose=False,
            )
        if not results:
            return []

        r = results[0]
        if r.keypoints is None or r.keypoints.xy is None or len(r.keypoints.xy) == 0:
            return []

        xy = r.keypoints.xy.cpu().numpy()
        conf = (
            r.keypoints.conf.cpu().numpy()
            if r.keypoints.conf is not None
            else np.ones(xy.shape[:2])
        )
        boxes = r.boxes
        bxyxy = boxes.xyxy.cpu().numpy() if boxes is not None else None
        bconf = boxes.conf.cpu().numpy() if boxes is not None else None
        ids = (
            boxes.id.cpu().numpy().astype(int)
            if boxes is not None and getattr(boxes, "id", None) is not None
            else None
        )

        out: list[PoseResult] = []
        for i in range(xy.shape[0]):
            out.append(
                PoseResult(
                    keypoints=xy[i],
                    confidences=conf[i],
                    bbox=bxyxy[i] if bxyxy is not None else None,
                    bbox_conf=float(bconf[i]) if bconf is not None else 0.0,
                    track_id=int(ids[i]) if ids is not None else None,
                )
            )
        return out

    @staticmethod
    def pick_primary(persons: list[PoseResult], frame_shape: tuple[int, int]) -> Optional[PoseResult]:
        if not persons:
            return None
        h, w = frame_shape[:2]
        cx, cy = w / 2.0, h / 2.0

        def score(p: PoseResult) -> float:
            if p.bbox is None:
                return 0.0
            x1, y1, x2, y2 = p.bbox
            area = max(1.0, (x2 - x1) * (y2 - y1))
            pcx, pcy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
            dist = ((pcx - cx) ** 2 + (pcy - cy) ** 2) ** 0.5
            return area / (1.0 + dist)

        return max(persons, key=score)
