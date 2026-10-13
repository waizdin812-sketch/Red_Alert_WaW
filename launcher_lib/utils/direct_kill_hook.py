"""Direct TechnoClass::RegisterDestruction event hook for Yuri's Revenge.

This hook records killer and victim in the same game call.  It is independent
from the legacy veterancy-value and DeathHook pairing implementation.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import os
import struct
import time
from dataclasses import dataclass


HOOK_ADDRESS = 0x00702E44
RETURN_ADDRESS = 0x00702E4E
EXPECTED_BYTES = bytes.fromhex("8B 16 8B CE FF 92 84 00 00 00")
HOOK_SIZE = len(EXPECTED_BYTES)

CURRENT_FRAME_ADDRESS = 0x00A8ED84
TECHNO_OWNER_OFFSET = 0x21C
TYPE_ID_OFFSET = 0x24
TYPE_ID_SIZE = 0x18

DEFAULT_SLOTS = 65536
SLOT_SIZE = 32
HEADER_SIZE = 32
HEADER_MAGIC = b"WAWDKH1\0"
HOOK_VERSION = 1
CAVE_SIGNATURE = b"WAWDKH1\0"

PROCESS_ALL_ACCESS = 0x1F0FFF
SYNCHRONIZE = 0x00100000
WAIT_TIMEOUT = 0x00000102
MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
MEM_RELEASE = 0x8000
PAGE_EXECUTE_READWRITE = 0x40


kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.VirtualAllocEx.restype = ctypes.c_void_p


class PROCESSENTRY32A(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", ctypes.c_char * 260),
    ]


def find_process_id(process_name: str) -> int | None:
    snapshot = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)
    if snapshot == wintypes.HANDLE(-1).value:
        return None
    entry = PROCESSENTRY32A()
    entry.dwSize = ctypes.sizeof(entry)
    try:
        ok = kernel32.Process32First(snapshot, ctypes.byref(entry))
        while ok:
            name = bytes(entry.szExeFile).split(b"\0", 1)[0]
            if name.decode("mbcs", errors="replace").lower() == process_name.lower():
                return int(entry.th32ProcessID)
            ok = kernel32.Process32Next(snapshot, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snapshot)
    return None


def open_process(pid: int) -> int:
    handle = kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
    if not handle:
        raise OSError(ctypes.get_last_error(), f"OpenProcess failed for PID {pid}")
    return int(handle)


def close_handle(handle: int) -> None:
    if handle:
        kernel32.CloseHandle(wintypes.HANDLE(handle))


def read_memory(handle: int, address: int, size: int) -> bytes | None:
    buffer = ctypes.create_string_buffer(size)
    read = ctypes.c_size_t()
    ok = kernel32.ReadProcessMemory(
        wintypes.HANDLE(handle), ctypes.c_void_p(address), buffer, size, ctypes.byref(read)
    )
    if not ok or read.value != size:
        return None
    return buffer.raw


def write_memory(handle: int, address: int, data: bytes) -> bool:
    written = ctypes.c_size_t()
    buffer = ctypes.create_string_buffer(data)
    ok = kernel32.WriteProcessMemory(
        wintypes.HANDLE(handle), ctypes.c_void_p(address), buffer, len(data), ctypes.byref(written)
    )
    return bool(ok and written.value == len(data))


def _alloc_memory(handle: int, size: int) -> int:
    address = kernel32.VirtualAllocEx(
        wintypes.HANDLE(handle), None, size, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE
    )
    return int(address or 0)


def _free_memory(handle: int, address: int) -> None:
    if address:
        kernel32.VirtualFreeEx(wintypes.HANDLE(handle), ctypes.c_void_p(address), 0, MEM_RELEASE)


def _protect_memory(handle: int, address: int, size: int, protection: int) -> int | None:
    old = wintypes.DWORD()
    ok = kernel32.VirtualProtectEx(
        wintypes.HANDLE(handle), ctypes.c_void_p(address), size, protection, ctypes.byref(old)
    )
    return int(old.value) if ok else None


def _flush_instruction_cache(handle: int, address: int, size: int) -> None:
    kernel32.FlushInstructionCache(wintypes.HANDLE(handle), ctypes.c_void_p(address), size)


def _pid_is_alive(pid: int) -> bool:
    if not pid:
        return False
    handle = kernel32.OpenProcess(SYNCHRONIZE, False, pid)
    if not handle:
        return False
    try:
        return kernel32.WaitForSingleObject(handle, 0) == WAIT_TIMEOUT
    finally:
        kernel32.CloseHandle(handle)


def _rel32(source_after_instruction: int, target: int) -> bytes:
    return struct.pack("<i", target - source_after_instruction)


@dataclass(frozen=True)
class DirectKillEvent:
    sequence: int
    frame: int
    victim_address: int
    killer_address: int
    victim_type_address: int
    killer_type_address: int
    victim_owner_address: int
    killer_owner_address: int
    victim_id: str | None = None
    killer_id: str | None = None


class DirectKillHook:
    """Install and consume one complete event per RegisterDestruction call."""

    def __init__(self, handle: int, slots: int = DEFAULT_SLOTS):
        if slots < 256 or slots & (slots - 1):
            raise ValueError("slots must be a power of two and at least 256")
        self.handle = handle
        self.requested_slots = slots
        self.slots = slots
        self.ring_address = 0
        self.cave_address = 0
        self.read_index = 0
        self.installed = False
        self.dropped_events = 0

    @property
    def slots_address(self) -> int:
        return self.ring_address + HEADER_SIZE

    @property
    def write_index_address(self) -> int:
        return self.ring_address + 0x14

    def install(self) -> None:
        if os.environ.get("WAW_DIAGNOSTIC_NO_CODE_PATCHES") == "1":
            raise RuntimeError("runtime code patches disabled by diagnostic mode")
        actual = read_memory(self.handle, HOOK_ADDRESS, HOOK_SIZE)
        if actual is None:
            raise RuntimeError(f"cannot read hook address 0x{HOOK_ADDRESS:08X}")
        if actual == EXPECTED_BYTES:
            self._install_new()
            return
        if actual[:1] == b"\xE9" and self._attach_existing(actual):
            return
        raise RuntimeError(
            "RegisterDestruction hook address is occupied or incompatible: "
            f"actual={actual.hex(' ')} expected={EXPECTED_BYTES.hex(' ')}"
        )

    def _install_new(self) -> None:
        ring_size = HEADER_SIZE + self.slots * SLOT_SIZE
        self.ring_address = _alloc_memory(self.handle, ring_size)
        self.cave_address = _alloc_memory(self.handle, 512)
        if not self.ring_address or not self.cave_address:
            self._free_allocations()
            raise RuntimeError("VirtualAllocEx failed while allocating direct-kill hook memory")

        header = struct.pack(
            "<8sIIIIII",
            HEADER_MAGIC,
            HOOK_VERSION,
            self.slots,
            SLOT_SIZE,
            0,
            os.getpid(),
            0,
        )
        cave = self._build_cave_code()
        if not write_memory(self.handle, self.ring_address, header):
            self._free_allocations()
            raise RuntimeError("failed to initialize direct-kill event buffer")
        if not write_memory(self.handle, self.cave_address, cave):
            self._free_allocations()
            raise RuntimeError("failed to write direct-kill code cave")
        _flush_instruction_cache(self.handle, self.cave_address, len(cave))

        old_protection = _protect_memory(
            self.handle, HOOK_ADDRESS, HOOK_SIZE, PAGE_EXECUTE_READWRITE
        )
        if old_protection is None:
            self._free_allocations()
            raise RuntimeError("VirtualProtectEx failed at RegisterDestruction hook address")
        hook = b"\xE9" + _rel32(HOOK_ADDRESS + 5, self.cave_address)
        hook += b"\x90" * (HOOK_SIZE - len(hook))
        try:
            if not write_memory(self.handle, HOOK_ADDRESS, hook):
                raise RuntimeError("failed to patch RegisterDestruction hook address")
            _flush_instruction_cache(self.handle, HOOK_ADDRESS, HOOK_SIZE)
        except Exception:
            write_memory(self.handle, HOOK_ADDRESS, EXPECTED_BYTES)
            self._free_allocations()
            raise
        finally:
            _protect_memory(self.handle, HOOK_ADDRESS, HOOK_SIZE, old_protection)

        self.read_index = 0
        self.installed = True

    def _attach_existing(self, hook_bytes: bytes) -> bool:
        cave_address = HOOK_ADDRESS + 5 + struct.unpack_from("<i", hook_bytes, 1)[0]
        prefix = read_memory(self.handle, cave_address, 64)
        if not prefix or prefix[0] != 0xEB:
            return False
        metadata_size = prefix[1]
        metadata = prefix[2 : 2 + metadata_size]
        if len(metadata) < 24 or metadata[:8] != CAVE_SIGNATURE:
            return False
        ring_address, slots, slot_size, version = struct.unpack_from("<IIII", metadata, 8)
        header = read_memory(self.handle, ring_address, HEADER_SIZE)
        if not header or header[:8] != HEADER_MAGIC:
            return False
        header_version, header_slots, header_slot_size, write_index, owner_pid = struct.unpack_from(
            "<IIIII", header, 8
        )
        if (version, slots, slot_size) != (header_version, header_slots, header_slot_size):
            return False
        if version != HOOK_VERSION or slot_size != SLOT_SIZE or slots & (slots - 1):
            return False
        if owner_pid and owner_pid != os.getpid() and _pid_is_alive(owner_pid):
            raise RuntimeError(f"direct-kill hook is already monitored by live PID {owner_pid}")

        self.cave_address = cave_address
        self.ring_address = ring_address
        self.slots = slots
        self.read_index = write_index
        if not write_memory(self.handle, ring_address + 0x18, struct.pack("<I", os.getpid())):
            self.cave_address = 0
            self.ring_address = 0
            return False
        self.installed = True
        return True

    def _build_cave_code(self) -> bytes:
        metadata = CAVE_SIGNATURE + struct.pack(
            "<IIII", self.ring_address, self.slots, SLOT_SIZE, HOOK_VERSION
        )
        if len(metadata) > 0x7F:
            raise AssertionError("code-cave metadata is too large")

        code = bytearray(b"\xEB" + bytes([len(metadata)]) + metadata)
        code += EXPECTED_BYTES
        code += b"\x9C\x60"  # pushfd; pushad
        code += b"\x8B\xE8"  # mov ebp,eax (victim TechnoTypeClass*)

        code += b"\x85\xFF"  # test edi,edi
        no_killer_patch = len(code) + 2
        code += b"\x0F\x84\x00\x00\x00\x00"  # jz no_killer
        code += b"\x8B\x17"  # mov edx,[edi]
        code += b"\x8B\xCF"  # mov ecx,edi
        code += b"\xFF\x92\x84\x00\x00\x00"  # call [edx+84h]
        code += b"\x8B\xD0"  # mov edx,eax (killer TechnoTypeClass*)
        killer_done_patch = len(code) + 1
        code += b"\xE9\x00\x00\x00\x00"
        no_killer = len(code)
        code += b"\x33\xD2"  # xor edx,edx
        killer_done = len(code)
        struct.pack_into("<i", code, no_killer_patch, no_killer - (no_killer_patch + 4))
        struct.pack_into("<i", code, killer_done_patch, killer_done - (killer_done_patch + 4))

        code += b"\x8B\x1D" + struct.pack("<I", self.write_index_address)
        code += b"\x8B\xC3"  # mov eax,ebx
        code += b"\x25" + struct.pack("<I", self.slots - 1)
        code += b"\xC1\xE0\x05"  # shl eax,5
        code += b"\x05" + struct.pack("<I", self.slots_address)
        code += b"\x89\x18"  # [slot+00] sequence
        code += b"\x8B\x0D" + struct.pack("<I", CURRENT_FRAME_ADDRESS)
        code += b"\x89\x48\x04"  # [slot+04] frame
        code += b"\x89\x70\x08"  # [slot+08] victim
        code += b"\x89\x78\x0C"  # [slot+0C] killer
        code += b"\x89\x68\x10"  # [slot+10] victim type
        code += b"\x89\x50\x14"  # [slot+14] killer type
        code += b"\x8B\x8E" + struct.pack("<I", TECHNO_OWNER_OFFSET)
        code += b"\x89\x48\x18"  # [slot+18] victim owner

        code += b"\x85\xFF"  # test edi,edi
        no_owner_patch = len(code) + 2
        code += b"\x0F\x84\x00\x00\x00\x00"
        code += b"\x8B\x8F" + struct.pack("<I", TECHNO_OWNER_OFFSET)
        owner_done_patch = len(code) + 1
        code += b"\xE9\x00\x00\x00\x00"
        no_owner = len(code)
        code += b"\x33\xC9"  # xor ecx,ecx
        owner_done = len(code)
        struct.pack_into("<i", code, no_owner_patch, no_owner - (no_owner_patch + 4))
        struct.pack_into("<i", code, owner_done_patch, owner_done - (owner_done_patch + 4))
        code += b"\x89\x48\x1C"  # [slot+1C] killer owner

        code += b"\x43"  # inc ebx
        code += b"\x89\x1D" + struct.pack("<I", self.write_index_address)
        code += b"\x61\x9D"  # popad; popfd
        jump_position = self.cave_address + len(code)
        code += b"\xE9" + _rel32(jump_position + 5, RETURN_ADDRESS)
        return bytes(code)

    def poll(self) -> list[DirectKillEvent]:
        if not self.installed:
            return []
        raw_index = read_memory(self.handle, self.write_index_address, 4)
        if raw_index is None:
            raise RuntimeError("game process or direct-kill event buffer is no longer readable")
        write_index = struct.unpack("<I", raw_index)[0]
        available = (write_index - self.read_index) & 0xFFFFFFFF
        if available > self.slots:
            lost = available - self.slots
            self.dropped_events += lost
            self.read_index = (write_index - self.slots) & 0xFFFFFFFF
            available = self.slots
        if not available:
            return []

        start_slot = self.read_index & (self.slots - 1)
        first_count = min(available, self.slots - start_slot)
        chunks = [
            read_memory(
                self.handle,
                self.slots_address + start_slot * SLOT_SIZE,
                first_count * SLOT_SIZE,
            )
        ]
        if available > first_count:
            chunks.append(
                read_memory(
                    self.handle,
                    self.slots_address,
                    (available - first_count) * SLOT_SIZE,
                )
            )
        if any(chunk is None for chunk in chunks):
            raise RuntimeError("failed to read direct-kill event slots")

        events = []
        data = b"".join(chunks)  # At most one ring capacity, normally only a few slots.
        for offset in range(0, len(data), SLOT_SIZE):
            values = struct.unpack_from("<8I", data, offset)
            expected_sequence = self.read_index & 0xFFFFFFFF
            if values[0] != expected_sequence:
                # The producer lapped this read while the slots were copied.
                self.dropped_events += 1
                self.read_index = (self.read_index + 1) & 0xFFFFFFFF
                continue
            event = DirectKillEvent(
                *values,
                victim_id=self.read_type_id(values[4]),
                killer_id=self.read_type_id(values[5]),
            )
            events.append(event)
            self.read_index = (self.read_index + 1) & 0xFFFFFFFF
        return events

    def read_type_id(self, type_address: int) -> str | None:
        if not type_address:
            return None
        raw = read_memory(self.handle, type_address + TYPE_ID_OFFSET, TYPE_ID_SIZE)
        if raw is None:
            return None
        raw = raw.split(b"\0", 1)[0]
        if not raw:
            return None
        text = raw.decode("ascii", errors="replace")
        return text if all(char.isprintable() for char in text) else None

    def stats(self) -> dict[str, int]:
        raw = read_memory(self.handle, self.write_index_address, 4)
        write_index = struct.unpack("<I", raw)[0] if raw else 0
        return {
            "write_index": write_index,
            "read_index": self.read_index,
            "capacity": self.slots,
            "dropped": self.dropped_events,
        }

    def uninstall(self) -> bool:
        if not self.installed:
            return True
        actual = read_memory(self.handle, HOOK_ADDRESS, HOOK_SIZE)
        expected_hook = b"\xE9" + _rel32(HOOK_ADDRESS + 5, self.cave_address)
        expected_hook += b"\x90" * (HOOK_SIZE - len(expected_hook))
        restored = False
        if actual == expected_hook:
            old = _protect_memory(self.handle, HOOK_ADDRESS, HOOK_SIZE, PAGE_EXECUTE_READWRITE)
            if old is not None:
                restored = write_memory(self.handle, HOOK_ADDRESS, EXPECTED_BYTES)
                _flush_instruction_cache(self.handle, HOOK_ADDRESS, HOOK_SIZE)
                _protect_memory(self.handle, HOOK_ADDRESS, HOOK_SIZE, old)
        elif actual == EXPECTED_BYTES:
            restored = True

        if restored:
            # No new thread can enter the cave after restoring the entry point.
            time.sleep(0.02)
            self._free_allocations()
        self.installed = False
        return restored

    def _free_allocations(self) -> None:
        _free_memory(self.handle, self.cave_address)
        _free_memory(self.handle, self.ring_address)
        self.cave_address = 0
        self.ring_address = 0


__all__ = [
    "DEFAULT_SLOTS",
    "DirectKillEvent",
    "DirectKillHook",
    "close_handle",
    "find_process_id",
    "open_process",
]
