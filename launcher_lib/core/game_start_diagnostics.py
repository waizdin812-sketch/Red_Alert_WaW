"""Observe launch waits without depending on Qt's event loop or game memory."""
import itertools
import logging
import os
from pathlib import Path
import sys
import threading
import time


_ids = itertools.count(1)


def _process_snapshot():
    """Use Toolhelp, avoiding psutil.status/cwd calls on a suspended engine."""
    import ctypes
    from ctypes import wintypes

    class Entry(ctypes.Structure):
        _fields_ = [
            ('size', wintypes.DWORD), ('usage', wintypes.DWORD),
            ('pid', wintypes.DWORD), ('heap', ctypes.c_size_t),
            ('module', wintypes.DWORD), ('threads', wintypes.DWORD),
            ('parent', wintypes.DWORD), ('priority', wintypes.LONG),
            ('flags', wintypes.DWORD), ('name', wintypes.WCHAR * 260),
        ]

    api = ctypes.WinDLL('kernel32', use_last_error=True)
    api.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    api.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    api.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    api.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    api.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = api.CreateToolhelp32Snapshot(2, 0)
    if handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    entry = Entry()
    entry.size = ctypes.sizeof(entry)
    result = []
    try:
        ok = api.Process32FirstW(handle, ctypes.byref(entry))
        if not ok:
            raise ctypes.WinError(ctypes.get_last_error())
        while ok:
            result.append((entry.pid, entry.parent, entry.name.lower()))
            ok = api.Process32NextW(handle, ctypes.byref(entry))
    finally:
        api.CloseHandle(handle)
    return result


def _visible_game_window(pids):
    import ctypes
    from ctypes import wintypes
    api = ctypes.WinDLL('user32', use_last_error=True)
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    api.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
    api.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    api.IsWindowVisible.argtypes = [wintypes.HWND]
    api.IsIconic.argtypes = [wintypes.HWND]
    found = []

    @callback_type
    def visit(hwnd, _):
        pid = wintypes.DWORD()
        api.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids and api.IsWindowVisible(hwnd) and not api.IsIconic(hwnd):
            found.append(pid.value)
        return True

    api.EnumWindows(visit, 0)
    return found


def _stack(thread_id):
    frame = sys._current_frames().get(thread_id)
    entries = []
    try:
        while frame is not None and len(entries) < 5:
            entries.append(f'{os.path.basename(frame.f_code.co_filename)}:{frame.f_lineno}:{frame.f_code.co_name}')
            frame = frame.f_back
    finally:
        del frame
    return ' <- '.join(entries) or '无线程堆栈'


