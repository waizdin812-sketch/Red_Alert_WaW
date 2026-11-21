"""Run the shared game executable patch transaction without blocking Qt."""
from PyQt5.QtCore import QThread, pyqtSignal

_workers = set()


class PatchWorker(QThread):
    completed = pyqtSignal(bool, str)

    def __init__(self, exe_path, user_config, parent=None):
        super().__init__(parent)
        self.exe_path = exe_path
        self.user_config = user_config

    def start(self, *args, **kwargs):
        # Keep the QThread alive if its UI owner closes while patching.
        _workers.add(self)
        self.finished.connect(lambda worker=self: _workers.discard(worker))
        super().start(*args, **kwargs)

    def run(self):
        try:
            from .patch_exe import PatchExe

            patcher = PatchExe(self.exe_path, self.user_config)
            success = patcher.ensure()
            self.completed.emit(bool(success), '' if success else
                                (patcher.last_error or '游戏补丁准备失败'))
        except Exception as exc:
            self.completed.emit(False, str(exc))

