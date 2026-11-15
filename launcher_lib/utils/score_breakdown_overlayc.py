"""Always-on-top PyQt overlay for the live player/AI score ledger.

Run from the game directory with::

    python -m launcher_lib.utils.score_breakdown_overlayc

The overlay is deliberately a separate top-level window.  It keeps polling
until gamemd.exe exists, then installs the same score-store Hook used by
``score_breakdown_monitor.py`` and displays four values for every playable
House: kill, mining, other, and the three-way total.
"""

from __future__ import annotations

import ctypes
import struct
import sys
import time
from dataclasses import dataclass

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
        PLAYER_OBJECTS_RVA,
        ScoreLedgerHook,
        find_pid,
        read_mem,
    )
except ImportError:  # Support running this file directly from the game root.
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from launcher_lib.utils.score_breakdown_monitor import (
        POINT_TOTAL_OFFSET,
        PLAYER_OBJECTS_RVA,
        ScoreLedgerHook,
        find_pid,
        read_mem,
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


@dataclass(frozen=True)
class ScoreHouse:
    address: int
    is_human: bool
    player_name: str
    country: str

    @property
    def label(self) -> str:
        if self.is_human:
            name = self.player_name.strip()
            return f"玩家 {name} {self.country}" if name else f"玩家 {self.country}"
        return f"AI {self.country}"


def _read_c_string(handle: int, address: int, size: int = 64) -> str:
    raw = read_mem(handle, address, size).split(b"\0", 1)[0]
    for encoding in ("utf-8", "mbcs", "gbk"):
        try:
            return raw.decode(encoding).strip()
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("latin1", "replace").strip()


def _read_utf16_string(handle: int, address: int, chars: int = 32) -> str:
    raw = read_mem(handle, address, chars * 2)
    end = next(
        (index for index in range(0, len(raw) - 1, 2)
         if raw[index:index + 2] == b"\0\0"),
        len(raw),
    )
    return raw[:end].decode("utf-16-le", "replace").strip()


def _country_display_name(country: str) -> str:
    try:
        from launcher_lib.core.config import PathConfig
        for localized, info in PathConfig().country_mapping.items():
            if str(info.get('eng', '')).lower() == country.lower():
                return localized
    except Exception:
        pass
    return country or "未知国家"


def read_all_score_houses(handle: int, base: int) -> list[ScoreHouse]:
    """Return every playable human/AI House in table order."""
    table = struct.unpack(
        "<I", read_mem(handle, base + PLAYER_OBJECTS_RVA, 4))[0]
    if table < 0x10000:
        raise RuntimeError("player House table is not initialized")

    houses = []
    for index in range(8):
        address = struct.unpack(
            "<I", read_mem(handle, table + index * 4, 4))[0]
        if address < 0x10000:
            continue
        try:
            is_human = bool(read_mem(handle, address + 0x1EC, 1)[0])
            is_spectator = bool(read_mem(handle, address + 0x1F1, 1)[0])
            house_type = struct.unpack(
                "<I", read_mem(handle, address + 0x34, 4))[0]
            country = _read_c_string(handle, house_type + 0x64)
            player_name = (
                _read_utf16_string(handle, address + 0x1602A)
                if is_human else ""
            )
        except OSError:
            continue
        if is_spectator or country in ("Civilian", "Special"):
            continue
        houses.append(ScoreHouse(
            address=address,
            is_human=is_human,
            player_name=player_name,
            country=_country_display_name(country),
        ))
    return houses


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
            | Qt.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setObjectName("scoreOverlay")
        self._apply_style()

        self.rows_layout = QVBoxLayout(self)
        self.rows_layout.setContentsMargins(4, 3, 4, 3)
        self.rows_layout.setSpacing(0)
        self.rows_layout.setSizeConstraint(QLayout.SetFixedSize)

        self.labels: dict[int, QLabel] = {}
        self.waiting_label = QLabel("等待游戏开始...")
        self.waiting_label.setProperty("class", "waiting")
        self.waiting_label.setMinimumWidth(1200)
        self.rows_layout.addWidget(self.waiting_label)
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
            QLabel.human {{
                color: {self.colors['PLAYER']};
            }}
            QLabel.ai {{
                color: {self.colors['AI']};
            }}
            """
        )

    def _set_scores(
            self,
            houses: list[ScoreHouse],
            values: dict[int, tuple[int, int, int, int]]) -> None:
        active_addresses = {house.address for house in houses}
        for address in list(self.labels):
            if address not in active_addresses:
                label = self.labels.pop(address)
                self.rows_layout.removeWidget(label)
                label.deleteLater()

        self.waiting_label.setVisible(not houses)
        for row, house in enumerate(houses):
            label = self.labels.get(house.address)
            if label is None:
                label = QLabel()
                label.setTextFormat(Qt.PlainText)
                label.setMinimumWidth(1200)
                self.labels[house.address] = label
                self.rows_layout.addWidget(label)
            label.setProperty("class", "human" if house.is_human else "ai")
            label.style().unpolish(label)
            label.style().polish(label)
            self.rows_layout.insertWidget(row, label)
            score_values = values.get(house.address, (0, 0, 0, 0))
            score_text = "   ".join(
                f"{title}: {value:,}"
                for (_, title), value in zip(self._COLUMNS, score_values)
            )
            label.setText(f"{house.label}   {score_text}")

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
        self.totals: dict[int, dict[int, int]] = {}
        self.baselined: dict[int, bool] = {}
        self.last_values = None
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
        self.totals = {}
        self.baselined = {}
        self.last_values = None
        self.overlay._set_scores([], {})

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

    def _sync_houses(self, houses: list[ScoreHouse]) -> None:
        active = {house.address for house in houses}
        self.totals = {
            address: totals for address, totals in self.totals.items()
            if address in active
        }
        self.baselined = {
            address: value for address, value in self.baselined.items()
            if address in active
        }
        for address in active:
            self.totals.setdefault(address, {1: 0, 2: 0, 3: 0})
            self.baselined.setdefault(address, False)

    def _read_values(
            self, houses: list[ScoreHouse]
    ) -> dict[int, tuple[int, int, int, int]]:
        values: dict[int, tuple[int, int, int, int]] = {}
        for house in houses:
            address = house.address
            actual = struct.unpack(
                "<i", read_mem(
                    self.handle, address + POINT_TOTAL_OFFSET, 4))[0]
            accounted = sum(self.totals[address].values())
            if not self.baselined[address]:
                self.totals[address][3] += actual - accounted
                self.baselined[address] = True
            else:
                expected = sum(self.totals[address].values())
                if actual != expected:
                    self.totals[address][3] += actual - expected
            values[address] = (
                self.totals[address][1],
                self.totals[address][2],
                self.totals[address][3],
                sum(self.totals[address].values()),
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

            houses = read_all_score_houses(self.handle, self.base)
            self._sync_houses(houses)
            active_addresses = {house.address for house in houses}

            for category, house, old, new in self.hook.poll():
                if house not in active_addresses or category not in self.totals[house]:
                    continue
                delta = ctypes.c_int32((new - old) & 0xFFFFFFFF).value
                self.totals[house][category] += delta

            values = self._read_values(houses)
            # Keep the window quiet when no score changed.
            current_state = (
                tuple((house.address, house.label) for house in houses),
                values,
            )
            if current_state != self.last_values:
                self.overlay._set_scores(houses, values)
                self.last_values = current_state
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
    import argparse
    import psutil
    from launcher_lib.core.helper_process import LauncherWatchdog

    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--launcher-pid', type=int)
    args, _ = parser.parse_known_args()
    watchdog = None
    if args.launcher_pid is not None:
        try:
            watchdog = LauncherWatchdog(args.launcher_pid)
        except psutil.NoSuchProcess:
            return 0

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
        if watchdog is not None:
            # Also exit after a launcher crash or forced termination.
            parent_timer = QTimer(app)
            parent_timer.setInterval(1000)
            parent_timer.timeout.connect(
                lambda: None if watchdog.is_alive() else app.quit())
            parent_timer.start()
        overlay.show()
        return app.exec_()
    finally:
        instance_guard.close()


if __name__ == "__main__":
    raise SystemExit(main())
