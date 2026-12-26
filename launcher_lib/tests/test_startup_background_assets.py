"""Check GUI responsiveness and handoff while assets/room controls prepare."""
import os
import threading
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import numpy as np
import pytest
from PyQt5 import QtCore, QtGui, QtWidgets

from launcher_lib.core.background_assets import BackgroundAssets
from launcher_lib.ui import kanbanniang_mixin as kbn
from launcher_lib.ui import multiplayer_window as mp


@pytest.fixture
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def wait_until(predicate, timeout=5000):
    loop = QtCore.QEventLoop()
    poll = QtCore.QTimer()
    poll.timeout.connect(lambda: loop.quit() if predicate() else None)
    poll.start(5)
    QtCore.QTimer.singleShot(timeout, loop.quit)
    if not predicate():
        loop.exec_()
    assert predicate()


def test_worker_does_not_block_gui_and_delivers_errors_on_gui(app):
    owner = QtCore.QObject()
    released = threading.Event()
    observations = []

    def work():
        assert QtCore.QThread.currentThread() != app.thread()
        assert released.wait(2)
        raise ValueError('broken input')

    BackgroundAssets(owner, work, lambda value, error: observations.append(
        (value, error, QtCore.QThread.currentThread())))
    QtCore.QTimer.singleShot(20, released.set)
    wait_until(lambda: bool(observations))
    assert observations[0][0] is None
    assert isinstance(observations[0][1], ValueError)
    assert observations[0][2] == app.thread()


@pytest.fixture(autouse=True)
def isolated_character_downloads(monkeypatch):
    monkeypatch.setattr(kbn, 'ensure_clip',
                        lambda root, hero, key, info: os.path.join(root, hero, key))


