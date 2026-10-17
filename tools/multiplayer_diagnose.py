"""Read-only NP2 multiplayer evidence collector (Windows, standard library).

Run before launching a match: py tools/multiplayer_diagnose.py --watch
File parity only: py tools/multiplayer_diagnose.py --inventory
Offsets are valid ONLY for the NP2 SHA256 below. No process memory is written.
"""

import argparse
import ctypes
from ctypes import wintypes
import datetime
import hashlib
import ipaddress
import json
from pathlib import Path
import socket
import struct
import sys
import time
import uuid
import zlib


NP2_SHA256 = "a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a"
BLOCK_SIZE = 0x4000
BLOCK_COUNT = 0xF8
HOOKS = {0x702E44: 10, 0x70300F: 6, 0x70337D: 14,
         0x7015D2: 6, 0x4F9628: 6, 0x502866: 6, 0x5C9A2A: 6}


def sha256(path):
    with Path(path).open("rb") as stream:
        digest = hashlib.sha256()
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(data)
        return digest.hexdigest()


def differences(image, saved, seed, start):
    result = []
    for index, expected in enumerate(saved):
        actual = zlib.crc32(image[index * BLOCK_SIZE:(index + 1) * BLOCK_SIZE], seed)
        if actual != expected:
            result.append({"block": index, "address": hex(start + index * BLOCK_SIZE),
                           "saved": hex(expected), "actual": hex(actual)})
    return result


class WindowsReader:
    def __init__(self):
        self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        self.k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        self.k.CloseHandle.argtypes = [wintypes.HANDLE]
        self.k.CloseHandle.restype = wintypes.BOOL
        self.k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.k.OpenProcess.restype = wintypes.HANDLE
        self.k.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p,
                                             ctypes.c_void_p, ctypes.c_size_t,
                                             ctypes.POINTER(ctypes.c_size_t)]
        self.k.ReadProcessMemory.restype = wintypes.BOOL
        self.k.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        self.k.GetExitCodeProcess.restype = wintypes.BOOL
        self.handle = None

    def entries(self, pid=None):
        if pid is None:
            class Entry(ctypes.Structure):
                _fields_ = [("dwSize", wintypes.DWORD), ("usage", wintypes.DWORD),
                            ("pid", wintypes.DWORD), ("heap", ctypes.c_size_t),
                            ("module", wintypes.DWORD), ("threads", wintypes.DWORD),
                            ("parent", wintypes.DWORD), ("priority", wintypes.LONG),
                            ("flags", wintypes.DWORD), ("name", wintypes.WCHAR * 260)]
            flags, first, following = 2, "Process32FirstW", "Process32NextW"
        else:
            class Entry(ctypes.Structure):
                _fields_ = [("dwSize", wintypes.DWORD), ("id", wintypes.DWORD),
                            ("pid", wintypes.DWORD), ("global_usage", wintypes.DWORD),
                            ("process_usage", wintypes.DWORD), ("base", ctypes.c_void_p),
                            ("size", wintypes.DWORD), ("module", wintypes.HMODULE),
                            ("name", wintypes.WCHAR * 256), ("path", wintypes.WCHAR * 260)]
            flags, first, following = 0x18, "Module32FirstW", "Module32NextW"
        snapshot = self.k.CreateToolhelp32Snapshot(flags, pid or 0)
        if snapshot == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            entry = Entry()
            entry.dwSize = ctypes.sizeof(entry)
            first_fn, next_fn = getattr(self.k, first), getattr(self.k, following)
            for fn in (first_fn, next_fn):
                fn.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
                fn.restype = wintypes.BOOL
            if not first_fn(snapshot, ctypes.byref(entry)):
                raise ctypes.WinError(ctypes.get_last_error())
            while True:
                yield Entry.from_buffer_copy(entry)
                if not next_fn(snapshot, ctypes.byref(entry)):
                    error = ctypes.get_last_error()
                    if error != 18:  # ERROR_NO_MORE_FILES
                        raise ctypes.WinError(error)
                    break
        finally:
            self.k.CloseHandle(snapshot)

    def read(self, address, size):
        buffer = ctypes.create_string_buffer(size)
        count = ctypes.c_size_t()
        if not self.k.ReadProcessMemory(self.handle, address, buffer, size, ctypes.byref(count)):
            raise ctypes.WinError(ctypes.get_last_error())
        if count.value != size:
            raise OSError(f"partial memory read at {address:#x}: {count.value}/{size}")
        return buffer.raw

    def u32(self, address):
        return struct.unpack("<I", self.read(address, 4))[0]


