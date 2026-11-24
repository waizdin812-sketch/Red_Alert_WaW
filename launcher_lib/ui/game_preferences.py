"""Shared local keyboard/audio editor for single-player and multiplayer."""
from pathlib import Path
import re
from PyQt5 import QtCore, QtWidgets
from launcher_lib.core.game_preferences import read_section, write_setting, command_name, hotkey_name
from launcher_lib.ui.settings_sections import build_option_group


HIDDEN_HOTKEYS = re.compile(r'(?:TeamCreate_|TeamCenter_|TeamAddSelect_|Taunt_|View)[0-9]+', re.IGNORECASE)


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
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)
        self.save_error = QtWidgets.QLabel()
        self.save_error.setStyleSheet("color: #e0e0e0;")
        self.save_error.setWordWrap(True)
        self.save_error.hide()
        layout.addWidget(self.save_error)
        keyboard_group = build_option_group('键盘设置', '点击按键按钮修改快捷键。')
        self.keyboard_grid = QtWidgets.QGridLayout()
        for column in range(4):
            self.keyboard_grid.setColumnStretch(column, 1)
        keyboard_group.layout().addLayout(self.keyboard_grid)
        layout.addWidget(keyboard_group)

        audio_group = build_option_group('声音设置', '缺失的音量项显示 100%。')
        self.audio_form = QtWidgets.QFormLayout()
        audio_group.layout().addLayout(self.audio_form)
        layout.addWidget(audio_group)
        self.setStyleSheet("GameKeyButton { color: #FFD400; background: #241414; padding: 6px; }")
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
            self.save_error.setText('保存失败：' + str(exc))
            self.save_error.show()
            return False
        self.save_error.hide()
        return True

    def reload(self):
        self.save_error.hide()
        self.editors.clear()
        self.sliders.clear()
        while self.keyboard_grid.count():
            widget = self.keyboard_grid.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        while self.audio_form.rowCount():
            self.audio_form.removeRow(0)

        keyboard = self.ini_path('KeyboardMD.ini')
        for key, value in read_section(keyboard, 'Hotkey').items():
            if HIDDEN_HOTKEYS.fullmatch(key):
                continue
            try:
                code = int(value)
            except ValueError:
                continue
            button = GameKeyButton(code)
            def update(code, key=key, button=button):
                if self.save(keyboard, 'Hotkey', key, code):
                    button.code = code
            button.changed.connect(update)
            row, column = divmod(len(self.editors), 4)
            self.editors[key] = button
            cell = QtWidgets.QWidget()
            cell_layout = QtWidgets.QVBoxLayout(cell)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            cell_layout.setSpacing(2)
            label = QtWidgets.QLabel(command_name(key))
            label.setStyleSheet("color: #e0e0e0;")
            label.setWordWrap(True)
            label.setBuddy(button)
            cell_layout.addWidget(label, 1)
            cell_layout.addWidget(button)
            self.keyboard_grid.addWidget(cell, row, column)
        if not self.editors:
            empty = QtWidgets.QLabel('未找到快捷键配置，请先在游戏中保存一次快捷键设置。')
            empty.setStyleSheet("color: #e0e0e0;")
            empty.setWordWrap(True)
            self.keyboard_grid.addWidget(empty, 0, 0, 1, 4)

        audio = self.ini_path('RA2MD.INI')
        values = {k.lower():v for k,v in read_section(audio, 'Audio').items()}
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
            label.setStyleSheet("color: #e0e0e0;")
            line.addWidget(slider)
            line.addWidget(label)
            slider.valueChanged.connect(lambda value, label=label: label.setText(str(value)+'%'))
            slider.valueChanged.connect(lambda value, key=key: self.save(audio,'Audio',key,format(value/100,'.6f')))
            self.sliders[key] = slider
            title_label = QtWidgets.QLabel(title)
            title_label.setStyleSheet("color: #e0e0e0;")
            title_label.setBuddy(slider)
            self.audio_form.addRow(title_label, row)
