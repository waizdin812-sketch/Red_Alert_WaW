"""On-demand FinalAlert 2 editor page."""
import logging
import os
from pathlib import Path
from time import perf_counter

from PyQt5.QtCore import QThread, QTimer, Qt, pyqtSignal
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit,
                             QListWidget, QMenu, QMenuBar, QMessageBox, QPushButton,
                             QVBoxLayout, QWidget)


_MENU_ZH = {
    'Paste structures': '粘贴建筑',
    'Paste vehicles': '粘贴车辆',
    'Paste aircraft': '粘贴飞行器',
    'Paste infantry': '粘贴步兵',
    'Paste terrain objects': '粘贴地形摆件',
    'Paste smudges': '粘贴污迹',
    'Tunnel paths': '隧道路线',
    'Map bounds': '地图边界',
    'Map credits': '地图矿物价值',
    'Overwrite existing': '覆盖已有覆盖物',
    'Property presets': '格式预设',
    'Stop property brush': '停止格式刷',
    'Building property brush': '建筑格式刷',
    'Vehicle property brush': '车辆格式刷',
    'Infantry property brush': '步兵格式刷',
    'Aircraft property brush': '飞行器格式刷',
    'Lighting preview': '光照沙盒',
    'No lighting': '无光照',
    'Normal lighting': '默认光照',
    'Lightning lighting': '闪电光照',
    'Dominator lighting': '心控光照',
    'Paste options': '粘贴选项',
    'Paste tiles': '粘贴地块',
    'Paste height': '粘贴高度',
    'Paste overlays': '粘贴覆盖物',
    'Framework mode': '框架模式',
    'Layers': '图层',
    'Overlays': '覆盖物',
    'Structures': '建筑',
    'Base nodes': '基地节点',
    'Vehicles': '车辆',
    'Aircraft': '飞行器',
    'Infantry': '步兵',
    'Terrain objects': '地形摆件',
    'Smudges': '地表污迹',
    'Cell tags': '单元标签',
    'Waypoints': '路径点',
    'File': '文件',
    'Edit': '编辑',
    'Terrain': '地形',
    'Map tools': '地图工具',
    'Options': '选项',
    'Help': '帮助',
    'New': '新建',
    'Open': '打开',
    'Save': '保存',
    'Save as': '另存为',
    'Check map': '检查地图',
    'Quit': '退出',
    'Undo': '撤销',
    'Redo': '重做',
    'Copy': '复制',
    'Copy whole map': '复制整张地图',
    'Paste': '粘贴',
    'Paste centered': '居中粘贴',
    'Map': '地图设置',
    'Basic': '基本设置',
    'Special flags': '特殊标记',
    'Lighting': '光照设置',
    'Singleplayer settings': '单人任务设置',
    'Houses': '所属方',
    'Local variables (Locals)': '局部变量',
    'Trigger editor': '触发编辑器',
    'Tag editor': '标签编辑器',
    'Scripts': '脚本',
    'Taskforces': '特遣部队',
    'Teams': '作战小队',
    'AI Triggers': 'AI 触发',
    'AI Trigger enabling': '启用 AI 触发',
    'INI editing': '编辑 INI',
    'Raise ground': '抬高地形',
    'Lower ground': '降低地形',
    'Flatten ground': '平整地形',
    'Hide tileset': '隐藏地块组',
    'Show every tileset': '显示所有地块组',
    'Hide single field': '隐藏单格',
    'Show all fields': '显示所有格子',
    'Raise single tile (Be careful!)': '抬高单个地块（慎用）',
    'Lower single tile (Be careful!)': '降低单个地块（慎用）',
    'Change map height': '调整地图高度',
    'Autocreate shores': '自动生成岸线',
    'Auto level using cliffs': '按悬崖自动平整',
    'Paint cliff front': '绘制正面悬崖',
    'Paint cliff back': '绘制背面悬崖',
    'Search Waypoint': '查找路径点',
    'Tool Scripts': '工具脚本',
    'Settings': '设置',
    'Show minimap': '显示小地图',
    'Easy mode': '简易模式',
    'Sounds': '音效',
    'Show Building Outline': '显示建筑轮廓',
    'Disable AutoShore': '关闭自动岸线',
    'Disable AutoLat': '关闭自动地表过渡',
    'Disable Slope Correction': '关闭坡地校正',
    'Smooth zoom': '平滑缩放',
    'Use default mouse cursor': '使用默认鼠标指针',
    'Manual': '手册',
    'Info': '关于',
    'Tip of the day': '每日提示',
    'Show logs': '查看日志',
}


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
        self.tools = QWidget(self)
        self.tools.setObjectName('mapEditorTools')
        self.tools.setStyleSheet("""
            QWidget#mapEditorTools { background: #252124; }
            QWidget#mapEditorTools QPushButton {
                color: #f2e6d4; background: #3a3033;
                border: 1px solid #705356; padding: 3px 10px;
            }
            QWidget#mapEditorTools QPushButton:hover { background: #663631; }
            QWidget#mapEditorTools QMenu { color: #f2e6d4; background: #292427; }
            QWidget#mapEditorTools QMenu::item:selected { background: #663631; }
        """)
        tool_layout = QHBoxLayout(self.tools)
        tool_layout.setContentsMargins(4, 3, 4, 3)
        for label, handler in (
            ('框架模式', lambda: self._editor.command(40115)),
            ('地形管理器', self._open_terrain_manager),
            ('属性查看', lambda: self._editor.command(40232)),
        ):
            button = QPushButton(label, self.tools)
            button.clicked.connect(handler)
            tool_layout.addWidget(button)
        brush = QPushButton('格式刷', self.tools)
        brush_menu = QMenu(brush)
        for label, command in (('建筑', 40218), ('车辆', 40219), ('步兵', 40220),
                               ('飞行器', 40221), ('停止格式刷', 40217)):
            brush_menu.addAction(label, lambda cmd=command: self._editor.command(cmd))
        brush.setMenu(brush_menu)
        tool_layout.addWidget(brush)
        tool_layout.addStretch()
        self.tools.hide()
        layout.addWidget(self.tools)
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
        self._schedule_native_editor(map_path)

    def _open_local_editor(self):
        from launcher_lib.core.map_editor import launch_local_fa2sp
        try:
            process = launch_local_fa2sp()
        except OSError:
            logging.exception('[MapEditor] Could not start local FA2sp')
            QMessageBox.warning(self, '地图编辑器', '无法启动本机中文版 FA2sp。')
        else:
            if process is None:
                QMessageBox.information(self, '地图编辑器', '找不到本机中文版 FA2sp。')

    def _schedule_native_editor(self, map_path):
        # Let Qt paint the status message before the native DLL starts. The
        # embedded HWND is created and serviced on the Qt GUI thread.
        generation = self._generation
        QTimer.singleShot(50, lambda: self._start_native_editor(map_path, generation))

    def _start_native_editor(self, map_path, generation):
        if generation != self._generation or not self.isVisible():
            return
        started = perf_counter()
        logging.info('[MapEditor] Starting FA2sp, open_map=%s', map_path is not None)
        try:
            from launcher_lib.core.fa2sp import HostedEditor
            self._editor = HostedEditor(int(self.surface.winId()), self.root, map_path)
        except Exception as exc:
            logging.exception('[MapEditor] FA2sp initialization failed')
            self.message.setText(f'无法打开 FA2sp：{exc}')
            return
        self._fill_menu(self.menus, ())
        self.menus.addAction('地形管理器', self._open_terrain_manager)
        self.menus.addAction('打开本机中文版 FA2sp', self._open_local_editor)
        self.menus.show()
        self.tools.show()
        self.message.hide()
        self.layout().invalidate()
        self.layout().activate()
        self._resize_editor()
        logging.info('[MapEditor] FA2sp ready in %.2fs', perf_counter() - started)

    def _open_terrain_manager(self):
        editor = self._editor
        if editor is None:
            return
        combo, names, current = editor.terrain_tilesets()
        if not names:
            QMessageBox.information(self, '地形管理器', '请先打开或新建地图。')
            return
        dialog = QDialog(self)
        dialog.setWindowTitle('地形管理器')
        dialog.resize(720, 520)
        dialog.setMinimumSize(480, 360)
        dialog.setStyleSheet("""
            QDialog { background: #20242b; }
            QLabel, QLineEdit, QListWidget, QPushButton { color: #f5f7fa; }
            QLineEdit, QListWidget { background: #151a21; border: 1px solid #677485;
                                    font-size: 16px; padding: 6px; }
            QListWidget::item { padding: 5px; }
            QListWidget::item:selected { background: #305983; color: white; }
            QPushButton { background: #334052; padding: 7px 15px; }
        """)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel('选择地块组，在下方地形面板中绘制'))
        search = QLineEdit(dialog)
        search.setPlaceholderText('搜索地块组编号或名称')
        layout.addWidget(search)
        groups = QListWidget(dialog)
        groups.addItems(names)
        groups.setCurrentRow(max(0, current))
        content = QHBoxLayout()
        content.addWidget(groups, 1)
        preview = QLabel(dialog)
        preview.setAlignment(Qt.AlignCenter)
        preview.setMinimumSize(180, 192)
        content.addWidget(preview)
        layout.addLayout(content, 1)

        def show_preview(row):
            preview.clear()
            if row < 0 or self._editor is not editor:
                return
            group = names[row].split(maxsplit=1)[0]
            image = editor.terrain_thumbnail(int(group)) if group.isdecimal() else None
            if image is not None and not image.isNull():
                preview.setPixmap(QPixmap.fromImage(image))
            else:
                preview.setText('暂无地块预览')

        groups.currentRowChanged.connect(show_preview)
        show_preview(groups.currentRow())

        def filter_groups(query):
            query = query.casefold().strip()
            for index, name in enumerate(names):
                groups.item(index).setHidden(query not in name.casefold())
            selected = groups.currentItem()
            if selected is None or selected.isHidden():
                groups.setCurrentRow(next(
                    (index for index in range(groups.count()) if not groups.item(index).isHidden()),
                    -1,
                ))

        search.textChanged.connect(filter_groups)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, dialog)
        buttons.button(QDialogButtonBox.Ok).setText('选择地块组')
        buttons.button(QDialogButtonBox.Cancel).setText('取消')
        groups.currentRowChanged.connect(
            lambda row: buttons.button(QDialogButtonBox.Ok).setEnabled(row >= 0)
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        groups.itemDoubleClicked.connect(dialog.accept)
        layout.addWidget(buttons)
        if dialog.exec_() and self._editor is editor and groups.currentItem():
            if not groups.currentItem().isHidden():
                editor.select_terrain_tileset(combo, groups.currentRow())

    def _fill_menu(self, parent, path):
        parent.clear()
        editor = self._editor
        if editor is None:
            return
        for index, label, has_children, command, state in editor.menu_items(path):
            if not has_children and state & 0x800:  # Popup states also encode the item count here.
                parent.addSeparator()
                continue
            caption, separator, shortcut = label.partition('\t')
            translated = _MENU_ZH.get(caption.replace('&', ''))
            if translated is not None:
                label = translated + separator + shortcut
            if has_children:
                menu = parent.addMenu(label)
                menu.aboutToShow.connect(
                    lambda m=menu, p=(*path, index): self._fill_menu(m, p))
                action = menu.menuAction()
            else:
                action = parent.addAction(label)
                action.triggered.connect(lambda checked=False, cmd=command: editor.command(cmd))
                if state & 8 or 40200 <= command <= 40231:
                    action.setCheckable(True)
                    action.setChecked(bool(state & 8))
            action.setEnabled(not (state & 3))

    def _resize_editor(self):
        if self._editor:
            self._editor.resize()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self._resize_editor)

    def stop(self):
        self.tools.hide()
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
