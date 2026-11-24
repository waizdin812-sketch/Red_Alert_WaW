"""Register the in-game teammate microphone shortcut on Windows."""
import ctypes
import os
import logging
from PyQt5 import QtWidgets
from PyQt5.QtCore import Qt, QAbstractNativeEventFilter
from PyQt5.QtGui import QKeySequence


def parse_hotkey(text):
    sequence = QKeySequence(text)
    if sequence.isEmpty() or sequence.count() != 1:
        raise ValueError('请输入一个组合键。')
    value = sequence[0]
    key = value & 0x01ffffff
    if 65 <= key <= 90 or 48 <= key <= 57 or key == 32:
        vk = key
    elif Qt.Key_F1 <= key <= Qt.Key_F12:
        vk = 112 + key - Qt.Key_F1
    else:
        raise ValueError('支持字母、数字、空格和 F1–F12。')
    modifiers = [vk_code for flag, vk_code in
                 ((Qt.ShiftModifier, 0x10), (Qt.ControlModifier, 0x11),
                  (Qt.AltModifier, 0x12), (Qt.MetaModifier, 0x5b))
                 if value & int(flag)]
    return modifiers, vk


class InGameSpeakerHotkey(QAbstractNativeEventFilter):
    def __init__(self, controller, hotkey):
        super().__init__()
        self.controller = controller
        self.speaker_hotkey = hotkey
        self._speaker_hotkey_id = 5718360
        self._speaker_hotkey_registered = False
        self.speaker_muted = False
        self.active = False

    def set_active(self, active):
        if self.active == active:
            return
        self.active = active
        app = QtWidgets.QApplication.instance()
        if active:
            self._register_speaker_hotkey()
            if app is not None:
                app.installNativeEventFilter(self)
        else:
            self._unregister_speaker_hotkey()
            if app is not None:
                app.removeNativeEventFilter(self)

    def set_speaker_hotkey(self, text):
        self.speaker_hotkey = str(text or '')
        if self.active:
            self._register_speaker_hotkey()

    def _register_speaker_hotkey(self):
        self._unregister_speaker_hotkey()
        if os.name != 'nt' or not self.speaker_hotkey:
            return
        try:
            modifiers, vk = parse_hotkey(self.speaker_hotkey)
            flags = 0x4000  # MOD_NOREPEAT
            for modifier in modifiers:
                flags |= {0x10: 0x0004, 0x11: 0x0002,
                          0x12: 0x0001, 0x5b: 0x0008}[modifier]
            self._speaker_hotkey_registered = bool(
                ctypes.windll.user32.RegisterHotKey(None, self._speaker_hotkey_id,
                                                     flags, vk))
            if not self._speaker_hotkey_registered:
                logging.warning('[SpeakerHotkey] 麦克风屏蔽热键注册失败: %s',
                                self.speaker_hotkey)
        except (ValueError, OSError):
            self._speaker_hotkey_registered = False

    def _unregister_speaker_hotkey(self):
        if (os.name == 'nt' and self._speaker_hotkey_registered):
            ctypes.windll.user32.UnregisterHotKey(None, self._speaker_hotkey_id)
        self._speaker_hotkey_registered = False

    def _on_speaker_hotkey(self):
        self.speaker_muted = not self.speaker_muted
        self.controller._set_all_teammates_audio_muted(self.speaker_muted)

    def nativeEventFilter(self, event_type, message):
        if os.name == 'nt':
            from ctypes.wintypes import MSG
            msg = ctypes.cast(int(message), ctypes.POINTER(MSG)).contents
            if (msg.message == 0x0312 and msg.wParam ==
                    self._speaker_hotkey_id):
                self._on_speaker_hotkey()
                return True, 0
        return False, 0

