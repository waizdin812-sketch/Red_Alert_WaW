import shutil
import struct
from pathlib import Path

import pytest
from unicorn import UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, Uc
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP

from NP2_compiler.patch import building_unit_change as patch
from NP2_compiler.patch.fix_rng import _va_offset

ROOT = Path(__file__).resolve().parents[2] / "NP2_compiler" / "base"


def rel_target(data, site):
    offset = _va_offset(data, site)
    displacement = struct.unpack_from("<i", data, offset + 1)[0]
    return site + 5 + displacement


def test_building_unit_change_installs_and_restores_all_registration_calls(tmp_path):
    source = ROOT / "gamemd.exe"
    target = tmp_path / "gamemd.exe"
    shutil.copyfile(source, target)
    original = target.read_bytes()

    result = patch.apply(target)

    assert result["success"], result
    assert patch.is_applied(target, strict=True)
    assert patch.apply(target)["patches_applied"] == 0
    installed = target.read_bytes()
    assert len(installed) > len(original)
    section = next(s for s in patch._layout(installed)[6] if s[0] == patch.SECTION_NAME)
    payload_base = 0x400000 + section[2]
    for site in patch.HOOKS:
        label = "can_build_hook" if site == 0x4F7870 else "building_register_hook"
        entry = payload_base + patch.payload.META["exports"][label]
        assert installed[_va_offset(installed, site)] == (0xE9 if site == 0x4F7870 else 0xE8)
        assert rel_target(installed, site) == entry

    assert patch.remove(target)["success"]
    restored = target.read_bytes()
    for site, original_call in patch.HOOKS.items():
        offset = _va_offset(restored, site)
        assert restored[offset:offset + len(original_call)] == original_call


def test_building_unit_change_rejects_hook_conflict_without_modifying_file(tmp_path):
    target = tmp_path / "gamemd.exe"
    shutil.copyfile(ROOT / "gamemd.exe", target)
    data = bytearray(target.read_bytes())
    offset = _va_offset(data, next(iter(patch.HOOKS)))
    data[offset] ^= 1
    target.write_bytes(data)
    original = target.read_bytes()

    result = patch.apply(target)

    assert not result["success"]
    assert target.read_bytes() == original


def test_payload_has_only_embedded_native_dependencies():
    assert b"UnitChangeTo." in patch.payload.IMAGE
    assert b"ProductionChangeTo." in patch.payload.IMAGE
    assert len(patch.payload.META["relocs"]) > 0


