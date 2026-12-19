import importlib
import json
import struct
from types import SimpleNamespace

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EFLAGS, UC_X86_REG_EIP, UC_X86_REG_ESP

from launcher_lib.core.patch.patch_exe import PATCHES
from launcher_lib.core.user_config import UserConfig

from patch_audit_baseline import baseline
SOURCE = baseline()


def _read_u32(uc, address):
    return struct.unpack("<I", uc.mem_read(address, 4))[0]


def _read_string(uc, address):
    return bytes(uc.mem_read(address, 256)).split(b"\0", 1)[0].decode("ascii")


def _engine(raw, patch, base=0x10000000, ini_values=None):
    pe = pefile.PE(data=raw)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    mapped_size = (pe.OPTIONAL_HEADER.SizeOfImage + 0xFFF) & ~0xFFF
    uc.mem_map(0x400000, mapped_size)
    uc.mem_write(0x400000, pe.get_memory_mapped_image())
    uc.mem_map(0x20000000, 0x20000)
    uc.mem_map(base, 0x10000)
    blob, entries = patch.build_payload(base)
    uc.mem_write(base, blob)
    values = {(section.lower(), key.lower()): value
              for (section, key), value in (ini_values or {}).items()}

    def api(engine, address, _size, _):
        if address not in (patch.INI_READ_STRING, patch.STRICMP):
            return
        sp = engine.reg_read(UC_X86_REG_ESP)
        ret = _read_u32(engine, sp)
        if address == patch.INI_READ_STRING:
            section = _read_string(engine, _read_u32(engine, sp + 4)).lower()
            key = _read_string(engine, _read_u32(engine, sp + 8)).lower()
            buffer = _read_u32(engine, sp + 16)
            size = _read_u32(engine, sp + 20)
            default = _read_string(engine, _read_u32(engine, sp + 12))
            value = values.get((section, key), default).encode("ascii")[:max(0, size - 1)]
            engine.mem_write(buffer, value + b"\0")
            engine.reg_write(UC_X86_REG_EAX, len(value))
            engine.reg_write(UC_X86_REG_ESP, sp + 24)  # thiscall callee removes five args
        else:
            left = _read_string(engine, _read_u32(engine, sp + 4)).lower()
            right = _read_string(engine, _read_u32(engine, sp + 8)).lower()
            engine.reg_write(UC_X86_REG_EAX, 0 if left == right else 1)
            engine.reg_write(UC_X86_REG_ESP, sp + 12)  # cdecl return plus two args
        engine.reg_write(UC_X86_REG_EIP, ret)

    uc.hook_add(UC_HOOK_CODE, api)
    return uc, entries


def _invoke(uc, address, *args):
    stop = 0x20001000
    sp = 0x2001F000 - 4 * (len(args) + 1)
    uc.mem_write(sp, struct.pack("<I", stop) + struct.pack("<" + "I" * len(args), *args))
    uc.reg_write(UC_X86_REG_ESP, sp)
    uc.emu_start(address, stop, count=100000)
    return uc.reg_read(UC_X86_REG_EAX)


def test_country_hunter_patch_is_registered():
    patch = importlib.import_module("launcher_lib.core.patch.country_hunter_seeker")

    assert patch.NAME == "country_hunter_seeker"
    assert PATCHES[patch.NAME] is patch


def test_revision_six_migration_does_not_add_country_hunter_or_other_patches(tmp_path):
    config_path = tmp_path / "user_config.json"
    old_list = ["jump", "fix_rng"]
    config_path.write_text(json.dumps({
        "patch_list": old_list,
        "default_patch_revision": 6,
        "kbn_catalog_version": 1113,
    }))
    config = UserConfig(SimpleNamespace(src_dir=str(tmp_path)))

    assert config.load()
    assert config.get("patch_list") == old_list
    assert config.get("default_patch_revision") == 13

    config.set("patch_list", old_list)
    config.save_if_dirty()
    reloaded = UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert reloaded.load()
    assert reloaded.get("patch_list") == old_list


def test_country_hunter_ini_override_precedes_side_and_missing_country_falls_back():
    patch = importlib.import_module("launcher_lib.core.patch.country_hunter_seeker")
    uc, entries = _engine(SOURCE.read_bytes(), patch, ini_values={("Russians", "Hunter"): "RBOMB"})
    house_type = 0x20006000
    house = 0x20005000
    unit_types = 0x20007000
    uc.mem_write(house_type + patch.TYPE_ID_OFFSET, b"Russians\0")
    uc.mem_write(house + patch.HOUSE_TYPE_OFFSET, struct.pack("<I", house_type))
    uc.mem_write(house + 0xDF8, struct.pack("<I", 23))
    uc.mem_write(unit_types + patch.TYPE_ID_OFFSET, b"RBOMB\0")
    uc.mem_write(patch.UNIT_TYPE_ARRAY + 4, struct.pack("<I", 0x20008000))
    uc.mem_write(patch.UNIT_TYPE_ARRAY + 0x10, struct.pack("<I", 1))
    uc.mem_write(0x20008000, struct.pack("<I", unit_types))

    _invoke(uc, entries["read_country_hunter"], house_type, 0x20009000)
    assert _invoke(uc, entries["resolve_country_hunter"], house, 23) == 0

    asian_type = 0x20006100
    asian_house = 0x20005100
    uc.mem_write(asian_type + patch.TYPE_ID_OFFSET, b"Asians\0")
    uc.mem_write(asian_house + patch.HOUSE_TYPE_OFFSET, struct.pack("<I", asian_type))
    _invoke(uc, entries["read_country_hunter"], asian_type, 0x20009000)
    assert _invoke(uc, entries["resolve_country_hunter"], asian_house, 23) == 23