class Character(kbn.KanbanniangMixin, QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.paths = SimpleNamespace(kbn_base_dir='unused')
        self.kbn_json = {'heros': {'tany': {key: {'locked': False}
                                          for key in ('idle', 'old', 'new', 'missing')}}}
        self.allheros_info = {}
        self.mix95 = self.mix_cameo = self.mix_cameomd = None
        self.kbn_image_paths = {'heros': {}}
        self.kbn_avatar_image_paths = {'heros': {}}
        self.kbn_height, self.kbnx = 40, 0
        self.kbn_windowset = self.kbn_show = True
        self.kbn_label = QtWidgets.QLabel(self)
        self.kbn_timer = QtCore.QTimer(self)
        self.ui = SimpleNamespace(**{name: QtWidgets.QPushButton(self) for name in
            ('pushButton_60', 'pushButton_61', 'pushButton_62')})

    def _maybe_show_tips_after_ready(self):
        pass


def test_character_decodes_in_worker_and_caches_displayed_pixmaps(app, monkeypatch):
    threads = []

    def decode(_path, **kwargs):
        threads.append(QtCore.QThread.currentThread())
        return [np.zeros((4, 6, 4), dtype=np.uint8) for _ in range(3)]

    monkeypatch.setattr(kbn, 'get_rgba_frame', decode)
    window = Character()
    done = []
    window._request_kbn_animation(['heros', 'idle', 'tany'], done.append)
    wait_until(lambda: bool(done))
    assert done == [True]
    assert threads[0] != app.thread()
    assert window.kbn_total_frames == 3
    assert window._pixmap_cache[1:] == [None, None]
    window._kbn_clock = SimpleNamespace(isValid=lambda: True, elapsed=lambda: 160)
    window.change_kbn_image()
    assert window._pixmap_cache[0] is None
    assert not window._pixmap_cache[1].isNull()
    assert window._pixmap_cache[2] is None
    window._kbn_clock = SimpleNamespace(isValid=lambda: True, elapsed=lambda: 320)
    window.change_kbn_image()
    assert window._pixmap_cache[1] is None
    assert not window._pixmap_cache[2].isNull()
    window.close()


def test_new_character_request_supersedes_slow_old_request(app, monkeypatch):
    release = threading.Event()

    def decode(path, **kwargs):
        if path.endswith('old'):
            assert release.wait(2)
        return [np.zeros((4, 6, 4), dtype=np.uint8)]

    monkeypatch.setattr(kbn, 'get_rgba_frame', decode)
    window = Character()
    stale = []
    done = []
    window._request_kbn_animation(['heros', 'old', 'tany'], stale.append)
    window._request_kbn_animation(['heros', 'new', 'tany'], done.append)
    wait_until(lambda: bool(done))
    release.set()
    # Drain completion of both jobs, including the obsolete result.
    wait_until(lambda: not window.findChildren(BackgroundAssets))
    assert window.kbn_selected == ['heros', 'new', 'tany']
    assert stale == []
    window.close()


def test_broken_character_keeps_previous_animation(app, monkeypatch):
    monkeypatch.setattr(kbn, 'get_rgba_frame',
                        lambda path, **kwargs: [np.zeros((4, 6, 4), dtype=np.uint8)])
    window = Character()
    done = []
    window._request_kbn_animation(['heros', 'idle', 'tany'], done.append)
    wait_until(lambda: bool(done))
    old = window._pixmap_cache
    done.clear()
    monkeypatch.setattr(kbn, 'get_rgba_frame', lambda path, **kwargs: None)
    window._request_kbn_animation(['heros', 'missing', 'tany'], done.append)
    wait_until(lambda: bool(done))
    assert done == [False]
    assert window.kbn_selected == ['heros', 'idle', 'tany']
    assert window._pixmap_cache is old
    window.close()


@pytest.mark.parametrize('next_key', ['idle', None])
def test_finished_character_restarts_current_clip(app, monkeypatch, next_key):
    window = Character()
    window.kbn_selected = ['heros', 'idle', 'tany']
    monkeypatch.setattr(window, '_select_idle_animation', lambda: next_key)
    window._on_kbn_animation_finished()
    assert window.kbn_timer.isActive()
    assert window._kbn_clock.elapsed() < 1000
    window.close()


def test_character_keeps_playing_during_failed_transition(app, monkeypatch):
    window = Character()
    monkeypatch.setattr(window, '_request_kbn_animation',
                        lambda selection, callback: callback(False))
    window._play_selected_animation(['heros', 'missing', 'tany'])
    assert window.kbn_timer.isActive()
    window.close()


def test_finished_character_does_not_replace_pending_load(app, monkeypatch):
    window = Character()
    window._kbn_frames_loading = True
    def unexpected():
        raise AssertionError('must preserve pending animation request')
    monkeypatch.setattr(window, '_select_idle_animation', unexpected)
    window._on_kbn_animation_finished()
    assert window.kbn_timer.isActive()
    window.close()


def test_404_returns_to_cached_highest_weight_idle(app, monkeypatch):
    from urllib.error import HTTPError
    window = Character()
    window.kbn_json['heros']['tany'] = {
        'idle': {'weight': 92.5}, 'new': {'weight': 2.5},
        'missing': {'weight': 1}, 'happy': {'trigger': 'click_top', 'weight': 999}}
    monkeypatch.setattr(kbn, 'get_rgba_frame',
                        lambda path, **kw: [np.zeros((4, 6, 4), dtype=np.uint8)])
    window._request_kbn_animation(['heros', 'idle', 'tany'])
    wait_until(lambda: getattr(window, 'kbn_total_frames', 0) == 1)
    window._request_kbn_animation(['heros', 'new', 'tany'])
    wait_until(lambda: window.kbn_selected[1] == 'new')
    def fail(*args):
        raise HTTPError('https://example/missing', 404, 'Not Found', {}, None)
    monkeypatch.setattr(kbn, 'ensure_clip', fail)
    window._request_kbn_animation(['heros', 'missing', 'tany'])
    wait_until(lambda: window.kbn_selected[1] == 'idle')
    assert window._highest_weight_idle('heros', 'tany') == 'idle'
    window.close()


def test_click_animation_ignores_repeated_clicks_until_finished(app, monkeypatch):
    window = Character()
    window.kbn_selected = ['heros', 'idle', 'tany']
    window.kbn_json['heros']['tany']['happy'] = {'trigger': 'click_top'}
    calls = []
    monkeypatch.setattr(window, '_play_selected_animation', calls.append)
    assert window._trigger_kbn_animation('click_top')
    for _ in range(10):
        assert not window._trigger_kbn_animation('click_top')
    assert len(calls) == 1
    window.close()


@pytest.mark.parametrize('local_y,zone', [(5, 'click_top'), (60, 'click_center'), (115, 'click_bottom')])
def test_click_zone_uses_label_coordinates(app, monkeypatch, local_y, zone):
    window = Character()
    window.kbn_label.setGeometry(100, 400, 80, 120)
    class ZoneChecked(Exception):
        pass
    def trigger(actual):
        assert actual == zone
        raise ZoneChecked()
    monkeypatch.setattr(window, '_trigger_kbn_animation', trigger)
    event = QtGui.QMouseEvent(QtCore.QEvent.MouseButtonPress,
        QtCore.QPointF(20, local_y), QtCore.QPointF(120, local_y + 400),
        QtCore.QPointF(120, local_y + 800), QtCore.Qt.LeftButton, QtCore.Qt.LeftButton, QtCore.Qt.NoModifier)
    with pytest.raises(ZoneChecked):
        window.kanbanniang_start_position(event)
    # A rapid second click must be consumed before triggering again.
    window.kanbanniang_start_position(event)
    window.close()


@pytest.mark.parametrize('clicked,expected', [(False, 'idle'), (True, 'happy')])
def test_interaction_clip_requires_explicit_click_authorization(app, monkeypatch, clicked, expected):
    window = Character()
    window.kbn_json['heros']['tany'] = {
        'idle': {'weight': 92.5}, 'happy': {'trigger': 'click_top', 'weight': 1}}
    monkeypatch.setattr(kbn, 'get_rgba_frame',
                        lambda path, **kw: [np.zeros((4, 6, 4), dtype=np.uint8)])
    done = []
    window._request_kbn_animation(['heros', 'happy', 'tany'], done.append, _click_trigger=clicked)
    wait_until(lambda: bool(done))
    assert done == [True]
    assert window.kbn_selected[1] == expected
    window.close()


def test_closed_owner_discards_background_completion(app):
    release = threading.Event()
    completed = threading.Event()
    owner = QtCore.QObject()
    called = []

    def work():
        assert release.wait(2)
        completed.set()

    BackgroundAssets(owner, work, lambda *args: called.append(args))
    owner.deleteLater()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)
    release.set()
    wait_until(completed.is_set)
    assert called == []


