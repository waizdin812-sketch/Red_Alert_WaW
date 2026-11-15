"""Real-time RA2/YR score ledger.

This monitor instruments the score stores in the running gamemd.exe process.
It reports three engine-side buckets:

* kill: direct destruction score writes (GetPointsValue paths)
* mining: GiveTiberium / resource-storage score writes (the ``amount * 5`` path)
* other: score changes not attributed to either instrumented family

Run from the game directory with::

    python -m launcher_lib.utils.score_breakdown_monitor

The addresses are for the 0x400000 YR/gamemd build used by this repository.
The script rebases them against the actual module base, verifies every patch,
and shares a game-lifetime event buffer between independent readers.
"""

from __future__ import annotations

import argparse
import os
import ctypes
import ctypes.wintypes as wintypes
import struct
import sys
import time
from dataclasses import dataclass


PROCESS_NAME = "gamemd.exe"
IMAGE_BASE = 0x00400000
POINT_TOTAL_OFFSET = 0x54E8
PLAYER_HOUSE_RVA = 0x683D4C
PLAYER_OBJECTS_RVA = 0x68022C

PAGE_EXECUTE_READWRITE = 0x40
MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
MEM_RELEASE = 0x8000
PROCESS_ALL_ACCESS = 0x1F0FFF

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.VirtualAllocEx.restype = ctypes.c_void_p


class PROCESSENTRY32A(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_char * 260),
    ]


def find_pid(name: str) -> int | None:
    snap = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)
    if snap == wintypes.HANDLE(-1).value:
        return None
    entry = PROCESSENTRY32A()
    entry.dwSize = ctypes.sizeof(entry)
    try:
        # The wide/ANSI suffix is not exported by every Wine/compatibility
        # layer; the unsuffixed entry points are available on Windows and in
        # the same environments used by the launcher.
        ok = kernel32.Process32First(snap, ctypes.byref(entry))
        while ok:
            current = bytes(entry.szExeFile).split(b"\0", 1)[0].decode("mbcs", "replace")
            if current.lower() == name.lower():
                return int(entry.th32ProcessID)
            ok = kernel32.Process32Next(snap, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snap)
    return None


def read_mem(handle: int, address: int, size: int) -> bytes:
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t()
    if not kernel32.ReadProcessMemory(handle, ctypes.c_void_p(address), buf, size, ctypes.byref(got)) or got.value != size:
        raise OSError(f"ReadProcessMemory failed at 0x{address:08X}")
    return buf.raw


def write_mem(handle: int, address: int, data: bytes) -> None:
    buf = ctypes.create_string_buffer(data)
    written = ctypes.c_size_t()
    if not kernel32.WriteProcessMemory(handle, ctypes.c_void_p(address), buf, len(data), ctypes.byref(written)) or written.value != len(data):
        raise OSError(f"WriteProcessMemory failed at 0x{address:08X}")
    kernel32.FlushInstructionCache(handle, ctypes.c_void_p(address), len(data))


def alloc(handle: int, size: int) -> int:
    address = kernel32.VirtualAllocEx(
        handle, None, size, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE
    )
    if not address:
        raise OSError("VirtualAllocEx failed")
    address = int(address)
    if address > 0xFFFFFFFF:
        free(handle, address)
        raise OSError(f"VirtualAllocEx returned a non-32-bit address: 0x{address:X}")
    return address


def free(handle: int, address: int) -> None:
    if address:
        kernel32.VirtualFreeEx(handle, ctypes.c_void_p(address), 0, MEM_RELEASE)


def rel32(after: int, target: int) -> bytes:
    return struct.pack("<i", target - after)


@dataclass(frozen=True)
class PatchSpec:
    name: str
    rva: int
    original: bytes
    category: int
    house_reg: str
    new_reg: str


# category: 1=kill, 2=mining, 3=other/reset
# The store instruction is included in every patch, so the cave can observe
# old and new values before replaying the exact original instruction.
PATCHES = (
    PatchSpec("kill_register_destruction", 0x70300F, bytes.fromhex("01 A8 E8 54 00 00"), 1, "eax", "add_ebp"),
    # Capture this path before its load/add/store sequence. Hooking only the
    # final mov would observe an already-updated value and report zero.
    PatchSpec("kill_teleport_destruction", 0x70337D, bytes.fromhex("8B 87 E8 54 00 00 03 C5 89 87 E8 54 00 00"), 1, "edi", "add_ebp"),
    PatchSpec("kill_special_destruction", 0x7015D2, bytes.fromhex("89 8D E8 54 00 00"), 1, "ebp", "ecx"),
    PatchSpec("mining_give_tiberium", 0x4F9628, bytes.fromhex("89 86 E8 54 00 00"), 2, "esi", "eax"),
    PatchSpec("mining_storage_path", 0x502866, bytes.fromhex("89 87 E8 54 00 00"), 2, "edi", "eax"),
)


