import pytest


@pytest.fixture(autouse=True)
def fixed_test_baseline(monkeypatch):
    monkeypatch.setattr('WAWlauncher.SIDEBAR_BUTTON_BASE_HEIGHT', 50)

from WAWlauncher import (
    logical_size_for_physical_size,
    sidebar_button_font_size_for_scale,
    sidebar_button_font_pixel_size_for_dpr,
    sidebar_visual_sizes,
)


def test_physical_button_height_converts_to_qt_logical_pixels_once():
    assert logical_size_for_physical_size(50, 1) == 50
    assert logical_size_for_physical_size(50, 1.5) == 33
    assert logical_size_for_physical_size(50, 2) == 25
    assert logical_size_for_physical_size(50, None) == 50


@pytest.mark.parametrize('height,dpr,dpi', [
    (1600, 1.5, 96), (1080, 1, 96), (1600, 2, 96),
    (2160, 2.5, 96), (1080, 1.25, 120),
])
def test_visual_proportions(height, dpr, dpi):
    button, points = sidebar_visual_sizes(height / dpr, dpi)
    assert button * dpr / height == pytest.approx(75 / 1600, abs=0.5*dpr/height + 1e-12)
    assert points * dpi / 72 * dpr / height == pytest.approx(36 / 1600)


def test_logical_baseline_and_1080():
    assert sidebar_visual_sizes(1600 / 1.5, 96) == (50, 18)
    height, points = sidebar_visual_sizes(1080, 96)
    assert height == 51
    assert points == pytest.approx(18.225)


def test_sidebar_height_at_2560x1600_and_200_percent_is_not_resolution_scaled():
    # Qt exposes 2560 physical pixels as 1280 logical pixels at 200%, but the
    # calibrated 50px physical button height must still only be divided by DPR.
    assert logical_size_for_physical_size(50, 2.0) == 25


def test_sidebar_button_font_preserves_150_percent_apparent_size():
    assert sidebar_button_font_size_for_scale(100) == pytest.approx(27)
    assert sidebar_button_font_size_for_scale(125) == pytest.approx(21.6)
    assert sidebar_button_font_size_for_scale(150) == pytest.approx(18)
    assert sidebar_button_font_size_for_scale(175) == pytest.approx(108 / 7)
    assert sidebar_button_font_size_for_scale(200) == pytest.approx(13.5)


def test_sidebar_button_font_pixel_size_preserves_physical_target():
    assert sidebar_button_font_pixel_size_for_dpr(1) == 36
    assert sidebar_button_font_pixel_size_for_dpr(1.5) == 24
    assert sidebar_button_font_pixel_size_for_dpr(2) == 18


@pytest.mark.parametrize('invalid_scale', [None, 'invalid', 0, -100, float('nan'), float('inf')])
def test_sidebar_button_font_uses_baseline_for_invalid_scale(invalid_scale):
    assert sidebar_button_font_size_for_scale(invalid_scale) == pytest.approx(18)
