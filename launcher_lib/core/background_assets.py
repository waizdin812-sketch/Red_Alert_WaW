"""Run data preparation off-thread and deliver results on the owner's Qt thread."""
import logging
import threading

from PyQt5.QtCore import QObject, Qt, pyqtSignal, pyqtSlot


class BackgroundAssets(QObject):
    completed = pyqtSignal(object, object)

    def __init__(self, parent, operation, callback, name='WAWAssets'):
        super().__init__(parent)
        self._callback = callback
        self.completed.connect(self._finish, Qt.QueuedConnection)

        def run():
            try:
                value, error = operation(), None
            except Exception as exc:
                logging.exception('[Assets] %s failed', name)
                value, error = None, exc
            try:
                self.completed.emit(value, error)
            except RuntimeError:
                # The owning window may have closed while decoding.
                pass

        threading.Thread(target=run, name=name, daemon=True).start()

    @pyqtSlot(object, object)
    def _finish(self, value, error):
        try:
            self._callback(value, error)
        finally:
            self._callback = None
            self.deleteLater()
