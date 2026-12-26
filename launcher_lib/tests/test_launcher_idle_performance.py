"""Exercise the actual Qt timers, repaint regions and player option models."""
from types import SimpleNamespace

import numpy as np
import pytest
from PyQt5 import QtCore, QtGui, QtWidgets

from launcher_lib.core.music_mixin import _HomepageFramePlayer, _MarqueeTimer
from launcher_lib.ui import multiplayer_window as mp
from launcher_lib.ui.singleplayer_window import SinglePlayerWindow
from launcher_lib.utils.map_preview import MapPreviewWidget


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv('QT_QPA_PLATFORM', 'offscreen')
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_video_pixels_and_visibility(app, monkeypatch):
    cv2 = pytest.importorskip('cv2')
    frame = np.arange(5 * 7 * 3, dtype=np.uint8).reshape(5, 7, 3)
    capture = SimpleNamespace(isOpened=lambda: True, get=lambda key: 15,
                              read=lambda: (True, frame), release=lambda: None)
    monkeypatch.setattr(cv2, 'VideoCapture', lambda path: capture)
    window = QtWidgets.QWidget()
    label = QtWidgets.QLabel(window)
    player = _HomepageFramePlayer('sample.mp4', label)
    marquee = _MarqueeTimer(label, lambda: None)
    player.play()
    assert not player._timer.isActive()
    pixels = label.pixmap().toImage()
    for y, x in np.ndindex(frame.shape[:2]):
        assert pixels.pixelColor(x, y).getRgb() == (*frame[y, x, ::-1], 255)
    for action, active in ((window.show, True), (window.showMinimized, False),
                           (window.showNormal, True), (window.hide, False),
                           (window.show, True)):
        action()
        app.processEvents()
        assert player._timer.isActive() == marquee.isActive() == active
    player.pause()
    label.hide()
    label.show()
    assert not player._timer.isActive()
    player.stop()
    window.close()


def test_preview_repaints_all_changed_pixels_only_near_markers(app):
    preview = MapPreviewWidget()
    source = QtGui.QPixmap(800, 600)
    source.fill(QtCore.Qt.darkBlue)
    for width, point in [(800, 80040), (800, 40100), (430, 40100)]:
        preview.resize(width, 600)
        preview.set_preview(source, dict(map_width=100, map_height=100,
                                         waypoints_section={0: point}))
        preview._phase = 0
        partial = preview.grab()
        region = preview._marker_region
        assert not region.isEmpty()
        assert region.boundingRect().width() < width // 4
        preview._phase = 1.2
        preview.render(partial, region.boundingRect().topLeft(), region)
        assert partial.toImage() == preview.grab().toImage()


def test_room_options_reused_until_another_player_reserves_a_choice(app):
    parent = QtWidgets.QWidget()
    rows = [dict(slot_combo=QtWidgets.QComboBox(parent),
                 color_combo=QtWidgets.QComboBox(parent),
                 position=QtWidgets.QComboBox(parent)) for _ in range(2)]
    for row in rows:
        for combo in row.values():
            combo.addItem('随机')
    parent.show()
    room = SimpleNamespace(_slot_rows=rows, _current_room_maxplayers=4)
    refresh = mp.MultiPlayerWindow._recompute_uniques
    refresh(room)
    color, pos = rows[1]['color_combo'], rows[1]['position']
    indexes = [QtCore.QPersistentModelIndex(c.model().index(1, 0)) for c in (color, pos)]
    refresh(room)
    assert all(i.isValid() for i in indexes)
    rows[0]['color_combo'].setCurrentIndex(1)
    rows[0]['position'].setCurrentIndex(1)
    refresh(room)
    assert color.findData(mp.color_list[0]) == pos.findText('1') == -1
    rows[0]['slot_combo'].setItemText(0, '无')
    room._current_room_maxplayers = 2
    refresh(room)
    assert color.findData(mp.color_list[0]) == pos.findText('1') == 1
    assert pos.count() == 3
    parent.close()


def test_singleplayer_restore_and_filter(app):
    owner = SimpleNamespace(color_list=['red', 'blue'],
                            _color_icon_for_name=lambda name: QtGui.QIcon())
    color, pos = QtWidgets.QComboBox(), QtWidgets.QComboBox()
    def fill(name, position, excluded):
        SinglePlayerWindow._populate_color_combo(owner, color, name, excluded)
        SinglePlayerWindow._populate_position_combo(owner, pos, position, excluded, 4)
    fill('red', '1', set())
    indexes = [QtCore.QPersistentModelIndex(c.model().index(1, 0)) for c in (color, pos)]
    fill('blue', '2', set())
    assert all(i.isValid() for i in indexes)
    assert (color.currentData(), pos.currentText()) == ('blue', '2')
    fill('blue', '2', {'red', '1'})
    assert color.findData('red') == pos.findText('1') == -1
    fill(None, None, set())
    assert (color.currentData(), pos.currentText()) == ('随机', '随机')
