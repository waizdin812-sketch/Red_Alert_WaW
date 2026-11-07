"""Execute current EXE instruction slices in Unicorn with explicit synthetic state.

This is isolated CPU emulation, NOT a launched game, engine integration test,
proof of naturally reachable state, or DLL-free patch validation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

import pefile
import unicorn
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_ECX,
                              UC_X86_REG_ESI, UC_X86_REG_ESP, UC_X86_REG_EIP)

from export_infantry_pe_evidence import EXPECTED_SHA256

OBJECT = 0x20000000
TYPE = 0x20002000
VTABLE = 0x20004000
STUBS = 0x21000000
STACK = 0x30000000
STOP = STUBS + 0xF00


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=Path("gamemd.exe"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = args.binary.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError("Binary identity differs")
    pe = pefile.PE(data=raw, fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    image = pe.get_memory_mapped_image()
    rows = []

    def execute(name, entry, state, expected, mode="normal"):
        uc = Uc(UC_ARCH_X86, UC_MODE_32)
        image_size = (max(len(image), pe.OPTIONAL_HEADER.SizeOfImage) + 0xFFF) & ~0xFFF
        uc.mem_map(base, image_size)
        uc.mem_write(base, image)
        uc.mem_map(OBJECT, 0x10000)
        uc.mem_map(STUBS, 0x1000)
        uc.mem_map(STACK, 0x10000)
        pack = lambda x: struct.pack("<I", x & 0xFFFFFFFF)
        write32 = lambda addr, value: uc.mem_write(addr, pack(value))
        read32 = lambda addr: struct.unpack("<i", bytes(uc.mem_read(addr, 4)))[0]
        write32(OBJECT, VTABLE)
        write32(OBJECT + 0x6C0, TYPE)
        write32(OBJECT + 0x6C4, state.get("sequence", 28))
        write32(OBJECT + 0x2FC, state.get("ammo", 0))
        write32(OBJECT + 0x6D4, state.get("counter", 0))
        write32(OBJECT + 0x1FC, state.get("timer_start", 100))
        write32(OBJECT + 0x204, state.get("timer_duration", 10))
        write32(TYPE + 0x684, state.get("capacity", 6))
        write32(TYPE + 0x698, state.get("reload", 30))
        write32(TYPE + 0x69C, state.get("empty_reload", 60))
        write32(TYPE + 0x6A0, state.get("reload_increment", 2))
        write32(TYPE + 0x3E4, state.get("divisor", 0))
        write32(0xA8ED84, state.get("now", 110))
        for offset, key in [(0xEBC, "fearless"), (0xEBF, "fraidycat"), (0xEC8, "deployer")]:
            uc.mem_write(TYPE + offset, bytes([state.get(key, 0)]))
        uc.mem_write(OBJECT + 0x81, bytes([state.get("object81", 0)]))
        uc.mem_write(OBJECT + 0x6DB, bytes([state.get("crawling", 0)]))
        uc.mem_write(OBJECT + 0x68D, b"\x01")
        # Clearly synthetic stubs: type lookup, weapon-presence bool, mission, redraw.
        definitions = [(0x84, 0x00, TYPE, 0),
                       (0x2AC, 0x20, state.get("weapon_gate", 1), 0),
                       (0x184, 0x40, 0, 0),
                       (0x124, 0x60, 0, 4),
                       (0x3C, 0x80, OBJECT + 0x6000, 0)]
        stub_names = {}
        for slot, stub_offset, return_value, pop_bytes in definitions:
            address = STUBS + stub_offset
            write32(VTABLE + slot, address)
            ret = b"\xc3" if pop_bytes == 0 else b"\xc2" + struct.pack("<H", pop_bytes)
            uc.mem_write(address, b"\xb8" + pack(return_value) + ret)
            stub_names[address] = hex(slot)
        write32(VTABLE + 0x390, 0x70D670)
        uc.mem_write(STOP, b"\x90")
        initial_stack = STACK + 0x8000
        uc.mem_write(initial_stack, pack(STOP) + pack(0) + pack(0) + pack(0))
        uc.reg_write(UC_X86_REG_ESP, initial_stack)
        uc.reg_write(UC_X86_REG_ECX, OBJECT)
        uc.reg_write(UC_X86_REG_ESI, OBJECT)
        visits = []
        stub_calls = []

        def hook(engine, address, size, _):
            visits.append(address)
            if address in stub_names:
                stub_calls.append("vtable+" + stub_names[address])
            if mode == "fire-result-stub" and address == 0x6FDD50:
                stub_calls.append("0x6FDD50 synthetic return; no fire body executed")
                esp = engine.reg_read(UC_X86_REG_ESP)
                return_address = struct.unpack("<I", bytes(engine.mem_read(esp, 4)))[0]
                engine.reg_write(UC_X86_REG_EAX, state.get("fire_result", 1))
                engine.reg_write(UC_X86_REG_ESP, esp + 12)
                engine.reg_write(UC_X86_REG_EIP, return_address)
            if mode == "movement-prefix" and address == 0x50B730:
                stub_calls.append("0x50B730 synthetic owner predicate")
                esp = engine.reg_read(UC_X86_REG_ESP)
                return_address = struct.unpack("<I", bytes(engine.mem_read(esp, 4)))[0]
                engine.reg_write(UC_X86_REG_EAX, state.get("owner_gate", 1))
                engine.reg_write(UC_X86_REG_ESP, esp + 4)
                engine.reg_write(UC_X86_REG_EIP, return_address)
            if mode == "movement-prefix" and address == 0x51AA84:
                engine.emu_stop()
            if mode == "refill-prefix" and address == 0x52010B:
                engine.emu_stop()
            if mode == "empty-gate" and address in (0x6FCA17, 0x6FCA26):
                engine.emu_stop()

        uc.hook_add(UC_HOOK_CODE, hook)
        uc.emu_start(entry, STOP, timeout=1_000_000, count=1500)
        ip = uc.reg_read(UC_X86_REG_EIP)
        allowed_stops = {STOP}
        if mode == "refill-prefix":
            allowed_stops.add(0x52010B)
        if mode == "empty-gate":
            allowed_stops.update((0x6FCA17, 0x6FCA26))
        if mode == "movement-prefix":
            allowed_stops.add(0x51AA84)
        if ip not in allowed_stops:
            raise AssertionError(f"{name}: unexpected stop {ip:#x}")
        actual = {"ammo": read32(OBJECT + 0x2FC), "counter": read32(OBJECT + 0x6D4),
                  "timer_start": read32(OBJECT + 0x1FC), "timer_duration": read32(OBJECT + 0x204),
                  "eax": read32_register(uc.reg_read(UC_X86_REG_EAX)),
                  "stop": hex(ip), "blocked_for_empty": ip == 0x6FCA17,
                  "movement_early_return": mode == "movement-prefix" and ip == STOP,
                  "latch": uc.mem_read(OBJECT + 0x68D, 1)[0]}
        passed = all(actual[key] == value for key, value in expected.items())
        rows.append({"name": name, "entry": hex(entry), "mode": mode, "state": state,
                     "expected": expected, "actual": actual, "passed": passed,
                     "stub_calls": stub_calls, "executed_addresses": [hex(addr) for addr in visits]})
        if not passed:
            raise AssertionError(f"{name}: expected {expected}, got {actual}")

    for ammo, expected in [(-1, -1), (0, 0), (1, 0), (5, 4)]:
        execute(f"decrement_{ammo}", 0x70D670, {"ammo": ammo}, {"ammo": expected})
    for ammo in (-1, 0, 1):
        execute(f"empty_gate_{ammo}", 0x6FCA0D, {"ammo": ammo},
                {"blocked_for_empty": ammo == 0}, "empty-gate")
    for overrides, expected in [({}, 300), ({"fraidycat": 0}, 0),
                                ({"ammo": 1}, 0), ({"fire_result": 0}, 0),
                                ({"object81": 1}, 0)]:
        state = {"fraidycat": 1, "fire_result": 1, **overrides}
        execute("fire_counter_" + str(len(rows)), 0x51DF60, state,
                {"counter": expected, "latch": 0}, "fire-result-stub")
    for state, expected in [
        ({"counter": 1}, {"ammo": 6, "counter": 0}),
        ({"counter": 0}, {"ammo": 0, "counter": 0}),
        ({"counter": 2}, {"ammo": 0, "counter": 1}),
        ({"counter": 1, "fearless": 1}, {"ammo": 0, "counter": 1}),
        ({"counter": 1, "weapon_gate": 0}, {"ammo": 0, "counter": 0}),
        ({"counter": 1, "ammo": 2}, {"ammo": 2, "counter": 0}),
    ]:
        execute("refill_" + str(len(rows)), 0x5200B0, state, expected, "refill-prefix")
    for state, expected in [
        ({"ammo": 1}, {"ammo": 2, "timer_start": 110, "timer_duration": 32}),
        ({"ammo": 1, "now": 109}, {"ammo": 1, "timer_duration": 10}),
        ({"ammo": 6}, {"ammo": 6, "timer_duration": 10}),
        ({"ammo": -1, "capacity": -1}, {"ammo": -1, "timer_duration": 10}),
    ]:
        execute("generic_reload_tick_" + str(len(rows)), 0x6FB010, state, expected)
    for state, duration in [({"ammo": 0}, 60),
                            ({"ammo": 0, "empty_reload": -1}, 32),
                            ({"ammo": 4, "divisor": 2}, 38)]:
        execute("generic_reload_timer_" + str(len(rows)), 0x6FB080, state,
                {"timer_duration": duration, "timer_start": 110})
    for sequence, deployer, expected in [(28, 1, 1), (27, 1, 1), (29, 1, 1),
                                         (30, 1, 1), (31, 1, 0), (28, 0, 0),
                                         (5, 1, 0), (8, 1, 0)]:
        execute(f"deployed_{sequence}_{deployer}", 0x5228D0,
                {"sequence": sequence, "deployer": deployer}, {"eax": expected})
    for sequence, owner_gate, crawling, expected in [(27, 1, 0, True), (28, 1, 0, True),
                                                    (29, 1, 0, True), (30, 1, 0, True),
                                                    (31, 1, 0, False), (28, 0, 0, False),
                                                    (5, 1, 1, False), (8, 1, 1, False)]:
        execute(f"movement_gate_{sequence}_{owner_gate}_{crawling}", 0x51AA40,
                {"sequence": sequence, "owner_gate": owner_gate, "crawling": crawling},
                {"movement_early_return": expected}, "movement-prefix")
    payload = {"schema": "infantry-isolated-cpu-emulation-v1", "binary_sha256": digest,
               "unicorn_version": unicorn.__version__, "cases": rows,
               "passed": sum(row["passed"] for row in rows), "total": len(rows),
               "limitations": ["Synthetic objects and stubs; no actual game process, combat, save/load or multiplayer.",
                                 "Slices verify machine-code branch behavior under declared input states only.",
                                 "The 0x6FDD50 stub does not validate complete firing or natural timer activation.",
                                 "Generic reload helper tests do not establish Infantry scheduling of those helpers.",
                                 "Movement tests stub owner predicate and stop at first accepted branch; they do not move a unit.",
                                 "Refill-prefix mode may stop before unrelated animation and locomotor logic."]}
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"output": str(args.output), "passed": payload["passed"], "total": len(rows)}))


def read32_register(value):
    return value if value < 0x80000000 else value - 0x100000000


if __name__ == "__main__":
    main()
