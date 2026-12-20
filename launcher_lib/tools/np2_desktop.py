"""Launch the isolated game on a private, non-input Windows desktop."""
import ctypes
import time
import subprocess
import sys
import uuid
from pathlib import Path

import psutil
import win32con
import win32process
import win32service


GAME = Path(__file__).resolve().parents[2] / 'NP2_compiler/test/game'


def desktop_name(thread):
    user32 = ctypes.WinDLL('user32', use_last_error=True)
    user32.GetThreadDesktop.restype = ctypes.c_void_p
    handle = ctypes.c_void_p(user32.GetThreadDesktop(thread))
    name = ctypes.create_unicode_buffer(256)
    needed = ctypes.c_ulong()
    if not handle or not user32.GetUserObjectInformationW(
            handle, 2, name, ctypes.sizeof(name), ctypes.byref(needed)):
        raise ctypes.WinError(ctypes.get_last_error())
    return name.value


class TestDesktop:
    def __init__(self):
        self.name = 'NP2Test_' + uuid.uuid4().hex
        self.handle = win32service.CreateDesktop(self.name, 0, win32con.GENERIC_ALL, None)
        probe = self.launch(Path(sys.executable), '-c "import ctypes,time; ctypes.windll.user32.GetDesktopWindow(); time.sleep(20)"')
        try:
            self.check(probe)
            child = self.launch(Path(sys.executable), subprocess.list2cmdline([
                '-c', 'import subprocess,sys,ctypes; ctypes.windll.user32.GetDesktopWindow(); subprocess.run([sys.executable,"-c","import ctypes,time; ctypes.windll.user32.GetDesktopWindow(); time.sleep(10)"])']))
            try:
                for _ in range(100):
                    children = child.children()
                    if children:
                        self.check(children[0])
                        break
                    time.sleep(.05)
                else:
                    raise RuntimeError("Child desktop verification failed")
            finally:
                for sub in child.children():
                    sub.terminate()
                child.terminate()
        finally:
            probe.terminate()
            probe.wait(5)

    def check(self, process):
        thread = process.threads()[0].id
        for _ in range(100):
            try:
                name = desktop_name(thread)
            except OSError:
                time.sleep(.05)
                continue
            if name != self.name:
                raise RuntimeError(f'Test process unexpectedly on {name}')
            return
        raise RuntimeError('Could not verify test desktop')

    def launch(self, exe, args):
        if GAME.resolve() != GAME:
            raise RuntimeError('Test game directory must be independent')
        startup = win32process.STARTUPINFO()
        startup.lpDesktop = 'WinSta0\\' + self.name
        startup.dwFlags = win32con.STARTF_USESHOWWINDOW
        startup.wShowWindow = win32con.SW_HIDE
        process, thread, pid, tid = win32process.CreateProcess(
            str(exe), f'"{exe}" {args}', None, None, False,
            subprocess.CREATE_NO_WINDOW | win32con.CREATE_SUSPENDED | win32con.CREATE_NEW_PROCESS_GROUP,
            None, str(GAME), startup)
        try:
            win32process.ResumeThread(thread)
            proc = psutil.Process(pid)
            try:
                self.check(proc)
                return proc
            except Exception:
                if proc.is_running():
                    proc.terminate()
                raise
        finally:
            thread.Close()
            process.Close()

    def close(self):
        self.handle.CloseDesktop()


if __name__ == '__main__':
    desktop = TestDesktop()
    print('Verified', desktop.name)
    desktop.close()
