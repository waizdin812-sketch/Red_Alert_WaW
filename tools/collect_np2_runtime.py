"""Read NP2 state while gamemd.exe is alive, including during stuck loading.
Sequential samples are not atomic and do not prove packet delivery.
"""
import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import socket
import time
import psutil

NP2_SHA256 = 'a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a'


def read_process_identity(runtime_process):
    """Capture launch-path evidence without reading or modifying game memory."""
    try:
        command_line = runtime_process.cmdline()
    except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
        command_line = None
    try:
        parent_pid = runtime_process.ppid()
    except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
        parent_pid = None
    ancestry = []
    try:
        current = runtime_process
        seen = set()
        for _ in range(16):
            pid = getattr(current, 'pid', None)
            if pid in seen or pid in (None, 0):
                break
            seen.add(pid)
            try:
                ancestry.append({
                    'pid': pid,
                    'name': current.name(),
                    'exe': current.exe(),
                    'command_line': current.cmdline(),
                    'parent_pid': current.ppid(),
                })
                ppid = current.ppid()
                if not ppid or ppid in seen:
                    break
                current = psutil.Process(ppid)
            except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
                break
    except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
        ancestry = []
    modules = []
    try:
        for module in runtime_process.memory_maps():
            path = module.path
            if path and path not in modules:
                modules.append(path)
    except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
        modules = None
    return {
        'command_line': command_line,
        'parent_pid': parent_pid,
        'ancestry': ancestry,
        'modules': modules,
    }


def read_spawn_ini_evidence(config_path):
    """Return immutable on-disk evidence used to identify the active protocol."""
    path = Path(config_path)
    evidence = {'path': str(path), 'exists': False, 'sha256': None, 'protocol': None}
    if not path.is_file():
        return evidence
    raw_config = path.read_bytes()
    evidence.update(exists=True, sha256=hashlib.sha256(raw_config).hexdigest())
    for line in raw_config.decode('utf-8', errors='ignore').splitlines():
        if line.strip().lower().startswith('protocol='):
            evidence['protocol'] = line.split('=', 1)[1].split(';', 1)[0].strip()
            break
    return evidence
READ_ACCESS = 0x410  # PROCESS_QUERY_INFORMATION | PROCESS_VM_READ


def read_sync_diagnostic_state(read):
    """Use the same decoder as the launcher's automatic snapshots."""
    from launcher_lib.core.sync_diagnostics import read_sync_diagnostic_state as decode
    return decode(read)


def decode_state(read, base):
    def number(offset, size=4, order='little'):
        return int.from_bytes(read(base + offset, size), order)
    def ip(offset):
        return socket.inet_ntoa(read(base + offset, 4))
    peers = []
    for slot in range(8):
        offset = 0x61CC8 + slot * 8
        port = number(offset, 2, 'big')
        peers.append(dict(slot=slot, port=port, ip=ip(offset + 4), active=bool(port)))
    return dict(sync_diagnostics=read_sync_diagnostic_state(read),
        dll_base=hex(base), key=hex(number(0x6E120)),
        rotated_game_id=hex(number(0x6E11C)),
        raw_game_id=int.from_bytes(read(0xB779D4, 4), 'little'),
        session=int.from_bytes(read(0xA8B238, 4), 'little'),
        frame=int.from_bytes(read(0xA8ED84, 4), 'little'),
        tunnel_id=number(0x61D08, 2, 'big'),
        tunnel_port=number(0x61D10, 2, 'big'), tunnel_ip=ip(0x61D0C),
        ignore_source_port=bool(number(0x3221C, 1)),
        crc_cursor=number(0x6E118, 1),
        crc_baseline=[number(0x6DD38 + 4 * i) for i in range(248)], peers=peers)


