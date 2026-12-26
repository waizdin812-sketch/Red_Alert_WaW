import ast
import os
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QApplication, QListWidget, QListWidgetItem


SOURCE = Path(__file__).resolve().parents[1] / 'ui/multiplayer_window.py'


def _refresh_method():
    tree = ast.parse(SOURCE.read_text(encoding='utf-8-sig'))
    cls = next(node for node in tree.body
               if isinstance(node, ast.ClassDef) and node.name == 'MultiPlayerWindow')
    method = next(node for node in cls.body
                  if isinstance(node, ast.FunctionDef)
                  and node.name == '_refresh_lobby_player_list')
    namespace = {'QColor': QColor, 'QListWidgetItem': QListWidgetItem, 'Qt': Qt}
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(SOURCE), 'exec'), namespace)
    return namespace[method.name]


def test_unchanged_lobby_roster_preserves_items_but_changed_roster_rebuilds():
    app = QApplication.instance() or QApplication([])
    refresh = _refresh_method()
    class CountingList(QListWidget):
        def __init__(self):
            super().__init__()
            self.clear_count = 0

        def clear(self):
            self.clear_count += 1
            super().clear()

    player_list = CountingList()
    window = SimpleNamespace(
        _lobby_player_list=player_list,
        player_name='Local Player',
        _lobby_players={'peer': {'name': 'Remote Player', 'last_seen': 1}},
        _game_lobby_discovery=object(),
    )

    refresh(window, None)
    assert player_list.count() == 2
    assert player_list.item(0).text() == 'Local Player'
    assert player_list.item(0).foreground().color() == QColor('#FFD400')
    assert player_list.item(1).text() == 'Remote Player'
    assert player_list.clear_count == 1

    window._lobby_players['peer']['last_seen'] = 2
    refresh(window, None)
    assert player_list.clear_count == 1

    window._lobby_players['peer']['name'] = 'Renamed Player'
    refresh(window, None)
    assert player_list.item(1).text() == 'Renamed Player'
    assert player_list.clear_count == 2


def _rooms_updated_method():
    tree = ast.parse(SOURCE.read_text(encoding='utf-8-sig'))
    cls = next(node for node in tree.body
               if isinstance(node, ast.ClassDef) and node.name == 'MultiPlayerWindow')
    method = next(node for node in cls.body
                  if isinstance(node, ast.FunctionDef)
                  and node.name == '_on_rooms_updated')
    namespace = {
        'Qt': Qt,
        'QColor': QColor,
        'QListWidgetItem': QListWidgetItem,
        'LOBBY_ROOM_ITEM_ID': '__lobby__',
        'logging': __import__('logging'),
    }
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(SOURCE), 'exec'), namespace)
    return namespace[method.name]


def test_unchanged_room_beacons_skip_rebuild_but_visible_change_rebuilds_and_restores_selection():
    app = QApplication.instance() or QApplication([])
    update_rooms = _rooms_updated_method()

    class CountingList(QListWidget):
        def __init__(self):
            super().__init__()
            self.clear_count = 0

        def clear(self):
            self.clear_count += 1
            super().clear()

    room_list = CountingList()
    room_list.addItem(QListWidgetItem('old'))
    status = __import__('PyQt5.QtWidgets', fromlist=['QLabel']).QLabel()
    player_list = CountingList()
    selected = []
    join_button = __import__('PyQt5.QtWidgets', fromlist=['QPushButton']).QPushButton()
    window = SimpleNamespace(
        _lobby_connected=True,
        _last_room_list_log_state=None,
        _available_rooms={},
        _room_list_widget=room_list,
        _lobby_player_list=player_list,
        _lobby_status=status,
        _btn_join_room=join_button,
        _lobby_avatar_icon=lambda name: __import__('PyQt5.QtGui', fromlist=['QIcon']).QIcon(),
        _on_lobby_room_selected=selected.append,
    )
    rooms = {
        '10.0.0.2': {
            'room_name': 'Test', 'host_name': 'Host', 'current_players': 1,
            'max_players': 8, 'ai_count': 0, 'game_status': 'waiting',
        },
    }

    update_rooms(window, rooms)
    room_list.setCurrentRow(1)
    assert room_list.item(1).data(Qt.UserRole) == '10.0.0.2'
    assert room_list.clear_count == 1

    # Beacon metadata changes do not replace the visible row or lose selection.
    rooms['10.0.0.2']['last_seen'] = 123
    update_rooms(window, rooms)
    assert room_list.clear_count == 1
    assert room_list.currentRow() == 1

    # A visible field change rebuilds the list while restoring the selected host.
    rooms['10.0.0.2']['room_name'] = 'Changed'
    update_rooms(window, rooms)
    assert room_list.clear_count == 2
    assert room_list.item(room_list.currentRow()).data(Qt.UserRole) == '10.0.0.2'
    assert room_list.item(1).text().startswith('Changed')
    assert selected[-1] == 1
    assert room_list.item(1).text() == 'Changed  空闲'
    info = rooms['10.0.0.2']
    info.update(mode_name='作战：困难', game_version='1.48_test')
    update_rooms(window, rooms)
    assert room_list.item(1).text() == 'Changed  作战：困难  空闲'
    assert room_list.item(1).data(Qt.UserRole + 3) == '1.48'
    info['mode_name'] = '作战：简单'
    update_rooms(window, rooms)
    assert room_list.item(1).text() == 'Changed  作战：简单  空闲'
    info['game_status'] = 'gaming'
    update_rooms(window, rooms)
    assert room_list.item(1).text() == 'Changed  作战：简单  进行中'
    assert room_list.currentRow() == 1
