import base64
import hashlib
import io
import time
from array import array
from unittest.mock import Mock

import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication
from launcher_lib.core import display_mode, kbn_catalog, mp_network, voice_chat
from launcher_lib.core.mp_spawn_config import apply_map_directives
from launcher_lib.ui import multiplayer_window as mp
from launcher_lib.ui.home_profile_card import HomeProfileCard


@pytest.fixture(scope='module')
def app():
    return QApplication.instance() or QApplication([])


def test_avatar_only_left_click(app):
    card = HomeProfileCard()
    card.resize(240, 140)
    activate = Mock()
    card.profile_menu_requested.connect(activate)
    center = card.card_geometry()[0].center().toPoint()
    QTest.mouseClick(card, Qt.LeftButton, pos=center)
    QTest.mouseClick(card, Qt.RightButton, pos=center)
    activate.assert_called_once_with(center)


def test_display_choices(tmp_path):
    path = tmp_path / 'ddraw.ini'
    path.write_text('[ddraw]\nrenderer=auto\nshader=external.glsl\n[other]\nrenderer=gdi\n')
    shader = tmp_path / 'Shaders/windowed/aa.glsl'
    shader.parent.mkdir(parents=True)
    shader.touch()
    renderer, current, choices = display_mode.graphics_options(path)
    assert (renderer, current) == ('auto', 'external.glsl')
    assert r'Shaders\windowed\aa.glsl' in choices and current in choices
    display_mode.set_graphics_option(path, 'renderer', 'opengl')
    assert 'renderer=opengl' in path.read_text() and '[other]\nrenderer=gdi' in path.read_text()


def test_version_label(tmp_path):
    from launcher_lib.core.version_mixin import game_version_label
    exe = tmp_path / 'gamemd.exe'
    assert 'NP2' not in game_version_label('1.47', exe)
    with exe.open('wb') as stream:
        stream.seek(0x4A8231)
        stream.write(b'NPSE 2.0 #0500\0')
    assert 'NP2 #0500' in game_version_label('1.47', exe)


