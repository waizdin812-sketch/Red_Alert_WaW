import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from unittest.mock import Mock

import pytest
from PyQt5 import QtWidgets
from launcher_lib.ui.multiplayer_window import MultiPlayerWindow


@pytest.fixture(scope='module')
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.mark.parametrize('is_host,status,has_ai', [
    (False, 'waiting', False), (False, 'waiting', True),
    (True, 'waiting', False), (True, 'waiting', True),
    (True, 'playing', True),
])
def test_refresh_empty_and_ai_rows(app, is_host, status, has_ai):
    room = Mock()
    room._room_players = {}
    room._current_room_maxplayers = 1
    room._slot_assignments = [None]
    room._is_host = is_host
    room._room_game_status = status
    room._theme_metrics = None
    room._room_combo_style = ''
    room._room_country_combo_style = ''
    room._ai_slot_configs = ([dict(row_index=0, slot='AI', country='France',
                                    team='1', position='1')] if has_ai else [])
    row = {key: QtWidgets.QLabel() for key in
           ('name', 'country_label', 'color_label', 'status', 'cpu')}
    for key, items in (
            ('slot_combo', ['无', 'AI']), ('country_combo', ['随机', 'France']),
            ('color_combo', ['随机']), ('team', ['无', '1']),
            ('position', ['随机', '1'])):
        row[key] = QtWidgets.QComboBox()
        row[key].addItems(items)
    row['ping'] = Mock()
    room._slot_rows = [row]
    MultiPlayerWindow._refresh_player_grid(room)
    editable = is_host and status == 'waiting' and has_ai
    assert row['team'].isEnabled() == editable
    assert row['position'].isEnabled() == editable
    assert row['country_combo'].currentText() == ('France' if has_ai else '随机')
    assert row['team'].currentText() == ('1' if has_ai else '无')
    assert not row['team'].signalsBlocked()
    room._refresh_observer_statuses.assert_called_once()
