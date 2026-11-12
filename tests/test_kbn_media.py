import cv2
import numpy as np
import pytest
from launcher_lib.core.kbn_media import load_rgba_frames, media_fps, animation_frame


def make_clip(path, value, fps=24, count=24):
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'mp4v'), fps, (160, 240))
    for _ in range(count):
        writer.write(np.full((240, 160, 3), value, np.uint8))
    writer.release()


def test_decode_preserves_alpha_and_limits_memory(tmp_path):
    make_clip(tmp_path / 'rgb.mp4', 80)
    make_clip(tmp_path / 'mask.mp4', 255)
    frames = load_rgba_frames(tmp_path, budget_bytes=100_000)
    assert len(frames) == 24
    assert sum(f.nbytes for f in frames) <= 100_000
    assert frames[0].shape[2] == 4
    assert frames[0][:, :, 3].min() > 245
    assert media_fps(tmp_path) == pytest.approx(24)


def test_animation_uses_time_and_wraps_without_slow_motion():
    assert animation_frame(5000, 24, 240) == 120
    assert animation_frame(10000, 24, 240) == 0
    assert animation_frame(1500, 10, 100) == 15


def test_mismatched_videos_rejected(tmp_path):
    make_clip(tmp_path / 'rgb.mp4', 80, count=24)
    make_clip(tmp_path / 'mask.mp4', 255, count=12)
    with pytest.raises(ValueError):
        load_rgba_frames(tmp_path)


