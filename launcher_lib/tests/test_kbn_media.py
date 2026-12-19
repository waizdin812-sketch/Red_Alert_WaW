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
    make_clip(tmp_path / 'idle_breath_rgb.mp4', 80)
    make_clip(tmp_path / 'idle_breath_mask.mp4', 255)
    frames = load_rgba_frames(tmp_path / 'idle_breath', budget_bytes=100_000)
    assert len(frames) == 24
    assert sum(f.nbytes for f in frames) <= 100_000
    assert frames[0].shape[2] == 4
    assert frames[0][:, :, 3].min() > 245
    assert media_fps(tmp_path / 'idle_breath') == pytest.approx(24)


def test_animation_uses_time_and_wraps_without_slow_motion():
    assert animation_frame(5000, 24, 240) == 120
    assert animation_frame(10000, 24, 240) == 0
    assert animation_frame(1500, 10, 100) == 15


def test_display_quality_does_not_depend_on_animation_length(tmp_path):
    base = tmp_path / 'idle_breath'
    make_clip(tmp_path / 'idle_breath_rgb.mp4', 80)
    make_clip(tmp_path / 'idle_breath_mask.mp4', 255)
    frames = load_rgba_frames(base, budget_bytes=1024, target_height=180)
    try:
        assert len(frames) == 24
        assert frames[0].shape == (180, 120, 4)
        assert np.array_equal(frames[0], frames[-1])
        assert frames.file._rolled  # Spill to disk rather than reducing detail.
    finally:
        frames.close()


def test_display_decode_never_upscales_source(tmp_path):
    make_clip(tmp_path / 'idle_breath_rgb.mp4', 80)
    make_clip(tmp_path / 'idle_breath_mask.mp4', 255)
    frames = load_rgba_frames(tmp_path / 'idle_breath', target_height=1200)
    try:
        assert frames[0].shape == (240, 160, 4)
    finally:
        frames.close()


def test_mismatched_videos_rejected(tmp_path):
    make_clip(tmp_path / 'idle_breath_rgb.mp4', 80, count=24)
    make_clip(tmp_path / 'idle_breath_mask.mp4', 255, count=12)
    with pytest.raises(ValueError):
        load_rgba_frames(tmp_path / 'idle_breath')


def test_seedance_clip_base_resolves_rgb_and_mask_suffixes(tmp_path):
    base = tmp_path / 'idle_breath'
    make_clip(tmp_path / 'idle_breath_rgb.mp4', 80, count=24)
    make_clip(tmp_path / 'idle_breath_mask.mp4', 255, count=24)
    frames = load_rgba_frames(base, budget_bytes=100_000)
    assert len(frames) == 24
    assert frames[0][:, :, 3].min() > 245
    assert media_fps(base) == pytest.approx(24)




def test_zero_weight_animation_is_never_selected():
    from launcher_lib.core.kbn_media import weighted_animation_key
    assert weighted_animation_key({'talk': {'weight': 0}}) is None
    for _ in range(100):
        assert weighted_animation_key({'talk': {'weight': 0}, 'idle': {'weight': 1}}) == 'idle'


def test_weighted_animation_key_uses_only_eligible_entries():
    from launcher_lib.core.kbn_media import weighted_animation_key
    class R:
        @staticmethod
        def choices(keys, weights, k):
            assert keys == ['a', 'c']
            assert weights == [2.0, 1.0]
            return ['c']
    assert weighted_animation_key({'a': {'weight': 2}, 'b': {'weight': 99, '_eligible': False}, 'c': {'weight': 1}}, R()) == 'c'
