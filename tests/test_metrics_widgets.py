import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtWidgets

from launcher_lib.ui.metrics_widgets import apply_control_metrics
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale


@pytest.fixture(scope='module')
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_fixed_control_can_grow_then_shrink_without_stale_maximum(app):
    button = QtWidgets.QPushButton('Start')
    button.setFixedSize(150, 45)
    for factor in (0.5, 1.5, 0.5):
        metrics = ThemeMetrics(VisualScale(1600 / 1.5 * factor))
        apply_control_metrics(button, metrics, base_height=45, min_width=150)
        assert button.maximumWidth() == 16777215
        assert button.minimumHeight() == round(45 * factor)
        assert button.maximumHeight() == round(45 * factor)


def test_explicit_style_factory_controls_rendered_font(app):
    button = QtWidgets.QPushButton('Start')
    button.setStyleSheet('QPushButton { font-size: 20pt; }')
    metrics = ThemeMetrics(VisualScale(1600 / 1.5 * 0.5))
    apply_control_metrics(
        button, metrics, base_font=10,
        style_factory=lambda m: 'QPushButton { font-size: %spt; }' % m.scaled_font(10))
    button.ensurePolished()
    assert button.font().pointSizeF() == pytest.approx(5)


def test_control_height_accounts_for_font_and_padding_after_refresh(app):
    button = QtWidgets.QPushButton('Start game')
    for base_font in (10, 28, 10):
        metrics = ThemeMetrics(VisualScale(800))
        apply_control_metrics(
            button, metrics, base_height=20, base_font=base_font,
            style_factory=lambda m: (
                'QPushButton { font-size: %spt; padding: 8px 16px; }'
                % m.scaled_font(base_font)))
        button.ensurePolished()
        assert button.height() >= button.minimumSizeHint().height()
        assert button.height() >= metrics.scaled_size(20)
