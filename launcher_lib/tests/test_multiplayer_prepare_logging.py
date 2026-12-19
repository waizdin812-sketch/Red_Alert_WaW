"""Host failure dialogs must have durable reasons before state reset/UI."""
import logging
from types import SimpleNamespace
from unittest.mock import Mock
from test_multiplayer_paths import method


def test_prepare_failure_logged_before_dialog(tmp_path):
    target = tmp_path / '报错文档.txt'
    handler = logging.FileHandler(target, encoding='utf-8')
    root = logging.getLogger()
    root.addHandler(handler)
    try:
        def shown(*args):
            text = target.read_text(encoding='utf-8')
            for token in ('PREPARE_FAILED', 'match-42', 'player-8', '玩家八', '文件被占用 WinError 32'):
                assert token in text
        room = SimpleNamespace(_pending_game_id='match-42',
            _room_players={'player-8': {'name': '玩家八'}},
            _restore_waiting_after_start_failure=Mock())
        callback = method('_on_client_game_prepare_failed', _msg_warning=shown)
        callback(room, 'player-8', 'match-42', '文件被占用 WinError 32')
        room._restore_waiting_after_start_failure.assert_called_once()
    finally:
        root.removeHandler(handler)
        handler.close()