class ScoreLedgerHook:
    """Patch score stores and expose a small remote ring buffer."""

    SLOT_SIZE = 16                 # category, house, old score, new score
    SLOTS = 4096
    HEADER = 16

    def __init__(self, handle: int, module_base: int):
        self.handle = handle
        self.base = module_base
        self.ring = 0
        self.caves: list[int] = []
        self.originals: list[tuple[int, bytes]] = []
        self.read_index = 0

    def va(self, rva: int) -> int:
        return self.base + (rva - IMAGE_BASE)

    @staticmethod
    def _mov_reg_mem(reg: str, address: int) -> bytes:
        # mov reg, [absolute address], using the normal ModRM form.
        codes = {"eax": 0x05, "ecx": 0x0D, "edx": 0x15}
        return bytes((0x8B, codes[reg])) + struct.pack("<I", address)

    @staticmethod
    def _mov_reg_stack(reg: str, offset: int) -> bytes:
        codes = {"eax": 0, "ecx": 1, "edx": 2}
        # [esp+disp8] requires the SIB byte 0x24.
        return bytes((0x8B, 0x44 + (codes[reg] << 3), 0x24, offset))

    @staticmethod
    def _mov_reg_memoffset(reg: str, base_reg: str, offset: int) -> bytes:
        regs = {"eax": 0, "ecx": 1, "edx": 2}
        modrm = 0x80 | (regs[reg] << 3) | regs[base_reg]
        return bytes((0x8B, modrm)) + struct.pack("<I", offset)

    @staticmethod
    def _mov_mem_reg(base_reg: str, offset: int, reg: str) -> bytes:
        regs = {"eax": 0, "ecx": 1, "edx": 2}
        modrm = 0x80 | (regs[reg] << 3) | regs[base_reg]
        return bytes((0x89, modrm)) + struct.pack("<I", offset)

    def _cave_code(self, spec: PatchSpec, target: int, cave: int) -> bytes:
        # pushad leaves original registers at: EDI=+0, ESI=+4, EBP=+8,
        # ECX=+24, EAX=+28.  The cave uses only restored registers.
        b = bytearray(b"\x60")
        b += self._mov_reg_mem("ecx", self.ring)             # write index
        b += b"\x89\xC8"                                    # mov eax, ecx
        b += b"\x25" + struct.pack("<I", self.SLOTS - 1)   # and eax, mask
        b += b"\x6B\xC0" + bytes((self.SLOT_SIZE,))         # imul eax,eax,16
        b += b"\x05" + struct.pack("<I", self.ring + self.HEADER)
        b += b"\xC7\x00" + struct.pack("<I", spec.category)

        # Resolve House pointer from the saved register.
        saved = {"eax": 28, "ecx": 24, "ebp": 8, "esi": 4, "edi": 0}[spec.house_reg]
        b += self._mov_reg_stack("edx", saved)
        b += self._mov_mem_reg("eax", 4, "edx")
        b += self._mov_reg_memoffset("ecx", "edx", POINT_TOTAL_OFFSET)
        b += self._mov_mem_reg("eax", 8, "ecx")       # old score

        if spec.new_reg == "add_ebp":
            b += self._mov_reg_stack("edx", 8)
            b += b"\x01\xCA"                               # add edx, ecx (delta+old)
        else:
            saved_new = {"eax": 28, "ecx": 24}[spec.new_reg]
            b += self._mov_reg_stack("edx", saved_new)
        b += self._mov_mem_reg("eax", 12, "edx")       # new score

        b += self._mov_reg_mem("ecx", self.ring)
        b += b"\x41"                                    # inc ecx
        b += b"\x89\x0D" + struct.pack("<I", self.ring)
        b += b"\x61"                                    # popad
        b += spec.original
        b += b"\xE9" + rel32(cave + len(b) + 5, target + len(spec.original))
        return bytes(b)

    def _stale_cave_target(self, target: int, actual: bytes) -> int | None:
        """Return a leftover cave address if ``target`` has our old jump.

        A debugger stop can terminate Python before ``finally`` restores the
        process.  The old patch is recognized by the E9 jump plus the first
        ``pushad`` instruction and the absolute ring-index load emitted by
        this module.  Unknown hooks are rejected instead of overwritten.
        """
        if len(actual) < 5 or actual[0] != 0xE9:
            return None
        cave = target + 5 + struct.unpack("<i", actual[1:5])[0]
        try:
            prefix = read_mem(self.handle, cave, 7)
        except OSError:
            return None
        if prefix[0] != 0x60 or prefix[1:3] != b"\x8B\x0D":
            return None
        return cave

    def _attach_existing(self) -> bool:
        """Recognize the complete generated hook set; never steal another reader."""
        found = []
        for spec in PATCHES:
            target = self.va(spec.rva)
            actual = read_mem(self.handle, target, len(spec.original))
            if actual == spec.original:
                found.append(None)
                continue
            cave = self._stale_cave_target(target, actual)
            if cave is None:
                raise RuntimeError(f'{spec.name}: unknown score hook; not overwritten')
            ring = struct.unpack('<I', read_mem(self.handle, cave + 3, 4))[0]
            self.ring = ring
            expected = self._cave_code(spec, target, cave)
            jump = b'\xe9' + rel32(target + 5, cave) + b'\x90' * (len(spec.original)-5)
            if actual != jump or read_mem(self.handle, cave, len(expected)) != expected:
                self.ring = 0
                raise RuntimeError(f'{spec.name}: incompatible score hook; not overwritten')
            found.append(ring)
        rings = {ring for ring in found if ring is not None}
        if not rings:
            self.ring = 0
            return False
        if None in found or len(rings) != 1:
            self.ring = 0
            raise RuntimeError('Incomplete or inconsistent score hook set; not overwritten')
        self.ring = rings.pop()
        # Each consumer has its own cursor. Replay retained history for late joiners.
        end = struct.unpack('<I', read_mem(self.handle, self.ring, 4))[0]
        self.read_index = max(0, end - self.SLOTS)
        return True

    def install(self) -> None:
        if os.environ.get("WAW_DIAGNOSTIC_NO_CODE_PATCHES") == "1":
            raise RuntimeError("runtime code patches disabled by diagnostic mode")
        # A named OS mutex serializes installation across launcher/helper processes.
        api = ctypes.WinDLL('kernel32', use_last_error=True)
        api.GetProcessId.argtypes = [wintypes.HANDLE]
        api.GetProcessId.restype = wintypes.DWORD
        api.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        api.CreateMutexW.restype = wintypes.HANDLE
        api.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        api.ReleaseMutex.argtypes = [wintypes.HANDLE]
        api.CloseHandle.argtypes = [wintypes.HANDLE]
        pid = api.GetProcessId(self.handle)
        if not pid:
            raise ctypes.WinError(ctypes.get_last_error())
        mutex = api.CreateMutexW(None, False, f'Local\\WaW.ScoreLedger.{pid}')
        if not mutex:
            raise ctypes.WinError(ctypes.get_last_error())
        locked = False
        try:
            status = api.WaitForSingleObject(mutex, 10000)
            if status not in (0, 0x80):
                raise RuntimeError('Score ledger installation lock timed out')
            locked = True
            if self._attach_existing():
                return
            self._install_new()
        finally:
            if locked:
                api.ReleaseMutex(mutex)
            api.CloseHandle(mutex)

    def _install_new(self) -> None:
        self.ring = alloc(self.handle, self.HEADER + self.SLOTS * self.SLOT_SIZE)
        write_mem(self.handle, self.ring, b"\x00" * (self.HEADER + self.SLOTS * self.SLOT_SIZE))
        try:
            for spec in PATCHES:
                target = self.va(spec.rva)
                actual = read_mem(self.handle, target, len(spec.original))
                if actual != spec.original:
                    raise RuntimeError(f"{spec.name}: bytes mismatch ({actual.hex(' ')})")
                cave = alloc(self.handle, 256)
                code = self._cave_code(spec, target, cave)
                write_mem(self.handle, cave, code)
                patch = b"\xE9" + rel32(target + 5, cave) + b"\x90" * (len(spec.original) - 5)
                write_mem(self.handle, target, patch)
                self.caves.append(cave)
                self.originals.append((target, spec.original))
        except Exception:
            self._rollback_install()
            raise

    def poll(self) -> list[tuple[int, int, int, int]]:
        write_index = struct.unpack("<I", read_mem(self.handle, self.ring, 4))[0]
        events = []
        self.read_index = max(self.read_index, write_index - self.SLOTS)
        while self.read_index < write_index:
            slot = self.ring + self.HEADER + (self.read_index & (self.SLOTS - 1)) * self.SLOT_SIZE
            raw = read_mem(self.handle, slot, self.SLOT_SIZE)
            events.append(struct.unpack("<IIII", raw))
            self.read_index += 1
        return events

    def uninstall(self) -> None:
        # Hooks belong to the game, not to a particular display/recorder. Leaving
        # them resident also avoids freeing a cave while the simulation executes it.
        # Windows releases this bounded buffer/code when the game process exits.
        self.ring = 0
        self.caves.clear()
        self.originals.clear()
        self.read_index = 0

    def _rollback_install(self) -> None:
        for target, original in reversed(self.originals):
            try:
                write_mem(self.handle, target, original)
            except Exception:
                pass
        self.originals.clear()
        for cave in self.caves:
            free(self.handle, cave)
        self.caves.clear()
        if self.ring:
            free(self.handle, self.ring)
            self.ring = 0


