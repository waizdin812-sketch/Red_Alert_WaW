"""Load the native editor into the launcher only when an editor page opens."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path

from PyQt5.QtCore import QAbstractNativeEventFilter, QCoreApplication
from PyQt5.QtGui import QImage


class _EditorKeys(QAbstractNativeEventFilter):
    def __init__(self, dispatch):
        super().__init__()
        self.dispatch = dispatch

    def nativeEventFilter(self, event_type, message):
        if event_type == b'windows_generic_MSG':
            return bool(self.dispatch(int(message))), 0
        return False, 0


class HostedEditor:
    def __init__(self, parent, game_root, map_path):
        directory = Path(__file__).resolve().parents[1] / 'native' / 'fa2sp'
        with os.add_dll_directory(str(directory)):
            self.module = ctypes.CDLL(str(directory / 'WawFA2sp.dll'))
        self.module.WawEditorOpen.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
        self.module.WawEditorOpen.restype = wintypes.HWND
        self.module.WawEditorClose.argtypes = []
        self.module.WawEditorClose.restype = None
        self.module.WawEditorMenu.argtypes = []
        self.module.WawEditorMenu.restype = wintypes.HMENU
        self.module.WawEditorKey.argtypes = [ctypes.c_void_p]
        self.module.WawEditorKey.restype = wintypes.BOOL
        self.keys = None
        self.parent = wintypes.HWND(parent)
        from launcher_lib.core.map_editor import LOCAL_FA2SP_DIR
        archive = LOCAL_FA2SP_DIR / 'marble.mix'
        translations = LOCAL_FA2SP_DIR / 'FAData_TriggerAndScript.ini'
        set_references = self.module.WawEditorSetReferenceFiles
        set_references.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
        set_references.restype = None
        set_references(
            str(archive) if archive.is_file() else None,
            str(translations) if translations.is_file() else None,
        )
        self.window = self.module.WawEditorOpen(self.parent, str(game_root / 'gamemd.exe'),
                                                str(map_path) if map_path else None)
        if not self.window:
            self.module.WawEditorClose()
            raise OSError('FA2sp 初始化失败')
        pid = wintypes.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(wintypes.HWND(self.window), ctypes.byref(pid))
        is_child = ctypes.windll.user32.IsChild(self.parent, wintypes.HWND(self.window))
        if pid.value != os.getpid() or not is_child:
            self.close()
            raise OSError('编辑器窗口未嵌入当前启动器进程')

        self.keys = _EditorKeys(self.module.WawEditorKey)
        QCoreApplication.instance().installNativeEventFilter(self.keys)

    def menu_items(self, path=()):
        user = ctypes.windll.user32
        user.GetSubMenu.argtypes = [wintypes.HMENU, ctypes.c_int]
        user.GetSubMenu.restype = wintypes.HMENU
        menu = self.module.WawEditorMenu()
        for index in path:
            menu = user.GetSubMenu(menu, index)
            if not menu:
                return
        handle = wintypes.HMENU(menu)
        by_position = 0x400
        for index in range(user.GetMenuItemCount(handle)):
            label = ctypes.create_unicode_buffer(512)
            user.GetMenuStringW(handle, index, label, len(label), by_position)
            state = user.GetMenuState(handle, index, by_position)
            command = user.GetMenuItemID(handle, index)
            yield index, label.value, bool(user.GetSubMenu(handle, index)), command, state

    def command(self, command):
        ctypes.windll.user32.SendMessageW(wintypes.HWND(self.window), 0x111, command, 0)

    def terrain_thumbnail(self, group):
        width, height = 256, 192
        render = self.module.WawEditorTerrainThumbnail
        render.argtypes = [ctypes.c_int, ctypes.POINTER(wintypes.DWORD), ctypes.c_int, ctypes.c_int]
        render.restype = wintypes.BOOL
        pixels = (wintypes.DWORD * (width * height))()
        if not render(group, pixels, width, height):
            return QImage()
        return QImage(bytes(pixels), width, height, width * 4, QImage.Format_RGB32).copy()

    def terrain_tilesets(self):
        """Return the native terrain selector and its current list of tile sets."""
        user = ctypes.windll.user32
        callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        matches = []

        @callback_type
        def visit(hwnd, _):
            if user.GetDlgCtrlID(wintypes.HWND(hwnd)) == 1366:  # IDC_TILESET
                matches.append(hwnd)
                return False
            return True

        user.EnumChildWindows(wintypes.HWND(self.window), visit, 0)
        if not matches:
            return None, [], -1
        combo = wintypes.HWND(matches[0])
        send = user.SendMessageW
        send.restype = wintypes.LPARAM
        names = []
        for index in range(send(combo, 0x146, 0, 0)):  # CB_GETCOUNT
            length = send(combo, 0x149, index, 0)  # CB_GETLBTEXTLEN
            label = ctypes.create_unicode_buffer(max(0, length) + 1)
            if length >= 0:
                send(combo, 0x148, index, label)  # CB_GETLBTEXT
            names.append(label.value)
        return combo, names, send(combo, 0x147, 0, 0)  # CB_GETCURSEL

    def select_terrain_tileset(self, combo, index):
        user = ctypes.windll.user32
        user.GetParent.argtypes = [wintypes.HWND]
        user.GetParent.restype = wintypes.HWND
        if user.SendMessageW(combo, 0x14E, index, 0) >= 0:  # CB_SETCURSEL
            command = user.GetDlgCtrlID(combo) | (1 << 16)  # CBN_SELCHANGE
            user.SendMessageW(user.GetParent(combo), 0x111, command, combo)

    def resize(self):
        rect = wintypes.RECT()
        if ctypes.windll.user32.GetClientRect(self.parent, ctypes.byref(rect)):
            ctypes.windll.user32.MoveWindow(wintypes.HWND(self.window), 0, 0, rect.right, rect.bottom, True)

    def close(self):
        if self.keys is not None:
            QCoreApplication.instance().removeNativeEventFilter(self.keys)
            self.keys = None
        self.module.WawEditorClose()
        self.window = None
