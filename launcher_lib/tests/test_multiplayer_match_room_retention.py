"""Finishing a match preserves the four-player room and network connections."""
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from launcher_lib.ui.multiplayer_window import MultiPlayerWindow


@pytest.mark.parametrize('host', [True, False])
def test_finished_match_preserves_room(host):
    players = {str(i): {'ready': True} for i in range(4)}
    server, client = Mock(), Mock()
    room = SimpleNamespace(
        _is_in_room=True, _is_host=host, _room_game_status='gaming',
        _room_server=server, _room_client=client, _room_players=players,
        _btn_ready=Mock(), _set_game_ui_locked=Mock(),
        _update_broadcaster_info=Mock(), _set_room_controls_readonly=Mock(),
        _refresh_player_grid=Mock(), _add_chat_system_msg=Mock(),
        _reset_all_ready_states=Mock(), _cleanup_room=Mock(),
        _reset_start_positions_after_match=Mock(),
        _archive_multiplayer_runtime_artifacts=Mock(),
        _return_to_lobby=Mock(), _sync_room_metric_timers=Mock())
    for _ in range(2):
        room._room_game_status='gaming'
        MultiPlayerWindow._on_game_process_ended(room)
        assert room._is_in_room
        assert room._room_game_status=='waiting'
        assert room._room_players is players and len(players)==4
        assert room._room_server is server and room._room_client is client
    room._cleanup_room.assert_not_called()
    room._return_to_lobby.assert_not_called()
    room._set_game_ui_locked.assert_called_with(False)
    room._sync_room_metric_timers.assert_called()
    assert room._archive_multiplayer_runtime_artifacts.call_count == 2
    if host:
        assert room._reset_start_positions_after_match.call_count == 2
        server.set_game_status.assert_called_with('waiting')
        server.broadcast_to_all.assert_called_with({'type':'room_waiting'})
        assert room._reset_all_ready_states.call_count==2
    else:
        room._reset_start_positions_after_match.assert_not_called()


def test_reset_positions_preserves_ai_and_other_settings_and_broadcasts_snapshot():
    from PyQt5.QtWidgets import QApplication, QComboBox
    app = QApplication.instance() or QApplication([])
    rows = []
    for position in ('1', '2', '3'):
        combo = QComboBox()
        combo.addItems(['随机', '1', '2', '3'])
        combo.setCurrentText(position)
        rows.append({'position': combo})
    edits = Mock()
    for row in rows:
        row['position'].currentIndexChanged.connect(edits)
    original = {'country': '美国', 'color': 'Red', 'team': 'A', 'position': '1'}
    ai = {'row_index': 2, 'slot': '困难', 'country': '苏联',
          'color': 'Blue', 'team': 'B', 'position': '3'}
    room = SimpleNamespace(
        _is_host=True, _slot_rows=rows, _slot_assignments=['host', 'guest', None],
        _room_players={'host': {'name': 'H', 'ready': True, 'config': dict(original)},
                       'guest': {'name': 'G', 'ready': True,
                                 'config': dict(original, position='2')}},
        _room_server=Mock(), _current_room_maxplayers=3,
        _refresh_player_grid=Mock(), _ai_slot_configs=[dict(ai)])
    room._collect_ai_slot_configs = lambda: [dict(ai, position=rows[2]['position'].currentText())]
    room._broadcast_player_list = lambda: MultiPlayerWindow._broadcast_player_list(room)
    MultiPlayerWindow._reset_start_positions_after_match(room)
    assert all(p['config'] == dict(original, position='随机')
               for p in room._room_players.values())
    assert room._ai_slot_configs == [ai]
    assert [row['position'].currentText() for row in rows] == ['随机', '随机', '3']
    edits.assert_not_called()
    snapshot = room._room_server.broadcast_to_all.call_args.args[0]
    assert snapshot['ai_slots'] == room._ai_slot_configs
    assert snapshot['ai_slots'][0]['position'] == '3'
    assert all(p['config']['position'] == '随机' for p in snapshot['players'])
    assert [p['slot_index'] for p in snapshot['players']] == [0, 1]
