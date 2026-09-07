"""Check rendered proportions, including Qt's final device conversion."""
from dataclasses import FrozenInstanceError

import pytest

from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale


@pytest.mark.parametrize('height', [1080, 1440, 1600, 2160])
@pytest.mark.parametrize('dpr', [1, 1.25, 1.5, 2])
@pytest.mark.parametrize('dpi', [96, 120])
def test_screen_height_policy_preserves_rendered_proportions(height, dpr, dpi):
    metrics = ThemeMetrics.from_scale(VisualScale(height / dpr, dpi, dpr))
    assert metrics.scaled_size(50) * dpr / height == pytest.approx(
        75 / 1600, abs=0.5 * dpr / height + 1e-12)
    assert metrics.scaled_font(18) * dpi / 72 * dpr / height == pytest.approx(
        36 / 1600)


def test_metrics_always_start_from_design_values():
    metrics = ThemeMetrics.from_scale(VisualScale(1600 / 1.5))
    for _ in range(3):
        assert metrics.scaled_size(50) == 50
        assert metrics.scaled_font(18) == 18
        assert metrics.scaled_spacing(0) == 0
    with pytest.raises(FrozenInstanceError):
        metrics.scale = VisualScale(1080)


@pytest.mark.parametrize('invalid', [None, 'bad', 0, -1, float('nan'), float('inf')])
def test_unavailable_metrics_fall_back_to_design_baseline(invalid):
    scale = VisualScale(invalid, invalid, invalid)
    assert scale.scale_factor == 1
    assert scale.logical_dpi == 96
    assert scale.dpr == 1


def test_screen_snapshot_does_not_apply_dpr_twice():
    class Screen:
        def geometry(self):
            return self

        def width(self):
            return 1280

        def height(self):
            return 800

        def logicalDotsPerInchY(self):
            return 96

        def devicePixelRatio(self):
            return 2

    context = VisualScale.from_screen(Screen()).as_legacy_context()
    assert context['logical_height'] == 800
    assert context['scale_factor'] == 0.75
    assert context['screen_width'] == 1280
