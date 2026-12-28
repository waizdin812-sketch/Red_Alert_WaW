"""Allow a HunterSeeker superweapon to use a country-specific hunter unit."""
import struct
from pathlib import Path

from .fix_rng import _align, _layout, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error
from .field_rules import append_function

NAME = "country_hunter_seeker"
SECTION_NAME = b".chunter"
IMAGE_BASE = 0x400000
HOUSE_LOAD_OK = 0x51214F
HOUSE_LOAD_FAIL = 0x51215A
HUNTER_CREATE = 0xB93BAA
HUNTER_CREATE_CURRENT = 0xC297AE
HOUSE_TYPE_OFFSET = 0x34
TYPE_ID_OFFSET = 0x24
UNIT_TYPE_ARRAY = 0xA83CE0
INI_READ_STRING = 0x528A10
STRICMP = 0x7C8D20
SLOT_COUNT = 128
SLOT_SIZE = 36  # HouseType pointer + a 32-byte UnitType ID.
HUNTER_BUFFER_SIZE = 64

HOOKS = {
    0xC29720: ("launch_site", bytes.fromhex("a150eba800")),
    HOUSE_LOAD_OK: ("load_ok", bytes.fromhex("b0 01 5f 5e 5b")),
    HOUSE_LOAD_FAIL: ("load_fail", bytes.fromhex("5f 5e 32 c0 5b")),
    HUNTER_CREATE: ("create", bytes.fromhex("8b 8a f8 0d 00 00")),
    HUNTER_CREATE_CURRENT: ("create_current", bytes.fromhex("8b 88 dc 00 00 00")),
}
CONTEXT_SIGNATURES = {
    0x512144: bytes.fromhex("4e 10 8b 8b b8 00 00 00 89 0c 82 b0 01 5f 5e 5b"),
    0x512154: bytes.fromhex("8b e5 5d c2 04 00 5f 5e 32 c0 5b 8b e5 5d c2 04"),
    0xB93B9C: bytes.fromhex("00 00 8b 88 4c 01 00 00 83 fd ff 8b 14 b1 8b 8a f8 0d 00 00 74 21"),
    0xC29795: bytes.fromhex("8b4424448b702c8b56348b82bc0000008b1524418b008b04828b88dc0000008bf9"),
}


def _call_label(x, label):
    x.emit(b"\xE8")
    x.rel32.append((len(x.code), label))
    x.emit(b"\0\0\0\0")


