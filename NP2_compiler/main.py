"""Desktop interface for selecting and exporting NPSE game patches."""

import sys
from pathlib import Path

from PyQt5.QtCore import QSettings, QThread, Qt, pyqtSignal
from PyQt5.QtGui import QFont, QIcon
from PyQt5.QtWidgets import (
    QApplication, QComboBox, QCheckBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QMessageBox, QPushButton, QScrollArea, QVBoxLayout,
    QWidget,
)

from NP2_compiler.profiles import SAMPLES, inspect_image
from NP2_compiler.compiler import PATCH_DETAILS, PATCH_ORDER, export_game, release_image
from NP2_compiler.patch.patch_exe import DEFAULT_PATCH_LIST, PATCHES


BUG_FIX_PATCHES = frozenset({
    'observer_flags', 'sidebar_rows', 'chmcv_landing',
    'quiet_radiation', 'parachute_mutation', 'particle_faces',
    'rocker_owner', 'team_sensor', 'spawn_cloak', 'missile_waypoint',
    'ai_airstrike_stop', 'upgrade_limit', 'shift_limit', 'np2_long_ini',
    'ai_traffic_jam',
    'fix_invisible', 'ai_trigger_modify', 'ai_ignore_neutral',
    'ai_superweapon_targeting', 'stale_ai_candidate_guard',
    'psychic_sensor_line_guard', 'tesla_transport', 'animation_repair',
    'temporal_legionnaire_ie', 'temporal_target_guard',
    'aa_underground_target',
    'bunker_undeploy_eject', 'strafe_retarget',
})


class ExportWorker(QThread):
    exported = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, source, destination, version, selected, parent):
        super().__init__(parent)
        self.args = source, destination, version, selected

    def run(self):
        try:
            path = export_game(*self.args)
        except Exception as exc:
            self.failed.emit(str(exc))
        else:
            self.exported.emit(path)


class CompilerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.source = release_image()
        self.worker = None
        self.setWindowTitle('NP2 Compiler')
        self.resize(1060, 690)
        self.setMinimumSize(740, 480)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel('NP2 Compiler')
        title.setObjectName('title')
        layout.addWidget(title)
        source_label = (f'基础镜像  {self.source}' if not getattr(sys, 'frozen', False)
                        else '基础镜像  NPSE 2.0 #359（程序内置）')
        source = QLabel(source_label)
        source.setWordWrap(True)
        source.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(source)

        presets = QHBoxLayout()
        presets.addWidget(QLabel('查看版本'))
        self.profiles = QComboBox()
        self.profiles.addItem('自定义')
        self.profiles.setAccessibleName('查看版本')
        self.profiles.setMinimumContentsLength(20)
        self.profiles.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.settings = QSettings('RedAlertWaW', 'NP2Compiler')
        self.samples = {}
        for sample, title in zip(SAMPLES, ('基础镜像', '历史样本', '历史样本', '修复前', '高分辨率修复版', '国旗与出厂保护版', '阵营徽标与国旗版', '盟军联合进攻版', '防空支援版', '射程控制版', '基地回防版', '时空目标修复版', '载员回防版')):
            self.add_profile(sample, title)
        for digest in self.settings.value('imports', [], type=list):
            record = self.settings.value('sample/' + digest, [], type=list)
            if len(record) == 4 and set((record[2] + " " + record[3]).split()) <= PATCHES.keys():
                self.add_profile(tuple(record), '本机记录')
        self.profiles.currentIndexChanged.connect(self.show_profile)
        presets.addWidget(self.profiles, 1)
        browse = QPushButton('从 EXE 识别…')
        browse.clicked.connect(self.import_profile)
        presets.addWidget(browse)
        self.count = QLabel()
        presets.addWidget(self.count)
        layout.addLayout(presets)

        self.items = {}
        panels = QHBoxLayout()
        panels.setSpacing(12)
        for heading, is_bug_fix in (('修复 BUG', True), ('新增功能', False)):
            names = [name for name in PATCH_ORDER if (name in BUG_FIX_PATCHES) == is_bug_fix]
            panels.addWidget(self.patch_panel(heading, names), 1)
        layout.addLayout(panels, 1)

        controls = QHBoxLayout()
        self.defaults_button = QPushButton('恢复默认勾选')
        self.clear_button = QPushButton('取消勾选')
        self.defaults_button.clicked.connect(lambda: self.reset_selection(DEFAULT_PATCH_LIST))
        self.clear_button.clicked.connect(lambda: self.reset_selection(()))
        controls.addWidget(self.defaults_button)
        controls.addWidget(self.clear_button)
        controls.addStretch()
        version_label = QLabel('导出版本号')
        self.version = QLineEdit('359')
        self.version.setMaxLength(4)
        self.version.setFixedWidth(90)
        self.version.setAccessibleName('版本号')
        controls.addWidget(version_label)
        controls.addWidget(self.version)
        self.export_button = QPushButton('导出 EXE…')
        self.export_button.setObjectName('export')
        self.export_button.clicked.connect(self.choose_output)
        controls.addWidget(self.export_button)
        layout.addLayout(controls)
        self.status = QLabel('可直接导出，也可先勾选需要的补丁。')
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.status)
        self.set_selection(DEFAULT_PATCH_LIST)

    def patch_panel(self, heading, names):
        panel = QFrame()
        panel.setObjectName('patchPanel')
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        title = QLabel(heading)
        title.setObjectName('patchHeading')
        layout.addWidget(title)

        scroll = QScrollArea()
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName('patchContent')
        rows = QVBoxLayout(content)
        rows.setContentsMargins(0, 0, 0, 0)
        rows.setSpacing(0)
        for name in names:
            entry = PATCH_DETAILS.get(name)
            if entry is None:
                entry = (name, PATCHES[name].__doc__ or '')
            label, detail = entry
            row = QFrame()
            row.setObjectName('patchRow')
            row_layout = QVBoxLayout(row)
            row_layout.setContentsMargins(12, 8, 12, 9)
            row_layout.setSpacing(3)
            checkbox = QCheckBox(label)
            checkbox.setToolTip(name)
            checkbox.clicked.connect(self.customize)
            row_layout.addWidget(checkbox)
            description = QLabel(detail.strip())
            description.setWordWrap(True)
            description.setIndent(20)
            row_layout.addWidget(description)
            rows.addWidget(row)
            self.items[name] = checkbox
        rows.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)
        return panel

    def add_profile(self, sample, title, remember=False):
        version, digest, current, legacy = sample
        if digest not in self.samples:
            self.samples[digest] = sample
            total = len(current.split()) + len(legacy.split())
            self.profiles.addItem(f'{version} · {title} · {total} 项 · {digest[:8]}', digest)
            if remember:
                imports = self.settings.value('imports', [], type=list)
                self.settings.setValue('sample/' + digest, list(sample))
                self.settings.setValue('imports', [digest] + imports[:49])
        return self.profiles.findData(digest)

    def show_profile(self, index):
        if index <= 0:
            return
        version, digest, current, legacy = self.samples[self.profiles.itemData(index)]
        self.version.setText(version)
        self.set_selection(current.split() + legacy.split(), legacy.split())
        note = '导出将使用当前实现。' if legacy else ''
        self.status.setText(f'#{version}  已识别 {len(current.split())} 项当前补丁，'
                            f'{len(legacy.split())} 项旧版补丁。{note} 未识别的改动不会随导出保留。')

    def import_profile(self):
        path, _ = QFileDialog.getOpenFileName(self, '选择 NPSE 镜像', '', '游戏程序 (*.exe)')
        if path:
            try:
                self.select_image(path)
            except Exception as exc:
                QMessageBox.warning(self, '识别失败', str(exc))

    def select_image(self, path):
        sample = inspect_image(path)
        index = self.add_profile(sample, '本机导入', True)
        if index == self.profiles.currentIndex():
            self.show_profile(index)
        else:
            self.profiles.setCurrentIndex(index)

    def on_exported(self, path):
        try:
            self.select_image(path)
        except Exception as exc:
            self.status.setText(f'已导出 {path}，读取版本清单失败 {exc}')
            return
        self.status.setText(f'已导出  {path}')

    def customize(self):
        if self.profiles.currentIndex():
            for name, item in self.items.items():
                item.setText(PATCH_DETAILS[name][0])
        self.profiles.setCurrentIndex(0)
        self.count.setText(f'已选 {sum(c.isChecked() for c in self.items.values())} 项')
        self.status.setText('自定义选择，导出时使用当前补丁实现。')

    def reset_selection(self, names):
        self.set_selection(names)
        self.customize()

    def set_selection(self, names, legacy=()):
        for name, item in self.items.items():
            item.setText(PATCH_DETAILS[name][0] + (' 〔旧版〕' if name in legacy else ''))
            item.setChecked(name in names)
        self.count.setText(f'已选 {len(names)} 项')

    def choose_output(self):
        version = self.version.text().strip()
        if not version or any(digit not in '0123456789' for digit in version):
            self.status.setText('请输入 1–4 位数字版本号。')
            self.version.setFocus()
            return
        selected = tuple(name for name, item in self.items.items() if item.isChecked())
        output, _ = QFileDialog.getSaveFileName(
            self, '导出游戏 EXE', str(Path.home() / f'gamemd-{version}.exe'),
            '可执行程序 (*.exe)')
        if output:
            self.start_export(output, version, selected)

    def start_export(self, output, version, selected):
        self.centralWidget().setEnabled(False)
        self.status.setText(f'正在生成 #{version}，已选 {len(selected)} 项补丁…')
        self.worker = ExportWorker(self.source, output, version, selected, self)
        self.worker.exported.connect(self.on_exported)
        self.worker.failed.connect(self.report_error)
        self.worker.finished.connect(self.finish_export)
        self.worker.start()

    def report_error(self, message):
        self.status.setText('导出失败')
        QMessageBox.warning(self, '导出失败', message)

    def finish_export(self):
        self.worker.deleteLater()
        self.worker = None
        self.centralWidget().setEnabled(True)

    def closeEvent(self, event):
        if self.worker is not None:
            event.ignore()
        else:
            super().closeEvent(event)


