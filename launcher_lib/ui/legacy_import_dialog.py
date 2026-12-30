"""从旧启动器导入数据的对话框。"""
import logging

from PyQt5 import QtWidgets
from PyQt5.QtCore import Qt, QThread, pyqtSignal

from launcher_lib.core.legacy_import import (
    GAME, PROFILE, SAVES, SETTINGS, ImportCancelled, inspect_source, run_import)


class LegacyImportWorker(QThread):
    progress = pyqtSignal(int)
    status = pyqtSignal(str)

    def __init__(self, info, target, user_config, items, is_inner):
        super().__init__()
        self._args = (info, target, user_config, items)
        self._is_inner = is_inner
        self.cancel_requested = False
        self.error = None
        self.notes = []

    def run(self):
        try:
            self.notes = run_import(
                *self._args, is_inner=self._is_inner, progress=self.progress.emit,
                status=self.status.emit, cancelled=lambda: self.cancel_requested)
        except Exception as exc:
            if not isinstance(exc, ImportCancelled):
                logging.exception('[LegacyImport] failed')
            self.error = exc


class LegacyImportDialog(QtWidgets.QDialog):
    OPTIONS = ((PROFILE, '个人资料'), (SETTINGS, '设置'), (GAME, '游戏文件'), (SAVES, '存档'))

    def __init__(self, target, user_config, *, is_inner=False, game_installed=False,
                 parent=None):
        super().__init__(parent)
        self.target = target
        self.user_config = user_config
        self.is_inner = is_inner
        self.game_installed = game_installed
        self.info = None
        self.worker = None
        self.imported = frozenset()
        self.notes = []

        self.setWindowTitle('从旧启动器导入')
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.setMinimumWidth(620)
        self.setStyleSheet(
            'QDialog { background: #241414; }'
            'QLabel, QCheckBox { color: #f0f0f0; font: 11pt "微软雅黑"; background: transparent; }'
            'QCheckBox:disabled { color: #8a8080; }'
            'QLineEdit { color: #f0f0f0; background: #3a2222; border: 1px solid #6b4444;'
            ' padding: 5px; font: 11pt "微软雅黑"; }'
            'QPushButton { color: #2f3640; background: #f5f6fa; border-radius: 8px;'
            ' padding: 6px 18px; font: 11pt "微软雅黑"; }'
            'QPushButton:hover { color: white; background: #CC0000; }'
            'QPushButton:disabled { color: #8a8080; background: #4a3838; }')
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(12)
        layout.addWidget(QtWidgets.QLabel('选择旧启动器所在的文件夹（StartGame.exe 所在目录）：'))
        row = QtWidgets.QHBoxLayout()
        self.path_edit = QtWidgets.QLineEdit()
        self.path_edit.setReadOnly(True)
        self.browse_button = QtWidgets.QPushButton('浏览…')
        self.browse_button.clicked.connect(self._browse)
        row.addWidget(self.path_edit, 1)
        row.addWidget(self.browse_button)
        layout.addLayout(row)

        self.checks = {}
        for key, title in self.OPTIONS:
            check = QtWidgets.QCheckBox(title)
            check.setEnabled(False)
            check.toggled.connect(self._refresh_start)
            self.checks[key] = check
            layout.addWidget(check)
        note = QtWidgets.QLabel(
            '画面与声音设置（ddraw.ini、RA2MD.INI）不会导入。旧文件夹不会被修改，'
            '导入完成并确认无误后可自行删除。')
        note.setWordWrap(True)
        note.setStyleSheet('color: #c8b0b0; font: 10pt "微软雅黑";')
        layout.addWidget(note)

        self.status_label = QtWidgets.QLabel()
        self.status_label.setWordWrap(True)
        self.status_label.setTextFormat(Qt.PlainText)
        layout.addWidget(self.status_label)
        self.progress_bar = QtWidgets.QProgressBar()
        self.progress_bar.hide()
        layout.addWidget(self.progress_bar)

        buttons = QtWidgets.QHBoxLayout()
        buttons.addStretch(1)
        self.cancel_button = QtWidgets.QPushButton('取消')
        self.cancel_button.clicked.connect(self.reject)
        self.start_button = QtWidgets.QPushButton('开始导入')
        self.start_button.setEnabled(False)
        self.start_button.clicked.connect(self._start)
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.start_button)
        layout.addLayout(buttons)

    def _browse(self):
        path = QtWidgets.QFileDialog.getExistingDirectory(self, '选择旧启动器文件夹')
        if path:
            self.set_source(path)

    def set_source(self, path):
        self.path_edit.setText(path)
        self.info = None
        try:
            self.info = inspect_source(path, self.target)
        except (OSError, ValueError) as exc:
            self._status(str(exc), error=True)
        else:
            self._status('')
        for key, title in self.OPTIONS:
            available = bool(self.info and self.info.available[key])
            detail = self._detail(key) if self.info else ''
            if key == GAME and self.game_installed:
                available, detail = False, '当前启动器已安装游戏，无需导入'
            check = self.checks[key]
            check.setText(f'{title}（{detail}）' if detail else title)
            check.setEnabled(available)
            check.setChecked(available)
        self._refresh_start()

    def _detail(self, key):
        info = self.info
        if not info.available[key]:
            return '旧目录中没有找到' if key != GAME else '旧目录没有完整安装的游戏'
        if key == PROFILE:
            name = f'{info.display_name}：' if info.display_name else ''
            return name + '昵称、头像、用户码、签到、战绩、内测认证'
        if key == SETTINGS:
            return '界面风格、看板娘、首页、快捷键等'
        if key == GAME:
            return f'版本 {info.version}'
        return f'{len(info.saves)} 个文件'

    def _status(self, text, error=False):
        self.status_label.setStyleSheet(
            f'color: {"#ff8080" if error else "#f0f0f0"}; font: 11pt "微软雅黑";')
        self.status_label.setText(text)

    def _selected(self):
        return frozenset(key for key, check in self.checks.items()
                         if check.isEnabled() and check.isChecked())

    def _refresh_start(self):
        self.start_button.setEnabled(self.worker is None and bool(self._selected()))

    def _start(self):
        items = self._selected()
        self.worker = LegacyImportWorker(
            self.info, self.target, self.user_config, items, self.is_inner)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self._status)
        self.worker.finished.connect(lambda: self._finished(items))
        self._set_busy(True)
        self.worker.start()

    def _set_busy(self, busy):
        self.browse_button.setEnabled(not busy)
        for key, check in self.checks.items():
            check.setEnabled(not busy and bool(self.info.available[key])
                             and not (key == GAME and self.game_installed))
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(busy)
        self.cancel_button.setEnabled(True)
        self._refresh_start()

    def _finished(self, items):
        worker, self.worker = self.worker, None
        worker.deleteLater()
        if worker.error is None:
            self.imported = items
            self.notes = worker.notes
            self.accept()
            return
        self._set_busy(False)
        if isinstance(worker.error, ImportCancelled):
            self._status('已取消导入，可以重新开始。')
        else:
            self._status(f'导入失败：{worker.error}', error=True)

    def reject(self):
        if self.worker is not None:
            self.worker.cancel_requested = True
            self.cancel_button.setEnabled(False)
            self._status('正在取消…')
            return
        super().reject()