def build_payload(base, inherit_missing=True, current_path=True, reload_rules=True):
    """Build loader hooks and the Type=HunterSeeker country override."""
    x = X86(base)
    entries = {}

    def house_load_hook(name, continuation, original):
        x.label(name)
        entries[name] = base + len(x.code)
        x.emit(b"\x9c\x60")  # Preserve flags and all general registers.
        x.emit(b"\x8b\x45\x08\x50\x53")  # INI from [EBP+8], HouseType from EBX.
        _call_label(x, "read_country_hunter")
        x.emit(b"\x83\xc4\x08\x61\x9d")
        x.emit(original)
        x.jump(continuation)

    house_load_hook("load_ok", HOUSE_LOAD_OK + 5, HOOKS[HOUSE_LOAD_OK][1])
    house_load_hook("load_fail", HOUSE_LOAD_FAIL + 5, HOOKS[HOUSE_LOAD_FAIL][1])

    x.label("create")
    entries["create"] = base + len(x.code)
    x.emit(HOOKS[HUNTER_CREATE][1])  # ECX = engine's Side-level fallback type index.
    x.emit(b"\x9c\x60")  # The stolen MOV preserves flags; keep its caller's branch condition.
    x.emit(b"\x51\x52")  # resolve(HouseClass* from EDX, original type index from ECX)
    _call_label(x, "resolve_country_hunter")
    x.emit(b"\x83\xc4\x08\x89\x44\x24\x18\x61\x9d")  # replace saved ECX only.
    x.jump(HUNTER_CREATE + len(HOOKS[HUNTER_CREATE][1]))

    # void read_country_hunter(HouseTypeClass* item, CCINIClass* ini)
    x.label("read_country_hunter")
    x.emit(bytes.fromhex("55 8b ec 53 56 57 81 ec 80 00 00 00"))
    x.emit(bytes.fromhex("8b 5d 08 8b 75 0c 8d 7d 80 31 c0 b9 10 00 00 00 f3 ab"))
    # Read [HouseTypeID] Hunter into a temporary 64-byte buffer.
    x.emit(b"\x68" + struct.pack("<I", HUNTER_BUFFER_SIZE))
    x.emit(bytes.fromhex("8d 45 80 50"))
    x.emit(b"\x68")
    x.address("missing_string" if inherit_missing else "empty_string")
    x.emit(b"\x68")
    x.address("key_hunter")
    x.emit(bytes.fromhex("8d 43 24 50 8b ce"))
    x.call(INI_READ_STRING)
    # Later map INIs inherit an omitted field; explicit Hunter= clears it.
    if inherit_missing:
        x.emit(bytes.fromhex("807d807e"))
        x.branch(b"\x0f\x84", "read_done")

    # Find this HouseType's slot, or the first free slot.  Re-loads replace
    # the previous value when explicitly set, including Hunter= clearing it.
    x.emit(b"\x8d\x35")
    x.address("country_table")
    x.emit(b"\xb9" + struct.pack("<I", SLOT_COUNT))
    x.label("slot_find")
    x.emit(bytes.fromhex("39 1e 74 09 83 3e 00 74 04 83 c6") + bytes((SLOT_SIZE,)) + b"\x49")
    x.branch(b"\x0f\x85", "slot_find")
    x.emit(bytes.fromhex("85 c9"))
    x.branch(b"\x0f\x84", "read_done")
    x.emit(bytes.fromhex("89 1e 8d 7e 04 31 c0 b9 08 00 00 00 f3 ab 8d 7e 04"))
    # Copy the first semicolon-delimited ID, trimming surrounding spaces.
    x.emit(bytes.fromhex("8d 5d 80"))
    x.label("trim_left")
    x.emit(bytes.fromhex("8a 03 3c 20"))
    x.branch(b"\x0f\x85", "copy_start")
    x.emit(b"\x43")
    x.branch(b"\xe9", "trim_left")
    x.label("copy_start")
    x.emit(b"\x31\xc9")
    x.label("copy_name")
    x.emit(bytes.fromhex("8a 03 84 c0"))
    x.branch(b"\x0f\x84", "trim_right")
    x.emit(b"\x3c\x3b")
    x.branch(b"\x0f\x84", "trim_right")
    # Keep one byte for the terminator in the 32-byte table field. Reject
    # longer IDs instead of silently truncating them to a different UnitType.
    x.emit(bytes.fromhex("83 f9 1f"))
    x.branch(b"\x0f\x83", "name_too_long")
    x.emit(bytes.fromhex("88 04 0f 43 41"))
    x.branch(b"\xe9", "copy_name")
    x.label("name_too_long")
    x.emit(bytes.fromhex("c6 47 00 00"))
    x.branch(b"\xe9", "read_done")
    x.label("trim_right")
    x.emit(bytes.fromhex("85 c9"))
    x.branch(b"\x0f\x84", "read_done")
    x.emit(bytes.fromhex("8a 44 0f ff 3c 20"))
    x.branch(b"\x0f\x85", "read_done")
    x.emit(bytes.fromhex("c6 44 0f ff 00 49"))
    x.branch(b"\xe9", "trim_right")
    x.label("read_done")
    x.emit(bytes.fromhex("81 c4 80 00 00 00 5f 5e 5b 8b e5 5d c3"))

    # int resolve_country_hunter(HouseClass* house, int sideTypeIndex)
    # A missing or invalid country type returns the original Side value.
    x.label("resolve_country_hunter")
    x.emit(bytes.fromhex("55 8b ec 53 56 57 83 ec 08 8b 45 08 8b 58") + bytes((HOUSE_TYPE_OFFSET,)))
    x.emit(bytes.fromhex("85 db"))
    x.branch(b"\x0f\x84", "resolve_fallback")
    if reload_rules:
        x.emit(bytes.fromhex("31ff"))
        x.label("resolve_retry")
    x.emit(b"\x8d\x35")
    x.address("country_table")
    x.emit(b"\xb9" + struct.pack("<I", SLOT_COUNT))
    x.label("resolve_slot_find")
    x.emit(bytes.fromhex("39 1e"))
    x.branch(b"\x0f\x84", "resolve_slot_found")
    x.emit(b"\x83\xc6" + bytes((SLOT_SIZE,)) + b"\x49")
    x.branch(b"\x0f\x85", "resolve_slot_find")
    if reload_rules:
        # Rehydrate a missing runtime slot from active Rules after save reload.
        x.emit(bytes.fromhex("85ff"))
        x.branch(b"\x0f\x85", "resolve_fallback")
        x.emit(bytes.fromhex("a1") + struct.pack("<I", 0x887048))
        x.emit(bytes.fromhex("85c0"))
        x.branch(b"\x0f\x84", "resolve_fallback")
        x.emit(bytes.fromhex("5053"))
        _call_label(x, "read_country_hunter")
        x.emit(bytes.fromhex("83c40847"))
        x.branch(b"\xe9", "resolve_retry")
    x.branch(b"\xe9", "resolve_fallback")
    x.label("resolve_slot_found")
    x.emit(bytes.fromhex("8d 5e 04 80 3b 00"))
    x.branch(b"\x0f\x84", "resolve_fallback")
    # Search the native UnitType array by case-insensitive ID.
    x.emit(b"\xbe" + struct.pack("<I", UNIT_TYPE_ARRAY + 4))
    x.emit(bytes.fromhex("8b 36 8b 0d") + struct.pack("<I", UNIT_TYPE_ARRAY + 0x10) + b"\x31\xd2")
    x.emit(bytes.fromhex("89 4d ec"))  # Keep count across the string comparison.
    x.label("resolve_type_loop")
    x.emit(bytes.fromhex("39 ca"))
    x.branch(b"\x0f\x8d", "resolve_fallback")
    x.emit(bytes.fromhex("89 55 f0 8b 04 96 85 c0"))
    x.branch(b"\x0f\x84", "resolve_next_type")
    x.emit(bytes.fromhex("8d 40 24 53 50"))
    x.call(STRICMP)
    x.emit(bytes.fromhex("83 c4 08 8b 55 f0 85 c0 8b 4d ec"))
    x.branch(b"\x0f\x84", "resolve_found")
    x.label("resolve_next_type")
    x.emit(b"\x42")
    x.branch(b"\xe9", "resolve_type_loop")
    x.label("resolve_found")
    x.emit(b"\x89\xd0")
    x.branch(b"\xe9", "resolve_return")
    x.label("resolve_fallback")
    x.emit(bytes.fromhex("8b 45 0c"))
    x.label("resolve_return")
    x.emit(bytes.fromhex("83 c4 08 5f 5e 5b 8b e5 5d c3"))

    if current_path:
        # Current NPSE HunterSeeker dispatch (type 24) holds a UnitType pointer
        # in Side+DC, unlike the older type-13 path, which holds an index.
        entries["create_current"] = base + len(x.code)
        x.emit(HOOKS[HUNTER_CREATE_CURRENT][1])
        x.emit(bytes.fromhex("9c60 6aff 56"))  # resolver(house=ESI, fallback=-1)
        _call_label(x, "resolve_country_hunter")
        x.emit(bytes.fromhex("83c408 83f8ff"))
        x.branch(bytes.fromhex("0f84"), "current_done")
        x.emit(bytes.fromhex("8b15") + struct.pack("<I", UNIT_TYPE_ARRAY + 4))
        x.emit(bytes.fromhex("8b0482 89442418"))  # replace saved ECX only
        x.label("current_done")
        x.emit(bytes.fromhex("619d"))
        x.jump(HUNTER_CREATE_CURRENT + len(HOOKS[HUNTER_CREATE_CURRENT][1]))
    x.label("key_hunter")
    x.emit(b"Hunter\0")
    x.label("empty_string")
    x.emit(b"\0")
    if inherit_missing:
        x.label("missing_string")
        x.emit(b"~\0")
    x.label("country_table")
    x.emit(bytes(SLOT_COUNT * SLOT_SIZE))
    x.label("build_marker")
    x.emit(b"WAW_COUNTRY_HUNTER_SEEKER_V1\0")
    if current_path and reload_rules:
        choose = append_function(x, 'hunter')
        entries['launch_site'] = base + len(x.code)
        x.emit(bytes.fromhex('60 ff762c'))  # SuperClass.Owner
        x.call(choose)
        x.emit(bytes.fromhex('83c404 89442418 61'))  # ECX=building or null
        x.jump(0xC29789)
    blob, labels = x.finish()
    entries.update({name: base + labels[name] for name in ("read_country_hunter", "resolve_country_hunter", "country_table")})
    return blob, entries


