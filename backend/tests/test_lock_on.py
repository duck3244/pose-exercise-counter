import time

import numpy as np

from backend.core.pose.detector import PoseResult
from backend.core.pose.lock_on import SubjectLockOn


def _person(tid: int, cx: float = 320, cy: float = 240, size: float = 200, conf: float = 0.9) -> PoseResult:
    bbox = np.array([cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2])
    return PoseResult(
        keypoints=np.zeros((17, 2)),
        confidences=np.full(17, conf),
        bbox=bbox,
        bbox_conf=conf,
        track_id=tid,
    )


def test_locks_on_first_primary():
    lo = SubjectLockOn()
    persons = [_person(1, cx=100, size=150), _person(2, cx=320, size=250)]
    picked = lo.select(persons, (480, 640))
    assert picked is not None
    assert picked.track_id == 2
    assert lo.locked_id == 2


def test_keeps_lock_when_subject_moves_off_center():
    lo = SubjectLockOn()
    lo.select([_person(1, cx=320, size=300), _person(2, cx=100, size=200)], (480, 640))
    assert lo.locked_id == 1
    picked = lo.select([_person(1, cx=100, size=300), _person(2, cx=320, size=250)], (480, 640))
    assert picked is not None
    assert picked.track_id == 1


def test_releases_lock_on_timeout():
    lo = SubjectLockOn(lost_timeout_s=0.15)
    lo.select([_person(1)], (480, 640))
    assert lo.locked_id == 1
    lo.select([_person(9)], (480, 640))
    assert lo.locked_id == 1
    time.sleep(0.2)
    picked = lo.select([_person(9, cx=320, size=250)], (480, 640))
    assert picked is not None
    assert picked.track_id == 9
    assert lo.locked_id == 9


def test_handles_empty_frame():
    lo = SubjectLockOn()
    lo.select([_person(3)], (480, 640))
    assert lo.locked_id == 3
    assert lo.select([], (480, 640)) is None
