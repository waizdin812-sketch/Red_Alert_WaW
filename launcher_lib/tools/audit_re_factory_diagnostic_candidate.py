"""Audit the built factory-null guard against the verified EXE bytes."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UcError
from unicorn.x86_const import *

from export_infantry_pe_evidence import EXPECTED_SHA256

HOOK = 0x4CA452
CONTINUATION = 0x4CA47E
LOGGER = 0x4068E0
DISPLACED = bytes.fromhex("8b4e5883c410")


def align(value: int, boundary: int) -> int:
    return (value + boundary - 1) & ~(boundary - 1)


def load_image(path: Path):
    raw = path.read_bytes()
    pe = pefile.PE(data=raw, fast_load=False)
    base = pe.OPTIONAL_HEADER.ImageBase
    mapped = pe.get_memory_mapped_image()
    return raw, pe, base, mapped


def execute(path: Path, linked: bool, expect_fault: bool = False):
    _raw, pe, base, mapped = load_image(path)
    size = align(max(len(mapped), pe.OPTIONAL_HEADER.SizeOfImage), 0x1000)
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(base, size)
    u.mem_write(base, mapped)

    obj, product, vtable = 0x20000000, 0x20002000, 0x20004000
    cave = next((base + s.VirtualAddress for s in pe.sections
                 if s.Name.rstrip(b"\0") == b".wawdiag"), 0x21000000)
    methods_base = cave + 0x200
    stack = 0x30008000
    u.mem_map(obj, 0x10000)
    u.mem_map(0x30000000, 0x10000)
    if cave == 0x21000000:
        u.mem_map(cave, 0x1000)

    def write_u32(address: int, value: int) -> None:
        u.mem_write(address, struct.pack("<I", value))

    def read_u32(address: int) -> int:
        return struct.unpack("<I", bytes(u.mem_read(address, 4)))[0]

    write_u32(obj + 0x58, product if linked else 0)
    write_u32(product, vtable)
    write_u32(vtable + 0x2C, methods_base)
    write_u32(vtable + 0x40, methods_base + 0x10)
    u.mem_write(methods_base, b"\xb8\x03\x00\x00\x00\xc3")
    u.mem_write(methods_base + 0x10, b"\xb8\x2a\x00\x00\x00\xc3")

    regs = {
        UC_X86_REG_ESI: obj,
        UC_X86_REG_EDI: 0x12345678,
        UC_X86_REG_EBX: 0x87654321,
        UC_X86_REG_EBP: 0x30009000,
    }
    for register, value in regs.items():
        u.reg_write(register, value)
    u.reg_write(UC_X86_REG_ESP, stack)

    logs, calls = [], []

    def intercept(engine, address, _size, _user_data):
        if address == LOGGER:
            esp = engine.reg_read(UC_X86_REG_ESP)
            logs.append((read_u32(esp + 4), read_u32(esp + 8)))
            engine.reg_write(UC_X86_REG_EAX, 1)
            engine.reg_write(UC_X86_REG_ECX, 0xDEADBEEF)
            engine.reg_write(UC_X86_REG_EDX, 0xDEADBEEF)
            engine.reg_write(UC_X86_REG_EIP, read_u32(esp))
            engine.reg_write(UC_X86_REG_ESP, esp + 4)
        elif address in (methods_base, methods_base + 0x10):
            calls.append(address)

    u.hook_add(UC_HOOK_CODE, intercept)
    fault = None
    try:
        u.emu_start(HOOK, CONTINUATION, count=1000)
    except UcError as exc:
        fault = str(exc)

    if expect_fault:
        assert fault is not None and u.reg_read(UC_X86_REG_EIP) == 0x4CA458
        assert u.reg_read(UC_X86_REG_ECX) == 0
        return {"expected_null_deref": True, "fault": fault}

    assert fault is None, fault
    assert u.reg_read(UC_X86_REG_EIP) == CONTINUATION
    assert all(u.reg_read(reg) == value for reg, value in regs.items())
    return {
        "logs": logs,
        "calls": calls,
        "esp_at_continuation": u.reg_read(UC_X86_REG_ESP),
        "expected_null_deref": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", type=Path, default=Path("gamemd.exe"))
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    original_raw, original, base, _ = load_image(args.original)
    assert hashlib.sha256(original_raw).hexdigest() == EXPECTED_SHA256
    candidate_raw, candidate, candidate_base, candidate_map = load_image(args.candidate)
    assert candidate_base == base
    section = next(s for s in candidate.sections if s.Name.rstrip(b"\0") == b".wawdiag")
    runtime_va = base + section.VirtualAddress
    target = HOOK + 5 + struct.unpack_from("<i", candidate.get_data(HOOK - base, 5), 1)[0]
    assert target == runtime_va, (hex(target), hex(runtime_va))
    assert bytes(candidate_map[section.VirtualAddress:section.VirtualAddress + len(DISPLACED)])
    assert original.get_data(HOOK - base, len(DISPLACED)) == DISPLACED
    assert candidate.get_data(HOOK - base + 5, 1) == b"\x90"

    baseline_live = execute(args.original, linked=True)
    candidate_live = execute(args.candidate, linked=True)
    assert candidate_live["logs"] == baseline_live["logs"]
    assert len(candidate_live["calls"]) == len(baseline_live["calls"]) == 2
    assert candidate_live["esp_at_continuation"] == baseline_live["esp_at_continuation"]
    original_null = execute(args.original, linked=False, expect_fault=True)
    guarded_null = execute(args.candidate, linked=False)
    assert len(guarded_null["calls"]) == 0
    assert len(guarded_null["logs"]) == 1
    assert guarded_null["logs"][0] == (runtime_va + 0x100, 0)
    assert guarded_null["esp_at_continuation"] == baseline_live["esp_at_continuation"]

    result = {
        "original_sha256": hashlib.sha256(original_raw).hexdigest(),
        "candidate_sha256": hashlib.sha256(candidate_raw).hexdigest(),
        "hook_target": hex(target),
        "section_runtime_va": hex(runtime_va),
        "nonnull_logs_stack_and_virtual_call_count_match": True,
        "original_null_fault": original_null,
        "guarded_null": guarded_null,
        "limits": [
            "Unicorn emulates this local diagnostic path with stub logger and product virtual methods.",
            "This does not verify live game startup, deterministic sync, NPSE acceptance, or disk durability.",
        ],
    }
    rendered = json.dumps(result, indent=2)
    if args.report:
        with args.report.open("x", encoding="utf-8") as report:
            report.write(rendered + "\n")
    print(rendered)


if __name__ == "__main__":
    main()
