from types import SimpleNamespace


def test_game_process_detection_uses_running_processes_and_filters_status(monkeypatch):
    from launcher_lib.core import helpers

    class FakeProcess:
        def __init__(self, name, status, exe=None, cwd=None):
            self.info = {'name': name, 'status': status, 'exe': exe, 'cwd': cwd}

    processes = [
        FakeProcess('gamemd.exe', 'stopped'),
        FakeProcess('GAMEMD.EXE', 'running', cwd='/game'),
    ]
    monkeypatch.setattr(helpers.psutil, 'process_iter', lambda fields: processes)

    assert helpers.is_game_process_running(game_root='/game')


def test_game_process_detection_ignores_other_directories(monkeypatch):
    from launcher_lib.core import helpers

    process = SimpleNamespace(info={
        'name': 'gamemd.exe', 'status': 'running',
        'exe': '/other/gamemd.exe', 'cwd': '/other',
    })
    monkeypatch.setattr(helpers.psutil, 'process_iter', lambda fields: [process])

    assert not helpers.is_game_process_running(game_root='/game')
