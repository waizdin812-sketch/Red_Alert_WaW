"""Hold-to-show multiplayer metrics without activating the game overlay."""
import ctypes
import os
import threading
from PyQt5 import QtWidgets
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QAbstractNativeEventFilter
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import QLabel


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


class InGameMetricsOverlay(QLabel):
    results = pyqtSignal(object)

    def __init__(self, controller, hotkey='Shift+P'):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint |
                         Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus |
                         Qt.WindowTransparentForInput)
        self.controller = controller
        self.speaker_hotkey = 'Shift+O'
        self._speaker_filter = _SpeakerHotkeyFilter(self)
        self._speaker_hotkey_id = 5718360
        self.speaker_muted = False
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setStyleSheet('background: rgba(15,15,20,210); color: #FFD400; padding: 12px; font-size: 12pt;')
        self.set_hotkey(hotkey)
        self.active = False
        self.pings = {}
        self.pending = False
        self.results.connect(self._received)
        self.timer = QTimer(self)
        self.timer.setInterval(30)
        self.timer.timeout.connect(self._poll)
        self.probe_timer = QTimer(self)
        self.probe_timer.setInterval(1500)
        self.probe_timer.timeout.connect(self._probe)

    def set_hotkey(self, text):
        self.modifiers, self.vk = parse_hotkey(text)

    def set_active(self, active):
        self.active = active
        if active:
            self._register_speaker_hotkey()
            app = QtWidgets.QApplication.instance()
            if app is not None:
                app.installNativeEventFilter(self._speaker_filter)
            self.timer.start()
            self.probe_timer.start()
        else:
            self._unregister_speaker_hotkey()
            app = QtWidgets.QApplication.instance()
            if app is not None:
                app.removeNativeEventFilter(self._speaker_filter)
            self.timer.stop()
            self.probe_timer.stop()
            self.hide()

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
                import logging
                logging.warning('[MetricsOverlay] 麦克风屏蔽热键注册失败: %s',
                                self.speaker_hotkey)
        except (ValueError, OSError):
            self._speaker_hotkey_registered = False

    def _unregister_speaker_hotkey(self):
        if (os.name == 'nt' and getattr(self, '_speaker_hotkey_registered', False)):
            ctypes.windll.user32.UnregisterHotKey(None, self._speaker_hotkey_id)
        self._speaker_hotkey_registered = False

    def _on_speaker_hotkey(self):
        self.speaker_muted = not self.speaker_muted
        self.controller._set_all_teammates_audio_muted(self.speaker_muted)

    def _probe(self):
        if self.pending or not self.isVisible():
            return
        self.pending = True
        snapshot = [(pid, info.get('ip', ''))
                    for pid, info in list(self.controller._room_players.items())]
        def work():
            values = {pid: (0 if pid == self.controller._my_player_id else
                           self.controller._ping_ip(ip)) for pid, ip in snapshot}
            self.results.emit(values)
        threading.Thread(target=work, daemon=True).start()

    def _received(self, values):
        self.pending = False
        self.pings = values

    def _poll(self):
        if os.name != 'nt':
            return
        user = ctypes.windll.user32
        user.GetForegroundWindow.restype = ctypes.c_void_p
        hwnd = user.GetForegroundWindow()
        name = ctypes.create_unicode_buffer(256)
        user.GetClassNameW(ctypes.c_void_p(hwnd), name, 256)
        held = all(user.GetAsyncKeyState(k) & 0x8000 for k in self.modifiers + [self.vk])
        if not held or name.value != 'RA2':
            self.hide()
            return
        from ctypes.wintypes import RECT
        rect = RECT()
        user.GetWindowRect(ctypes.c_void_p(hwnd), ctypes.byref(rect))
        rows = ['玩家             延迟        CPU']
        for pid, info in list(self.controller._room_players.items()):
            ms = self.pings.get(pid)
            ping = '--' if ms is None or ms < 0 else str(ms) + ' ms'
            rows.append('%s    %s    %s' % (info.get('name', ''), ping, info.get('cpu_score', 0)))
        self.setText('\n'.join(rows))
        self.adjustSize()
        self.move(round(rect.left / self.devicePixelRatioF()) + 20,
                  round(rect.top / self.devicePixelRatioF()) + 45)
        self.show()


class _SpeakerHotkeyFilter(QAbstractNativeEventFilter):
    def __init__(self, overlay):
        super().__init__()
        self.overlay = overlay

    def nativeEventFilter(self, event_type, message):
        if os.name == 'nt':
            from ctypes.wintypes import MSG
            msg = ctypes.cast(int(message), ctypes.POINTER(MSG)).contents
            if (msg.message == 0x0312 and msg.wParam ==
                    getattr(self.overlay, '_speaker_hotkey_id', -1)):
                self.overlay._on_speaker_hotkey()
                return True, 0
        return False, 0