def _jump(site, target, original):
    if len(original) < 5:
        raise ValueError("hook overwrite must span at least five bytes")
    return b"\xe9" + struct.pack("<i", target - site - 5) + b"\x90" * (len(original) - 5)


def _section(data):
    layout = _layout(data)
    if layout[4] != IMAGE_BASE or struct.unpack_from("<I", data, layout[0] + 8)[0] != 0x3BDF544E:
        raise ValueError("当前 gamemd.exe 版本不受国家级猎手补丁支持")
    return next((section for section in layout[6] if section[0] == SECTION_NAME), None)


def _check_context(data):
    for site, signature in CONTEXT_SIGNATURES.items():
        offset = _va_offset(data, site)
        for index, expected in enumerate(signature):
            va = site + index
            if any(hook <= va < hook + len(original)
                   for hook, (_, original) in HOOKS.items()):
                continue  # Verified as original or patched bytes by _verify/apply.
            if data[offset + index] != expected:
                raise ValueError("猎手国家配置 Hook 上下文不匹配: %08X" % va)


def _verify(data, enabled=True):
    _check_context(data)
    section = _section(data)
    if not section:
        return False
    _, virtual_size, virtual_address, raw_size, raw_offset, _ = section
    blob, entries = build_payload(IMAGE_BASE + virtual_address)
    if virtual_size != len(blob) or raw_size < len(blob) or bytes(data[raw_offset:raw_offset + len(blob)]) != blob:
        return False
    for site, (name, original) in HOOKS.items():
        actual = bytes(data[_va_offset(data, site):_va_offset(data, site) + len(original)])
        expected = _jump(site, entries[name], original) if enabled else original
        if actual != expected:
            return False
    return True