@pytest.mark.parametrize("site", [s for s in patch.HOOKS if s != 0x4F7870])
def test_runtime_wrapper_changes_only_same_house_player_infantry_and_preserves_health(site):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0x400000, 0x900000)
    uc.mem_map(0x10000000, (len(patch.payload.IMAGE) + 4095) & ~4095)
    image = patch._image(0x10000000)
    uc.mem_write(0x10000000, image)
    uc.mem_map(0x50000000, 0x20000)
    uc.mem_map(0x30000000, 0x10000)
    stop, sp = 0x30000100, 0x30008000
    house, building, unit = 0x50001000, 0x50002000, 0x50003000
    building_type, source_type, target_type = 0x50004000, 0x50005000, 0x50006000
    building_vt, unit_vt = 0x7E3EBC, 0x7EB058
    source_types, unit_types, objects = 0x50008000, 0x50008100, 0x50008200
    ini, key_ptr, section_ptr = 0x50009000, 0x50009100, 0x50009200
    events = []

    def write(address, value):
        uc.mem_write(address, struct.pack("<I", value & 0xFFFFFFFF))

    def read(address):
        return struct.unpack("<I", uc.mem_read(address, 4))[0]

    def cstring(address):
        return bytes(uc.mem_read(address, 128)).split(b"\0", 1)[0].decode()

    def finish(address, value=0, pop=0):
        cur = uc.reg_read(UC_X86_REG_ESP)
        ret = read(cur)
        uc.reg_write(UC_X86_REG_EAX, value & 0xFFFFFFFF)
        uc.reg_write(UC_X86_REG_EIP, ret)
        uc.reg_write(UC_X86_REG_ESP, cur + 4 + pop)

    write(0x887048, ini)
    uc.mem_write(house + 0x1ED, b"\x01")  # HouseClass::PlayerControl
    uc.mem_write(0x50B730, bytes.fromhex("b001c3"))
    write(0xA8E348 + 4, source_types)
    write(0xA8E348 + 0x10, 2)
    write(source_types, source_type)
    write(source_types + 4, target_type)
    write(0xA83CE0 + 4, unit_types)
    write(0xA83CE0 + 0x10, 0)
    write(0xA8EC7C, objects)
    write(0xA8EC88, 1)
    write(objects, unit)
    for obj, vt in ((building, building_vt), (unit, unit_vt)):
        write(obj, vt)
        write(obj + 0x21c, house)
        uc.mem_write(obj + 0x90, b"\x01")
    write(building + 0x520, building_type)
    write(building + 0x6c, 100)
    write(unit + 0x6c0, source_type)
    write(unit + 0x6c, 50)
    write(unit + 0x74, 1)
    uc.mem_write(0x5025F0, bytes.fromhex("c20800"))
    write(unit + 0xac, 0)
    write(source_type + 0xa0, 100)
    write(target_type + 0xa0, 200)
    uc.mem_write(building_type + 0x24, b"BUILDING\0")
    uc.mem_write(source_type + 0x24, b"TANY\0")
    uc.mem_write(target_type + 0x24, b"SHK\0")
    uc.mem_write(key_ptr, b"UnitChangeTo.TANY\0")
    uc.mem_write(section_ptr, b"BUILDING\0")
    uc.mem_write(0x50009300, b"SHK\0")

    def native(engine, address, size, _):
        current = engine.reg_read(UC_X86_REG_ESP)
        if address == 0x526960:
            events.append(("get_key_count", cstring(read(current + 4))))
            assert engine.reg_read(UC_X86_REG_ECX) == ini
            assert cstring(read(current + 4)) == "BUILDING"
            finish(address, 1, 4)
        elif address == 0x526CC0:
            events.append(("get_key_name", cstring(read(current + 4)), read(current + 8)))
            assert engine.reg_read(UC_X86_REG_ECX) == ini
            assert cstring(read(current + 4)) == "BUILDING"
            finish(address, key_ptr, 8)
        elif address == 0x528A10:
            assert cstring(read(current + 4)) == "BUILDING"
            assert cstring(read(current + 8)) == "UnitChangeTo.TANY"
            out = read(current + 16)
            engine.mem_write(out, b"SHK\0")
            finish(address, out, 20)
        elif address == 0x7C8D20:
            a, b = cstring(read(current + 4)), cstring(read(current + 8))
            events.append(("compare", a, b))
            finish(address, int(a.casefold() != b.casefold()))
        elif address == 0x4FF700:
            obj = read(current + 4)
            events.append(("register", engine.reg_read(UC_X86_REG_ECX), obj))
            finish(address, 0, 4)
        elif address == 0x4FF550:
            events.append(("remove", engine.reg_read(UC_X86_REG_ECX), read(current + 4)))
            finish(address, 0, 4)
        elif address == 0x502A80:
            events.append(("refresh", engine.reg_read(UC_X86_REG_ECX), read(current + 4)))
            finish(address, 0, 8)

    uc.hook_add(UC_HOOK_CODE, native)
    trace = []
    uc.hook_add(UC_HOOK_CODE, lambda engine, address, size, _: trace.append(address) if len(trace)<1000 else None)
    # Start at the patched caller, with an object and unrelated stack data
    # just above it. The CALL itself must supply the return address.
    stop = site + 5
    uc.mem_write(site, patch._call(site, patch._target(site, 0x10000000)))
    write(sp + 4, building)
    write(sp + 8, 0)
    uc.reg_write(UC_X86_REG_ESP, sp + 4)
    uc.reg_write(UC_X86_REG_ECX, house)
    uc.reg_write(UC_X86_REG_EDX, 0)
    entry = site
    try:
        uc.emu_start(entry, stop, count=10000)
    except Exception as exc:
        raise AssertionError((str(exc), hex(uc.reg_read(UC_X86_REG_EIP)), [hex(x) for x in trace[-40:]], events)) from exc

    assert events[0] == ("refresh", house, building)
    assert read(unit + 0x6c0) == target_type, events
    assert read(unit + 0x6c) == 100
    assert ("remove", house, unit) in events
    assert ("register", house, unit) in events
    assert ("refresh", house, unit) in events
    assert uc.reg_read(UC_X86_REG_EIP) == stop
    assert uc.reg_read(UC_X86_REG_ESP) == sp + 12


