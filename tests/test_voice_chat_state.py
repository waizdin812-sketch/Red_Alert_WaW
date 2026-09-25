from types import SimpleNamespace
from unittest.mock import Mock, call


def test_closing_speaker_also_mutes_microphone():
    from launcher_lib.core.voice_chat import VoiceChatManager

    manager = VoiceChatManager()
    manager._sender = Mock()
    manager._receiver = Mock()
    manager.set_muted(False)

    manager.set_speaker_muted(True)

    assert manager.is_speaker_muted
    assert manager.is_muted
    manager._receiver.set_muted.assert_called_once_with(True)
    manager._sender.set_muted.assert_called_with(True)


def test_microphone_cannot_open_while_speaker_is_muted():
    from launcher_lib.core.voice_chat import VoiceChatManager

    manager = VoiceChatManager()
    manager.set_speaker_muted(True)

    manager.set_muted(False)
    assert manager.is_muted
    assert manager.toggle_mute() is True
    assert manager.is_muted


def test_opening_speaker_keeps_microphone_muted_until_user_opens_it():
    from launcher_lib.core.voice_chat import VoiceChatManager

    manager = VoiceChatManager()
    manager.set_speaker_muted(True)

    manager.set_speaker_muted(False)
    assert not manager.is_speaker_muted
    assert manager.is_muted

    assert manager.toggle_mute() is False
    assert not manager.is_muted


def test_room_speaker_button_closes_mic_and_updates_both_icons(monkeypatch):
    from launcher_lib.ui import multiplayer_window

    manager = SimpleNamespace(
        is_active=True,
        is_muted=False,
        is_speaker_muted=False,
    )

    def toggle_speaker():
        manager.is_speaker_muted = True
        manager.is_muted = True
        return True

    manager.toggle_speaker = toggle_speaker
    room = SimpleNamespace(
        _audio_allow=True,
        _is_in_room=True,
        _voice_manager=manager,
        _start_voice_chat=Mock(),
        _update_speaker_button_icon=Mock(),
        _update_mic_button_icon=Mock(),
        _add_chat_system_msg=Mock(),
    )
    monkeypatch.setattr(multiplayer_window, 'PYAUDIO_AVAILABLE', True)

    multiplayer_window.MultiPlayerWindow._on_toggle_speaker(room)

    room._update_speaker_button_icon.assert_called_once_with(muted=True)
    room._update_mic_button_icon.assert_called_once_with(muted=True)
    assert room._add_chat_system_msg.call_args_list == [
        call("语音: 已关麦"),
        call("听筒: 已关闭"),
    ]


def test_room_mic_button_refuses_to_open_with_speaker_muted(monkeypatch):
    from launcher_lib.ui import multiplayer_window

    manager = SimpleNamespace(
        is_active=True,
        is_muted=True,
        is_speaker_muted=True,
        toggle_mute=Mock(),
    )
    room = SimpleNamespace(
        _audio_allow=True,
        _is_in_room=True,
        _voice_manager=manager,
        _start_voice_chat=Mock(),
        _update_mic_button_icon=Mock(),
        _add_chat_system_msg=Mock(),
    )
    monkeypatch.setattr(multiplayer_window, 'PYAUDIO_AVAILABLE', True)

    multiplayer_window.MultiPlayerWindow._on_toggle_mic(room)

    manager.toggle_mute.assert_not_called()
    room._update_mic_button_icon.assert_not_called()
    room._add_chat_system_msg.assert_called_once_with(
        "语音: 请先开启听筒后再开麦")