def sample(reader, dll, game):
    seed = reader.u32(dll + 0x6E11C)
    saved_bytes = reader.read(dll + 0x6DD38, BLOCK_COUNT * 4)
    start = (~reader.u32(dll + 0x322D8)) & 0xFFFFFFFF
    image = reader.read(start, BLOCK_COUNT * BLOCK_SIZE)
    saved = struct.unpack("<248I", saved_bytes)
    # A baseline can be rewritten during scenario initialization. Discard torn samples.
    stable = (saved_bytes == reader.read(dll + 0x6DD38, BLOCK_COUNT * 4)
              and seed == reader.u32(dll + 0x6E11C))
    game_id = reader.u32(reader.u32(dll + 0x321DC))
    peers = reader.read(dll + 0x61CC8, 64)
    endpoints = []
    for index in range(8):
        port, ip = struct.unpack_from("<H2x4s", peers, index * 8)
        endpoints.append({"slot": index + 1, "ip": socket.inet_ntoa(ip),
                          "port": socket.ntohs(port)})
    checker = reader.read(game + 0x15D8B4, 5)
    destination = None
    if checker[0] == 0xE8:
        destination = game + 0x15D8B4 + 5 + struct.unpack("<i", checker[1:])[0]
    return {"session": reader.u32(reader.u32(dll + 0x32028)),
            "game_id": game_id, "header": hex(seed),
            "expected_header": hex(((game_id >> 8) | (game_id << 24)) & 0xFFFFFFFF),
            "xor_key": hex(reader.u32(dll + 0x6E120)),
            "frame": reader.u32(game + 0x68ED84),
            "checker_index": reader.read(dll + 0x6E118, 1)[0],
            "checker_installed": destination == dll + 0xBE10,
            "baseline_stable": stable, "baseline_nonzero": any(saved),
            "observed_mismatches": differences(image, saved, seed, start) if stable and any(saved) else None,
            "endpoints": endpoints, "ignore_source_port": bool(reader.read(dll + 0x3221C, 1)[0]),
            "hook_bytes": {hex(a): reader.read(game + a - 0x400000, n).hex()
                           for a, n in HOOKS.items()}}


