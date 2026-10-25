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
    if host:
        server.set_game_status.assert_called_with('waiting')
        server.broadcast_to_all.assert_called_with({'type':'room_waiting'})
        assert room._reset_all_ready_states.call_count==2