class GameStartDiagnostics:
    """One heartbeat per second from click until a game window is visible."""

    def __init__(self, root, *, interval=1.0, timeout=120.0):
        self.root = Path(root).resolve()
        self.id = f'{os.getpid()}-{next(_ids)}'
        self.started = time.monotonic()
        self.stage_started = self.started
        self.stage = '检查重复启动'
        self.thread_id = threading.get_ident()
        self.preparation = None
        self.process = None
        self.submitted = False
        self.snapshot = '尚未提交 Syringe 启动命令'
        self.probe_started = None
        self.probe_finished = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._baseline = self._log_stamp()
        self._last_syringe_line = ''
        self._interval = interval
        self._timeout = timeout
        logging.info('[GameStart] id=%s 点击开始游戏 root=%s', self.id, self.root)
        threading.Thread(target=self._run, name='GameStartHeartbeat', daemon=True).start()

    def set_stage(self, stage):
        with self._lock:
            if self._stop.is_set():
                return
            self.stage = stage
            self.stage_started = time.monotonic()
            self.thread_id = threading.get_ident()
            self.preparation = None
        logging.info('[GameStart] id=%s 阶段=%s 总耗时=%.3fs',
                     self.id, stage, time.monotonic() - self.started)

    def wait_for_patch(self, preparation):
        self.set_stage('等待 EXE 补丁准备及主线程完成回调')
        self.preparation = preparation

    def process_submitted(self, process):
        if self._stop.is_set():
            return
        self.set_stage('Syringe 启动命令已提交，等待游戏窗口')
        self.process = process
        self.submitted = True
        self.thread_id = None
        threading.Thread(target=self._probe, name='GameStartProcessProbe', daemon=True).start()

    def finish(self, reason):
        with self._lock:
            if self._stop.is_set():
                return
            self._stop.set()
        logging.info('[GameStart] id=%s 结束=%s 总耗时=%.3fs',
                     self.id, reason, time.monotonic() - self.started)

    def _log_stamp(self):
        try:
            stat = (self.root / 'syringe.log').stat()
            return stat.st_mtime_ns, stat.st_size
        except OSError:
            return None

    def _syringe_tail(self):
        if self._log_stamp() in (None, self._baseline):
            return '本次 syringe.log 尚未更新（不使用上一局日志）'
        try:
            with (self.root / 'syringe.log').open('rb') as stream:
                stream.seek(0, 2)
                stream.seek(max(0, stream.tell() - 4096))
                lines = stream.read().decode('utf-8', errors='replace').splitlines()
            line = next((line.strip() for line in reversed(lines) if line.strip()), '')
        except OSError as exc:
            return f'syringe.log 暂不可读：{exc}'
        if line and line != self._last_syringe_line:
            self._last_syringe_line = line
            logging.info('[GameStart] id=%s Syringe最近日志=%s', self.id, line[:600])
        return line[:600] or '本次 syringe.log 已创建，尚无已刷新的内容'

    def _probe(self):
        seen_game = False
        descendants = {self.process.pid}
        while not self._stop.is_set():
            self.probe_started = time.monotonic()
            try:
                rows = _process_snapshot()
                while True:
                    children = {pid for pid, parent, _ in rows if parent in descendants}
                    if children <= descendants:
                        break
                    descendants.update(children)
                syringes = [pid for pid, _, name in rows if pid in descendants and name == 'syringe.exe']
                games = [pid for pid, _, name in rows if pid in descendants and name in ('gamemd.exe', 'yuri.exe')]
                seen_game = seen_game or bool(games)
                visible = _visible_game_window(games) if games else []
                tail = self._syringe_tail()
                if visible:
                    self.finish(f'游戏窗口已显示 pid={visible}（不代表首帧或地图加载完成）')
                    return
                if games:
                    waiting = '游戏进程已创建，等待窗口显示或从最小化恢复'
                elif syringes:
                    waiting = 'Syringe 已运行，尚未发现游戏子进程；具体内部等待以最近日志为线索'
                else:
                    waiting = '等待启动命令创建 Syringe/游戏子进程'
                self.snapshot = f'{waiting}；SyringePID={syringes} 游戏PID={games}；Syringe最近日志={tail}'
                code = self.process.poll()
                if not games and not syringes and (seen_game or code is not None):
                    self.finish(f'进程已退出但未观察到可见游戏窗口 exit_code={code}')
                    return
            except Exception as exc:
                self.snapshot = f'进程诊断失败：{type(exc).__name__}: {exc}'
            self.probe_finished = time.monotonic()
            self._stop.wait(min(self._interval, .25))

    def _heartbeat(self):
        now = time.monotonic()
        with self._lock:
            stage, since, thread_id = self.stage, self.stage_started, self.thread_id
        details = self.snapshot
        preparation = self.preparation
        if preparation is not None:
            worker = preparation.worker
            worker_id = getattr(worker, 'diagnostic_thread_id', None)
            if worker_id:
                details = '补丁线程调用位置=' + _stack(worker_id)
            else:
                details = '补丁结果=' + str(preparation.result) + '；等待主线程处理回调'
        elif thread_id is not None:
            details = '调用位置=' + _stack(thread_id)
        if self.probe_started is not None:
            if self.probe_finished is None or self.probe_started > self.probe_finished:
                details += f'；进程探测进行中={now - self.probe_started:.1f}s'
            else:
                details += f'；进程状态采样距今={now - self.probe_finished:.1f}s'
        logging.info('[GameStart] id=%s 启动等待 总耗时=%.1fs 阶段=%s 阶段耗时=%.1fs；%s',
                     self.id, now - self.started, stage, now - since, details)

    def _run(self):
        while not self._stop.wait(self._interval):
            try:
                self._heartbeat()
                if time.monotonic() - self.started >= self._timeout:
                    self.finish('启动等待诊断超时，停止记录（不终止游戏）')
            except Exception:
                logging.exception('[GameStart] id=%s 等待诊断异常', self.id)
                self.finish('诊断异常，停止记录')


def set_start_stage(owner, stage):
    trace = getattr(owner, '_game_start_diagnostics', None)
    if trace is not None:
        trace.set_stage(stage)
