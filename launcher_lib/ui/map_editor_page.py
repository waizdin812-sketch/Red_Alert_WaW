"""Lazy native child-window host for the WAW build of World-Altering Editor."""
import json
import os
from pathlib import Path

from PyQt5.QtCore import QProcess, QProcessEnvironment, QThread, QTimer, Qt, pyqtSignal
from PyQt5.QtWidgets import QLabel, QVBoxLayout, QWidget


class _MapExport(QThread):
    completed = pyqtSignal(object, str)

    def __init__(self, root, entry):
        super().__init__()
        self.root, self.entry = root, entry

    def run(self):
        try:
            from launcher_lib.core.map_editor import export_map
            data = None
            entry = dict(self.entry)
            if not entry.get('is_local'):
                from launcher_lib.utils.basereader import MixReader
                for filename in ('expandmd96.mix', 'expandmd94.mix'):
                    if self.isInterruptionRequested():
                        return
                    path = self.root / filename
                    if not path.is_file():
                        continue
                    reader = MixReader(path.read_bytes())
                    for extension in ('.yrm', '.map'):
                        key = reader.filename_to_key(entry['section'] + extension)
                        if key in reader.hash_map:
                            data = reader.read(reader.hash_map[key])
                            entry['map_ext'] = extension
                            break
                    if data:
                        break
            if not self.isInterruptionRequested():
                self.completed.emit(export_map(self.root, entry, data), '')
        except Exception as exc:
            self.completed.emit(None, str(exc))


class MapEditorPage(QWidget):
    def __init__(self, root, parent=None):
        super().__init__(parent)
        self.root = Path(root).resolve()
        self.process = None
        self._closing = []
        self._buffer = ''
        self._exports = []
        self._generation = 0
        self._poll = QTimer(self)
        self._poll.setSingleShot(True)
        self._poll.timeout.connect(self._startup_timeout)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.message = QLabel('正在准备地图编辑器…', self)
        self.message.setStyleSheet('color: white; background: #202020; padding: 12px;')
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        self.surface = QWidget(self)
        self.surface.setAttribute(Qt.WA_NativeWindow)
        self.surface.setStyleSheet('background: #202020;')
        layout.addWidget(self.surface, 1)
        from PyQt5.QtWidgets import QApplication
        QApplication.instance().aboutToQuit.connect(self.stop)

    def open_entry(self, entry=None):
        self.stop()
        if entry is None:
            self.start()
            return
        self.message.show()
        self.message.setText('正在准备地图编辑副本…')
        worker = _MapExport(self.root, entry)
        self._exports.append(worker)
        generation = self._generation

        def completed(path, error):
            if generation != self._generation or not self.isVisible():
                return
            if error:
                self.message.setText('无法打开地图：' + error)
            else:
                self.start(path)

        def finished():
            self._exports.remove(worker)
            worker.deleteLater()

        worker.completed.connect(completed)
        worker.finished.connect(finished)
        worker.start()

    def start(self, map_path=None):
        self.stop()
        self.message.show()
        self.message.setText('正在启动地图编辑器…')
        if os.name != 'nt':
            self.message.setText('地图编辑器的原生嵌入功能需要 Windows。')
            return
        folder = self.root / '.temp' / 'MapEditor'
        executable = folder / 'WorldAlteringEditor.exe'
        try:
            manifest = json.loads((folder / 'waw-embedded.json').read_text(encoding='utf-8'))
            if manifest.get('protocol') != 1 or not executable.is_file():
                raise ValueError('编辑器嵌入版本不匹配')
        except (OSError, ValueError) as exc:
            self.message.setText(f'地图编辑器组件尚未正确安装：{exc}\n请先运行 tools/map_editor/build.py 构建组件。')
            return
        process = QProcess(self)
        self.process = process
        environment = QProcessEnvironment.systemEnvironment()
        environment.insert('WAW_EDITOR_PARENT_HWND', str(int(self.surface.winId())))
        environment.insert('WAW_EDITOR_PARENT_PID', str(os.getpid()))
        environment.insert('WAW_EDITOR_GAME_DIR', str(self.root))
        process.setProcessEnvironment(environment)
        process.setWorkingDirectory(str(folder))
        process.setProcessChannelMode(QProcess.MergedChannels)
        process.readyReadStandardOutput.connect(lambda: self._read_output(process))
        process.errorOccurred.connect(lambda _: self._failed(process))
        process.finished.connect(lambda code, status: self._finished(process, code))
        self._buffer = ''
        process.start(str(executable), [str(map_path)] if map_path else [])
        self._poll.start(120000)

    def _read_output(self, process):
        text = bytes(process.readAllStandardOutput()).decode('utf-8', errors='replace')
        if process is not self.process:
            return
        self._buffer = (self._buffer + text)[-16384:]
        if 'WAW_EDITOR_READY' in self._buffer:
            self._poll.stop()
            self.message.hide()

    def _failed(self, process):
        if process is self.process:
            self._poll.stop()
            self.message.show()
            self.message.setText(f'地图编辑器启动失败：{process.errorString()}')

    def _finished(self, process, code):
        if process is self.process:
            self.process = None
            self._poll.stop()
            self.message.show()
            self.message.setText(f'地图编辑器已退出（{code}）。\n{self._buffer[-2000:]}')
        if process in self._closing:
            self._closing.remove(process)
        process.deleteLater()

    def _startup_timeout(self):
        self.stop()
        self.message.show()
        self.message.setText('地图编辑器启动超时，请检查 .temp/MapEditor/MapEditorLog.log。')

    def stop(self):
        """Kill only our owned editor, without waiting on the launcher UI thread."""
        self._poll.stop()
        self._generation += 1
        for worker in self._exports:
            worker.requestInterruption()
        process, self.process = self.process, None
        if process is not None:
            if process.state() != QProcess.NotRunning:
                self._closing.append(process)
                process.kill()
            else:
                process.deleteLater()

    def hideEvent(self, event):
        self.stop()
        super().hideEvent(event)

    def closeEvent(self, event):
        self.stop()
        super().closeEvent(event)
