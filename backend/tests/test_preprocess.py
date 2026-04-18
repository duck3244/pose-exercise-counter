import numpy as np

from backend.core.io.preprocess import Letterbox, LetterboxConfig, downscale_if_larger


def test_letterbox_portrait_to_landscape():
    frame = np.full((1920, 1080, 3), 100, dtype=np.uint8)
    lb = Letterbox(LetterboxConfig(target_width=1280, target_height=720))
    out = lb.apply(frame)
    assert out.shape == (720, 1280, 3)
    assert out[0, 0].tolist() == [0, 0, 0]
    assert out[360, 640].tolist() == [100, 100, 100]


def test_letterbox_noop_when_matching():
    frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    lb = Letterbox()
    out = lb.apply(frame)
    assert out is frame


def test_downscale_long_side():
    frame = np.zeros((2160, 3840, 3), dtype=np.uint8)
    out = downscale_if_larger(frame, 1280)
    assert max(out.shape[:2]) == 1280


def test_downscale_noop():
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    out = downscale_if_larger(frame, 1280)
    assert out is frame
