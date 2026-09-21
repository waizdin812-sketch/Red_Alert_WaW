from types import SimpleNamespace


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
