"""Small GUI launcher for reproducible multiplayer diagnostics.

This module intentionally uses only the Python standard library.  It starts
the existing run2.bat path or the Syringe SPAWN path, records the exact input
files and network state, and runs the read-only collector beside the game.
Build with PyInstaller using ``tools/build_multiplayer_diagnostic.bat``.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import ipaddress
import json
import os
import struct
import zlib
from pathlib import Path
import queue
import re
import random
import shutil
import socket
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


ROOT = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parents[1])
sys.path.insert(0, str(Path(__file__).resolve().parent))
if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(ROOT))
from multiplayer_diagnose import watch as watch_game  # noqa: E402
from launcher_lib.core.mp_spawn_config import build_spawn_ini_contents  # noqa: E402


COUNTRY_CHOICES = [
    ("美利坚合众国", 0), ("西太平洋公约", 1), ("法兰西共和国", 2),
    ("德意志联邦", 3), ("联合王国", 4), ("苏维埃俄罗斯", 8),
    ("尤里心灵军团", 9), ("加拿大", 14), ("巴西共和国", 17),
    ("印度共和国", 18), ("人民合作组织", 26),
]

DIAGNOSTIC_HYPOTHESES = {
    "network_path": "netstat/netsh trace records whether UDP 1234 reaches the game host",
    "content_key_mismatch": "compare GameID, header, XOR key and runtime endpoints between peers",
    "integrity_patch_conflict": "CRC mismatch blocks 62, 64, 114 or 192 can implicate launcher code writes",
    "spawn_mapping": "compare spawn.ini/spawnmap.ini hashes and complete snapshots",
    "ai_or_sync_failure": "compare frame progression, read errors and exit codes around AI startup",
}


class SimpleMixReader:
    """Read Westwood MIX entries with lazy support for encrypted indexes."""

    INDEX_ENTRY_SIZE = 12

    def __init__(self, data: bytes):
        self.data = data
        self.entries = {}
        self.encrypted = False
        self._parse()

    @staticmethod
    def filename_to_key(name: str) -> int:
        # This is the same padded, upper-case CRC used by the project's
        # MixReader. MIX stores names as hashes, so the original filename is
        # retained by the caller for logging only.
        name = name.upper().replace("/", "\\")
        length = len(name)
        aligned = length & ~3
        if length & 3:
            name += chr(length - aligned)
            name += name[aligned] * (3 - (length & 3))
        return zlib.crc32(name.encode("latin-1")) & 0xffffffff

    def _parse(self):
        if len(self.data) < 6:
            raise ValueError("MIX 文件头不完整")
        if self.data[:2] == b"\x00\x00":
            flags = struct.unpack_from("<H", self.data, 2)[0]
            self.encrypted = bool(flags & 0x02)
            if self.encrypted:
                if len(self.data) < 92:
                    raise ValueError("MIX 加密头不完整")
                # Import the project's dependency-free Westwood Blowfish only
                # for encrypted files; ordinary MIX startup stays lightweight.
                from launcher_lib.utils.mix.crypto import BlowfishWW, get_blowfish_key
                key = get_blowfish_key(self.data[4:84])
                cipher = BlowfishWW(key)
                first = cipher.decipher(self.data[84:92])
                if len(first) < 6:
                    raise ValueError("MIX 加密索引头无法解密")
                count = struct.unpack_from("<H", first, 0)[0]
                total = 6 + count * self.INDEX_ENTRY_SIZE
                encrypted_size = (total + 7) & ~7
                if 84 + encrypted_size > len(self.data):
                    raise ValueError("MIX 加密索引超出文件范围")
                header = cipher.decipher(self.data[84:84 + encrypted_size])
                if len(header) < total:
                    raise ValueError("MIX 加密索引解密结果不完整")
                index_offset = 6
                body_offset = 84 + encrypted_size
                if body_offset > len(self.data):
                    raise ValueError("MIX 加密索引超出文件范围")
                self._read_entries(header, index_offset, count, body_offset)
                return
            count = struct.unpack_from("<H", self.data, 4)[0]
            index_offset = 10
        else:
            count = struct.unpack_from("<H", self.data, 0)[0]
            index_offset = 6
        body_offset = index_offset + count * self.INDEX_ENTRY_SIZE
        if body_offset > len(self.data):
            raise ValueError("MIX 索引超出文件范围")
        self._read_entries(self.data, index_offset, count, body_offset)

    def _read_entries(self, data, index_offset, count, body_offset):
        for index in range(count):
            offset = index_offset + index * self.INDEX_ENTRY_SIZE
            key, relative, size = struct.unpack_from("<III", data, offset)
            start = body_offset + relative
            end = start + size
            if end > len(self.data):
                raise ValueError("MIX 条目超出文件范围")
            self.entries[key] = (start, size)

    def read(self, key: int) -> bytes | None:
        entry = self.entries.get(key)
        if entry is None:
            return None
        start, size = entry
        return self.data[start:start + size]


def _mix_paths(root: Path):
    preferred = [root / name for name in ("expandmd96.mix", "expandmd94.mix", "expandmd99.mix")]
    others = sorted(root.glob("*.mix"), key=lambda path: path.name.lower())
    return list(dict.fromkeys(path for path in preferred + others if path.is_file()))


def _map_label(name: str, source: Path | None = None):
    return f"{name} [{source.name}]" if source else name


def _map_name_from_label(value: str):
    return re.sub(r"\s+\[[^\]]+\]\s*$", "", str(value).strip())


def _resolve_map(root: Path, map_name: str):
    """Return (bytes, display name, source path, mix key) for a map."""
    requested = _map_name_from_label(map_name)
    names = [requested]
    if Path(requested).suffix.lower() not in {".map", ".yrm"}:
        names += [requested + ".map", requested + ".yrm"]
    for candidate in (root / name for name in names):
        if candidate.is_file():
            return candidate.read_bytes(), candidate.name, candidate, None
    for directory in (root / "maps", root):
        for name in names:
            candidate = directory / name
            if candidate.is_file():
                return candidate.read_bytes(), candidate.name, candidate, None
    mix_errors = []
    for mix_path in _mix_paths(root):
        try:
            reader = SimpleMixReader(mix_path.read_bytes())
        except (OSError, ValueError) as exc:
            mix_errors.append(f"{mix_path.name}: {exc}")
            continue
        for name in names:
            key = reader.filename_to_key(name)
            data = reader.read(key)
            if data is not None:
                return data, name, mix_path, key
    if mix_errors and not any((root / name).is_file() for name in names):
        encrypted = [item for item in mix_errors if "加密索引" in item]
        if encrypted:
            raise ValueError("所选地图位于加密 MIX，但索引无法解密；请确认 MIX 与游戏版本匹配")
    raise FileNotFoundError(f"找不到选择的地图：{requested}")


def _stamp():
    return _dt.datetime.now().strftime("%Y%m%d-%H%M%S")


def _sha256(path: Path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _run_capture(args, cwd, timeout=15):
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    try:
        result = subprocess.run(args, cwd=str(cwd), capture_output=True,
                                text=True, encoding="utf-8", errors="replace",
                                timeout=timeout, creationflags=flags)
        return {"args": [str(x) for x in args], "returncode": result.returncode,
                "stdout": result.stdout[-20000:], "stderr": result.stderr[-20000:]}
    except Exception as exc:
        return {"args": [str(x) for x in args], "error": repr(exc)}


def _write_event(path: Path, event, **fields):
    line = {"time": _dt.datetime.now(_dt.timezone.utc).isoformat(),
            "event": event, **fields}
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(line, ensure_ascii=False) + "\n")
        stream.flush()
    return line


def _network_snapshot(root: Path):
    result = {"hostname": socket.gethostname(), "addresses": [], "commands": []}
    try:
        result["addresses"] = sorted({item[4][0] for item in socket.getaddrinfo(
            socket.gethostname(), None, socket.AF_INET)})
    except OSError as exc:
        result["address_error"] = str(exc)
    for command in (("ipconfig",), ("route", "print", "-4"),
                    ("netstat", "-ano", "-p", "udp"),
                    ("netsh", "advfirewall", "show", "allprofiles"),
                    ("tasklist", "/fo", "csv", "/v")):
        result["commands"].append(_run_capture(command, root))
    return result


def _inventory(root: Path, output: Path):
    extensions = {".exe", ".dll", ".mix", ".ini", ".bat", ".map"}
    for path in sorted(root.iterdir()):
        if path.is_file() and path.suffix.lower() in extensions:
            try:
                _write_event(output, "file", name=path.name, size=path.stat().st_size,
                             sha256=_sha256(path))
            except OSError as exc:
                _write_event(output, "file_error", name=path.name, error=str(exc))


def _spawn_files(root: Path, output: Path):
    for name in ("spawn.ini", "spawnmap.ini"):
        path = root / name
        if not path.exists():
            _write_event(output, "spawn_missing", name=name)
            continue
        try:
            data = path.read_bytes()
            _write_event(output, "spawn_snapshot", name=name, size=len(data),
                         sha256=hashlib.sha256(data).hexdigest(),
                         content=data.decode("utf-8-sig", errors="replace"))
        except OSError as exc:
            _write_event(output, "spawn_error", name=name, error=str(exc))


def _backup_spawn_files(root: Path, session_dir: Path, output: Path):
    for name in ("spawn.ini", "spawnmap.ini"):
        source = root / name
        if not source.is_file():
            continue
        destination = session_dir / f"before-{name}"
        try:
            shutil.copy2(source, destination)
            _write_event(output, "spawn_backup", name=name,
                         path=str(destination), sha256=_sha256(destination))
        except OSError as exc:
            _write_event(output, "spawn_backup_error", name=name, error=str(exc))


def _start_net_trace(root: Path, trace_path: Path):
    """Start Windows' built-in packet trace when available.

    The command may require an elevated GUI. Failure is recorded by the caller
    and never prevents the game from starting.
    """
    return _run_capture(("netsh", "trace", "start", "capture=yes", "report=no",
                         "persistent=no", f"tracefile={trace_path}", "maxsize=512"), root)


def _stop_net_trace(root: Path):
    return _run_capture(("netsh", "trace", "stop"), root)


def _windows_error_events(root: Path):
    if os.name != "nt":
        return {"error": "Windows event log is only available on Windows"}
    return _run_capture(("wevtutil", "qe", "Application", "/q:*[System[(Provider[@Name='Application Error'])]]",
                         "/f:text", "/c:10", "/rd:true"), root, timeout=30)


def _safe_int(value, default, minimum=0, maximum=99):
    try:
        return max(minimum, min(maximum, int(value)))
    except (TypeError, ValueError):
        return default


def _country_id(value):
    match = re.search(r"\((\d+)\)\s*$", str(value).strip())
    return str(int(match.group(1))) if match else str(value).strip() or "0"


def generate_spawn(root: Path, local_name, local_ip, peer_ip, map_name,
                   country, ai_count, port, game_id, is_host=False,
                   peer_country=None, peer_name="Remote"):
    """Generate matching perspectives using one canonical host-first roster."""
    port, ai_count, game_id = int(port), int(ai_count), int(game_id)
    if not (1 <= port <= 65535 and 0 <= ai_count <= 6 and 1 <= game_id <= 0x7FFFFFFF):
        raise ValueError("端口、AI 数量或 GameID 超出范围")
    local_ip = str(ipaddress.IPv4Address(local_ip))
    peer_ip = str(ipaddress.IPv4Address(peer_ip))
    if local_ip == peer_ip:
        raise ValueError("本机和对方 IP 不能相同")
    map_name = map_name.strip()
    map_bytes, resolved_name, source, mix_key = _resolve_map(root, map_name)
    for encoding in ("utf-8-sig", "gbk", "latin-1"):
        try:
            map_text = map_bytes.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    sections = {}
    current_section = None
    for line in map_text.splitlines():
        match = re.match(r"^\s*\[([^\]]+)\]\s*$", line)
        if match:
            current_section = match.group(1).strip().lower()
            sections.setdefault(current_section, [])
        elif current_section is not None:
            sections[current_section].append(line)
    waypoint_section = sections.get("waypoints")
    if waypoint_section is None:
        raise ValueError("地图缺少 Waypoints，不能确定玩家出生点")
    waypoint_indices = {int(match.group(1)) for line in waypoint_section
                        if (match := re.match(r"\s*(\d+)\s*=", line))}
    waypoint_capacity = 0
    while waypoint_capacity < 8 and waypoint_capacity in waypoint_indices:
        waypoint_capacity += 1
    declared_max = next((int(match.group(1)) for line in sections.get("basic", [])
                         if (match := re.match(r"\s*MaxPlayers\s*=\s*(\d+)", line, re.I))),
                        waypoint_capacity)
    capacity = min(waypoint_capacity, declared_max)
    if capacity < 2 + ai_count:
        raise ValueError(f"地图容量为 {capacity}，无法容纳 {2 + ai_count} 名参与者")
    country = str(country).strip() or "0"
    peer_country = str(peer_country if peer_country is not None else country).strip() or "0"
    # Keep the shared roster in host-first order on both machines. The local
    # process is selected only after the roster is built; otherwise the two
    # perspectives silently swap colors, countries and network identities.
    if is_host:
        host_data = ("host", local_name or "Host", local_ip, country, "0", "1")
        client_data = ("client", peer_name or "Client", peer_ip, peer_country, "1", "2")
    else:
        host_data = ("host", peer_name or "Host", peer_ip, peer_country, "0", "1")
        client_data = ("client", local_name or "Client", local_ip, country, "1", "2")
    players = []
    for pid, name, ip, side, color, position in (host_data, client_data):
        players.append({"player_id": pid, "name": name, "ip": ip,
                        "config": {"country": side, "color": color,
                                   "position": position}})
    local_id = "host" if is_host else "client"
    ai = [{"country": country, "color": "随机", "position": "随机",
           "slot": "中等：久经沙场"} for _ in range(ai_count)]
    settings = {
        "scenario": "spawnmap.ini", "map_name": resolved_name,
        "map_section": Path(resolved_name).stem, "map_maxplayers": capacity,
        "mode_display": "诊断", "game_mode": 3, "host_ip": local_ip or "127.0.0.1",
        "host_player_id": "host", "credits": 10000,
        "game_speed": 2,
    }
    generated = build_spawn_ini_contents(
        players, ai,
        {host_data[3]: _safe_int(host_data[3], 0, 0, 255),
         client_data[3]: _safe_int(client_data[3], 0, 0, 255)},
        {str(index): index for index in range(8)}, settings,
        rng=random.Random(game_id), game_id=game_id, seed=game_id)
    content = generated[local_id]
    if port != 1234:
        # Only [Settings] and [OtherN] carry the game's UDP port. The
        # [Tunnel] section must stay on zero so the spawner keeps the direct
        # n2n path instead of enabling the relay protocol.
        section = None
        patched = []
        for line in content.splitlines():
            header = re.match(r"^\s*\[([^\]]+)\]\s*$", line)
            if header:
                section = header.group(1).strip().lower()
            if (section == "settings" or re.match(r"^other\d+$", section or "", re.I)) \
                    and re.match(r"^\s*Port\s*=\s*1234\s*$", line, re.I):
                line = re.sub(r"^\s*Port\s*=.*$", f"Port={port}", line, flags=re.I)
            patched.append(line)
        content = "\n".join(patched)
    map_path = root / "spawnmap.ini"
    map_path.write_bytes(map_bytes)
    (root / "spawn.ini").write_text(content, encoding="utf-8")
    return {"spawn_ini": str(root / "spawn.ini"), "spawnmap_ini": str(map_path),
            "map_name": resolved_name, "ai_count": ai_count, "peer_ip": peer_ip,
            "port": port, "game_id": game_id, "host": bool(is_host),
            "map_source": str(source), "map_source_sha256": _sha256(source),
            "map_source_type": "mix" if mix_key is not None else "file",
            "map_entry_hash": mix_key,
            "map_entry_size": len(map_bytes),
            "map_sha256": hashlib.sha256(map_bytes).hexdigest(),
            "spawnmap_sha256": _sha256(map_path)}


class DiagnosticGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("联机诊断启动器")
        self.geometry("760x620")
        self.minsize(680, 520)
        self.events = queue.Queue()
        self.game_process = None
        self.monitor_thread = None
        self.monitor_stop = threading.Event()
        self.session_dir = None
        self.log_path = None
        self._build()
        self.after(100, self._drain_events)

    def _build(self):
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)
        form = ttk.Frame(frame)
        form.pack(fill="x")
        self.status = tk.StringVar(value="")
        self.root_var = tk.StringVar(value=str(ROOT))
        self.exe_var = tk.StringVar(value="gamemd.exe")
        self.syringe_var = tk.StringVar(value="Syringe.exe")
        self.local_var = tk.StringVar(value="Player")
        self.peer_name_var = tk.StringVar(value="Remote")
        self.ip_var = tk.StringVar()
        self.peer_var = tk.StringVar()
        self.map_var = tk.StringVar(value="diagnostic.map")
        self.country_var = tk.StringVar(value="美利坚合众国 (0)")
        self.peer_country_var = tk.StringVar(value="美利坚合众国 (0)")
        self.ai_var = tk.StringVar(value="0")
        self.port_var = tk.StringVar(value="1234")
        self.game_id_var = tk.StringVar(value="14101")
        self.host_var = tk.BooleanVar(value=False)
        rows = [("游戏目录", self.root_var, True), ("游戏 EXE", self.exe_var, False),
                ("Syringe", self.syringe_var, False), ("本机玩家名", self.local_var, False),
                ("对方玩家名", self.peer_name_var, False), ("本机虚拟 IP", self.ip_var, False),
                ("对方虚拟 IP", self.peer_var, False), ("地图名", self.map_var, False),
                ("本机国家", self.country_var, False), ("对方国家", self.peer_country_var, False),
                ("AI 数量", self.ai_var, False),
                ("游戏 UDP 端口", self.port_var, False), ("本局 GameID（双方相同）", self.game_id_var, False)]
        for row, (label, var, browse) in enumerate(rows):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", pady=3)
            if label == "地图名":
                widget = ttk.Combobox(form, textvariable=var, width=63,
                                      values=[], state="normal")
                self.map_combo = widget
            elif label in {"本机国家", "对方国家"}:
                values = [f"{name} ({cid})" for name, cid in COUNTRY_CHOICES]
                widget = ttk.Combobox(form, textvariable=var, width=63,
                                      values=values, state="normal")
            else:
                widget = ttk.Entry(form, textvariable=var, width=66)
            widget.grid(row=row, column=1, sticky="ew", pady=3)
            if browse:
                ttk.Button(form, text="选择", command=self._choose_root).grid(row=row, column=2, padx=5)
            elif label == "本机虚拟 IP":
                ttk.Button(form, text="自动", command=self._detect_ip).grid(row=row, column=2, padx=5)
        form.columnconfigure(1, weight=1)
        self.status.set("正在扫描游戏目录中的地图，请稍候…")
        threading.Thread(target=self._refresh_map_choices, daemon=True).start()
        ttk.Separator(frame).pack(fill="x", pady=10)
        ttk.Checkbutton(frame, text="我是房主", variable=self.host_var).pack(anchor="w")
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="run2.bat 原版启动", command=lambda: self.start("run2")).pack(side="left", padx=3)
        ttk.Button(buttons, text="Syringe SPAWN 启动", command=lambda: self.start("syringe")).pack(side="left", padx=3)
        ttk.Button(buttons, text="停止监测", command=self.stop_monitor).pack(side="left", padx=3)
        ttk.Button(buttons, text="打开日志目录", command=self.open_logs).pack(side="right", padx=3)
        self.status.set("等待启动。请双方各自运行一份工具，并为每局保留独立日志。")
        ttk.Label(frame, textvariable=self.status, wraplength=720).pack(anchor="w", pady=8)
        self.text = tk.Text(frame, height=22, state="disabled", font=("Consolas", 9))
        self.text.pack(fill="both", expand=True)

    def _choose_root(self):
        value = filedialog.askdirectory(initialdir=self.root_var.get())
        if value:
            self.root_var.set(value)
            self._refresh_map_choices()

    def _refresh_map_choices(self):
        choices = self._map_choices()
        def apply():
            self.map_combo["values"] = choices
            if choices and self.map_var.get() == "diagnostic.map":
                self.map_var.set(choices[0])
            self.status.set(f"已发现 {len(choices)} 张地图，请从下拉框选择")
        self.after(0, apply)

    def _map_choices(self):
        root = Path(self.root_var.get()).expanduser()
        if not root.is_dir():
            return []
        choices = []
        paths = []
        for directory in (root / "maps", root):
            if directory.is_dir():
                paths.extend(directory.glob("*.map"))
                paths.extend(directory.glob("*.yrm"))
        choices.extend(path.name for path in paths)
        for mix_path in _mix_paths(root):
            try:
                with mix_path.open("rb") as stream:
                    reader = SimpleMixReader(stream.read())
            except (OSError, ValueError):
                continue
            # MIX indexes only contain hashes. Resolve the standard map names
            # used by Westwood maps without trying to reverse arbitrary hashes.
            for stem in ("all", "arena", "mp", "new", "snow", "urban", "desert"):
                for index in range(1, 100):
                    for trailer in ("", "t"):
                        for suffix in (".map", ".yrm"):
                            name = f"{stem}{index:02d}{trailer}{suffix}"
                            if reader.filename_to_key(name) in reader.entries:
                                choices.append(_map_label(name, mix_path))
        return sorted(set(choices), key=str.lower)

    def _detect_ip(self):
        result = _run_capture(("ipconfig",), Path(self.root_var.get()).expanduser())
        text = result.get("stdout", "")
        addresses = re.findall(r"(?<!\d)(10\.\d{1,3}(?:\.\d{1,3}){2})(?!\d)", text)
        if not addresses:
            addresses = re.findall(r"(?<!\d)(192\.168\.\d{1,3}\.\d{1,3})(?!\d)", text)
        if addresses:
            self.ip_var.set(addresses[0])
            self.status.set(f"已识别本机地址：{addresses[0]}。请确认它是 n2n 虚拟网卡地址。")
        else:
            self.status.set("未识别到 IPv4 地址，请手工填写 n2n 虚拟 IP。")

    def _append(self, value):
        self.text.configure(state="normal")
        self.text.insert("end", value + "\n")
        self.text.see("end")
        self.text.configure(state="disabled")

    def _emit(self, event, **fields):
        if self.log_path:
            line = _write_event(self.log_path, event, **fields)
            self.events.put(json.dumps(line, ensure_ascii=False))

    def start(self, mode):
        if ((self.game_process and self.game_process.poll() is None) or
                (self.monitor_thread and self.monitor_thread.is_alive())):
            messagebox.showwarning("正在运行", "当前已有一局游戏监测，请先结束游戏。")
            return
        root = Path(self.root_var.get()).expanduser().resolve()
        if not root.is_dir():
            messagebox.showerror("目录错误", f"目录不存在：{root}")
            return
        exe = root / self.exe_var.get().strip()
        syringe = root / self.syringe_var.get().strip()
        if not exe.exists():
            messagebox.showerror("文件错误", f"找不到游戏 EXE：{exe}")
            return
        if mode == "run2" and not (root / "run2.bat").exists():
            messagebox.showerror("文件错误", f"找不到：{root / 'run2.bat'}")
            return
        if mode == "syringe" and not syringe.exists():
            messagebox.showerror("文件错误", f"找不到 Syringe：{syringe}")
            return
        self.session_dir = root / "multiplayer-diagnostics" / f"{_stamp()}-{mode}"
        self.current_mode = mode
        self.session_dir.mkdir(parents=True, exist_ok=False)
        self.log_path = self.session_dir / "events.jsonl"
        self.monitor_stop.clear()
        self._emit("session_start", mode=mode, root=str(root), exe=str(exe),
                   syringe=str(syringe), pid=os.getpid())
        self._emit("user_config", local_name=self.local_var.get(),
                   peer_name=self.peer_name_var.get(),
                   local_ip=self.ip_var.get(), peer_ip=self.peer_var.get(),
                   map_name=self.map_var.get(), country=self.country_var.get(),
                   peer_country=self.peer_country_var.get(),
                   ai_count=self.ai_var.get(), port=self.port_var.get(),
                   game_id=self.game_id_var.get(), is_host=self.host_var.get())
        self._emit("diagnostic_hypotheses", hypotheses=DIAGNOSTIC_HYPOTHESES)
        self._emit("network_snapshot", **_network_snapshot(root))
        self.trace_path = self.session_dir / "network.etl"
        if mode == "syringe":
            _backup_spawn_files(root, self.session_dir, self.log_path)
            try:
                country_id = _country_id(self.country_var.get())
                peer_country_id = _country_id(self.peer_country_var.get())
                spawn = generate_spawn(root, self.local_var.get(), self.ip_var.get(),
                                       self.peer_var.get(), self.map_var.get(),
                                       country_id, self.ai_var.get(), self.port_var.get(),
                                       self.game_id_var.get(), self.host_var.get(),
                                       peer_country=peer_country_id,
                                       peer_name=self.peer_name_var.get())
                self._emit("spawn_generated", **spawn)
            except (OSError, ValueError) as exc:
                self._emit("spawn_error", error=str(exc))
                messagebox.showerror("spawn 配置失败", str(exc))
                return
        _spawn_files(root, self.log_path)
        trace_result = _start_net_trace(root, self.trace_path)
        self.trace_started = trace_result.get("returncode") == 0
        self._emit("net_trace_start", result=trace_result,
                   tracefile=str(self.trace_path), started=self.trace_started)
        self._append(f"日志：{self.log_path}")
        self.status.set("监测已启动，等待 gamemd.exe。请正常进行联机测试。")
        self.monitor_thread = threading.Thread(target=self._monitor, args=(root,), daemon=True)
        self.monitor_thread.start()
        try:
            if mode == "run2":
                command = ["cmd.exe", "/d", "/c", "run2.bat"]
            else:
                # Keep the invocation identical to the launcher.  Syringe
                # resolves the target and its hook DLLs relative to the game
                # working directory; passing an absolute target here changes
                # that bootstrap path on some installations.
                command = f'"{syringe.name}" "{exe.name}" -SPAWN'
            flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0) if os.name == "nt" else 0
            self.game_process = subprocess.Popen(
                command,
                cwd=str(root),
                shell=mode == "syringe",
                creationflags=flags,
            )
            self._emit("launcher_process", command=command, pid=self.game_process.pid)
            # Hashing the large MIX files can take minutes and must not delay
            # the actual game launch.  Collect the inventory in the background
            # after the launcher process has been created.
            threading.Thread(
                target=_inventory,
                args=(root, self.log_path),
                name="diagnostic-inventory",
                daemon=True,
            ).start()
        except OSError as exc:
            self._emit("launcher_error", error=str(exc))
            if getattr(self, "trace_started", False):
                self._emit("net_trace_stop", result=_stop_net_trace(root))
                self._capture_runtime_files(root)
            if self.monitor_stop is not None:
                self.monitor_stop.set()
            self._emit("session_end", incomplete=True)
            messagebox.showerror("启动失败", str(exc))

    def _monitor(self, root):
        class Args:
            pass
        args = Args()
        args.exe = Path(self.exe_var.get().strip()).name
        args.seconds = None
        args.interval = 1.0
        args.stop_event = self.monitor_stop
        # The original run2 path has no NP2 module by design. Syringe must
        # wait for injection so a late-loaded NP2 DLL is sampled rather than
        # being mistaken for a plain game process.
        args.allow_missing_dll = getattr(self, "current_mode", "run2") == "run2"
        poll_thread = threading.Thread(target=self._poll_network, args=(root,), daemon=True)
        poll_thread.start()
        try:
            watch_game(args, self._emit)
        except Exception as exc:
            self._emit("watch_error", error=repr(exc))
        finally:
            self.monitor_stop.set()
            if getattr(self, "trace_started", False):
                self._emit("net_trace_stop", result=_stop_net_trace(root))
            self._capture_runtime_files(root)
            self._emit("windows_application_errors", result=_windows_error_events(root))
            launcher = self.game_process
            if launcher is not None:
                self._emit("launcher_process_exit", returncode=launcher.poll())
        self._emit("session_end")

    def _poll_network(self, root):
        """Record UDP table changes while the game is running."""
        while not self.monitor_stop.wait(2.0):
            result = _run_capture(("netstat", "-ano", "-p", "udp"), root)
            self._emit("network_poll", command=result)

    def _capture_runtime_files(self, root):
        patterns = ("syringe*.log", "*.log", "报错文档.txt")
        seen = set()
        for pattern in patterns:
            for path in root.glob(pattern):
                if path in seen or not path.is_file():
                    continue
                seen.add(path)
                try:
                    data = path.read_bytes()
                    self._emit("runtime_file", name=path.name, size=len(data),
                               sha256=hashlib.sha256(data).hexdigest(),
                               content=data[-50000:].decode("utf-8", errors="replace"))
                except OSError as exc:
                    self._emit("runtime_file_error", name=path.name, error=str(exc))
        trace_path = getattr(self, "trace_path", None)
        if trace_path and trace_path.is_file() and trace_path not in seen:
            try:
                data = trace_path.read_bytes()
                self._emit("network_trace_file", name=trace_path.name, size=len(data),
                           sha256=hashlib.sha256(data).hexdigest())
            except OSError as exc:
                self._emit("network_trace_file_error", name=trace_path.name,
                           error=str(exc))

    def stop_monitor(self):
        self.monitor_stop.set()
        self._emit("monitor_stop_requested")
        self.status.set("已记录停止请求；游戏进程请按正常方式退出。")

    def open_logs(self):
        path = self.session_dir or (Path(self.root_var.get()) / "multiplayer-diagnostics")
        path.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            os.startfile(str(path))
        else:
            subprocess.Popen(["xdg-open", str(path)])

    def _drain_events(self):
        try:
            while True:
                self._append(self.events.get_nowait())
        except queue.Empty:
            pass
        self.after(100, self._drain_events)


def main():
    if os.name != "nt":
        print("此 GUI 用于 Windows 游戏运行环境；Linux 只能检查脚本语法。")
    DiagnosticGUI().mainloop()


if __name__ == "__main__":
    main()
