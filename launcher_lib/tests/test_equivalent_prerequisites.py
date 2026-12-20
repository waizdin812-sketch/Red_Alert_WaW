import importlib
import shutil
import struct
from pathlib import Path

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *

from patch_audit_baseline import baseline
SOURCE = baseline()


def _machine(raw):
    pe = pefile.PE(data=raw)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0x400000, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
    uc.mem_write(0x400000, pe.get_memory_mapped_image())
    for section in pe.sections:
        if section.Name.rstrip(b"\0") == b".eqprq":
            uc.mem_protect(0x400000 + section.VirtualAddress, 4096, 5)
    uc.mem_map(0x20000000, 0x20000)
    return uc


def _put(uc, address, value):
    uc.mem_write(address, struct.pack("<I", value & 0xFFFFFFFF))


def _cstring(uc, address):
    return bytes(uc.mem_read(address, 256)).split(b"\0", 1)[0].decode("ascii")


def _api_hooks(uc, keys, groups, building_ids, general_keys=None):
    building_ids = {name.lower(): value for name, value in building_ids.items()}
    sections = {"genericprerequisites": list(keys), "general": list(general_keys or [])}
    key_addresses = {}
    for section, names in sections.items():
        section_base = 0x20001000 if section == "genericprerequisites" else 0x20002000
        for i, key in enumerate(names):
            address = section_base + i * 0x100
            uc.mem_write(address, key.encode() + b"\0")
            key_addresses[(section, key.lower())] = address

    def hook(engine, address, _size, _):
        sp = engine.reg_read(UC_X86_REG_ESP)
        ret = struct.unpack("<I", engine.mem_read(sp, 4))[0]
        if address == 0x45E7B0:
            token = _cstring(engine, engine.reg_read(UC_X86_REG_ECX)).lower()
            value = building_ids.get(token, -1)
            engine.reg_write(UC_X86_REG_EAX, value & 0xFFFFFFFF)
            engine.reg_write(UC_X86_REG_EIP, ret)
            engine.reg_write(UC_X86_REG_ESP, sp + 4)
        elif address == 0x526960:
            section = _cstring(engine, struct.unpack("<I", engine.mem_read(sp + 4, 4))[0]).lower()
            engine.reg_write(UC_X86_REG_EAX, len(sections.get(section, [])))
            engine.reg_write(UC_X86_REG_EIP, ret)
            engine.reg_write(UC_X86_REG_ESP, sp + 8)
        elif address == 0x526CC0:
            section = _cstring(engine, struct.unpack("<I", engine.mem_read(sp + 4, 4))[0]).lower()
            index = struct.unpack("<I", engine.mem_read(sp + 8, 4))[0]
            names = sections.get(section, [])
            engine.reg_write(UC_X86_REG_EAX, key_addresses.get((section, names[index].lower()), 0)
                             if index < len(names) else 0)
            engine.reg_write(UC_X86_REG_EIP, ret)
            engine.reg_write(UC_X86_REG_ESP, sp + 12)
        elif address == 0x528A10:
            section = _cstring(engine, struct.unpack("<I", engine.mem_read(sp + 4, 4))[0]).lower()
            key = _cstring(engine, struct.unpack("<I", engine.mem_read(sp + 8, 4))[0]).lower()
            buffer = struct.unpack("<I", engine.mem_read(sp + 16, 4))[0]
            value = groups.get((section, key), groups.get(key, "")).encode("ascii")
            engine.mem_write(buffer, value + b"\0")
            engine.reg_write(UC_X86_REG_EAX, len(value))
            engine.reg_write(UC_X86_REG_EIP, ret)
            engine.reg_write(UC_X86_REG_ESP, sp + 24)
        elif address == 0x7C8D20:
            left = _cstring(engine, struct.unpack("<I", engine.mem_read(sp + 4, 4))[0]).lower()
            right = _cstring(engine, struct.unpack("<I", engine.mem_read(sp + 8, 4))[0]).lower()
            engine.reg_write(UC_X86_REG_EAX, 0 if left == right else 1)
            engine.reg_write(UC_X86_REG_EIP, ret)
            engine.reg_write(UC_X86_REG_ESP, sp + 12)

    uc.hook_add(UC_HOOK_CODE, hook)
    _put(uc, 0x887048, 0x20000040)
    return key_addresses


def _patched(tmp_path):
    patch = importlib.import_module("launcher_lib.core.patch.equivalent_prerequisites")
    path = tmp_path / "game.exe"
    shutil.copyfile(SOURCE, path)
    assert patch.apply(path)["success"]
    return patch, path


def _parse_token(patch, path, token, keys, general_keys=None):
    uc = _machine(path.read_bytes())
    _api_hooks(uc, keys, {}, {}, general_keys)
    token_addr, stack = 0x20003000, 0x20008000
    uc.mem_write(token_addr, token.encode() + b"\0")
    uc.reg_write(UC_X86_REG_ESI, token_addr)
    uc.reg_write(UC_X86_REG_ECX, token_addr)
    uc.reg_write(UC_X86_REG_ESP, stack)
    section = patch._section(path.read_bytes())
    base = 0x400000 + section[2]
    _, entries = patch.build_payload(base)
    start = 0x477389
    stop = start + 5
    uc.emu_start(start, stop, count=2000)
    assert uc.reg_read(UC_X86_REG_EIP) == stop
    return struct.unpack("<i", uc.reg_read(UC_X86_REG_EAX).to_bytes(4, "little"))[0]