def watch(args, emit):
    if sys.platform != "win32":
        raise RuntimeError("--watch requires Windows; --inventory works on any platform")
    reader = WindowsReader()
    deadline = None if args.seconds is None else time.monotonic() + args.seconds
    attached = False
    basic_attached = False
    missing_dll_reported = False
    detected_pid = None
    access_denied_since = None
    try:
        while True:
            now = time.monotonic()
            stop_event = getattr(args, "stop_event", None)
            if stop_event is not None and stop_event.is_set():
                emit("watch_stop_requested")
                return
            if deadline is not None and now >= deadline:
                break
            if not attached:
                matches = [p.pid for p in reader.entries() if p.name.lower() == args.exe.lower()]
                if len(matches) > 1:
                    raise RuntimeError("Multiple game processes; close the extra games first")
                if not matches:
                    detected_pid = None
                    time.sleep(args.interval)
                    continue
                pid = matches[0]
                if pid != detected_pid:
                    emit("game_detected", pid=pid)
                    detected_pid = pid
                    missing_dll_reported = False
                try:
                    modules = list(reader.entries(pid))
                except OSError as exc:
                    # Toolhelp snapshots can race module injection or process exit.
                    # Access may also be denied while the launcher initializes the game.
                    error = getattr(exc, "winerror", None)
                    if error not in (5, 24, 87, 299, 1168):
                        raise
                    if error == 5:
                        if access_denied_since is None:
                            access_denied_since = now
                        if now - access_denied_since >= 10:
                            raise RuntimeError(
                                "读取游戏模块连续被拒绝 10 秒。请以管理员身份运行游戏监控程序；"
                                "若已经提权，请检查游戏是否启用了进程保护或安全软件拦截。") from exc
                    else:
                        access_denied_since = None
                    fields = {"pid": pid, "winerror": error, "error": str(exc)}
                    if error == 5:
                        fields["hint"] = ("无法读取游戏模块；请确认游戏与诊断程序以相同权限运行。"
                                          "若游戏以管理员身份运行，请以管理员身份启动诊断程序。")
                    emit("attach_retry", **fields)
                    time.sleep(args.interval)
                    continue
                access_denied_since = None
                dll = next((m for m in modules if m.name.lower() == "cncnet-spawner-np2.dll"), None)
                game = next((m for m in modules if m.name.lower() == args.exe.lower()), None)
                if not game or (not dll and not getattr(args, "allow_missing_dll", False)):
                    if game and not dll and not missing_dll_reported:
                        emit("np2_missing", pid=pid,
                             modules=[m.name for m in modules],
                             hint="等待 CnCNet-Spawner-NP2.dll 注入")
                        missing_dll_reported = True
                    if not any(p.pid == pid for p in reader.entries()):
                        emit("process_exit_before_attach", pid=pid)
                        return
                    time.sleep(args.interval)
                    continue
                if not dll:
                    reader.handle = reader.k.OpenProcess(0x1010, False, pid)
                    if not reader.handle:
                        raise ctypes.WinError(ctypes.get_last_error())
                    emit("attached_basic", pid=pid, game_base=hex(game.base or 0),
                         dll_present=False, exe_sha256=sha256(game.path),
                         exe_path=game.path,
                         modules=[{"name": m.name, "base": hex(m.base or 0),
                                   "path": m.path} for m in modules])
                    attached = True
                    basic_attached = True
                    continue
                digest = sha256(dll.path)
                if digest != NP2_SHA256:
                    reader.handle = reader.k.OpenProcess(0x1010, False, pid)
                    if not reader.handle:
                        raise ctypes.WinError(ctypes.get_last_error())
                    emit("np2_unsupported", pid=pid, dll_sha256=digest,
                         expected_sha256=NP2_SHA256, dll_path=dll.path,
                         exe_sha256=sha256(game.path),
                         modules=[{"name": m.name, "base": hex(m.base or 0),
                                   "path": m.path} for m in modules],
                         hint="已记录网络与进程证据；固定偏移内存采样已跳过")
                    attached = True
                    basic_attached = True
                    continue
                reader.handle = reader.k.OpenProcess(0x1010, False, pid)  # QUERY_LIMITED_INFORMATION | VM_READ
                if not reader.handle:
                    raise ctypes.WinError(ctypes.get_last_error())
                emit("attached", pid=pid, dll_base=hex(dll.base), game_base=hex(game.base),
                     dll_sha256=digest, exe_sha256=sha256(game.path),
                     exe_path=game.path, dll_path=dll.path)
                attached = True
            exit_code = wintypes.DWORD()
            if not reader.k.GetExitCodeProcess(reader.handle, ctypes.byref(exit_code)):
                raise ctypes.WinError(ctypes.get_last_error())
            if exit_code.value != 259:
                emit("process_exit", exit_code=hex(exit_code.value))
                return
            if basic_attached:
                emit("process_poll", pid=detected_pid)
                time.sleep(args.interval)
                continue
            try:
                emit("sample", **sample(reader, dll.base, game.base))
            except OSError as exc:
                emit("read_error", error=str(exc))
            time.sleep(args.interval)
        emit("timeout", attached=attached)
    finally:
        if reader.handle:
            reader.k.CloseHandle(reader.handle)


