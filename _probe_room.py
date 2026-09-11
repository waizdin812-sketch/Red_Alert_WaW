# -*- coding: utf-8 -*-
"""Geometry probe for the room page in offscreen mode."""
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtWidgets, QtGui

from launcher_lib.core import config as launcher_config
from launcher_lib.core.config import PathConfig
from launcher_lib.ui import multiplayer_window as mp_mod
from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale


def install_font(app):
    """Load a real CJK font so offscreen geometry matches the desktop app."""
    for path in ('C:/Windows/Fonts/msyh.ttc', 'C:/Windows/Fonts/msyh.ttf',
                 'C:/Windows/Fonts/simsun.ttc'):
        if os.path.exists(path):
            index = QtGui.QFontDatabase.addApplicationFont(path)
            families = QtGui.QFontDatabase.applicationFontFamilies(index)
            if families:
                font = QtGui.QFont(families[0], 10)
                app.setFont(font)
                print('FONT LOADED:', families[0])
                return families[0]
    print('FONT NOT LOADED')
    return None


def build_room(app):
    mp_mod.create_qt_sound_pools = lambda *a, **k: ([], [])
    MultiPlayerWindow._start_room_discovery = lambda self: None
    MultiPlayerWindow._check_audio_allow = lambda self: False
    MultiPlayerWindow._start_ping_timer = lambda self: None
    MultiPlayerWindow._run_cpu_benchmark = lambda self: None
    cm = PathConfig().country_mapping
    room = MultiPlayerWindow(country_mapping=cm)
    room._net_check_timer.stop()
    room.map_list = [
        {'name': '测试地图 %d' % i, 'maxplayers': 8, 'gamemodes': []}
        for i in range(5)
    ]
    room._stacked.setCurrentWidget(room._room_page)
    room._is_host = True
    room._is_in_room = True
    room._refresh_player_grid()
    room._populate_room_map_list()
    room.show()
    return room


def relayout(room, app, width, height):
    room.resize(width, height)
    room._stacked.resize(width, height)
    room._room_page.resize(width, height)
    room.apply_visual_metrics(ThemeMetrics(VisualScale(height, room.logicalDpiY())))
    for _ in range(6):
        room.relayout_for_size(room.size())
        app.processEvents()
    print('  rs.compact=%s rs.sizes=%s grid.min=%dx%d leftH=%d' % (
        getattr(room._room_splitter, '_compact', None),
        room._room_splitter._splitter.sizes(),
        room._player_grid.minimumSize().width(),
        room._player_grid.minimumSize().height(),
        room._room_left_splitter.height()))


def main():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    install_font(app)
    room = build_room(app)
    rp = room._room_page
    print('page min/max =', rp.minimumWidth(), rp.minimumHeight(),
          '|', rp.maximumWidth(), rp.maximumHeight())
    print('page sizePolicy =', rp.sizePolicy().horizontalPolicy(),
          rp.sizePolicy().verticalPolicy())
    print('page minSizeHint =', rp.minimumSizeHint().width(), rp.minimumSizeHint().height())
    print('page sizeHint =', rp.sizeHint().width(), rp.sizeHint().height())
    rp.resize(1366, 864)
    app.processEvents()
    print('after rp.resize(1366,864):', rp.width(), rp.height())
    rp.show()
    app.processEvents()
    print('after rp.show():', rp.width(), rp.height())
    rp.hide()
    room._stacked.setCurrentIndex(1)
    app.processEvents()
    print('after setCurrentIndex(1):', rp.width(), rp.height())
    combo = room._slot_rows[0]['country_combo']
    for width, height in ((1366, 864), (1920, 1080)):
        relayout(room, app, width, height)
        sizes = room._room_left_splitter._splitter.sizes()
        right = room._room_right_splitter._splitter.sizes()
        grid = room._player_grid
        col1 = grid.cellRect(0, 1)
        print('--- %dx%d ---' % (width, height))
        print('room.size()      =', room.size().width(), 'x', room.size().height())
        print('stack.size()     =', room._stacked.width(), 'x', room._stacked.height())
        print('lobby.size()     =', room._lobby_page.width(), 'x', room._lobby_page.height())
        print('room_page.size() =', room._room_page.width(), 'x', room._room_page.height())
        print('left_splitter    =', room._room_left_splitter.width(), 'x', room._room_left_splitter.height())
        print('left sizes       =', sizes)
        print('right sizes      =', right)
        print('country_col width =', col1.width())
        print('combo.width()    =', combo.width(), 'combo.height() =', combo.height())
        print('combo font px    =', combo.font().pixelSize())
        print('grid colMin1     =', grid.columnMinimumWidth(1))
        print('row_min_0        =', grid.rowMinimumHeight(0))
        print('item rect0/1     =', room._room_map_list.visualItemRect(room._room_map_list.item(0)),
              room._room_map_list.visualItemRect(room._room_map_list.item(1)))
        print('setSpacing now 12 ->')
        room._room_map_list.setSpacing(12)
        app.processEvents()
        print('item rect0/1     =', room._room_map_list.visualItemRect(room._room_map_list.item(0)),
              room._room_map_list.visualItemRect(room._room_map_list.item(1)))
        room._room_map_list.setSpacing(0)
        app.processEvents()
        # 检查是否有窗口最大尺寸约束
        print('max size         =', room.maximumWidth(), room.maximumHeight())
    room.hide()
    room.deleteLater()


if __name__ == '__main__':
    main()
