import pytest

from WAWlauncher import (
    logical_size_for_physical_size,
    sidebar_button_font_size_for_scale,
)


def test_physical_button_height_converts_to_qt_logical_pixels_once():
    assert logical_size_for_physical_size(50, 1) == 50
    assert logical_size_for_physical_size(50, 1.5) == 33
    assert logical_size_for_physical_size(50, 2) == 25
    assert logical_size_for_physical_size(50, None) == 50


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


@pytest.mark.parametrize('invalid_scale', [None, 'invalid', 0, -100, float('nan'), float('inf')])
def test_sidebar_button_font_uses_baseline_for_invalid_scale(invalid_scale):
    assert sidebar_button_font_size_for_scale(invalid_scale) == pytest.approx(18)
