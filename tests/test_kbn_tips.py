import ast
import os
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest
from PyQt5 import QtWidgets
from launcher_lib.ui.dialog import BubbleWidget
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale


@pytest.mark.parametrize('method,args', [('_show_bubble', ()), ('_show_kbn_tip', ('tip',))])
@pytest.mark.parametrize('enabled', [0, 1])
def test_tips_switch_controls_every_display_entry(method, args, enabled):
    tree = ast.parse(Path('launcher_lib/ui/kanbanniang_mixin.py').read_text(encoding='utf-8-sig'))
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == method)
    namespace = {}
    exec(compile(ast.Module(body=[node], type_ignores=[]), '<tips>', 'exec'), namespace)
    shown = []
    owner = SimpleNamespace(tips_show=enabled, kbn_show=1, kbn_txt_data=['tip'],
        kbn_label=SimpleNamespace(isVisible=lambda: True),
        kanbanniang_get_one_sentence=lambda: None,
        _get_container_size=lambda: (800, 600),
        kbnx=0, kbny=0, kbn_width=100, kbn_height=200,
        kbn_bubble=SimpleNamespace(setText=lambda text: None, showBubble=lambda *args: shown.append(args)),
        timer=SimpleNamespace(start=lambda: None))
    namespace[method](owner, *args)
    assert len(shown) == enabled


def test_bubble_fits_small_container_with_large_text(monkeypatch):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    parent = QtWidgets.QWidget()
    parent.resize(480, 320)
    bubble = BubbleWidget(parent)
    monkeypatch.setattr(bubble, '_refresh_visual_metrics', lambda: None)
    bubble.apply_visual_metrics(ThemeMetrics(VisualScale(2160)))
    bubble.setText('<p>' + 'long tip text ' * 180 + '</p>')
    bubble.showBubble(400, 200, 60, 100, 480, 320)
    assert bubble.width() <= 480
    assert bubble.height() <= 320
    assert bubble.x() + bubble.width() <= 480
    assert bubble.y() + bubble.height() <= 320
    parent.show()
    parent.resize(320, 240)
    app.processEvents()
    assert bubble.width() <= 320
    assert bubble.height() <= 240
    assert bubble.x() + bubble.width() <= 320
    assert bubble.y() + bubble.height() <= 240
    bubble.closeBubble()
    parent.close()