def main():
    # Reproduce the full selection from the packaged binary in regression runs.
    if sys.argv[1:2] == ['--export-all-compatible']:
        if len(sys.argv) != 4 or Path(sys.argv[3]).exists():
            return 2
        export_game(release_image(), sys.argv[3], sys.argv[2],
                    set(PATCHES) - {'animation_repair'})
        return 0
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setFont(QFont('Microsoft YaHei UI', 10))
    icon = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent)) / 'RA2MD.ico'
    app.setWindowIcon(QIcon(str(icon)))
    app.setStyleSheet("""
        QMainWindow, QMainWindow > QWidget { background: #eef2f6; color: #17283a; }
        QLabel { color: #34485e; }
        QLabel#title { color: #102538; font-size: 26pt; font-weight: 700; }
        QFrame#patchPanel { background: white; border: 1px solid #becbd8; }
        QLabel#patchHeading { background: #dbe5ef; color: #17283a;
                              padding: 10px 12px; font-weight: 600; }
        QWidget#patchContent { background: white; }
        QFrame#patchRow { border-bottom: 1px solid #e2e9f0; }
        QCheckBox { color: #17283a; font-weight: 600; spacing: 6px; }
        QLineEdit, QComboBox { background: white; border: 1px solid #aab9cc; padding: 6px; }
        QPushButton { color: #19324a; background: white; border: 1px solid #aab9cc;
                      border-radius: 4px; padding: 7px 12px; }
        QPushButton:hover { background: #dceaf6; }
        QPushButton#export { color: white; background: #235985; border-color: #235985; }
        QPushButton#export:hover { background: #18466a; }
        QPushButton:disabled, QPushButton#export:disabled { color: #537086; background: #dce5ee; }
    """)
    window = CompilerWindow()
    window.show()
    return app.exec_()


if __name__ == '__main__':
    sys.exit(main())
