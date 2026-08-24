"""Always-on-top PyQt overlay for the live player/AI score ledger.

Run from the game directory with::

    python -m launcher_lib.utils.score_breakdown_overlay

The overlay is deliberately a separate top-level window.  It keeps polling
until gamemd.exe exists, then installs the same score-store Hook used by
``score_breakdown_monitor.py`` and displays four values for the player and the
first AI: kill, mining, other, and the three-way total.
"""

from __future__ import annotations

import ctypes
import struct
import sys
import time

from PyQt5.QtCore import QAbstractNativeEventFilter, QPoint, QSettings, QTimer, Qt
from PyQt5.QtGui import QColor, QKeySequence
from PyQt5.QtWidgets import (
    QApplication,
    QColorDialog,
    QInputDialog,
    QLabel,
    QLayout,
    QMenu,
    QShortcut,
    QVBoxLayout,
    QWidget,
)

try:
    from .score_breakdown_monitor import (
        POINT_TOTAL_OFFSET,
        ScoreLedgerHook,
        find_pid,
        read_mem,
        read_score_houses,
    )
except ImportError:  # Support running this file directly from the game root.
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from launcher_lib.utils.score_breakdown_monitor import (
        POINT_TOTAL_OFFSET,
        ScoreLedgerHook,
        find_pid,
        read_mem,
        read_score_houses,
    )


PROCESS_ACCESS = 0x1F0FFF
POLL_INTERVAL_MS = 100
EXIT_HOTKEY_ID = 0x5A02
WM_HOTKEY = 0x0312
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
VK_F12 = 0x7B
SINGLE_INSTANCE_MUTEX = r"Local\RedAlertWaW.ScoreBreakdownOverlay"
ERROR_ALREADY_EXISTS = 183


class SingleInstanceGuard:
    """Use a Windows named mutex to keep the overlay single-instance."""

    def __init__(self, name: str = SINGLE_INSTANCE_MUTEX) -> None:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._close_handle = kernel32.CloseHandle
        self._close_handle.argtypes = [ctypes.c_void_p]
        self._close_handle.restype = ctypes.c_bool

        create_mutex = kernel32.CreateMutexW
        create_mutex.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
        create_mutex.restype = ctypes.c_void_p
        ctypes.set_last_error(0)
        handle = create_mutex(None, False, name)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())

        self.is_primary = ctypes.get_last_error() != ERROR_ALREADY_EXISTS
        self.handle: int | None = int(handle)
        if not self.is_primary:
            self.close()

    def close(self) -> None:
        if self.handle is not None:
            self._close_handle(self.handle)
            self.handle = None


class ExitHotkeyFilter(QAbstractNativeEventFilter):
    """Register a global Ctrl+Shift+F12 exit shortcut on Windows."""

    class _MSG(ctypes.Structure):
        _fields_ = [
            ("hwnd", ctypes.c_void_p),
            ("message", ctypes.c_uint),
            ("wParam", ctypes.c_size_t),
            ("lParam", ctypes.c_ssize_t),
            ("time", ctypes.c_uint),
            ("pt_x", ctypes.c_long),
            ("pt_y", ctypes.c_long),
        ]

    def __init__(self, app: QApplication) -> None:
        super().__init__()
        self.app = app
        self.registered = bool(
            ctypes.windll.user32.RegisterHotKey(
                None,
                EXIT_HOTKEY_ID,
                MOD_CONTROL | MOD_SHIFT,
                VK_F12,
            )
        )
        if self.registered:
            app.installNativeEventFilter(self)
        else:
            print(
                "[score-overlay] Ctrl+Shift+F12 全局注册失败，可能已被其他程序占用；"
                "可右键叠加层选择关闭。",
                file=sys.stderr,
            )

    def nativeEventFilter(self, event_type, message):
        if self.registered and int(message):
            msg = ctypes.cast(int(message), ctypes.POINTER(self._MSG)).contents
            if msg.message == WM_HOTKEY and msg.wParam == EXIT_HOTKEY_ID:
                self.app.quit()
                return True, 0
        return False, 0

    def unregister(self) -> None:
        if self.registered:
            ctypes.windll.user32.UnregisterHotKey(None, EXIT_HOTKEY_ID)
            self.registered = False


