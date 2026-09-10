import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from types import SimpleNamespace

import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QImage
from PyQt5.QtWidgets import QApplication, QWidget

from launcher_lib.ui.connection_indicator import ConnectionIndicator


@pytest.fixture(scope='module')
def app():
    return QApplication.instance() or QApplication([])


@pytest.mark.parametrize('size', [(15, 15), (20, 20), (30, 30), (40, 25)])
@pytest.mark.parametrize('state,color', list(ConnectionIndicator.COLORS.items()))
def test_circle_pixels(app, size, state, color):
    light = ConnectionIndicator()
    light.setFixedSize(*size)
    light.set_state(state)
    image = QImage(light.size(), QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    light.render(image, flags=QWidget.DrawChildren)
    assert image.pixelColor(size[0] // 2, size[1] // 2) == QColor(color)
    assert image.pixelColor(0, 0).alpha() == 0
    pixels = [(x, y) for y in range(size[1]) for x in range(size[0])
              if image.pixelColor(x, y).alpha() > 128]
    width = max(x for x, y in pixels) - min(x for x, y in pixels) + 1
    height = max(y for x, y in pixels) - min(y for x, y in pixels) + 1
    assert abs(width - height) <= 1
    light.close()


def test_scaling_recovers_baseline(app):
    light = ConnectionIndicator()
    assert light.state == 'disconnected'
    for factor in (1, 1.5, 0.75, 1):
        metrics = SimpleNamespace(scaled_size=lambda n: round(n * factor))
        light.apply_visual_metrics(metrics)
        light.apply_visual_metrics(metrics)
        assert light.width() == light.height() == round(20 * factor)
    light.close()
