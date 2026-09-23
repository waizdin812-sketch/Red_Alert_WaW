from types import SimpleNamespace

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
