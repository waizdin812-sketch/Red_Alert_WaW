"""Run the shared game executable patch transaction without blocking Qt."""
from PyQt5.QtCore import QObject, QThread, pyqtSignal

_workers = set()


class PagePatchPreparation(QObject):
    """Prepare on page entry; launch requests only consume the result."""

    def __init__(self, exe_path, user_config):
        super().__init__()
        self.exe_path = exe_path
        self.user_config = user_config
        self.worker = None
        self.result = (False, '请重新进入页面以准备游戏补丁')
        self._callbacks = []

    def prepare(self):
        if self.worker is not None:
            return
        import os
        from launcher_lib.utils.game_process import is_game_process_running
        if is_game_process_running(game_root=os.path.dirname(self.exe_path)):
            return
        self.result = None
        self.worker = PatchWorker(self.exe_path, self.user_config)
        self.worker.completed.connect(self._completed)
        self.worker.start()

    def when_ready(self, callback):
        if self.result is None:
            self._callbacks.append(callback)
        else:
            # Let protect_start reserve its deferred state before completion.
            from PyQt5.QtCore import QTimer
            result = self.result
            QTimer.singleShot(0, lambda: callback(*result))

    def _completed(self, success, error):
        import logging
        self.worker = None
        self.result = (success, error)
        if not success:
            logging.error('[PagePatchPreparation] path=%s reason=%s', self.exe_path, error)
        callbacks, self._callbacks = self._callbacks, []
        for callback in callbacks:
            callback(success, error)


class PatchWorker(QThread):
    completed = pyqtSignal(bool, str)

    def __init__(self, exe_path, user_config, parent=None):
        super().__init__(parent)
        self.exe_path = exe_path
        self.user_config = user_config
        self.diagnostic_thread_id = None

    def start(self, *args, **kwargs):
        # Keep the QThread alive if its UI owner closes while patching.
        _workers.add(self)
        self.finished.connect(lambda worker=self: _workers.discard(worker))
        super().start(*args, **kwargs)

    def run(self):
        import threading
        self.diagnostic_thread_id = threading.get_ident()
        try:
            from .patch_exe import PatchExe

            patcher = PatchExe(self.exe_path, self.user_config)
            success = patcher.ensure()
            self.completed.emit(bool(success), '' if success else
                                (patcher.last_error or '游戏补丁准备失败'))
        except Exception as exc:
            self.completed.emit(False, str(exc))
        finally:
            self.diagnostic_thread_id = None

