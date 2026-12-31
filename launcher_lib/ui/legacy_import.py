"""运行设置页“用户信息导入”：选择旧启动器目录后导入数据。"""
import logging
import os

from PyQt5.QtCore import QEventLoop, Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import QFileDialog, QMessageBox, QProgressDialog

from launcher_lib.core.legacy_import import (
    GAME, PROFILE, SAVES, SETTINGS, ImportCancelled, inspect_source, run_import)
from launcher_lib.utils.game_process import is_game_process_running

TITLE = '用户信息导入'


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

    def cancel(self):
        self.cancel_requested = True

    def run(self):
        try:
            self.notes = run_import(
                *self._args, is_inner=self._is_inner, progress=self.progress.emit,
                status=self.status.emit, cancelled=lambda: self.cancel_requested)
        except Exception as exc:
            if not isinstance(exc, ImportCancelled):
                logging.exception('[LegacyImport] failed')
            self.error = exc


def _describe(info, items, game_installed):
    lines = []
    if PROFILE in items:
        name = f'（{info.display_name}）' if info.display_name else ''
        lines.append(f'· 个人资料{name}：昵称、头像、签到、战绩等')
    if SETTINGS in items:
        lines.append('· 设置：界面风格、看板娘、首页、快捷键等')
    if GAME in items:
        lines.append(f'· 游戏文件：版本 {info.version}')
    elif game_installed:
        lines.append('· 游戏文件：当前启动器已安装游戏，跳过')
    else:
        lines.append('· 游戏文件：旧目录没有完整安装的游戏，跳过')
    lines.append(f'· 存档：{len(info.saves)} 个文件' if SAVES in items else '· 存档：没有找到，跳过')
    return '\n'.join(lines)


def import_from_old_launcher(host):
    if (getattr(host, '_game_update_downloading', False)
            or getattr(host, '_game_update_install_worker', None) is not None):
        QMessageBox.information(host, TITLE, '正在下载或安装游戏，请完成后再导入。')
        return
    if is_game_process_running():
        QMessageBox.information(host, TITLE, '请先退出正在运行的游戏，再导入旧数据。')
        return
    path = QFileDialog.getExistingDirectory(host, '选择旧启动器所在的文件夹')
    if not path:
        return
    target = os.getcwd()
    try:
        info = inspect_source(path, target)
    except (OSError, ValueError) as exc:
        QMessageBox.warning(host, TITLE, str(exc))
        return
    game_installed = getattr(host, 'first_run', '0') == '0'
    items = {key for key, available in info.available.items()
             if available and not (key == GAME and game_installed)}
    if QMessageBox.question(
            host, TITLE,
            f'将从以下目录导入：\n{info.root}\n\n{_describe(info, items, game_installed)}\n\n'
            '当前启动器的个人资料和设置会被替换。画面与声音设置（ddraw.ini、RA2MD.INI）不导入，'
            '旧目录不会被修改。是否继续？',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes) != QMessageBox.Yes:
        return

    dialog = QProgressDialog('正在准备导入…', '取消', 0, 100, host)
    dialog.setWindowTitle(TITLE)
    dialog.setWindowModality(Qt.WindowModal)
    dialog.setMinimumWidth(420)
    dialog.setMinimumDuration(0)
    dialog.setAutoClose(False)
    dialog.setAutoReset(False)
    worker = LegacyImportWorker(
        info, target, host.user_config, items, getattr(host, 'is_inner', False))
    worker.progress.connect(dialog.setValue)
    worker.status.connect(dialog.setLabelText)
    dialog.canceled.connect(worker.cancel)
    loop = QEventLoop()
    worker.finished.connect(loop.quit)
    dialog.show()
    worker.start()
    loop.exec_()
    worker.wait()
    dialog.canceled.disconnect(worker.cancel)
    dialog.close()
    dialog.deleteLater()

    if isinstance(worker.error, ImportCancelled):
        QMessageBox.information(host, TITLE, '已取消导入，个人资料和设置没有改动。')
        return
    if worker.error is not None:
        QMessageBox.warning(host, TITLE, f'导入失败：{worker.error}')
        return
    notes = ''.join(f'\n· {note}' for note in worker.notes)
    QMessageBox.information(
        host, TITLE, '导入完成，启动器即将关闭，请重新打开后使用。' + notes)
    host.close()