def _member(patch, path, encoded, group, candidates, groups, keys, building_ids, general_keys=None):
    uc = _machine(path.read_bytes())
    _api_hooks(uc, keys, groups, building_ids, general_keys)
    _put(uc, 0xA83C6C, 0x20006000)
    building_types = [0x20007000 + 0x100 * i for i in range(len(building_ids))]
    for i, address in enumerate(building_types):
        _put(uc, 0x20006000 + 4 * i, address)
    vector, data = 0x20004000, 0x20004100
    _put(uc, vector + 4, data)
    ids = {name.lower(): i for i, name in enumerate(building_ids)}
    for i, candidate in enumerate(candidates):
        _put(uc, data + 4 * i, building_types[ids[candidate.lower()]])
    section = patch._section(path.read_bytes())
    _, entries = patch.build_payload(0x400000 + section[2])
    stack, stop = 0x20008000, 0x20009000
    _put(uc, stack, stop)
    _put(uc, stack + 4, encoded)
    _put(uc, stack + 8, 0)
    _put(uc, stack + 12, vector)
    _put(uc, stack + 16, len(candidates))
    uc.reg_write(UC_X86_REG_ESP, stack)
    uc.emu_start(entries["member"], stop, count=10000)
    assert uc.reg_read(UC_X86_REG_EIP) == stop
    return uc.reg_read(UC_X86_REG_EAX)


def test_custom_group_name_is_encoded_after_six_native_groups(tmp_path):
    patch, path = _patched(tmp_path)
    assert _parse_token(patch, path, "XXX", ["XXX", "YYY"]) == -7
    assert _parse_token(patch, path, "YYY", ["XXX", "YYY"]) == -8
    assert _parse_token(patch, path, "UNKNOWN", ["XXX", "YYY"]) == -1


def test_custom_group_members_are_or_and_old_groups_keep_native_dispatch(tmp_path):
    patch, path = _patched(tmp_path)
    keys = ["XXX", "YYY"]
    groups = {"xxx": "A1,A2,A3", "yyy": "B1,B2"}
    ids = {name: i for i, name in enumerate(["A1", "A2", "A3", "B1", "B2"])}
    assert _member(patch, path, -7, "XXX", ["A2"], groups, keys, ids) == 1
    assert _member(patch, path, -7, "XXX", ["B1"], groups, keys, ids) == 0
    assert _member(patch, path, -8, "YYY", ["B2"], groups, keys, ids) == 1


def test_checker_hook_preserves_prerequisite_and_semantics_and_old_dispatch(tmp_path):
    patch, path = _patched(tmp_path)
    keys = ["XXX", "YYY"]
    groups = {"xxx": "A1,A2,A3", "yyy": "B1,B2"}
    ids = {name: i for i, name in enumerate(["A1", "A2", "A3", "B1", "B2"])}
    uc = _machine(path.read_bytes())
    _api_hooks(uc, keys, groups, ids)
    _put(uc, 0xA83C6C, 0x20006000)
    building_types = [0x20007000 + 0x100 * i for i in range(5)]
    for i, address in enumerate(building_types):
        _put(uc, 0x20006000 + i * 4, address)
    vector, data = 0x20004000, 0x20004100
    _put(uc, vector + 4, data)
    _put(uc, data, building_types[1])
    _put(uc, data + 4, building_types[4])
    item, stack, stop = 0x20005000, 0x20008000, 0x20009000
    prereqs = 0x20005200
    _put(uc, item + 0x648, 2)
    _put(uc, item + 0x63C, prereqs)
    _put(uc, prereqs, -7)
    _put(uc, prereqs + 4, -8)
    _put(uc, stack + 0x14, stop)
    _put(uc, stack + 0x18, item)
    _put(uc, stack + 0x1C, vector)
    _put(uc, stack + 0x20, 2)
    house, house_type = 0x2000A000, 0x2000B000
    _put(uc, stack + 0x10, 0)
    _put(uc, house + 0x34, house_type)
    _put(uc, house_type + 0xB8, 0)
    _put(uc, item + 0xDA0, 0xFFFFFFFF)
    _put(uc, item + 0xDA4, 0xFFFFFFFF)
    section = patch._section(path.read_bytes())
    _, entries = patch.build_payload(0x400000 + section[2])
    def check(engine, expected):
        for site, (name, _) in patch.HOOKS.items():
            if not name.startswith("ai_call_"):
                continue
            engine.reg_write(UC_X86_REG_ECX, house)
            engine.reg_write(UC_X86_REG_ESP, stack + 0x18)
            engine.emu_start(site, site + 5, count=10000)
            assert engine.reg_read(UC_X86_REG_EIP) == site + 5
            assert engine.reg_read(UC_X86_REG_ESP) == stack + 0x24
            assert engine.reg_read(UC_X86_REG_EAX) & 0xFF == expected

    check(uc, 1)
    _put(uc, item + 0xDA4, 1)
    check(uc, 0)

    # The native AND loop rejects the item if any custom group has no member.
    failed = _machine(path.read_bytes())
    _api_hooks(failed, keys, groups, ids)
    _put(failed, 0xA83C6C, 0x20006000)
    for i, address in enumerate(building_types):
        _put(failed, 0x20006000 + i * 4, address)
    _put(failed, vector + 4, data)
    _put(failed, data, building_types[1])
    _put(failed, data + 4, building_types[0])
    _put(failed, item + 0x648, 2)
    _put(failed, item + 0x63C, prereqs)
    _put(failed, prereqs, -7)
    _put(failed, prereqs + 4, -8)
    for offset, value in [(0x14, stop), (0x18, item), (0x1C, vector), (0x20, 2), (0x10, 0)]:
        _put(failed, stack + offset, value)
    _put(failed, house + 0x34, house_type)
    _put(failed, house_type + 0xB8, 0)
    _put(failed, item + 0xDA0, 0xFFFFFFFF)
    _put(failed, item + 0xDA4, 0xFFFFFFFF)
    check(failed, 0)

    # Each of the six original negative encodings must still reach the native
    # six-way dispatch with its original table index (0..5).
    for encoded in range(-1, -7, -1):
        old = _machine(path.read_bytes())
        stack = 0x20008000
        _put(old, stack + 0x20, 3)
        _put(old, stack + 0x1C, 0x20004000)
        _put(old, stack + 0x18, 0x20005000)
        _, old_entries = patch.build_payload(0x400000 + section[2])
        old.reg_write(UC_X86_REG_EAX, encoded)
        old.reg_write(UC_X86_REG_ESP, stack)
        old.emu_start(old_entries["check"], 0x5053D2, count=1000)
        assert old.reg_read(UC_X86_REG_EIP) == 0x5053D2
        assert old.reg_read(UC_X86_REG_EAX) == encoded + 6