class ReadOnlyProcess:
    def __init__(self, pid):
        self.api = ctypes.WinDLL('kernel32', use_last_error=True)
        self.api.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.api.OpenProcess.restype = wintypes.HANDLE
        self.api.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
        self.api.ReadProcessMemory.restype = wintypes.BOOL
        self.api.CloseHandle.argtypes = [wintypes.HANDLE]
        self.api.CloseHandle.restype = wintypes.BOOL
        self.api.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        self.api.GetExitCodeProcess.restype = wintypes.BOOL
        self.handle = self.api.OpenProcess(READ_ACCESS, False, pid)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())

    def ensure_alive(self):
        code = wintypes.DWORD()
        if not self.api.GetExitCodeProcess(self.handle, ctypes.byref(code)):
            raise ctypes.WinError(ctypes.get_last_error())
        if code.value != 259:  # STILL_ACTIVE
            raise RuntimeError(f'Game process has exited (exit code {code.value:#x}); start a live game before collecting')

    def read(self, address, size):
        buffer = ctypes.create_string_buffer(size)
        count = ctypes.c_size_t()
        if not self.api.ReadProcessMemory(self.handle, address, buffer, size, ctypes.byref(count)):
            raise ctypes.WinError(ctypes.get_last_error())
        if count.value != size:
            raise OSError(f'Incomplete read at {address:#x}: {count.value}/{size}')
        return buffer.raw

    def close(self):
        if self.handle:
            self.api.CloseHandle(self.handle)
            self.handle = None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pid', type=int)
    ap.add_argument('--output', default='doc/np2_runtime_sample.json')
    ap.add_argument('--watch-seconds', type=float, default=0.0,
                    help='采样持续时间；大于0时每0.5秒记录一次运行时状态')
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--identity-only', action='store_true',
                    help='Record command line and modules without requiring NP2')
    mode.add_argument('--sync-only', action='store_true',
                      help='Read verified EXE diagnostic selector without requiring NP2')
    args = ap.parse_args()
    if args.sync_only and args.watch_seconds != 0:
        ap.error('--sync-only currently supports one sample; omit --watch-seconds')
    candidates = []
    for p in psutil.process_iter(['pid', 'name', 'status']):
        if (p.info['name'] or '').lower() != 'gamemd.exe':
            continue
        if args.pid is not None and p.info['pid'] != args.pid:
            continue
        # Windows can retain an exited process object briefly.  Do not
        # report that stale PID as a runtime sample target.
        try:
            if not p.is_running() or p.status() in (psutil.STATUS_ZOMBIE,
                                                     psutil.STATUS_DEAD):
                continue
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        candidates.append(p.info['pid'])
    if len(candidates) != 1:
        raise SystemExit(f'Expected one live gamemd.exe; candidates={candidates}')
    runtime_process = psutil.Process(candidates[0])
    process_identity = read_process_identity(runtime_process)
    try:
        process_cwd = Path(runtime_process.cwd())
    except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
        process_cwd = None
    if args.identity_only:
        sample = {
            'mode': 'identity-only',
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'pid': candidates[0],
            'process_identity': process_identity,
            'cwd': str(process_cwd) if process_cwd is not None else None,
            'spawn_ini': (read_spawn_ini_evidence(process_cwd / 'spawn.ini')
                          if process_cwd is not None else None),
            'scope': 'Sequential read-only launch-path sample; NP2 module not required',
        }
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(sample, indent=2, ensure_ascii=False), encoding='utf-8')
        print(json.dumps(sample, indent=2, ensure_ascii=False))
        return
    process = ReadOnlyProcess(candidates[0])
    try:
        process.ensure_alive()
        if args.sync_only:
            import pefile
            exe = Path(runtime_process.exe())
            raw = exe.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            expected = '0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba'
            if digest != expected:
                raise RuntimeError('Unsupported EXE SHA256; refusing diagnostic addresses')
            import pymem.process
            module = pymem.process.module_from_name(process.handle, 'gamemd.exe')
            if module is None or module.lpBaseOfDll != 0x400000:
                raise RuntimeError('Unverified runtime image base; refusing diagnostic addresses')
            with pefile.PE(data=raw, fast_load=True) as image:
                if image.OPTIONAL_HEADER.ImageBase != 0x400000:
                    raise RuntimeError('Unsupported preferred image base')
            sample = dict(mode='sync-only', timestamp=datetime.now(timezone.utc).isoformat(),
                          pid=candidates[0], exe_path=str(exe), exe_sha256=digest,
                          process_identity=process_identity,
                          cwd=str(process_cwd) if process_cwd is not None else None,
                          sync_diagnostics=read_sync_diagnostic_state(process.read),
                          scope='Read-only selector observation; NP2 not required; no branch trace')
            output = Path(args.output)
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(sample, indent=2, ensure_ascii=False), encoding='utf-8')
            print(json.dumps(sample, indent=2, ensure_ascii=False))
            return
        import pymem.process
        dll = pymem.process.module_from_name(process.handle, 'CnCNet-Spawner-NP2.dll')
        if dll is None:
            raise RuntimeError('NP2 module not found or enumeration failed')
        filename = dll.filename
        digest = hashlib.sha256(Path(filename).read_bytes()).hexdigest()
        if digest != NP2_SHA256:
            raise RuntimeError(f'Unsupported NP2 SHA256 {digest}; refusing fixed offsets')
        config_evidence = (read_spawn_ini_evidence(process_cwd / 'spawn.ini')
                           if process_cwd is not None else
                           {'path': None, 'exists': False, 'sha256': None, 'protocol': None})
        def enrich(value):
            value.update(timestamp=datetime.now(timezone.utc).isoformat(),
                         pid=candidates[0], dll_path=filename, dll_sha256=digest,
                         process_identity=process_identity,
                         spawn_ini=config_evidence,
                         scope='Sequential read-only sample; disk DLL fingerprint; no packet capture')
            return value
        if args.watch_seconds > 0:
            samples = []
            deadline = time.monotonic() + args.watch_seconds
            while time.monotonic() < deadline:
                process.ensure_alive()
                samples.append(enrich(decode_state(process.read, dll.lpBaseOfDll)))
                time.sleep(0.5)
            sample = dict(mode='watch', duration_seconds=args.watch_seconds,
                          samples=samples)
        else:
            sample = enrich(decode_state(process.read, dll.lpBaseOfDll))
    finally:
        process.close()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(sample, indent=2, ensure_ascii=False), encoding='utf-8')
    printable = sample if sample.get('mode') == 'watch' else {
        k: v for k, v in sample.items() if k != 'crc_baseline'}
    print(json.dumps(printable, indent=2))


if __name__ == '__main__':
    main()