def test_country_hunter_id_is_nul_terminated_and_overlong_ids_are_rejected():
    patch = importlib.import_module("launcher_lib.core.patch.country_hunter_seeker")
    house_type = 0x20006000
    uc, entries = _engine(SOURCE.read_bytes(), patch, ini_values={
        ("LongCountry", "Hunter"): "A" * 31,
    })
    uc.mem_write(house_type + patch.TYPE_ID_OFFSET, b"LongCountry\0")
    _invoke(uc, entries["read_country_hunter"], house_type, 0x20009000)
    assert _read_string(uc, entries["country_table"] + 4) == "A" * 31

    uc, entries = _engine(SOURCE.read_bytes(), patch, ini_values={
        ("LongCountry", "Hunter"): "A" * 32,
    })
    uc.mem_write(house_type + patch.TYPE_ID_OFFSET, b"LongCountry\0")
    _invoke(uc, entries["read_country_hunter"], house_type, 0x20009000)
    assert _read_string(uc, entries["country_table"] + 4) == ""


def test_create_hook_substitutes_unit_index_and_preserves_original_branch_flags():
    patch = importlib.import_module("launcher_lib.core.patch.country_hunter_seeker")
    uc, entries = _engine(SOURCE.read_bytes(), patch, ini_values={("Russians", "Hunter"): "RBOMB"})
    house_type, house, unit_types = 0x20006000, 0x20005000, 0x20007000
    uc.mem_write(house_type + patch.TYPE_ID_OFFSET, b"Russians\0")
    uc.mem_write(house + patch.HOUSE_TYPE_OFFSET, struct.pack("<I", house_type))
    uc.mem_write(house + 0xDF8, struct.pack("<I", 23))
    uc.mem_write(unit_types + patch.TYPE_ID_OFFSET, b"RBOMB\0")
    uc.mem_write(patch.UNIT_TYPE_ARRAY + 4, struct.pack("<I", 0x20008000))
    uc.mem_write(patch.UNIT_TYPE_ARRAY + 0x10, struct.pack("<I", 1))
    uc.mem_write(0x20008000, struct.pack("<I", unit_types))
    _invoke(uc, entries["read_country_hunter"], house_type, 0x20009000)

    captured = {}

    def stop_at_resume(engine, address, _size, _):
        if address == patch.HUNTER_CREATE + len(patch.HOOKS[patch.HUNTER_CREATE][1]):
            captured["ecx"] = engine.reg_read(UC_X86_REG_ECX)
            captured["eflags"] = engine.reg_read(UC_X86_REG_EFLAGS)
            engine.emu_stop()

    uc.hook_add(UC_HOOK_CODE, stop_at_resume)
    uc.reg_write(UC_X86_REG_EDX, house)
    uc.reg_write(UC_X86_REG_EBP, 0x200)
    uc.reg_write(UC_X86_REG_EFLAGS, 0x242)  # ZF=1, as though the preceding CMP matched.
    uc.reg_write(UC_X86_REG_ESP, 0x2001E000)
    uc.emu_start(entries["create"], 0, count=100000)

    assert captured["ecx"] == 0
    assert captured["eflags"] & 0x40


def test_patch_apply_remove_and_reapply_on_temporary_executable(tmp_path):
    patch = importlib.import_module("launcher_lib.core.patch.country_hunter_seeker")
    target = tmp_path / "gamemd.exe"
    target.write_bytes(SOURCE.read_bytes())

    assert patch.apply(target)["success"]
    assert patch.is_applied(target)
    assert patch.remove(target)["success"]
    assert not patch.is_applied(target)
    assert patch.apply(target)["success"]
    assert patch.is_applied(target)

def test_country_hunter_omitted_map_key_inherits_and_explicit_empty_clears():
    patch = importlib.import_module("launcher_lib.core.patch.country_hunter_seeker")
    uc, entries = _engine(SOURCE.read_bytes(), patch)
    house_type = 0x20006000
    uc.mem_write(house_type + patch.TYPE_ID_OFFSET, b"Russians" + bytes([0]))
    table = entries["country_table"]
    uc.mem_write(table, struct.pack("<I", house_type) + b"RBOMB" + bytes([0]))
    _invoke(uc, entries["read_country_hunter"], house_type, 0x20009000)
    assert _read_string(uc, table + 4) == "RBOMB"
    empty, empty_entries = _engine(SOURCE.read_bytes(), patch, ini_values={("Russians", "Hunter"): ""})
    empty.mem_write(house_type + patch.TYPE_ID_OFFSET, b"Russians" + bytes([0]))
    table = empty_entries["country_table"]
    empty.mem_write(table, struct.pack("<I", house_type) + b"RBOMB" + bytes([0]))
    _invoke(empty, empty_entries["read_country_hunter"], house_type, 0x20009000)
    assert _read_string(empty, table + 4) == ""