def is_applied(path, strict=False):
    try:
        return _verify(Path(path).read_bytes())
    except OSError:
        if strict:
            raise
        return False
    except (ValueError, IndexError, struct.error):
        return False


def apply(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if _verify(data):
            return {"success": True, "patches_applied": 0, "message": "国家级猎手单位补丁已安装"}
        section = _section(data)
        if section and not _verify(data, False):
            # Upgrade only the exact previous payload and its verified hooks.
            _, old_size, old_rva, raw_size, raw, _ = section
            payload_base = IMAGE_BASE + old_rva
            legacy_matches = False
            for inherited, current in ((False, False), (True, False), (True, True)):
                old_blob, old_entries = build_payload(payload_base, inherited, current_path=current, reload_rules=False)
                old_hooks = all(
                    bytes(data[_va_offset(data, site):_va_offset(data, site) + len(original)])
                    in ((original, _jump(site, old_entries[name], original))
                        if name in old_entries else (original,))
                    for site, (name, original) in HOOKS.items())
                if (old_size == len(old_blob)
                        and bytes(data[raw:raw + len(old_blob)]) == old_blob and old_hooks):
                    legacy_matches = True
                    break
            new_blob, _ = build_payload(payload_base)
            if not legacy_matches or len(new_blob) > raw_size:
                raise ValueError("国家级猎手补丁数据损坏或 Hook 冲突")
            data[raw:raw + raw_size] = new_blob + bytes(raw_size - len(new_blob))
            layout = _layout(data)
            index = next(i for i, item in enumerate(layout[6]) if item[0] == SECTION_NAME)
            struct.pack_into("<I", data, layout[2] + index * 40 + 8, len(new_blob))
            for site, (_, original) in HOOKS.items():
                off = _va_offset(data, site)
                data[off:off + len(original)] = original
        for site, (_, original) in HOOKS.items():
            offset = _va_offset(data, site)
            if bytes(data[offset:offset + len(original)]) != original:
                raise ValueError("猎手 Hook 原始字节不匹配: %08X" % site)

        pe, count, table, (section_alignment, file_alignment), image_base, size_offset, sections = _layout(data)
        if section:
            rva = section[2]
        else:
            if len(data) != max(item[4] + item[3] for item in sections if item[3]):
                raise ValueError("拒绝修改带 overlay 的 gamemd.exe")
            rva = _align(max(item[2] + max(item[1], item[3]) for item in sections), section_alignment)
            raw = _align(len(data), file_alignment)
            blob, _ = build_payload(image_base + rva)
            raw_size = _align(len(blob), file_alignment)
            header = table + count * 40
            if header + 40 > min(item[4] for item in sections if item[3]):
                raise ValueError("PE 节表没有足够空间添加国家级猎手补丁节")
            data.extend(bytes(raw - len(data)) + blob + bytes(raw_size - len(blob)))
            struct.pack_into("<8sIIIIIIHHI", data, header, SECTION_NAME, len(blob), rva,
                             raw_size, raw, 0, 0, 0, 0, 0xE0000020)
            struct.pack_into("<H", data, pe + 6, count + 1)
            struct.pack_into("<I", data, size_offset, _align(rva + len(blob), section_alignment))

        _, entries = build_payload(image_base + rva)
        for site, (name, original) in HOOKS.items():
            offset = _va_offset(data, site)
            data[offset:offset + len(original)] = _jump(site, entries[name], original)
        struct.pack_into("<I", data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, is_applied)
        return {"success": True, "patches_applied": len(HOOKS), "message": "已安装国家级猎手单位补丁"}
    except Exception as exc:
        return {"success": False, "patches_applied": 0, "message": str(exc),
                "retryable": transient_error(exc)}


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data):
            raise ValueError("国家级猎手补丁缺失或损坏，拒绝撤销")
        for site, (_, original) in HOOKS.items():
            offset = _va_offset(data, site)
            data[offset:offset + len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into("<I", data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, lambda p, strict=False: _verify(Path(p).read_bytes(), False))
        return {"success": True, "message": "国家级猎手单位补丁已关闭"}
    except Exception as exc:
        return {"success": False, "message": str(exc), "retryable": transient_error(exc)}
