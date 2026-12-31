"""Read-only Tab panel diagnostic for the WaW Windows client."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import time
import winreg

import psutil
import win32gui as gui
import win32process
from launcher_lib.tools.collect_np2_runtime import ReadOnlyProcess


def registry_flags():
    key = r'TypeLib\{B45A4A80-86DA-11D1-B706-00A024DDAFD1}\1.0\FLAGS'
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, key, 0,
                            winreg.KEY_READ | winreg.KEY_WOW64_32KEY) as handle:
            return winreg.QueryValueEx(handle, '')[0]
    except OSError as exc:
        return {'winerror': exc.winerror}


def controls(pid):
    rows = {}

    def child(h, _):
        number = gui.GetDlgCtrlID(h)
        if 1754 <= number <= 1761 and gui.GetClassName(h) == 'Static':
            rows[h] = dict(id=number, visible=bool(gui.IsWindowVisible(h)),
                           bounds=gui.GetWindowRect(h))

    def top(h, _):
        if (win32process.GetWindowThreadProcessId(h)[1] == pid
                and gui.GetClassName(h).strip().lower() == "yuri's revenge"):
            gui.EnumChildWindows(h, child, None)
    gui.EnumWindows(top, None)
    return rows


def bindings(pid, rows):
    # The native PCX control lookup at 0x603D30 indexes nodes by HWND.
    # Never log process addresses, player names or picture contents.
    proc = ReadOnlyProcess(pid)
    try:
        if proc.read(0x603d97, 3) != bytes.fromhex('897814'):
            return 'unknown-build'
        table, count, _, bits = struct.unpack('<4I', proc.read(0xac1b00, 16))
        if not table or not count or bits > 14 or count > 8192:
            return 'no-control-table'
        size = 1 << bits
        visited = set()
        for node in struct.unpack('<%dI' % size, proc.read(table, size * 4)):
            while node and node not in visited and len(visited) < count:
                visited.add(node)
                data = proc.read(node, 0x208)
                h = struct.unpack_from('<I', data)[0]
                if h in rows:
                    rows[h].update(picture=bool(struct.unpack_from('<I', data, 0x18)[0]),
                                   mode=struct.unpack_from('<I', data, 0x74)[0])
                node = struct.unpack_from('<I', data, 0x204)[0]
        return 'read'
    finally:
        proc.close()


def sample(pid):
    rows = controls(pid)
    if not rows:
        return None
    try:
        status = bindings(pid, rows)
    except OSError as exc:
        status = 'read-error-%s' % exc.winerror
    return dict(status=status, rows=sorted(rows.values(), key=lambda r: r['id']))


def main():
    folder = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).parent
    path = folder / 'TabFlagCheck.json'
    report = dict(flags=registry_flags(), samples=[])
    print('请在两分钟内进入有问题的对局，打开 Tab 面板并保持 3 秒。')
    print('只读检查，不改注册表，不截屏。报告保存在', path)
    end = time.monotonic() + 120
    while time.monotonic() < end and len(report['samples']) < 5:
        for p in psutil.process_iter(['name']):
            if (p.info['name'] or '').lower() != 'gamemd.exe':
                continue
            try:
                data = sample(p.pid)
                if data:
                    report['samples'].append(data)
                    if 'game' not in report:
                        report['game'] = hashlib.sha256(Path(p.exe()).read_bytes()).hexdigest()
            except (psutil.Error, OSError, gui.error):
                continue
        time.sleep(.4)
    path.write_text(json.dumps(report, indent=2), encoding='utf8')
    print('完成，采样次数', len(report['samples']))
    time.sleep(2)


if __name__ == '__main__':
    main()