class ScoreOverlay(QWidget):
    """Small independent desktop overlay with one row per score owner."""

    _DEFAULT_FONT_SIZE = 20
    _DEFAULT_COLORS = {"PLAYER": "#dceeff", "AI": "#ffd8a8"}

    _COLUMNS = (
        ("kill", "击杀"),
        ("mining", "采矿"),
        ("other", "其他"),
        ("total", "合计"),
    )

    def __init__(self) -> None:
        super().__init__(None)
        self.settings = QSettings("RedAlertWaW", "ScoreBreakdownOverlay")
        self.font_size = self._read_font_size()
        self.colors = {
            owner: self._read_color(owner, default)
            for owner, default in self._DEFAULT_COLORS.items()
        }
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setObjectName("scoreOverlay")
        self._apply_style()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 3, 4, 3)
        layout.setSpacing(0)
        layout.setSizeConstraint(QLayout.SetFixedSize)

        self.labels: dict[str, QLabel] = {}
        for owner, css_class in (("PLAYER", "player"), ("AI", "ai")):
            label = QLabel()
            label.setProperty("class", css_class)
            label.setTextFormat(Qt.PlainText)
            label.setMinimumWidth(1200)
            layout.addWidget(label)
            self.labels[owner] = label

        self._set_scores({"PLAYER": (0, 0, 0, 0), "AI": (0, 0, 0, 0)})
        self.exit_shortcut = QShortcut(QKeySequence("Ctrl+Shift+F12"), self)
        self.exit_shortcut.setContext(Qt.ApplicationShortcut)
        self.exit_shortcut.activated.connect(QApplication.instance().quit)
        self.move(QPoint(0, 0))

    def _read_font_size(self) -> int:
        value = self.settings.value("font_size", self._DEFAULT_FONT_SIZE, type=int)
        return max(8, min(72, value))

    def _read_color(self, owner: str, default: str) -> str:
        value = self.settings.value(f"{owner.lower()}_color", default, type=str)
        color = QColor(value)
        return color.name() if color.isValid() else default

    def _apply_style(self) -> None:
        self.setStyleSheet(
            f"""
            QWidget#scoreOverlay {{
                background: rgba(10, 16, 25, 225);
                border: 1px solid rgba(130, 170, 215, 210);
                border-radius: 4px;
            }}
            QLabel {{
                background: transparent;
                padding: 1px 20px;
                font-family: Consolas, 'Microsoft YaHei';
                font-size: {self.font_size}px;
            }}
            QLabel.player {{
                color: {self.colors['PLAYER']};
            }}
            QLabel.ai {{
                color: {self.colors['AI']};
            }}
            """
        )

    def _set_scores(self, values: dict[str, tuple[int, int, int, int]]) -> None:
        owner_titles = {"PLAYER": "玩家", "AI": "AI"}
        for owner, score_values in values.items():
            score_text = "   ".join(
                f"{title}: {value:,}"
                for (_, title), value in zip(self._COLUMNS, score_values)
            )
            self.labels[owner].setText(f"{owner_titles[owner]}   {score_text}")

    def contextMenuEvent(self, event) -> None:
        menu = QMenu(self)
        font_action = menu.addAction("字体大小...")
        player_color_action = menu.addAction("玩家颜色...")
        ai_color_action = menu.addAction("AI 颜色...")
        menu.addSeparator()
        reset_action = menu.addAction("恢复默认设置")
        menu.addSeparator()
        close_action = menu.addAction("关闭（Ctrl+Shift+F12）")

        selected = menu.exec_(event.globalPos())
        if selected == font_action:
            self._choose_font_size()
        elif selected == player_color_action:
            self._choose_color("PLAYER", "选择玩家文字颜色")
        elif selected == ai_color_action:
            self._choose_color("AI", "选择 AI 文字颜色")
        elif selected == reset_action:
            self._reset_appearance()
        elif selected == close_action:
            QApplication.instance().quit()

    def _choose_font_size(self) -> None:
        size, accepted = QInputDialog.getInt(
            self,
            "字体大小",
            "字号（像素）：",
            self.font_size,
            8,
            72,
            1,
        )
        if accepted and size != self.font_size:
            self.font_size = size
            self.settings.setValue("font_size", size)
            self._apply_style()

    def _choose_color(self, owner: str, title: str) -> None:
        color = QColorDialog.getColor(QColor(self.colors[owner]), self, title)
        if color.isValid():
            self.colors[owner] = color.name()
            self.settings.setValue(f"{owner.lower()}_color", color.name())
            self._apply_style()

    def _reset_appearance(self) -> None:
        self.font_size = self._DEFAULT_FONT_SIZE
        self.colors = self._DEFAULT_COLORS.copy()
        self.settings.remove("font_size")
        self.settings.remove("player_color")
        self.settings.remove("ai_color")
        self._apply_style()


