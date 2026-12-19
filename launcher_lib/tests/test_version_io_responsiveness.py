import os
import time
import json
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QApplication, QWidget

from launcher_lib.core.version_mixin import VersionMixin
from launcher_lib.core.game_update_mixin import GameUpdateMixin
from launcher_lib.ui.multiplayer_window import _run_operation_responsively
from launcher_lib.core.game_update_mixin import _GameUpdateInstallWorker


def test_version_file_operation_keeps_gui_events_running():
    app = QApplication.instance() or QApplication([])
    events = []

    QTimer.singleShot(0, lambda: events.append('processed'))
    result = VersionMixin._run_file_operation(
        lambda: (time.sleep(0.05), 'complete')[1]
    )

    assert result == 'complete'
    assert events == ['processed']


def test_version_verification_reports_each_completed_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cache = tmp_path / 'cache'
    cache.mkdir()
    for name in ('a.mix', 'b.mix'):
        (tmp_path / name).write_bytes(name.encode())
        (cache / name).write_bytes(name.encode())
    game = VersionMixin()
    updates = []
    result = game._verify_root_files(
        ['a.mix', 'b.mix', 'gamemd.exe'], str(cache), '1',
        ignored_names={'gamemd.exe'},
        progress_callback=lambda *args: updates.append(args))
    assert result == ([], [])
    assert updates == [('a.mix', 0, 2), ('a.mix', 1, 2),
                       ('b.mix', 1, 2), ('b.mix', 2, 2)]


def test_version_file_operation_propagates_worker_errors():
    app = QApplication.instance() or QApplication([])

    def fail():
        raise OSError('file operation failed')

    try:
        VersionMixin._run_file_operation(fail)
    except OSError as exc:
        assert str(exc) == 'file operation failed'
    else:
        raise AssertionError('worker error was not propagated')


def test_update_file_operation_keeps_gui_events_running():
    app = QApplication.instance() or QApplication([])
    game = GameUpdateMixin.__new__(GameUpdateMixin)
    events = []

    QTimer.singleShot(0, lambda: events.append('processed'))
    result = game._game_update_run_file_operation(
        lambda: (time.sleep(0.05), 'complete')[1]
    )

    assert result == 'complete'
    assert events == ['processed']


def test_update_install_progress_callbacks_run_on_gui_thread():
    app = QApplication.instance() or QApplication([])
    gui_thread = app.thread()
    callback_threads = []

    class Progress:
        def setProperty(self, *_args):
            callback_threads.append(QThread.currentThread())

    class Label:
        def setText(self, *_args):
            callback_threads.append(QThread.currentThread())

    class Owner:
        def _enable_music_after_mix_update(self):
            pass

        def _game_update_install_files_sync(self, _names, _path, _version,
                                            progress, status, _copy_func):
            progress(70)
            status('installing')

    from PyQt5.QtCore import QThread
    from PyQt5.QtCore import QEventLoop

    owner = Owner()
    worker = _GameUpdateInstallWorker(owner, [], '.', '1', None)
    progress, label = Progress(), Label()
    worker.progress.connect(lambda value: progress.setProperty('value', value))
    worker.status.connect(label.setText)
    loop = QEventLoop()
    worker.finished.connect(loop.quit)
    worker.start()
    loop.exec_()

    assert callback_threads
    assert all(thread == gui_thread for thread in callback_threads)


def test_slow_lobby_validation_keeps_gui_events_running():
    app = QApplication.instance() or QApplication([])
    events = []

    QTimer.singleShot(0, lambda: events.append('processed'))
    result = _run_operation_responsively(
        lambda: (time.sleep(0.05), 'validated')[1]
    )

    assert result == 'validated'
    assert events == ['processed']


def test_version_switch_preserves_files_and_version_state(tmp_path, monkeypatch, caplog):
    import logging
    caplog.set_level(logging.INFO)
    from launcher_lib.core import patch as patch_module

    app = QApplication.instance() or QApplication([])
    monkeypatch.chdir(tmp_path)
    temp_path = tmp_path / '.temp'
    release = temp_path / 'release'
    test = temp_path / 'test'
    base = temp_path / 'base'
    for directory in (release, test, base):
        directory.mkdir(parents=True)

    (tmp_path / 'rules.ini').write_bytes(b'release rules')
    (tmp_path / 'rules.ini_1').write_bytes(b'release rules')
    (release / 'rules.ini_1').write_bytes(b'release rules')
    (test / 'rules.ini_2').write_bytes(b'test rules')
    for directory, version in ((release, '1'), (test, '2')):
        (directory / 'manifest.json').write_text(json.dumps({
            'version': version,
            'files': {'rules.ini': 'unused'},
        }), encoding='utf-8')
    (base / 'manifest.json').write_text(json.dumps({'files': {}}), encoding='utf-8')
    (tmp_path / 'gamemd.exe').write_bytes(b'exe')

    class Patch:
        def __init__(self, *_args, **_kwargs):
            pass

        def ensure(self):
            return True

    monkeypatch.setattr(patch_module, 'PatchExe', Patch)
    class TestGame(VersionMixin, QWidget):
        pass

    game = TestGame()
    game.temp_path = str(temp_path)
    game.current_version = '1'
    game.user_config = object()
    game.paths = SimpleNamespace(gamemd_exe='gamemd.exe', version_filename='version.txt')
    game.ui = SimpleNamespace(label_78=SimpleNamespace(setText=lambda *_args: None))
    game.update_game_ui = None
    game.control_version = lambda: None
    events = []
    QTimer.singleShot(0, lambda: events.append('processed'))

    game._switch_version('1', '1', '2')

    assert (tmp_path / 'rules.ini').read_bytes() == b'test rules'
    assert (tmp_path / 'version.txt').read_text() == '2'
    assert game.current_version == '2'
    assert events == ['processed']
    for stage in ('读取文件清单', '切换前校验', '备份当前文件',
                  '复制目标版本文件', '切换后校验', '应用EXE补丁',
                  '更新版本状态', '清理临时备份'):
        assert f'stage={stage} elapsed=' in caplog.text
    assert 'verify_file=rules.ini root_elapsed=' in caplog.text
    assert 'total_elapsed=' in caplog.text
