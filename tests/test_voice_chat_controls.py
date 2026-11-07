from launcher_lib.core import voice_chat


class _FakeThread:
    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs
        self.muted = None
        self.started = False
        self.waited = False

    def set_muted(self, muted):
        self.muted = muted

    def start(self):
        self.started = True

    def isRunning(self):
        return self.started and not self.waited

    def stop(self):
        self.waited = True

    def wait(self, _timeout):
        self.waited = True

    def set_targets(self, targets):
        self.targets = list(targets)

    def set_my_player_id(self, _player_id):
        pass


def _manager(monkeypatch):
    monkeypatch.setattr(voice_chat, 'PYAUDIO_AVAILABLE', True)
    monkeypatch.setattr(voice_chat, 'VoiceReceiver', _FakeThread)
    monkeypatch.setattr(voice_chat, 'VoiceSender', _FakeThread)
    return voice_chat.VoiceChatManager(player_id='me', bind_ip='10.0.0.1')


def test_starting_speaker_does_not_open_microphone(monkeypatch):
    manager = _manager(monkeypatch)

    assert manager.start(targets=[('10.0.0.2', voice_chat.VOICE_UDP_PORT)])
    assert manager.is_active
    assert manager._receiver.started
    assert manager._sender is None
    assert manager.is_muted
    assert manager.is_speaker_muted


def test_microphone_and_speaker_are_independent(monkeypatch):
    manager = _manager(monkeypatch)
    manager.start()

    # Opening the microphone works even when speaker playback is muted.
    manager.set_speaker_muted(True)
    assert manager.toggle_mute() is False
    assert manager._sender.started
    assert manager._sender.muted is False

    # Closing the speaker does not force the microphone off.
    manager.set_speaker_muted(False)
    assert manager.is_muted is False
    assert manager._sender.muted is False

    # Closing the microphone leaves speaker playback enabled.
    manager.toggle_mute()
    assert manager.is_muted is True
    assert manager.is_speaker_muted is False
    assert manager._sender.muted is True


def test_speaker_toggle_does_not_change_microphone_state(monkeypatch):
    manager = _manager(monkeypatch)
    manager.start()
    manager.set_muted(False)
    manager.set_speaker_muted(False)

    assert manager.toggle_speaker() is True
    assert manager.is_muted is False
    assert manager._sender.muted is False


def test_targets_are_saved_before_microphone_is_opened(monkeypatch):
    manager = _manager(monkeypatch)
    manager.start(targets=[('10.0.0.2', voice_chat.VOICE_UDP_PORT)])

    new_targets = [('10.0.0.3', voice_chat.VOICE_UDP_PORT)]
    manager.update_targets(new_targets)
    manager.set_muted(False)

    assert manager._sender.kwargs['targets'] == new_targets


def test_restart_keeps_manual_mic_and_speaker_choices(monkeypatch):
    manager = _manager(monkeypatch)
    manager.start()
    manager.set_muted(False)
    manager.set_speaker_muted(True)
    manager.stop()
    manager.start()
    assert manager._sender.started
    assert manager._receiver.muted is True
    manager.set_muted(True)
    manager.stop()
    manager.start()
    assert manager._sender is None
    assert manager._receiver.muted is True


def test_four_players_mix_three_remote_voices_without_extending_playback():
    from array import array
    buffer = voice_chat.VoicePlaybackBuffer()
    for player, value in [('a', 1000), ('b', 2000), ('c', 3000)]:
        buffer.push(player, array('h', [value] * voice_chat.SAMPLES_PER_FRAME).tobytes())
    output = array('h', buffer.read(voice_chat.SAMPLES_PER_FRAME))
    assert list(output) == [6000] * voice_chat.SAMPLES_PER_FRAME
    assert not any(buffer.read(voice_chat.SAMPLES_PER_FRAME))


def test_voice_buffer_bounds_delay_clips_and_clears():
    from array import array
    buffer = voice_chat.VoicePlaybackBuffer()
    loud = array('h', [30000] * voice_chat.SAMPLES_PER_FRAME).tobytes()
    for _ in range(20):
        buffer.push('a', loud)
    assert len(buffer._buffers['a']) == voice_chat.FRAME_SIZE_BYTES * 4
    buffer.push('b', loud)
    assert set(array('h', buffer.read(voice_chat.SAMPLES_PER_FRAME))) == {32767}
    buffer.clear()
    assert not any(buffer.read(voice_chat.SAMPLES_PER_FRAME))


def test_opus_decoder_state_is_separate_for_each_speaker(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock
    factory = Mock(side_effect=lambda *args: Mock(decode=Mock(return_value=b'pcm')))
    monkeypatch.setattr(voice_chat, 'OPUS_AVAILABLE', True)
    monkeypatch.setattr(voice_chat, 'opuslib', SimpleNamespace(Decoder=factory), raising=False)
    receiver = voice_chat.VoiceReceiver()
    for player in (b'a', b'b', b'c', b'a'):
        assert receiver._decode_packet(player, b'opus', b'O') == b'pcm'
    assert factory.call_count == 3
    assert receiver._decoders[b'a'].decode.call_count == 2


def test_room_voice_start_keeps_closed_controls_and_is_idempotent(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock
    from launcher_lib.ui import multiplayer_window
    manager = _manager(monkeypatch)
    factory = Mock(return_value=manager)
    monkeypatch.setattr(multiplayer_window, 'PYAUDIO_AVAILABLE', True)
    monkeypatch.setattr(multiplayer_window, 'VoiceChatManager', factory)
    room = SimpleNamespace(
        _audio_allow=True, _voice_manager=None, _my_player_id='me',
        _my_n2n_ip='10.0.0.1', _voice_mic_muted=True,
        _voice_speaker_muted=True, _get_voice_targets=lambda: [],
        _add_chat_system_msg=Mock())
    for _ in range(2):
        multiplayer_window.MultiPlayerWindow._start_voice_chat(room)
    factory.assert_called_once()
    assert manager.is_muted and manager.is_speaker_muted
    assert manager._sender is None


def test_ingame_speaker_hotkey_respects_current_manual_choice():
    from types import SimpleNamespace
    from unittest.mock import Mock
    from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
    room = SimpleNamespace(_voice_speaker_muted=True,
                           _set_all_teammates_audio_muted=Mock())
    MultiPlayerWindow._toggle_all_teammates_audio(room)
    room._set_all_teammates_audio_muted.assert_called_with(False)
    room._voice_speaker_muted = False
    MultiPlayerWindow._toggle_all_teammates_audio(room)
    room._set_all_teammates_audio_muted.assert_called_with(True)