class ScoreOverlayController:
    """Own the process handle, Hook lifecycle, and 100ms polling loop."""

    def __init__(self, overlay: ScoreOverlay) -> None:
        self.overlay = overlay
        self.pid: int | None = None
        self.handle: int | None = None
        self.base: int | None = None
        self.hook: ScoreLedgerHook | None = None
        self.totals = {owner: {1: 0, 2: 0, 3: 0} for owner in ("PLAYER", "AI")}
        self.baselined = {owner: False for owner in self.totals}
        self.house_identity = {owner: None for owner in self.totals}
        self.last_values: dict[str, tuple[int, int, int, int]] | None = None
        self.timer = QTimer(overlay)
        self.timer.setInterval(POLL_INTERVAL_MS)
        self.timer.timeout.connect(self.poll)
        self.timer.start()

    def _close_session(self) -> None:
        if self.hook is not None:
            try:
                self.hook.uninstall()
            except Exception:
                pass
        self.hook = None
        if self.handle:
            ctypes.windll.kernel32.CloseHandle(self.handle)
        self.handle = None
        self.base = None
        self.pid = None
        self.totals = {owner: {1: 0, 2: 0, 3: 0} for owner in ("PLAYER", "AI")}
        self.baselined = {owner: False for owner in self.totals}
        self.house_identity = {owner: None for owner in self.totals}
        self.last_values = None
        self.overlay._set_scores({"PLAYER": (0, 0, 0, 0), "AI": (0, 0, 0, 0)})

    def _open_session(self, pid: int) -> bool:
        try:
            import pymem

            handle = int(ctypes.windll.kernel32.OpenProcess(PROCESS_ACCESS, False, pid))
            if not handle:
                return False
            pm = pymem.Pymem(pid)
            base = int(pm.base_address)
            pm.close_process()
            hook = ScoreLedgerHook(handle, base)
            hook.install()
        except Exception as exc:
            try:
                if 'handle' in locals() and handle:
                    ctypes.windll.kernel32.CloseHandle(handle)
            except Exception:
                pass
            print(f"[score-overlay] waiting for a usable gamemd.exe: {exc}", file=sys.stderr)
            return False

        self.pid = pid
        self.handle = handle
        self.base = base
        self.hook = hook
        return True

    def _read_values(self, houses: dict[str, int]) -> dict[str, tuple[int, int, int, int]]:
        values: dict[str, tuple[int, int, int, int]] = {}
        for owner, house in houses.items():
            actual = struct.unpack("<i", read_mem(self.handle, house + POINT_TOTAL_OFFSET, 4))[0]
            accounted = sum(self.totals[owner].values())
            if not self.baselined[owner]:
                self.totals[owner][3] += actual - accounted
                self.baselined[owner] = True
            else:
                expected = sum(self.totals[owner].values())
                if actual != expected:
                    self.totals[owner][3] += actual - expected
            values[owner] = (
                self.totals[owner][1],
                self.totals[owner][2],
                self.totals[owner][3],
                sum(self.totals[owner].values()),
            )
        return values

    def poll(self) -> None:
        try:
            pid = find_pid("gamemd.exe")
            if pid is None:
                if self.pid is not None:
                    self._close_session()
                return
            if self.pid != pid or self.hook is None:
                self._close_session()
                if not self._open_session(pid):
                    return

            houses = read_score_houses(self.handle, self.base)
            house_to_owner = {address: owner for owner, address in houses.items()}
            for owner, house in houses.items():
                if self.house_identity[owner] not in (None, house):
                    self.totals[owner] = {1: 0, 2: 0, 3: 0}
                    self.baselined[owner] = False
                self.house_identity[owner] = house

            for category, house, old, new in self.hook.poll():
                owner = house_to_owner.get(house)
                if owner is None or category not in self.totals[owner]:
                    continue
                delta = ctypes.c_int32((new - old) & 0xFFFFFFFF).value
                self.totals[owner][category] += delta

            values = self._read_values(houses)
            # Keep the window quiet when no score changed.
            if values != self.last_values:
                merged = {
                    "PLAYER": values.get("PLAYER", (0, 0, 0, 0)),
                    "AI": values.get("AI", (0, 0, 0, 0)),
                }
                self.overlay._set_scores(merged)
                self.last_values = values
        except Exception as exc:
            # A menu transition can briefly invalidate the House table. Keep
            # polling; the next tick will either recover or detect exit.
            if self.pid is not None and self._process_gone():
                self._close_session()
            elif getattr(self, "_last_error", None) != str(exc):
                self._last_error = str(exc)
                print(f"[score-overlay] waiting for game state: {exc}", file=sys.stderr)

    def _process_gone(self) -> bool:
        try:
            return find_pid("gamemd.exe") != self.pid
        except Exception:
            return True

    def close(self) -> None:
        self.timer.stop()
        self._close_session()


def main() -> int:
    instance_guard = SingleInstanceGuard()
    if not instance_guard.is_primary:
        print("[score-overlay] 叠加层已在运行，本次重复启动已退出。")
        return 0

    try:
        app = QApplication(sys.argv)
        overlay = ScoreOverlay()
        controller = ScoreOverlayController(overlay)
        hotkey = ExitHotkeyFilter(app)
        app.score_overlay_hotkey = hotkey
        app.aboutToQuit.connect(controller.close)
        app.aboutToQuit.connect(hotkey.unregister)
        overlay.show()
        return app.exec_()
    finally:
        instance_guard.close()


if __name__ == "__main__":
    raise SystemExit(main())
