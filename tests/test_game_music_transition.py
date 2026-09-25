from types import SimpleNamespace
from unittest.mock import Mock

import pytest


def test_game_music_transition_preserves_pre_game_music_intent():
    from launcher_lib.core.music_mixin import MusicMixin

    host = SimpleNamespace(
        music_state=1,
        _game_music_active=False,
        _game_music_user_enabled=None,
    )

    assert MusicMixin._update_game_music_state(host, True) == 'fade_out'
    assert host._game_music_user_enabled is True
    assert host._game_music_active is True
    assert MusicMixin._update_game_music_state(host, False) == 'fade_in'


def test_game_music_transition_does_not_restart_user_disabled_music():
    from launcher_lib.core.music_mixin import MusicMixin

    host = SimpleNamespace(
        music_state=0,
        _game_music_active=False,
        _game_music_user_enabled=None,
    )

    assert MusicMixin._update_game_music_state(host, True) == 'no_change'
    assert host._game_music_user_enabled is False
    assert MusicMixin._update_game_music_state(host, False) == 'no_change'


def test_game_start_requests_detection_without_changing_user_music_intent():
    from launcher_lib.core.music_mixin import MusicMixin

    host = SimpleNamespace(
        music_state=1,
        player=Mock(),
        _check_game_music_state=Mock(),
        _persist_music_state=Mock(),
    )

    MusicMixin.pause_music_for_game_start(host)

    host._check_game_music_state.assert_called_once_with()
    host.player.pause.assert_not_called()
    host._persist_music_state.assert_not_called()
    assert host.music_state == 1


def test_game_music_actions_fade_out_and_back_in():
    from launcher_lib.core.music_mixin import MusicMixin

    host = SimpleNamespace(
        music_state=1,
        _game_music_active=False,
        _game_music_user_enabled=None,
        _update_game_music_state=MusicMixin._update_game_music_state,
        player=Mock(),
        _fade_music_volume=Mock(),
    )

    MusicMixin._apply_game_music_state(host, True)
    host._fade_music_volume.assert_called_once_with(0, host.player.pause)

    host._fade_music_volume.reset_mock()
    MusicMixin._apply_game_music_state(host, False)
    host.player.setVolume.assert_called_once_with(0)
    host.player.play.assert_called_once_with()
    host._fade_music_volume.assert_called_once_with(100)


@pytest.mark.skipif(__import__('os').name != 'nt', reason='Windows tasklist path')
def test_music_probe_parses_tasklist_without_psutil_scan(monkeypatch):
    from launcher_lib.core import music_mixin

    def fake_run(command, **kwargs):
        assert command == ['tasklist', '/FO', 'CSV', '/NH']
        return SimpleNamespace(returncode=0, stdout=b'"other.exe","1"\r\n"GAMEMD.EXE","2"\r\n')

    monkeypatch.setattr(music_mixin.subprocess, 'run', fake_run)
    monkeypatch.setattr(music_mixin, 'is_game_process_running',
                        lambda: pytest.fail('unexpected psutil scan'))

    assert music_mixin._game_process_running_for_music()
