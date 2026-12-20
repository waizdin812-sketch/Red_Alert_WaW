import shutil
import struct
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_EFLAGS, UC_X86_REG_EIP,
                               UC_X86_REG_ESP, UC_X86_REG_ESI)

from launcher_lib.core.patch import powers_up_multiple as patch


BASE = 0x1000000
STACK = 0x30001000
STOP = 0x30000100


def test_token_comparison_matches_any_target_and_restores_input():
    code, entries = patch.build_payload(BASE)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(BASE, 0x10000)
    uc.mem_write(BASE, code)
    uc.mem_map(0x20000000, 0x10000)
    uc.mem_map(0x7C8000, 0x10000)
    uc.mem_map(STACK - 0x1000, 0x10000)
    source, target = 0x20001000, 0x20002000
    original = b"ABC,XXX,YYY\0"
    uc.mem_write(source, original)
    uc.mem_write(target, b"YYY\0")
    uc.mem_write(STACK, struct.pack("<III", STOP, source, target))
    uc.reg_write(UC_X86_REG_ESP, STACK)

    def native_compare(engine, address, size, user_data):
        sp = engine.reg_read(UC_X86_REG_ESP)
        ret, left, right = struct.unpack("<III", engine.mem_read(sp, 12))
        a = bytes(engine.mem_read(left, 64)).split(b"\0", 1)[0].lower()
        b = bytes(engine.mem_read(right, 64)).split(b"\0", 1)[0].lower()
        engine.reg_write(UC_X86_REG_EAX, (a > b) - (a < b))
        engine.reg_write(UC_X86_REG_EIP, ret)
        engine.reg_write(UC_X86_REG_ESP, sp + 4)

    uc.hook_add(UC_HOOK_CODE, native_compare, begin=patch.STRING_COMPARE, end=patch.STRING_COMPARE)
    uc.emu_start(entries["compare"], STOP, count=1000)
    assert uc.reg_read(UC_X86_REG_EAX) == 0
    assert bytes(uc.mem_read(source, len(original))) == original

    uc.mem_write(target, b"NOPE\0")
    uc.mem_write(STACK, struct.pack("<III", STOP, source, target))
    uc.reg_write(UC_X86_REG_ESP, STACK)
    uc.emu_start(entries["compare"], STOP, count=1000)
    assert uc.reg_read(UC_X86_REG_EAX) != 0
    assert bytes(uc.mem_read(source, len(original))) == original


def test_patcher_installs_both_native_comparison_hooks(tmp_path):
    source = Path(__file__).resolve().parents[2] / "NP2_compiler" / "base" / "gamemd.exe"
    target = tmp_path / "game.exe"
    shutil.copyfile(source, target)
    result = patch.apply(target)
    assert result["success"], result
    assert patch.is_applied(target, strict=True)
    assert patch.apply(target)["patches_applied"] == 0

    data = target.read_bytes()
    for site in patch.HOOKS:
        offset = patch._va_offset(data, site)
        assert data[offset] == 0xE8
    branch = patch._va_offset(data, 0x506C24)
    assert data[branch:branch+2] == b"\x75\x31"
    assert patch.remove(target)["success"]
    assert not patch.is_applied(target)
    restored = target.read_bytes()
    for site, original in patch.HOOKS.items():
        offset = patch._va_offset(restored, site)
        assert restored[offset:offset + len(original)] == original


def test_ai_placement_matches_later_comma_separated_target():
    code, entries = patch.build_payload(BASE)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(BASE, 0x10000)
    uc.mem_write(BASE, code)
    uc.mem_map(0x500000, 0x10000)  # Native AI selector resume address.
    uc.mem_map(0x20000000, 0x10000)
    uc.mem_map(0x7C8000, 0x10000)
    uc.mem_map(STACK - 0x1000, 0x10000)
    plugin, candidate, candidate_type = 0x20001000, 0x20002000, 0x20003000
    uc.mem_write(plugin + 0xE88, b"ABC,XXX,YYY\0")
    uc.mem_write(candidate_type + 0x24, b"YYY\0")
    uc.mem_write(candidate + 0x520, struct.pack("<I", candidate_type))
    uc.mem_write(STACK + 0x30, struct.pack("<I", plugin))
    uc.mem_write(STACK, struct.pack("<I", STOP))
    observed = []

    def native_compare(engine, address, size, user_data):
        sp = engine.reg_read(UC_X86_REG_ESP)
        ret, left, right = struct.unpack("<III", engine.mem_read(sp, 12))
        a = bytes(engine.mem_read(left, 64)).split(b"\0", 1)[0].lower()
        b = bytes(engine.mem_read(right, 64)).split(b"\0", 1)[0].lower()
        engine.reg_write(UC_X86_REG_EAX, (a > b) - (a < b))
        engine.reg_write(UC_X86_REG_EIP, ret)
        engine.reg_write(UC_X86_REG_ESP, sp + 4)

    def resume(engine, address, size, user_data):
        observed.append(engine.reg_read(UC_X86_REG_EFLAGS) & 0x40)
        engine.emu_stop()

    uc.hook_add(UC_HOOK_CODE, native_compare,
                begin=patch.STRING_COMPARE, end=patch.STRING_COMPARE)
    uc.mem_write(0x506C24, b"\x75\x31")
    for address in (0x506C26, 0x506C57):
        uc.hook_add(UC_HOOK_CODE, resume, begin=address, end=address)
    uc.reg_write(UC_X86_REG_ESP, STACK)
    uc.reg_write(UC_X86_REG_ESI, candidate)
    uc.reg_write(UC_X86_REG_EAX, 0x12345678)
    uc.reg_write(UC_X86_REG_ECX, 0x23456789)
    uc.reg_write(UC_X86_REG_EDX, 0x3456789A)
    uc.emu_start(entries["ai_compare"], 0xFFFFFFFF, count=1000)

    assert observed == [0x40]
    assert uc.reg_read(UC_X86_REG_EIP) == 0x506C26
    uc.mem_write(candidate_type + 0x24, b"OTHER\0")
    uc.emu_start(entries["ai_compare"], 0xFFFFFFFF, count=1000)
    assert uc.reg_read(UC_X86_REG_EIP) == 0x506C57
    assert observed == [0x40, 0]
    assert uc.reg_read(UC_X86_REG_EAX) == 0x12345678
    assert uc.reg_read(UC_X86_REG_ECX) == 0x23456789
    assert uc.reg_read(UC_X86_REG_EDX) == 0x3456789A

    uc.mem_map(0x450000, 0x10000)
    def find_index(engine, address, size, user_data):
        name = bytes(engine.mem_read(engine.reg_read(UC_X86_REG_ECX), 24)).split(b"\0")[0]
        engine.reg_write(UC_X86_REG_EAX, 7 if name == b"XXX" else -1)
        sp = engine.reg_read(UC_X86_REG_ESP)
        engine.reg_write(UC_X86_REG_EIP, struct.unpack("<I", engine.mem_read(sp,4))[0])
        engine.reg_write(UC_X86_REG_ESP, sp + 4)

    uc.hook_add(UC_HOOK_CODE, find_index, begin=0x45E7B0, end=0x45E7B0)
    uc.reg_write(UC_X86_REG_ECX, plugin + 0xE88)
    uc.emu_start(entries["ai_lookup"], STOP, count=1000)
    assert uc.reg_read(UC_X86_REG_EAX) == 7
    assert uc.mem_read(plugin + 0xE88, 12) == b"ABC,XXX,YYY\0"
