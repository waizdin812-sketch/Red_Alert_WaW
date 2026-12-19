import os
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtCore, QtWidgets
from launcher_lib.ui.metrics_widgets import append_metric_stylesheet
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale
from test_multiplayer_paths import method


@pytest.mark.parametrize('width,factor', [(420, 1), (190, 1.5), (130, 2), (420, 0.75)])
def test_hint_reflows_after_scaling_and_theme_changes(width, factor):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    preview = QtWidgets.QLabel()
    preview.resize(width, 250)
    room = SimpleNamespace(_room_map_preview_label=preview, _room_build_steps=object())
    source = Path('launcher_lib/ui/multiplayer_window.py').read_text(encoding='utf-8')
    start = source.index('        self._room_preview_hint_label = QLabel(')
    end = source.index('        preview_layout.addWidget(room_preview_container)', start)
    block = '\n'.join(line[8:] for line in source[start:end].splitlines())
    exec(block, dict(self=room, QLabel=QtWidgets.QLabel, QVBoxLayout=QtWidgets.QVBoxLayout,
                     QSizePolicy=QtWidgets.QSizePolicy, Qt=QtCore.Qt))
    hint = room._room_preview_hint_label
    apply = method('apply_visual_metrics', append_metric_stylesheet=append_metric_stylesheet)
    preview.show()
    for scale in (factor, 1, factor):
        metrics = ThemeMetrics(VisualScale(1600 / 1.5 * scale))
        apply(room, metrics)
        apply(room, metrics)
        app.processEvents()
        preview.layout().activate()
        assert hint.geometry().right() < preview.width()
        assert hint.height() >= hint.heightForWidth(hint.width())
        assert hint.styleSheet().count('/* room-preview-hint-metrics */') == 1
        assert hint.testAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
    hint.setStyleSheet('color: white; font-size: 20pt; padding: 4px;')
    app.processEvents()
    preview.layout().activate()
    assert hint.height() >= hint.heightForWidth(hint.width())
    preview.close()