def test_country_hunter_upgrades_exact_legacy_payload(tmp_path):
    patch = importlib.import_module("launcher_lib.core.patch.country_hunter_seeker")
    target = tmp_path / "legacy.exe"
    target.write_bytes(SOURCE.read_bytes())
    assert patch.apply(target)["success"]
    data = bytearray(target.read_bytes())
    section = patch._section(data)
    assert section is not None
    _, _, rva, raw_size, raw, _ = section
    legacy, entries = patch.build_payload(patch.IMAGE_BASE + rva, inherit_missing=False, current_path=False, reload_rules=False)
    data[raw:raw + raw_size] = legacy + bytes(raw_size - len(legacy))
    layout = patch._layout(data)
    index = next(i for i, item in enumerate(layout[6]) if item[0] == patch.SECTION_NAME)
    struct.pack_into("<I", data, layout[2] + index * 40 + 8, len(legacy))
    for site, (name, original) in patch.HOOKS.items():
        off = patch._va_offset(data, site)
        data[off:off + len(original)] = patch._jump(site, entries[name], original) if name in entries else original
    target.write_bytes(data)
    assert not patch.is_applied(target)
    assert patch.apply(target)["success"]
    assert patch.is_applied(target)
    assert patch.apply(target)["patches_applied"] == 0
    assert patch.remove(target)["success"]
    assert patch.apply(target)["success"]
    assert patch.is_applied(target)

def test_current_npse_hunter_hook_returns_pointer_and_keeps_fallback():
    patch = importlib.import_module("launcher_lib.core.patch.country_hunter_seeker")
    for override in (False, True):
        values = {("Russians", "Hunter"): "RBOMB"} if override else {}
        uc, entries = _engine(SOURCE.read_bytes(), patch, ini_values=values)
        house_type, house, unit_type, side = 0x20006000, 0x20005000, 0x20007000, 0x20009000
        uc.mem_write(house_type + patch.TYPE_ID_OFFSET, b"Russians" + bytes([0]))
        uc.mem_write(house + patch.HOUSE_TYPE_OFFSET, struct.pack("<I", house_type))
        uc.mem_write(unit_type + patch.TYPE_ID_OFFSET, b"RBOMB" + bytes([0]))
        uc.mem_write(patch.UNIT_TYPE_ARRAY + 4, struct.pack("<I", 0x20008000))
        uc.mem_write(patch.UNIT_TYPE_ARRAY + 0x10, struct.pack("<I", 1))
        uc.mem_write(0x20008000, struct.pack("<I", unit_type))
        uc.mem_write(side + 0xDC, struct.pack("<I", 0x12345678))
        _invoke(uc, entries["read_country_hunter"], house_type, 0x2000A000)
        captured = {}
        def resume(engine, address, _size, _):
            if address == patch.HUNTER_CREATE_CURRENT + 6:
                captured["ecx"] = engine.reg_read(UC_X86_REG_ECX)
                captured["flags"] = engine.reg_read(UC_X86_REG_EFLAGS)
                engine.emu_stop()
        uc.hook_add(UC_HOOK_CODE, resume)
        uc.reg_write(UC_X86_REG_EAX, side)
        from unicorn.x86_const import UC_X86_REG_ESI
        uc.reg_write(UC_X86_REG_ESI, house)
        uc.reg_write(UC_X86_REG_EFLAGS, 0x246)
        uc.reg_write(UC_X86_REG_ESP, 0x2001E000)
        uc.emu_start(entries["create_current"], 0, count=100000)
        assert captured["ecx"] == (unit_type if override else 0x12345678)
        assert captured["flags"] & 0x40

def test_country_hunter_rehydrates_missing_runtime_table_from_rules():
    patch = importlib.import_module("launcher_lib.core.patch.country_hunter_seeker")
    uc, entries = _engine(SOURCE.read_bytes(), patch, ini_values={("Russians", "Hunter"): "RBOMB"})
    house_type, house, unit_type = 0x20006000, 0x20005000, 0x20007000
    uc.mem_write(house_type + patch.TYPE_ID_OFFSET, b"Russians" + bytes([0]))
    uc.mem_write(house + patch.HOUSE_TYPE_OFFSET, struct.pack("<I", house_type))
    uc.mem_write(unit_type + patch.TYPE_ID_OFFSET, b"RBOMB" + bytes([0]))
    uc.mem_write(patch.UNIT_TYPE_ARRAY + 4, struct.pack("<I", 0x20008000))
    uc.mem_write(patch.UNIT_TYPE_ARRAY + 0x10, struct.pack("<I", 1))
    uc.mem_write(0x20008000, struct.pack("<I", unit_type))
    uc.mem_write(0x887048, struct.pack("<I", 0x20009000))
    assert _invoke(uc, entries["resolve_country_hunter"], house, 23) == 0