def test_volume_mix():
    buffer = voice_chat.VoicePlaybackBuffer()
    buffer.set_volume(b'p', 200)
    buffer.set_volume(b'q', 50)
    for pid, value in [(b'p', 15000), (b'q', 8000)]:
        buffer.push(pid, array('h', [value] * (voice_chat.FRAME_SIZE_BYTES // 2)).tobytes())
    assert array('h', buffer.read(1))[0] == 32767
    buffer.set_volume(b'p', 0)
    assert array('h', buffer.read(1))[0] == 4000


def test_countdown_ignores_other_computer_clock():
    window = Mock(_prepared_client_game_id='g')
    mp.MultiPlayerWindow._on_game_countdown(window, 'g', time.time() + 235)
    assert window._begin_launch_countdown.call_args.args[1] == 3.0


def test_failed_animation_not_redownloaded_on_every_click(tmp_path, monkeypatch):
    get = Mock(side_effect=lambda *args, **kwargs: io.BytesIO(b'bad'))
    monkeypatch.setattr(kbn_catalog.urllib.request, 'urlopen', get)
    for _ in range(2):
        with pytest.raises(ValueError):
            kbn_catalog.ensure_clip(tmp_path, 'tany', 'happy',
                                    dict(rgb_sha256='0'*64, rgb_url='https://example.org/clip'))
    assert get.call_count == 1


def test_client_custom_map_includes_mode(tmp_path, monkeypatch):
    raw, mode = b'[Map]\n', b'[Rules]\nExample=1'
    expected = apply_map_directives(raw, True, mode_ini_bytes=mode)
    window = Mock(realpath=str(tmp_path))
    window.mix99.extract_raw.return_value = mode
    monkeypatch.setattr(mp, 'validate_multiplayer_port', lambda *a: True)
    monkeypatch.setattr(mp, '_msg_critical', Mock())
    mp.MultiPlayerWindow._on_game_starting(window, 'g', '[Settings]', {
        'local_map_b64': base64.b64encode(raw).decode(), 'mode_ini_file': 'mode.ini',
        'auto_repair': True, 'spawnmap_sha256': hashlib.sha256(expected).hexdigest()})
    window._room_client.send_game_ready.assert_called_once_with('g')
    assert (tmp_path / 'spawnmap.ini').read_bytes() == expected


def test_old_room_cannot_close_new_room(monkeypatch):
    monkeypatch.setattr(mp, '_msg_warning', Mock())
    window = Mock(_is_in_room=True)
    mp.MultiPlayerWindow._on_client_disconnected(window)
    window._cleanup_room.assert_not_called()


def test_waiting_after_crash_unlocks_room():
    window = Mock(_is_in_room=True, _is_host=False, _game_proc_timer=None)
    mp.MultiPlayerWindow._on_room_waiting(window)
    window._set_game_ui_locked.assert_called_with(False)
    window._btn_ready.setEnabled.assert_called_with(True)


def test_failed_preview_does_not_resubmit(app):
    window = Mock(_pending_preview_sections={'m'}, _filtered_room_maps=[{'section':'m'}])
    window._room_map_list.currentRow.return_value = 0
    job = Mock()
    job.result.return_value = None
    mp.MultiPlayerWindow._finish_map_preview(window, 'm', job)
    window._update_room_map_preview.assert_not_called()


def test_no_periodic_cpu_stress_after_valid_score(monkeypatch):
    monkeypatch.setattr(mp.threading, 'Thread', Mock())
    window = Mock(_cpu_score=123, _cpu_test_started=False, _room_game_status='waiting',
                  _is_in_room=True)
    mp.MultiPlayerWindow._run_cpu_benchmark(window)
    assert not window._cpu_test_started


def test_room_initial_map_and_ready_round_trip(app, monkeypatch, tmp_path):
    from PyQt5.QtGui import QPixmap
    from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale
    monkeypatch.setattr(mp.MultiPlayerWindow, '_start_room_discovery', lambda self: None)
    monkeypatch.setattr(mp.MultiPlayerWindow, '_check_audio_allow', lambda self: False)
    room = mp.MultiPlayerWindow(resource_paths={})
    room.realpath = str(tmp_path)
    room._ensure_room_page()
    room._sync_room_metric_timers = Mock()
    room._play_sound = Mock()
    room._is_host = False
    room._is_in_room = True
    room._my_player_id = 'guest'
    room.map_list = [dict(section=key, name=key, maxplayers=4, is_local=True)
                     for key in ('wrong', 'host-map')]
    room._preview_cache = {key: QPixmap(6, 6) for key in ('wrong', 'host-map')}
    room._preview_cache['wrong'].fill(Qt.red)
    room._preview_cache['host-map'].fill(Qt.green)
    room._room_map_preview_label.set_preview(room._preview_cache['wrong'])
    try:
        room._on_settings_received(dict(map_section='host-map', map_row=0, maxplayers=4))
        assert room._room_map_list.currentRow() == 1
        assert room._room_map_preview_label._source.toImage().pixelColor(0, 0).green() == 255
        room._on_player_list_received([dict(player_id='guest', ready=False, name='player',
                                             slot_index=0, config={})])
        room._apply_player_grid_metrics(ThemeMetrics(VisualScale(1080)))
        country = room._slot_rows[0]['country_combo']
        assert 'multiplayer-combo-metrics' in country.styleSheet()
        refresh = Mock(wraps=room._refresh_player_grid)
        room._refresh_player_grid = refresh
        room._btn_ready.click()
        assert room._my_ready
        room._on_remote_ready_changed('guest', True)
        room._btn_ready.click()
        assert not room._my_ready
        refresh.assert_not_called()
        room._on_player_list_received([])
        assert 'multiplayer-combo-metrics' in country.styleSheet()
        assert country.font().pixelSize() == room._slot_rows[1]['country_combo'].font().pixelSize()
        room._btn_ready.setEnabled(False)
        room._set_game_ui_locked(True)
        room._cleanup_room()
        assert room.isEnabled() and room._btn_ready.isEnabled()
    finally:
        room.close()


def test_actual_graphics_widgets(app, tmp_path):
    from types import SimpleNamespace
    from PyQt5.QtWidgets import QComboBox, QLabel, QWidget, QVBoxLayout, QHBoxLayout
    from launcher_lib.ui.settings_page import SettingsPageController
    path = tmp_path / 'ddraw.ini'
    path.write_text('[ddraw]\nrenderer=gdi\nshader=example.glsl\n')
    frame = QWidget()
    ui = SimpleNamespace(frame_4=frame, label_12=QLabel(frame), comboBox=QComboBox(frame),
                         verticalLayout_17=QVBoxLayout(frame), horizontalLayout_25=QHBoxLayout(),
                         horizontalLayout_18=QHBoxLayout())
    ui.verticalLayout_17.addLayout(ui.horizontalLayout_25)
    ui.verticalLayout_17.addLayout(ui.horizontalLayout_18)
    controller = SimpleNamespace(ui=ui, host=SimpleNamespace(realpath=tmp_path),
                                 _ddraw_path=lambda: path)
    SettingsPageController._install_graphics_options(controller)
    assert ui.comboBox_renderer.currentData() == 'gdi'
    assert ui.comboBox_shader.currentData() == 'example.glsl'
    for combo, value in [(ui.comboBox_renderer, 'opengl'), (ui.comboBox_shader, '')]:
        combo.setCurrentIndex(combo.findData(value))
        combo.activated.emit(combo.currentIndex())
    assert path.read_text() == '[ddraw]\nrenderer=opengl\nshader=\n'


def test_kbn_preload_reuses_pending_decode(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from launcher_lib.ui import kanbanniang_mixin as kbn
    work = Mock()
    monkeypatch.setattr(kbn, 'BackgroundAssets', work)
    host = SimpleNamespace(kbn_json={'heros': {'tany': {'idle_breath': {}}}},
                           kbn_height=320, devicePixelRatioF=lambda: 1, allheros_info={},
                           mix95=None, mix_cameo=None, mix_cameomd=None,
                           paths=SimpleNamespace(kbn_base_dir=tmp_path))
    request = kbn.KanbanniangMixin._request_kbn_animation
    request(host, kbn.DEFAULT_SELECTION, _preload=True)
    assert not hasattr(host, '_kbn_load_generation')
    request(host, kbn.DEFAULT_SELECTION)
    work.assert_called_once()
    assert callable(next(iter(host._kbn_pending.values())))


def test_active_game_not_interrupted_by_room_disconnect():
    room = Mock(_is_in_room=True)
    room.sender.return_value = room._room_client
    mp.MultiPlayerWindow._on_client_disconnected(room)
    assert room._room_transport_lost is True
    room._cleanup_room.assert_not_called()


def test_heartbeat_and_large_map_message():
    import socket
    import threading
    message = {'type': 'game_prepare', 'map_directives': {'local_map_b64': 'X' * 1048576}}
    left, right = socket.socketpair()
    with left, right:
        worker = threading.Thread(target=mp_network.send_message, args=(left, message))
        worker.start()
        received, timed_out = mp_network.recv_message(right)
        worker.join(5)
        assert not timed_out and received == message
        assert mp_network.recv_message(right, timeout=0.01) == (None, True)
        assert mp_network.send_message(left, {'type': 'heartbeat_ack'})
        assert mp_network.recv_message(right) == ({'type': 'heartbeat_ack'}, False)


def test_ui_stall_report_contains_callsite_without_locals(caplog):
    import sys
    from launcher_lib.core.performance_diagnostics import report_ui_stall
    private_value = 'should-not-log-this'
    report_ui_stall(5.2, sys._getframe())
    assert 'test_ui_stall_report' in caplog.text
    assert private_value not in caplog.text


def test_room_capacity_uses_gui_snapshot():
    server = mp_network.RoomServer(max_players=3)
    server.set_ai_count(2)
    assert server.join_rejection_reason('new') == '房间已满'
    server.set_ai_count(1)
    assert server.join_rejection_reason('new') is None


def test_countdown_only_displays_three_two_one():
    game_id = 'local'
    window = Mock(_launch_countdown_game_id=game_id, _launch_countdown_end=13)
    from unittest.mock import patch
    with patch.object(mp.time, 'monotonic', side_effect=[10, 11, 12, 13]):
        for _ in range(4):
            mp.MultiPlayerWindow._tick_launch_countdown(window, game_id, False)
    assert [item.args[0] for item in window._launch_countdown_overlay.setText.call_args_list] == [
        '3', '2', '1']
    window._perform_client_game_launch.assert_called_once_with(game_id)


def test_room_loopback_ready_and_rejoin(app):
    from PyQt5.QtTest import QSignalSpy
    server = mp_network.RoomServer(host_ip='127.0.0.1', port=0)
    started = QSignalSpy(server.server_started)
    server.start()
    try:
        assert started or started.wait(3000)
        for index in range(2):
            client = mp_network.RoomClient('127.0.0.1', server._server_sock.getsockname()[1],
                                           'client_' + str(index) * 32, 'Guest')
            connected = QSignalSpy(client.connected)
            updated = QSignalSpy(server.player_ready_changed)
            disconnected = QSignalSpy(client.disconnected)
            client.start()
            try:
                assert connected or connected.wait(3000)
                assert client.send_ready_state(True)
                assert updated or updated.wait(3000)
                assert updated[0] == [client.player_id, True]
                assert client._sock.getsockopt(mp_network.socket.IPPROTO_TCP, mp_network.socket.TCP_NODELAY)
            finally:
                client.stop()
                assert client.wait(3000)
                app.processEvents()
                assert not disconnected
    finally:
        server.stop()
        assert server.wait(3000)


def test_async_frame_decode_and_delivery(app):
    from PyQt5.QtTest import QSignalSpy
    from PyQt5.QtGui import QImage
    from launcher_lib.ui.kanbanniang_mixin import _FrameDelivery
    import threading
    owner = threading.get_ident()
    class Frames:
        def __getitem__(self, index):
            assert threading.get_ident() != owner
            return QImage(5, 5, QImage.Format_ARGB32)
    delivery = _FrameDelivery()
    ready = QSignalSpy(delivery.ready)
    delivery.request(Frames(), 2)
    assert ready or ready.wait(3000)
    assert ready[0][1] == 2 and ready[0][2].width() == 5
