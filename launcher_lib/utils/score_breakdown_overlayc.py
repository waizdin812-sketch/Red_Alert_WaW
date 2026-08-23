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

from PyQt5.QtCore import QAbstractNativeEventFilter, QPoint, QTimer, Qt
from PyQt5.QtWidgets import QApplication, QGridLayout, QLabel, QWidget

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
            print("[score-overlay] Ctrl+Shift+F12 注册失败，请使用终端 Ctrl+C 退出。", file=sys.stderr)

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
    """Small independent desktop overlay with eight live score labels."""

    _COLUMNS = (
        ("kill", "击杀"),
        ("mining", "采矿"),
        ("other", "其他"),
        ("total", "合计"),
    )

    def __init__(self) -> None:
        super().__init__(None)
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setStyleSheet(
            """
            QWidget#scoreOverlay {
                background: rgba(10, 16, 25, 225);
                border: 1px solid rgba(130, 170, 215, 210);
                border-radius: 4px;
            }
            QLabel {
                color: #f0f4f8;
                background: transparent;
                padding: 1px 20px;
                font-family: Consolas, 'Microsoft YaHei';
                font-size: 20px;
            }
            QLabel.player {
                color: #dceeff;
            }
            QLabel.ai {
                color: #ffd8a8;
            }
            """
        )
        self.setObjectName("scoreOverlay")

        layout = QGridLayout(self)
        layout.setContentsMargins(4, 3, 4, 3)
        layout.setHorizontalSpacing(2)
        layout.setVerticalSpacing(0)

        self.labels: dict[str, dict[str, QLabel]] = {"PLAYER": {}, "AI": {}}
        owner_titles = {"PLAYER": "玩家", "AI": "AI"}
        for row, (key, title) in enumerate(self._COLUMNS):
            for label_name, css_class, column in (
                ("PLAYER", "player", 0),
                ("AI", "ai", 1),
            ):
                label = QLabel(f"{owner_titles[label_name]} {title}: 0")
                label.setProperty("class", css_class)
                label.setMinimumWidth(140)
                layout.addWidget(label, row, column)
                self.labels[label_name][key] = label

        self._set_scores({"PLAYER": (0, 0, 0, 0), "AI": (0, 0, 0, 0)})
        self.adjustSize()
        self.move(QPoint(0, 0))

    def _set_scores(self, values: dict[str, tuple[int, int, int, int]]) -> None:
        owner_titles = {"PLAYER": "玩家", "AI": "AI"}
        for owner, score_values in values.items():
            for (key, title), value in zip(self._COLUMNS, score_values):
                self.labels[owner][key].setText(f"{owner_titles[owner]} {title}: {value:,}")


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
    app = QApplication(sys.argv)
    overlay = ScoreOverlay()
    controller = ScoreOverlayController(overlay)
    hotkey = ExitHotkeyFilter(app)
    app.aboutToQuit.connect(controller.close)
    app.aboutToQuit.connect(hotkey.unregister)
    overlay.show()
    return app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())
