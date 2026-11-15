"""Regression: a departed human's reusable room slot must accept AI input."""
import ast
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest
from PyQt5.QtCore import QEvent, QObject, QSize, Qt, QTimer
from PyQt5.QtGui import QPixmap
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QComboBox, QLabel

SOURCE = Path(__file__).resolve().parents[1] / 'launcher_lib/ui/multiplayer_window.py'


def production_types():
    tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
    nodes = [n for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef))
             and n.name in ('SoundComboBox', '_ReadOnlyComboFilter', '_set_combo_readonly')]
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'MultiPlayerWindow')
    refresh = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == '_refresh_player_grid')
    refresh.decorator_list = []
    namespace = dict(QComboBox=QComboBox, QPixmap=QPixmap, QObject=QObject,
                     QEvent=QEvent, Qt=Qt, QSize=QSize, QTimer=QTimer,
                     _READONLY_COMBO_FILTER=None)
    exec(compile(ast.Module(body=nodes + [refresh], type_ignores=[]), str(SOURCE), 'exec'), namespace)
    return namespace


def make_window(ns):
    def combo(items):
        widget = ns['SoundComboBox']()
        widget.addItems(items)
        return widget
    row = dict(slot_combo=combo(['无', '士官：初出茅庐', '中等：久经沙场', '困难：冷酷凶残']),
               country_combo=combo(['随机', '测试国家']), color_combo=combo(['随机']),
               team=combo(['无', 'A']), position=combo(['随机', '1', '2']))
    row.update({key: QLabel() for key in ('name', 'country_label', 'color_label', 'status', 'cpu', 'ping')})
    row['ping'].set_ping = Mock()
    avatar = QPixmap(32, 32)
    avatar.fill(Qt.yellow)
    window = SimpleNamespace(_room_players={'guest': {'name': '中文Player', 'config': {}}},
        _current_room_maxplayers=2, _ai_slot_configs=[], _slot_assignments=['guest'],
        _slot_rows=[row], _my_player_id='host', _is_host=True, _my_ready=False,
        _room_game_status='waiting', _room_combo_style='', _room_country_combo_style='',
        _lobby_avatar_pixmap=lambda *args: avatar, _set_status_icon=Mock(),
        _recompute_uniques=Mock(), _refresh_observer_statuses=Mock(),
        _sync_player_area_height=Mock(), _sync_room_metric_timers=Mock())
    return window, row


def test_departed_human_slot_can_be_reused_for_ai_repeatedly():
    app = QApplication.instance() or QApplication([])
    ns = production_types()
    window, row = make_window(ns)
    refresh = ns['_refresh_player_grid']
    slot = row['slot_combo']
    for _ in range(3):
        window._room_players = {'guest': {'name': '中文Player', 'config': {}}}
        window._slot_assignments = ['guest']
        window._ai_slot_configs = []
        refresh(window)
        assert slot._room_avatar_mode
        QTest.keyClick(slot, Qt.Key_Down)
        assert slot.currentIndex() == 0  # Human row blocks interaction.
        window._room_players = {}
        window._slot_assignments = [None]
        refresh(window)
        assert not slot._room_avatar_mode
        assert slot._room_avatar_pixmap.isNull()
        assert slot.currentText() == '无'
        assert slot.isEnabled()
        QTest.keyClick(slot, Qt.Key_Down)
        assert slot.currentText() == '士官：初出茅庐'
        window._ai_slot_configs = [{'row_index': 0, 'slot': slot.currentText()}]
        refresh(window)
        assert row['country_combo'].isEnabled()
        assert row['team'].isEnabled()
        assert not slot._room_avatar_mode
    app.processEvents()


@pytest.mark.parametrize('host,status,maxplayers', [
    (False, 'waiting', 2), (True, 'playing', 2), (True, 'waiting', 0),
])
def test_released_slot_keeps_permissions_and_clears_avatar(host, status, maxplayers):
    app = QApplication.instance() or QApplication([])
    ns = production_types()
    window, row = make_window(ns)
    ns['_refresh_player_grid'](window)
    window._room_players = {}
    window._slot_assignments = [None]
    window._is_host = host
    window._room_game_status = status
    window._current_room_maxplayers = maxplayers
    ns['_refresh_player_grid'](window)
    slot = row['slot_combo']
    assert not slot._room_avatar_mode
    assert slot._room_avatar_pixmap.isNull()
    assert not slot.isEnabled()
    QTest.keyClick(slot, Qt.Key_Down)
    assert slot.currentIndex() == 0
    # Reusing the same controls for a new waiting host room restores input.
    window._is_host = True
    window._room_game_status = 'waiting'
    window._current_room_maxplayers = 2
    ns['_refresh_player_grid'](window)
    QTest.keyClick(slot, Qt.Key_Down)
    assert slot.currentIndex() == 1
    app.processEvents()