def test_lobby_has_no_room_and_room_stages_allow_gui_turns(app, monkeypatch):
    monkeypatch.setattr(mp.MultiPlayerWindow, '_start_room_discovery', lambda self: None)
    monkeypatch.setattr(mp.MultiPlayerWindow, '_check_audio_allow', lambda self: False)
    monkeypatch.setattr(mp, 'get_mix_image_path', lambda *a: pytest.fail('GUI asset I/O'))
    monkeypatch.setattr(mp, 'get_multiplayer_room_background_path',
                        lambda: pytest.fail('GUI room background I/O'))
    window = mp.MultiPlayerWindow(resource_paths={'_room_background_image': QtGui.QImage()})
    assert window._room_page is None
    assert not hasattr(window, '_slot_rows')
    observed = []
    timer = QtCore.QTimer()
    timer.timeout.connect(lambda: observed.append(True))
    timer.start(1)
    finished = []
    window.prepare_room_page(lambda: finished.append(window._room_page))
    window.prepare_room_page(lambda: pytest.fail('duplicate action'))
    wait_until(lambda: bool(finished), timeout=10000)
    timer.stop()
    assert len(observed) >= 5
    assert len(window._slot_rows) == 8
    assert window._ensure_room_page() is finished[0]
    assert window._room_record_re_cb.text() == '记录RE信息'
    assert window._room_left_width_ratio() == 0.25
    window._room_map_random_cb.setChecked(True)
    window._restore_last_room_settings()
    assert not window._room_map_random_cb.isChecked()
    assert not window._room_record_re_cb.isChecked()
    assert not window._room_record_re_cb.isHidden()
    action_row = next(layout for layout in window._room_page.findChildren(QtWidgets.QHBoxLayout)
                      if layout.indexOf(window._room_record_re_cb) >= 0)
    assert action_row.indexOf(window._room_record_re_cb) == action_row.indexOf(window._btn_start_game) + 1
    monkeypatch.setattr(window._room_splitter, 'reflow',
                        lambda: pytest.fail('hidden room must not reflow for lobby'))
    window.relayout_for_size(QtCore.QSize(800, 600))
    window.close()


def test_deferred_room_action_cannot_join_a_changed_selection(app, monkeypatch):
    monkeypatch.setattr(mp.MultiPlayerWindow, '_start_room_discovery', lambda self: None)
    monkeypatch.setattr(mp.MultiPlayerWindow, '_check_audio_allow', lambda self: False)
    window = mp.MultiPlayerWindow(resource_paths={})
    window.show()
    window._lobby_connected = True
    item = QtWidgets.QListWidgetItem('different room', window._room_list_widget)
    item.setData(QtCore.Qt.UserRole, '10.0.0.2')
    window._room_list_widget.setCurrentItem(item)
    actions = []
    window._resume_room_action(lambda: actions.append(True), '10.0.0.1')
    assert actions == []
    window._lobby_connected = False
    window._resume_room_action(lambda: actions.append(True))
    assert actions == []
    window.close()


@pytest.mark.parametrize('build_steps', [0, 1, 3])
def test_lobby_cleanup_without_completed_room(app, monkeypatch, build_steps):
    monkeypatch.setattr(mp.MultiPlayerWindow, '_start_room_discovery', lambda self: None)
    monkeypatch.setattr(mp.MultiPlayerWindow, '_check_audio_allow', lambda self: False)
    window = mp.MultiPlayerWindow(resource_paths={})
    if build_steps:
        window.prepare_room_page()
        window._room_build_timer.stop()
        for _ in range(build_steps):
            window._advance_room_build()
    assert window._room_page is None
    window._cleanup_room()
    window._cleanup_room()
    window.close()


def test_character_hiding_stops_playback_and_showing_restarts(app, monkeypatch):
    monkeypatch.setattr(kbn, 'get_rgba_frame',
                        lambda path, **kwargs: [np.zeros((4, 6, 4), dtype=np.uint8)])
    window = Character()
    window.show()
    done = []
    window._request_kbn_animation(['heros', 'idle', 'tany'], done.append)
    wait_until(lambda: bool(done))
    assert window.kbn_timer.isActive()
    window.kbn_label.hide()
    assert not window.kbn_timer.isActive()
    window.kbn_label.show()
    assert window.kbn_timer.isActive()
    window.close()


