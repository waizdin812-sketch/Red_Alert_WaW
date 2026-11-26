"""On-demand FinalAlert 2 editor page."""
import os
from pathlib import Path

from PyQt5.QtCore import QThread, QTimer, Qt, pyqtSignal
from PyQt5.QtWidgets import QLabel, QMenuBar, QVBoxLayout, QWidget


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
        self._editor = None
        self._exports = []
        self._generation = 0
        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        self.menus = QMenuBar(self)
        self.menus.setFixedHeight(self.menus.fontMetrics().height() + 12)
        self.menus.setStyleSheet("QMenuBar { background: #252124; color: #f2e6d4; }"
                                 "QMenuBar::item:selected { background: #663631; }"
                                 "QMenu { background: #292427; color: #f2e6d4; }"
                                 "QMenu::item:selected { background: #663631; }")
        self.menus.hide()
        layout.addWidget(self.menus)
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
        from launcher_lib.core.fa2sp import HostedEditor
        try:
            self._editor = HostedEditor(int(self.surface.winId()), self.root, map_path)
        except (OSError, ValueError) as exc:
            self.message.setText(f'无法打开 FA2sp：{exc}')
            return
        self._fill_menu(self.menus, ())
        self.menus.show()
        self.message.hide()
        self.layout().invalidate()
        self.layout().activate()
        self._resize_editor()

    def _fill_menu(self, parent, path):
        parent.clear()
        editor = self._editor
        if editor is None:
            return
        for index, label, has_children, command, state in editor.menu_items(path):
            if not has_children and state & 0x800:  # Popup states also encode the item count here.
                parent.addSeparator()
                continue
            if not path:
                label = {"File": "文件", "Edit": "编辑", "Terrain": "地形", "Map tools": "地图工具",
                         "Options": "选项", "Help": "帮助"}.get(label.replace("&", ""), label)
            if has_children:
                menu = parent.addMenu(label)
                menu.aboutToShow.connect(
                    lambda m=menu, p=(*path, index): self._fill_menu(m, p))
                action = menu.menuAction()
            else:
                action = parent.addAction(label)
                action.triggered.connect(lambda checked=False, cmd=command: editor.command(cmd))
                if state & 8:  # MF_CHECKED
                    action.setCheckable(True)
                    action.setChecked(True)
            action.setEnabled(not (state & 3))

    def _resize_editor(self):
        if self._editor:
            self._editor.resize()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self._resize_editor)

    def stop(self):
        self.menus.hide()
        self.menus.clear()
        self._generation += 1
        for worker in self._exports:
            worker.requestInterruption()
        if self._editor:
            self._editor.close()
            self._editor = None

    def hideEvent(self, event):
        self.stop()
        super().hideEvent(event)

    def closeEvent(self, event):
        self.stop()
        super().closeEvent(event)