@pytest.mark.parametrize("building_present,candidate_id,expected_native", [
    (True, "SHK", "source"),
    (False, "SHK", "candidate"),
    (True, "TANY", None),
])
def test_production_change_uses_original_can_build_conditions(building_present,candidate_id,expected_native):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0x400000, 0x900000)
    uc.mem_map(0x10000000, (len(patch.payload.IMAGE) + 4095) & ~4095)
    uc.mem_write(0x10000000, patch._image(0x10000000))
    uc.mem_map(0x50000000, 0x20000)
    uc.mem_map(0x30000000, 0x10000)
    house, building, building_type = 0x50001000, 0x50002000, 0x50003000
    source, candidate = 0x50004000, 0x50005000
    source_list, building_list = 0x50006000, 0x50006100
    section, key, out = 0x50007000, 0x50007100, 0x50007200
    sp, stop = 0x30008000, 0x30000100
    seen = []

    def write(addr, value):
        uc.mem_write(addr, struct.pack("<I", value & 0xFFFFFFFF))

    def read(addr):
        return struct.unpack("<I", uc.mem_read(addr, 4))[0]

    def string(addr):
        return bytes(uc.mem_read(addr, 128)).split(b"\0", 1)[0].decode()

    def ret(value=0, pop=0):
        esp = uc.reg_read(UC_X86_REG_ESP)
        uc.reg_write(UC_X86_REG_EAX, value & 0xFFFFFFFF)
        uc.reg_write(UC_X86_REG_EIP, read(esp))
        uc.reg_write(UC_X86_REG_ESP, esp + 4 + pop)

    write(0x887048, 0x50008000)
    uc.mem_write(house + 0x1ED, b"\x01")  # HouseClass::PlayerControl
    uc.mem_write(0x50B730, bytes.fromhex("b001c3"))
    uc.mem_write(section, b"BUILDING\0")
    uc.mem_write(building_type + 0x24, b"BUILDING\0")
    uc.mem_write(key, b"ProductionChangeTo.TANY\0")
    uc.mem_write(source + 0x24, b"TANY\0")
    uc.mem_write(candidate + 0x24, candidate_id.encode() + b"\0")
    write(source + 0xA0, 100)
    write(candidate, 0x7EB610)
    write(0xA8E348 + 4, source_list)
    write(0xA8E348 + 0x10, 2)
    write(source_list, source)
    target = 0x5000A000
    uc.mem_write(target + 0x24, b"SHK\0")
    write(source_list + 4, target)
    if candidate_id == "TANY":
        candidate = source
        write(source, 0x7EB610)
    else:
        write(source_list + 4, candidate)
    write(house + 0x6C, building_list)
    write(house + 0x78, int(building_present))
    write(building_list, building)
    write(building + 0x21C, house)
    write(building + 0x520, building_type)
    uc.mem_write(building_type + 0x24, b"BUILDING\0")
    write(building + 0x6C, 100)
    uc.mem_write(building + 0x90, b"\x01")
    uc.mem_write(building + 0x74, b"\x01")
    write(building, 0x7E3EBC)

    # Stand in for the native CanBuild body after the replayed prologue.
    uc.mem_write(0x4F7877, bytes.fromhex("83c43cc20c00"))

    def native(engine, address, size, _):
        esp = engine.reg_read(UC_X86_REG_ESP)
        if address == 0x526960:
            assert string(read(esp + 4)) == "BUILDING", (hex(esp), [hex(read(esp+i)) for i in range(4,28,4)])
            ret(1, 4)
        elif address == 0x526CC0:
            assert string(read(esp + 4)) == "BUILDING"
            ret(key, 8)
        elif address == 0x528A10:
            assert string(read(esp + 8)) == "ProductionChangeTo.TANY"
            engine.mem_write(read(esp + 16), b"SHK\0")
            ret(read(esp + 16), 20)
        elif address == 0x7C8D20:
            left, right = string(read(esp + 4)), string(read(esp + 8))
            ret(int(left.casefold() != right.casefold()))
        elif address == 0x4F7877:
            seen.append((engine.reg_read(UC_X86_REG_ECX), read(esp + 0x40)))
            # CanBuild keeps HouseClass in ECX and the queried TechnoType as
            # its first stack argument. The hook must replace that argument.
            engine.reg_write(UC_X86_REG_EAX, 1)
            engine.reg_write(UC_X86_REG_ESP, sp + 16)
            engine.reg_write(UC_X86_REG_EIP, stop)

    uc.hook_add(UC_HOOK_CODE, native)
    write(sp, stop)
    write(sp + 4, candidate)
    write(sp + 8, 0)
    write(sp + 12, 0)
    uc.reg_write(UC_X86_REG_ESP, sp)
    uc.reg_write(UC_X86_REG_ECX, house)
    entry = 0x10000000 + patch.payload.META["exports"]["can_build_hook"]
    trace = []
    uc.hook_add(UC_HOOK_CODE, lambda engine, address, size, _: trace.append(address) if len(trace)<1000 else None)
    try:
        uc.emu_start(entry, stop, count=10000)
    except Exception as exc:
        raise AssertionError((str(exc), hex(uc.reg_read(UC_X86_REG_EIP)),
                              [hex(a) for a in trace[-30:]])) from exc

    assert seen == ([(house, source)] if expected_native == "source" else
                    [(house, candidate)] if expected_native == "candidate" else [])
    if expected_native is None:
        assert uc.reg_read(UC_X86_REG_EAX) == 0
    assert uc.reg_read(UC_X86_REG_ESP) == sp + 16
