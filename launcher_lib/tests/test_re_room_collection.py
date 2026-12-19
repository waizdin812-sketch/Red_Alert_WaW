"""Exercise production collection slots, real TCP rooms and report workers.

Inputs are synthetic: this tests evidence delivery, not a gameplay RE cause.
"""
import hashlib
import json
import os
from pathlib import Path
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt5 import QtWidgets
import pytest

from launcher_lib.core.mp_network import RoomServer, RoomClient, RE_EVIDENCE_CHUNK_BYTES
from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
from tools.re_case_bundle import build_bundle, load_client, sha256


@pytest.fixture(scope='module')
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def pump(app, predicate, seconds=10):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        app.processEvents()
        if predicate():
            return
        time.sleep(0.005)
    assert predicate(), 'Timed out waiting for a specific room/report operation'


class CollectionWindow(QtWidgets.QWidget):
    # Run the real room methods without loading maps, graphics or launching a game.
    for _name in (
            '_on_local_re_bundle_ready', '_re_collection_is_current', '_archive_re_player_bundle',
            '_note_re_mismatch', '_on_re_collection_deadline',
            '_request_available_re_evidence', '_announce_completed_re_evidence',
            '_on_re_evidence_ready', '_on_re_evidence_requested',
            '_on_re_evidence_received', '_merge_received_re_evidence',
            '_on_re_evidence_rejected', '_on_re_evidence_upload_finished'):
        locals()[_name] = getattr(MultiPlayerWindow, _name)

    def __init__(self, root, player_id, connection, host=False):
        super().__init__()
        self.realpath = str(root)
        self._my_player_id = player_id
        self._is_host = host
        self._is_in_room = True
        self._room_server = connection if host else None
        self._room_client = None if host else connection
        self._re_evidence_pending = {}
        self._re_evidence_received = {}
        self._re_evidence_announced = set()
        self.messages = []

    def _add_chat_system_msg(self, message):
        self.messages.append(message)

    def begin(self, match, roster):
        self._mp_runtime_game_id = match
        self._re_evidence_pending[match] = {
            'expected': set(roster) - {self._my_player_id},
            'local_player_id': self._my_player_id,
            'connection': self._room_server if self._is_host else self._room_client,
            'participants': len(roster), 'ready': {}, 'requested': set(),
            'mismatch_observed': False, 'collection_closed': False,
        }


def bundle(root, player, match, status='mismatch-frozen', participants=4):
    capture = root / match / player
    capture.mkdir(parents=True)
    manifest = dict(client_id=player, match_id=match, participants=participants,
                    status=status, profile='synthetic-room-transfer', exe_sha256='same',
                    start_frame=0, rows=1, last_seq=1, dropped=0, probe_errors=0)
    (capture / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
    (capture / 'events.jsonl').write_text(
        json.dumps(dict(seq=1, kind='crc', frame=1, crc=123)) + '\n', encoding='utf-8')
    # Incompressible data forces multiple protocol chunks even in these small tests.
    (capture / 'payload.bin').write_bytes(os.urandom(RE_EVIDENCE_CHUNK_BYTES * 3))
    path = capture.with_suffix('.zip')
    build_bundle([capture], path)
    assert path.stat().st_size > RE_EVIDENCE_CHUNK_BYTES * 2
    meta = load_client(capture)
    metadata = {k: meta[k] for k in ('client_id', 'match_id', 'status',
                                      'manifest_sha256', 'events_sha256')}
    metadata.update(bytes=path.stat().st_size, bundle_sha256=sha256(path), directory_name=path.name)
    return str(path), metadata


@pytest.fixture
def room(tmp_path, app):
    server = RoomServer(host_ip='127.0.0.1', port=0, max_players=4,
                        evidence_root=tmp_path / 'received', game_version='test359')
    host = CollectionWindow(tmp_path, 'host_Test', server, host=True)
    server.re_evidence_ready.connect(host._on_re_evidence_ready)
    server.re_evidence_received.connect(host._on_re_evidence_received)
    server.re_evidence_rejected.connect(host._on_re_evidence_rejected)
    started, errors = [], []
    server.server_started.connect(lambda: started.append(True))
    server.server_failed.connect(errors.append)
    server.start()
    clients, windows = [], []
    try:
        pump(app, lambda: started or errors)
        assert not errors
        port = server._server_sock.getsockname()[1]
        for i in range(3):
            player = 'client_' + ('%032x' % (i + 1))
            client = RoomClient('127.0.0.1', port, player, 'Player%d' % i, game_version='test359')
            window = CollectionWindow(tmp_path, player, client)
            client.re_evidence_requested.connect(window._on_re_evidence_requested)
            client.connection_failed.connect(errors.append)
            clients.append(client)
            windows.append(window)
            client.start()
        pump(app, lambda: len(server.get_connected_players()) == 3 or errors)
        assert not errors
        yield host, windows, server, clients
    finally:
        for window in [host] + windows:
            window._is_in_room = False
            for case in window._re_evidence_pending.values():
                dialog = case.get('dialog')
                if dialog:
                    pump(app, lambda: dialog.worker is None)
                    dialog.close()
        for client in clients:
            client.stop()
        for client in clients:
            assert client.wait(5000), 'Client thread did not stop'
        pump(app, lambda: not server.get_connected_players())
        server.stop()
        assert server.wait(5000), 'Server thread did not stop'
        for window in [host] + windows:
            window.close()


def begin(host, windows, match):
    roster = [w._my_player_id for w in [host] + windows]
    for window in [host] + windows:
        window.begin(match, roster)


def report_count(host, match, count):
    dialog = host._re_evidence_pending[match].get('dialog')
    if not dialog or dialog.worker or not dialog.report_path:
        return False
    data = json.loads(Path(dialog.report_path).with_name('bundles.json').read_text(encoding='utf-8'))
    return data['received_clients'] == count



def test_four_player_re_stays_local_without_upload_or_analysis(tmp_path, app, room, monkeypatch):
    import launcher_lib.ui.multiplayer_window as module
    prompts=[]
    monkeypatch.setattr(module,'_msg_info',lambda *args:prompts.append(args[-1]))
    host,peers,server,clients=room
    for match,status in (('normal','stopped'),('incident','mismatch-frozen')):
        begin(host,peers,match)
        for window in [host]+peers:
            path,metadata=bundle(tmp_path,window._my_player_id,match,status=status)
            window._on_local_re_bundle_ready(match,path,metadata)
            window._announce_completed_re_evidence(match)
            window._request_available_re_evidence(match)
            window._merge_received_re_evidence(match)
            window._on_re_evidence_requested(dict(match_id=match))
        for _ in range(10):app.processEvents()
        assert not list((tmp_path/'received').rglob('*.zip'))
        assert not (tmp_path/'doc'/'re-records').exists()
        for window in [host]+peers:
            assert not window._re_evidence_received
            assert 'dialog' not in window._re_evidence_pending[match]
    assert len(prompts)==4
    assert all('CC' in message and '.zip' in message for message in prompts)
    assert len(server.get_connected_players())==3
