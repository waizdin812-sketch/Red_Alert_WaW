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
    assert not manager.is_speaker_muted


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
