from WAWlauncher import (
    logical_size_for_physical_size,
    sidebar_button_font_size_for_scale,
)


def test_physical_button_height_converts_to_qt_logical_pixels_once():
    assert logical_size_for_physical_size(50, 1) == 50
    assert logical_size_for_physical_size(50, 1.5) == 33
    assert logical_size_for_physical_size(50, 2) == 25
    assert logical_size_for_physical_size(50, None) == 50


def test_sidebar_button_font_matches_observed_scale_anchors():
    assert sidebar_button_font_size_for_scale(100) == 24
    assert sidebar_button_font_size_for_scale(125) == 18
    assert sidebar_button_font_size_for_scale(150) == 12
    assert sidebar_button_font_size_for_scale(175) == 12
    assert sidebar_button_font_size_for_scale(200) == 12


def test_sidebar_button_font_interpolates_and_has_safe_fallbacks():
    assert sidebar_button_font_size_for_scale(110) == 22
    assert sidebar_button_font_size_for_scale(None) == 12
    assert sidebar_button_font_size_for_scale(75) == 24
    assert sidebar_button_font_size_for_scale(400) == 12