def test_patch_lifecycle_and_default_opt_out(tmp_path):
    from launcher_lib.core.patch.patch_exe import PatchExe, PATCHES

    patch, path = _patched(tmp_path)
    assert PATCHES[patch.NAME] is patch

    class Config(dict):
        def set(self, key, value):
            self[key] = value

        def save_if_dirty(self):
            pass

    config = Config(patch_list=[patch.NAME])
    manager = PatchExe(str(path), config)
    assert manager.ensure(), manager.last_error
    assert patch.is_applied(path)
    config["patch_list"].remove(patch.NAME)
    assert manager.ensure(), manager.last_error
    assert not patch.is_applied(path)

def test_general_prerequisite_groups_support_requested_native_style(tmp_path):
    patch, path = _patched(tmp_path)
    general = ["Name", "PrerequisiteXXX", "PrerequisiteYYY"]
    assert _parse_token(patch, path, "XXX", [], general) == -65537
    assert _parse_token(patch, path, "yyy", [], general) == -65538
    assert _parse_token(patch, path, "XXX", ["XXX"], general) == -7
    ids = {"A1": 0, "A2": 1, "B1": 2}
    groups = {("general", "prerequisitexxx"): "A1,A2", ("general", "prerequisiteyyy"): "B1"}
    assert _member(patch, path, -65537, "XXX", ["A2"], groups, [], ids, general) == 1
    assert _member(patch, path, -65537, "XXX", ["B1"], groups, [], ids, general) == 0
    assert _member(patch, path, -65538, "YYY", ["B1"], groups, [], ids, general) == 1

def test_exact_legacy_payload_is_upgraded_and_corruption_is_rejected(tmp_path):
    patch = importlib.import_module("launcher_lib.core.patch.equivalent_prerequisites")
    path = tmp_path / "legacy.exe"
    path.write_bytes(SOURCE.read_bytes())
    assert patch.apply(path)["success"]
    raw = bytearray(path.read_bytes());section = patch._section(raw)
    _, _, rva, raw_size, off, _ = section
    legacy, entries = patch.build_payload(0x400000 + rva, general_groups=False)
    raw[off:off + raw_size] = legacy + bytes(raw_size - len(legacy))
    layout = patch._layout(raw)
    index = next(i for i, item in enumerate(layout[6]) if item[0] == patch.SECTION_NAME)
    struct.pack_into("<I", raw, layout[2] + index * 40 + 8, len(legacy))
    for site, (name, original) in patch.HOOKS.items():
        at = patch._va_offset(raw, site)
        raw[at:at + len(original)] = patch._hook_bytes(site, name, entries[name], original)
    path.write_bytes(raw)
    assert patch.apply(path)["success"]
    assert patch.is_applied(path)
    assert patch.remove(path)["success"]
    assert patch.apply(path)["success"]
    raw[off + 10] ^= 1;path.write_bytes(raw)
    assert not patch.apply(path)["success"]
    assert path.read_bytes() == raw
