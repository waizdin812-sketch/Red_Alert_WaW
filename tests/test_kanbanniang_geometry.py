"""Exercise character wheel/drag geometry independently of game resources."""
import ast
from pathlib import Path
from types import SimpleNamespace

import pytest
from PyQt5.QtCore import Qt, QPointF


def character(width=800, height=600):
    path = Path(__file__).resolve().parents[1] / 'launcher_lib/ui/kanbanniang_mixin.py'
    tree = ast.parse(path.read_text(encoding='utf-8-sig'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'KanbanniangMixin')
    namespace = {'Qt': Qt}
    for node in cls.body:
        if isinstance(node, ast.FunctionDef) and node.name in ('kanbanniang_wheel', 'kanbanniang_function'):
            exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), 'exec'), namespace)
    obj = SimpleNamespace(kbnx=100, kbny=200, kbn_width=200, kbn_height=400,
                          available_height=1440, available_width=2560, kbn_windowset=True,
                          kbn_bubble=SimpleNamespace(isVisibleBubble=lambda: False),
                          kbn_label=SimpleNamespace(setGeometry=lambda *args: None, move=lambda *args: None),
                          _get_container_size=lambda: (width, height))
    return obj, namespace


@pytest.mark.parametrize('delta', [120, -120])
def test_wheel_uses_window_bounds_and_preserves_feet(delta):
    obj, methods = character()
    methods['kanbanniang_wheel'](obj, SimpleNamespace(angleDelta=lambda: QPointF(0, delta)))
    assert obj.kbny + obj.kbn_height == 600
    assert obj.kbnx + obj.kbn_width <= 800
    assert obj.kbny >= 0


def test_repeated_zoom_fits_small_window_and_repairs_offscreen_position():
    obj, methods = character(180, 150)
    obj.kbny = 1040
    for _ in range(30):
        methods['kanbanniang_wheel'](obj, SimpleNamespace(angleDelta=lambda: QPointF(0, 120)))
        assert 0 <= obj.kbny <= 150 - obj.kbn_height
        assert 0 <= obj.kbnx <= 180 - obj.kbn_width


def test_middle_drag_recovers_invalid_position_and_moves_vertically():
    obj, methods = character()
    obj.kbny = 1040
    obj.mouse_start_type = Qt.MiddleButton
    obj.mouse_start_x = obj.mouse_start_y = 100
    def drag(x, y):
        methods['kanbanniang_function'](obj, SimpleNamespace(
            buttons=lambda: Qt.MiddleButton, windowPos=lambda: QPointF(x, y)))
    drag(100, 90)
    assert obj.kbny == 200
    drag(100, 70)
    assert obj.kbny == 180