def read_score_houses(handle: int, base: int) -> dict[str, int]:
    """Return the current human House and the first AI House."""
    current = struct.unpack("<I", read_mem(handle, base + PLAYER_HOUSE_RVA, 4))[0]
    if current < 0x10000:
        raise RuntimeError("player House pointer is not initialized")

    table = struct.unpack("<I", read_mem(handle, base + PLAYER_OBJECTS_RVA, 4))[0]
    if table < 0x10000:
        raise RuntimeError("player House table is not initialized")

    houses: list[tuple[int, bool, bool]] = []
    for index in range(8):
        address = struct.unpack("<I", read_mem(handle, table + index * 4, 4))[0]
        if address < 0x10000:
            continue
        try:
            is_human = bool(read_mem(handle, address + 0x1EC, 1)[0])
            is_spectator = bool(read_mem(handle, address + 0x1F1, 1)[0])
        except OSError:
            continue
        houses.append((address, is_human, is_spectator))

    ai = next(
        (address for address, is_human, is_spectator in houses
         if address != current and not is_human and not is_spectator),
        None,
    )
    if ai is None:
        # Fallback for the short initialization window before AI flags settle.
        ai = next((address for address, _, _ in houses if address != current), None)
    result = {"PLAYER": current}
    if ai is not None:
        result["AI"] = ai
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="实时拆分 RA2/YR 的 PointTotal")
    parser.add_argument("--interval", type=float, default=0.10, help="轮询间隔，默认 0.10 秒")
    args = parser.parse_args()
    pid = find_pid(PROCESS_NAME)
    if not pid:
        print("找不到 gamemd.exe，请先进入一局游戏。", file=sys.stderr)
        return 1
    handle = int(kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid))
    if not handle:
        print("无法打开 gamemd.exe，请用管理员权限运行。", file=sys.stderr)
        return 1
    try:
        # gamemd.exe is normally based at 0x400000; obtain the module base
        # through the Toolhelp module snapshot to support rebased processes.
        import pymem
        pm = pymem.Pymem(pid)
        base = int(pm.base_address)
        pm.close_process()
        hook = ScoreLedgerHook(handle, base)
        hook.install()
        totals = {label: {1: 0, 2: 0, 3: 0} for label in ("PLAYER", "AI")}
        residual_baseline = {label: None for label in totals}
        house_identity = {label: None for label in totals}
        last_printed = None
        started = time.monotonic()
        print("已安装分数账本 Hook，按 Ctrl+C 停止并恢复 gamemd.exe。")
        print("对象     时间       击杀       采矿       其他       三项合计   引擎实际 PointTotal")
        while True:
            time.sleep(max(0.02, args.interval))
            houses = read_score_houses(handle, base)
            house_to_label = {address: label for label, address in houses.items()}
            for label, house in houses.items():
                if house_identity[label] not in (None, house):
                    totals[label] = {1: 0, 2: 0, 3: 0}
                    residual_baseline[label] = None
                house_identity[label] = house
            for category, _house, old, new in hook.poll():
                label = house_to_label.get(_house)
                if label is None:
                    continue
                delta = ctypes.c_int32((new - old) & 0xFFFFFFFF).value
                if category in totals[label]:
                    totals[label][category] += delta

            current_values = {}
            for label, house in houses.items():
                actual = struct.unpack("<i", read_mem(handle, house + POINT_TOTAL_OFFSET, 4))[0]
                accounted = sum(totals[label].values())
                if residual_baseline[label] is None:
                    # Events before monitor start have no provenance; assign
                    # that baseline to OTHER so the ledger equals the engine.
                    totals[label][3] += actual - accounted
                    residual_baseline[label] = actual
                else:
                    expected = sum(totals[label].values())
                    if actual != expected:
                        totals[label][3] += actual - expected
                current_values[label] = (
                    totals[label][1],
                    totals[label][2],
                    totals[label][3],
                    sum(totals[label].values()),
                    actual,
                )
            elapsed = time.monotonic() - started
            if current_values != last_printed:
                for label in ("PLAYER", "AI"):
                    values = current_values.get(label)
                    if values is None:
                        continue
                    print(
                        f"{label:6s} {elapsed:7.1f}s {values[0]:10d} {values[1]:10d} "
                        f"{values[2]:10d} {values[3]:10d} {values[4]:18d}",
                        flush=True,
                    )
                last_printed = current_values
    except KeyboardInterrupt:
        return 0
    finally:
        try:
            hook.uninstall()
        except Exception:
            pass
        kernel32.CloseHandle(wintypes.HANDLE(handle))


if __name__ == "__main__":
    raise SystemExit(main())
