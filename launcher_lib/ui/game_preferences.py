"""Shared local keyboard/audio editor for single-player and multiplayer."""
from pathlib import Path
from PyQt5 import QtCore, QtWidgets
from launcher_lib.core.game_preferences import read_section, write_setting, command_name, hotkey_name


class GameKeyButton(QtWidgets.QPushButton):
    changed = QtCore.pyqtSignal(int)

    def __init__(self, code, parent=None):
        super().__init__(parent)
        self.code = code
        self.listening = False
        self.setText(hotkey_name(code))
        self.clicked.connect(self.capture)
        self.setToolTip('点击后按快捷键；退格清除，Esc 取消。支持 Ctrl、Shift、Alt 组合。')

    def capture(self):
        self.listening = True
        self.setText('请按快捷键…')
        self.setFocus()

    def event(self, event):
        # Tab is a game binding too, not focus navigation during capture.
        if getattr(self, 'listening', False) and event.type() == QtCore.QEvent.KeyPress:
            self.keyPressEvent(event)
            return True
        return super().event(event)

    def focusOutEvent(self, event):
        self.listening = False
        self.setText(hotkey_name(self.code))
        super().focusOutEvent(event)

    def keyPressEvent(self, event):
        if not self.listening:
            return super().keyPressEvent(event)
        key = event.key()
        if key in (QtCore.Qt.Key_Control, QtCore.Qt.Key_Shift, QtCore.Qt.Key_Alt, QtCore.Qt.Key_Meta):
            return
        if key == QtCore.Qt.Key_Escape:
            self.listening = False
            self.setText(hotkey_name(self.code))
            return
        vk = int(event.nativeVirtualKey())
        if not vk:
            special = {QtCore.Qt.Key_Return:13, QtCore.Qt.Key_Enter:13, QtCore.Qt.Key_Tab:9,
                       QtCore.Qt.Key_Delete:46, QtCore.Qt.Key_Insert:45, QtCore.Qt.Key_Home:36,
                       QtCore.Qt.Key_End:35, QtCore.Qt.Key_PageUp:33, QtCore.Qt.Key_PageDown:34,
                       QtCore.Qt.Key_Left:37, QtCore.Qt.Key_Up:38, QtCore.Qt.Key_Right:39,
                       QtCore.Qt.Key_Down:40, QtCore.Qt.Key_Space:32}
            vk = special.get(key, key if 48 <= key <= 90 else key - QtCore.Qt.Key_F1 + 112 if QtCore.Qt.Key_F1 <= key <= QtCore.Qt.Key_F24 else 0)
            if event.modifiers() & QtCore.Qt.KeypadModifier and 48 <= key <= 57:
                vk = key - 48 + 96
        if key == QtCore.Qt.Key_Backspace:
            code = 0
        elif not 0 < vk < 256:
            return
        else:
            code = vk
            for modifier, mask in [(QtCore.Qt.ShiftModifier,256),(QtCore.Qt.ControlModifier,512),(QtCore.Qt.AltModifier,1024)]:
                if event.modifiers() & modifier:
                    code |= mask
        self.listening = False
        self.changed.emit(code)
        self.setText(hotkey_name(self.code))


class GamePreferences(QtWidgets.QWidget):
    def __init__(self, root, parent=None):
        super().__init__(parent)
        self.root = Path(root)
        layout = QtWidgets.QVBoxLayout(self)
        self.status = QtWidgets.QLabel('修改后立即保存到本机 INI；下次启动游戏生效。缺失的音量项显示 100%。')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.tabs = QtWidgets.QTabWidget()
        self.tabs.setMinimumHeight(320)
        self.setStyleSheet("QLabel { color: #e0e0e0; } QPushButton { color: #FFD400; background: #241414; padding: 6px; } QTabWidget::pane { border: 1px solid #805020; } QTabBar::tab { color: #e0e0e0; background: #241414; padding: 8px 16px; } QTabBar::tab:selected { color: #FFD400; background: #501414; }")
        layout.addWidget(self.tabs)
        self.editors = {}
        self.sliders = {}
        self.reload()

    def ini_path(self, name):
        path = self.root / name
        if not path.exists() and self.root.exists():
            return next((p for p in self.root.iterdir() if p.name.lower() == name.lower()), path)
        return path

    def save(self, path, section, key, value):
        try:
            write_setting(path, section, key, value)
        except (OSError, ValueError) as exc:
            self.status.setText('保存失败：' + str(exc))
            return False
        self.status.setText('已保存到 ' + path.name)
        return True

    def reload(self):
        self.editors.clear()
        self.sliders.clear()
        while self.tabs.count():
            page = self.tabs.widget(0)
            self.tabs.removeTab(0)
            page.deleteLater()
        keyboard = self.ini_path('KeyboardMD.ini')
        content = QtWidgets.QWidget()
        form = QtWidgets.QFormLayout(content)
        for key, value in read_section(keyboard, 'Hotkey').items():
            try:
                code = int(value)
            except ValueError:
                continue
            button = GameKeyButton(code)
            def update(code, key=key, button=button):
                if self.save(keyboard, 'Hotkey', key, code):
                    button.code = code
            button.changed.connect(update)
            self.editors[key] = button
            form.addRow(command_name(key), button)
        if not self.editors:
            form.addRow(QtWidgets.QLabel('未找到快捷键配置，请先在游戏中保存一次快捷键设置。'))
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        self.tabs.addTab(scroll, '键盘设置')
        audio = self.ini_path('RA2MD.INI')
        values = {k.lower():v for k,v in read_section(audio, 'Audio').items()}
        page = QtWidgets.QWidget()
        form = QtWidgets.QFormLayout(page)
        for key, title in [('SoundVolume','游戏音效'),('VoiceVolume','单位语音'),('ScoreVolume','游戏音乐')]:
            row = QtWidgets.QWidget()
            line = QtWidgets.QHBoxLayout(row)
            slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
            slider.setRange(0,100)
            try:
                value = max(0,min(100,round(float(values.get(key.lower(),'1'))*100)))
            except (ValueError, OverflowError):
                value = 100
            slider.setValue(value)
            label = QtWidgets.QLabel(str(value)+'%')
            line.addWidget(slider)
            line.addWidget(label)
            slider.valueChanged.connect(lambda value, label=label: label.setText(str(value)+'%'))
            slider.valueChanged.connect(lambda value, key=key: self.save(audio,'Audio',key,format(value/100,'.6f')))
            self.sliders[key] = slider
            form.addRow(title,row)
        self.tabs.addTab(page, '声音设置')