def udp_probe(args, emit):
    """Both peers run this with the game closed; bind the actual game UDP port."""
    peers = {(str(ipaddress.IPv4Address(ip)), args.udp_port)
             for ip in args.udp_peer}
    nonce = uuid.uuid4().hex
    deadline = time.monotonic() + args.seconds
    next_send = 0
    pending = {}
    sequence = 0
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind((str(ipaddress.IPv4Address(args.local_ip)), args.udp_port))
        sock.settimeout(0.2)
        emit("udp_bound", local_ip=args.local_ip, port=args.udp_port,
             peers=sorted(peers), note="close game on both machines for this probe")
        while time.monotonic() < deadline:
            now = time.monotonic()
            if now >= next_send:
                sequence += 1
                message = {"tag": "waw-diagnostic-v1", "kind": "ping",
                           "nonce": nonce, "sequence": sequence}
                for peer in sorted(peers):
                    try:
                        sock.sendto(json.dumps(message).encode("ascii"), peer)
                        pending[(sequence, peer)] = now
                        emit("udp_sent", peer=peer, sequence=sequence)
                    except OSError as exc:
                        emit("udp_send_error", peer=peer, error=str(exc))
                # Keep at most the last minute of requests in long probes.
                pending = {key: sent for key, sent in pending.items() if now - sent < 60}
                next_send = now + args.interval
            try:
                data, source = sock.recvfrom(1024)
            except socket.timeout:
                continue
            except OSError as exc:
                emit("udp_receive_error", error=str(exc))
                continue
            if source not in peers:
                emit("udp_unexpected_source", source=source, length=len(data))
                continue
            try:
                message = json.loads(data)
            except (ValueError, UnicodeError):
                continue
            if not isinstance(message, dict) or message.get("tag") != "waw-diagnostic-v1":
                continue
            seq = message.get("sequence")
            if not isinstance(seq, int) or not isinstance(message.get("nonce"), str):
                continue
            if message.get("kind") == "ping":
                emit("udp_ping_received", source=source, sequence=seq)
                message["kind"] = "pong"
                sock.sendto(json.dumps(message).encode("ascii"), source)
            elif message.get("kind") == "pong" and message.get("nonce") == nonce:
                sent = pending.pop((seq, source), None)
                if sent is not None:
                    emit("udp_pong_received", source=source, sequence=seq,
                         rtt_ms=round((time.monotonic() - sent) * 1000, 2))
        emit("udp_probe_finished", unanswered_recent_requests=len(pending))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", action="store_true")
    parser.add_argument("--watch", action="store_true")
    parser.add_argument("--udp-peer", action="append", default=[], metavar="IP")
    parser.add_argument("--local-ip", help="local n2n IPv4 address, required for UDP probe")
    parser.add_argument("--udp-port", type=int, default=1234)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--exe", default="gamemd.exe")
    parser.add_argument("--seconds", type=float, default=180)
    parser.add_argument("--interval", type=float, default=1)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not (args.inventory or args.watch or args.udp_peer) or args.seconds <= 0 or args.interval <= 0:
        parser.error("choose --inventory, --watch or --udp-peer; seconds and interval must be positive")
    if args.udp_peer and (not args.local_ip or args.watch or args.inventory):
        parser.error("UDP probe requires --local-ip and must run separately with the game closed")
    if not 1 <= args.udp_port <= 65535:
        parser.error("UDP port must be between 1 and 65535")
    output = args.output or Path(f"multiplayer-evidence-{datetime.datetime.now():%Y%m%d-%H%M%S}.jsonl")
    with output.open("x", encoding="utf-8") as stream:
        def emit(event, **fields):
            line = json.dumps({"time": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                               "event": event, **fields}, ensure_ascii=False)
            stream.write(line + "\n")
            stream.flush()
            print(line, flush=True)
        try:
            if args.inventory:
                for file in sorted(args.root.iterdir()):
                    if file.is_file() and file.suffix.lower() in {".exe", ".dll", ".ddll", ".mix", ".ini"}:
                        try:
                            emit("file", name=file.name, size=file.stat().st_size, sha256=sha256(file))
                        except OSError as exc:
                            emit("file_error", name=file.name, error=str(exc))
            if args.watch:
                watch(args, emit)
            if args.udp_peer:
                udp_probe(args, emit)
        except (OSError, RuntimeError, ValueError) as exc:
            emit("error", error=str(exc))
            return 1
        except KeyboardInterrupt:
            emit("interrupted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
