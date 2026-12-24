"""Allow rules to define additional OR groups for TechnoType prerequisites."""
import struct
from pathlib import Path

from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = "equivalent_prerequisites"
SECTION_NAME = b".eqprq"
GENERIC_SECTION = b"GenericPrerequisites\0"
EMPTY_STRING = b"\0"
HOOKS = {
    # The native parser falls back to BuildingTypeClass::FindIndex here.
    0x477389: ("parse", bytes.fromhex("e82274feff")),
    # EAX is the negative prerequisite index; this block dispatches old groups.
    0x5053C8: ("check", bytes.fromhex("83c00633f683f8057757")),
    0x4FE7FB: ("ai_call_4fe7fb", bytes.fromhex("e8606b0000")),
    0x5058E0: ("ai_call_5058e0", bytes.fromhex("e87bfaffff")),
    0x507C4C: ("ai_call_507c4c", bytes.fromhex("e80fd7ffff")),
    0x507E3C: ("ai_call_507e3c", bytes.fromhex("e81fd5ffff")),
    0x50802C: ("ai_call_50802c", bytes.fromhex("e82fd3ffff")),
}
CONTEXT_SIGNATURES = {
    0x477383: bytes.fromhex("84db751e8bce"),
    0x505398: bytes.fromhex("85c07c2c33c985ff0f8ecf0000008b156c3ca800"),
    0x505429: bytes.fromhex("8b461033db85c07e438b06538bceff5018"),
}

RULES_INI = 0x00887048
GET_KEY_COUNT = 0x00526960
GET_KEY_NAME = 0x00526CC0
READ_STRING = 0x00528A10
BUILDING_FIND_INDEX = 0x0045E7B0
STRING_COMPARE = 0x007C8D20
BUILDING_TYPE_ARRAY = 0x00A83C6C


def build_payload(base, general_groups=True):
    x = X86(base)
    entries = {}

    # Called after native group-name checks. Preserve its ordinary building lookup.
    entries["parse"] = base + len(x.code)
    x.call(BUILDING_FIND_INDEX)
    x.emit(bytes.fromhex("83f8ff"))
    x.branch(bytes.fromhex("0f85"), "parse_return")
    x.emit(bytes.fromhex("5357"))  # preserve EBX/EDI; ESI is the token
    x.emit(bytes.fromhex("a1") + struct.pack("<I", RULES_INI))
    x.emit(bytes.fromhex("85c0"))
    x.branch(bytes.fromhex("0f84"), "parse_missing_ini")
    # GetKeyCount("GenericPrerequisites")
    x.emit(b"\x68")
    x.address("generic_section")
    x.emit(bytes.fromhex("8bc8"))
    x.call(GET_KEY_COUNT)
    x.emit(bytes.fromhex("85c0"))
    x.branch(bytes.fromhex("0f8e"), "parse_unmatched")
    x.emit(bytes.fromhex("89c3"))  # EBX = key count
    x.emit(bytes.fromhex("31ff"))  # EDI = key index
    x.label("parse_loop")
    x.emit(bytes.fromhex("57"))
    x.emit(b"\x68")
    x.address("generic_section")
    x.emit(bytes.fromhex("a1") + struct.pack("<I", RULES_INI) + bytes.fromhex("8bc8"))
    x.call(GET_KEY_NAME)
    x.emit(bytes.fromhex("85c0"))
    x.branch(bytes.fromhex("0f84"), "parse_next")
    x.emit(bytes.fromhex("56 50"))  # compare key name with the original token
    x.call(STRING_COMPARE)
    x.emit(bytes.fromhex("83c408 85c0"))
    x.branch(bytes.fromhex("0f84"), "parse_match")
    x.label("parse_next")
    x.emit(bytes.fromhex("47 3bfb"))
    x.branch(bytes.fromhex("0f8c"), "parse_loop")
    x.label("parse_unmatched")
    if general_groups:
        # Also support [General] PrerequisiteXXX= exactly as native groups.
        x.emit(bytes.fromhex("a1") + struct.pack("<I", RULES_INI))
        x.emit(b"\x68")
        x.address("general_section")
        x.emit(bytes.fromhex("8bc8"))
        x.call(GET_KEY_COUNT)
        x.emit(bytes.fromhex("89c3 31ff 85db"))
        x.branch(bytes.fromhex("0f8e"), "general_unmatched")
        x.label("general_loop")
        x.emit(bytes.fromhex("57 68"))
        x.address("general_section")
        x.emit(bytes.fromhex("a1") + struct.pack("<I", RULES_INI) + bytes.fromhex("8bc8"))
        x.call(GET_KEY_NAME)
        x.emit(bytes.fromhex("85c0"))
        x.branch(bytes.fromhex("0f84"), "general_next")
        for index, char in enumerate(b"prerequisite"):
            x.emit(bytes.fromhex("8a50") + bytes([index]) + bytes.fromhex("80ca20 80fa") + bytes([char]))
            x.branch(bytes.fromhex("0f85"), "general_next")
        x.emit(bytes.fromhex("83c00c 5650"))
        x.call(STRING_COMPARE)
        x.emit(bytes.fromhex("83c408 85c0"))
        x.branch(bytes.fromhex("0f84"), "general_match")
        x.label("general_next")
        x.emit(bytes.fromhex("47 3bfb"))
        x.branch(bytes.fromhex("0f8c"), "general_loop")
        x.branch(bytes.fromhex("e9"), "general_unmatched")
        x.label("general_match")
        x.emit(bytes.fromhex("89f8 f7d8 2d00000100"))
        x.branch(bytes.fromhex("e9"), "parse_done")
        x.label("general_unmatched")
    x.emit(bytes.fromhex("b8ffffffff"))
    x.branch(bytes.fromhex("e9"), "parse_done")
    x.label("parse_match")
    # Native generic groups occupy -1..-6. Custom groups start at -7.
    x.emit(bytes.fromhex("89f8 f7d8 83e807"))  # EAX = -7 - index
    x.branch(bytes.fromhex("e9"), "parse_done")
    x.label("parse_missing_ini")
    x.emit(bytes.fromhex("b8ffffffff"))
    x.label("parse_done")
    x.emit(bytes.fromhex("5f5b"))
    x.label("parse_return")
    x.jump(0x47738E)

    # Runtime membership check for custom groups. Called with cdecl args
    # (encoded prerequisite, item, candidate vector, candidate count).
    entries["member"] = base + len(x.code)
    x.emit(bytes.fromhex("60 81ec80020000"))  # pushad; 0x280-byte token buffer + scratch
    # Local base is ESP. Args are at +0x2a4, +0x2a8, +0x2ac, +0x2b0.
    if general_groups:
        x.emit(bytes.fromhex("8b8424a4020000 f7d8 3d00000100"))
        x.branch(bytes.fromhex("0f83"), "member_general")
        x.emit(bytes.fromhex("83e807 b9"))
        x.address("generic_section")
        x.branch(bytes.fromhex("e9"), "member_section_ready")
        x.label("member_general")
        x.emit(bytes.fromhex("2d00000100 b9"))
        x.address("general_section")
        x.label("member_section_ready")
        x.emit(bytes.fromhex("894c2410"))
    else:
        x.emit(bytes.fromhex("8b8424a4020000 f7d8 83e807"))
    x.emit(bytes.fromhex("89c6 a1") + struct.pack("<I", RULES_INI))
    x.emit(bytes.fromhex("85c0"))
    x.branch(bytes.fromhex("0f84"), "member_fail")
    x.emit(bytes.fromhex("89c7"))  # EDI = Rules INI
    # key = GetKeyName(section, group index)
    x.emit(bytes.fromhex("56"))
    if general_groups:
        x.emit(bytes.fromhex("ff742414"))  # section after pushing ordinal
    else:
        x.emit(b"\x68")
        x.address("generic_section")
    x.emit(bytes.fromhex("8bcf"))
    x.call(GET_KEY_NAME)
    x.emit(bytes.fromhex("85c0"))
    x.branch(bytes.fromhex("0f84"), "member_fail")
    x.emit(bytes.fromhex("89c2"))  # EDX = key name
    # ReadString(section, key, "", local buffer, sizeof(buffer)).
    x.emit(bytes.fromhex("68 00020000 8d442424 50"))
    x.emit(b"\x68")
    x.address("empty_string")
    x.emit(bytes.fromhex("52"))
    if general_groups:
        x.emit(bytes.fromhex("ff742420"))  # section after four pushed args
    else:
        x.emit(b"\x68")
        x.address("generic_section")
    x.emit(bytes.fromhex("8bcf"))
    x.call(READ_STRING)
    x.emit(bytes.fromhex("85c0"))
    x.branch(bytes.fromhex("0f8e"), "member_fail")
    # ESI walks the comma-separated list. The native INI parser treats these
    # as building IDs and ORs the results, so each token is looked up natively.
    x.emit(bytes.fromhex("8db42420000000"))  # ESI = local buffer
    x.emit(bytes.fromhex("8b9c24b0020000"))  # EBX = candidate count
    x.emit(bytes.fromhex("8bac24ac020000"))  # EBP = candidate vector
    x.label("member_skip")
    x.emit(bytes.fromhex("0fb606 84c0"))
    x.branch(bytes.fromhex("0f84"), "member_fail")
    x.emit(bytes.fromhex("3c2c"))
    x.branch(bytes.fromhex("0f85"), "member_token")
    x.emit(bytes.fromhex("46"))
    x.branch(bytes.fromhex("e9"), "member_skip")
    x.label("member_token")
    x.emit(bytes.fromhex("89f2"))  # EDX = token start
    x.label("member_scan")
    x.emit(bytes.fromhex("0fb606 84c0"))
    x.branch(bytes.fromhex("0f84"), "member_last_token")
    x.emit(bytes.fromhex("3c2c"))
    x.branch(bytes.fromhex("0f84"), "member_comma")
    x.emit(bytes.fromhex("46"))
    x.branch(bytes.fromhex("e9"), "member_scan")
    x.label("member_comma")
    x.emit(bytes.fromhex("c60600 8d7e01"))  # terminate token; EDI = next token
    x.branch(bytes.fromhex("e9"), "member_lookup")
    x.label("member_last_token")
    x.emit(bytes.fromhex("31ff"))  # no token follows the final item
    x.label("member_lookup")
    # Ignore an empty token and resolve non-empty names.
    x.emit(bytes.fromhex("803a00"))
    x.branch(bytes.fromhex("0f84"), "member_continue")
    x.emit(bytes.fromhex("8bca"))
    x.call(BUILDING_FIND_INDEX)
    x.emit(bytes.fromhex("85c0"))
    x.branch(bytes.fromhex("0f88"), "member_continue")
    x.emit(bytes.fromhex("8b15") + struct.pack("<I", BUILDING_TYPE_ARRAY))
    x.emit(bytes.fromhex("8b1482"))  # EDX = BuildingTypeClass*
    x.emit(bytes.fromhex("31c9"))  # candidate index
    x.label("candidate_loop")
    x.emit(bytes.fromhex("3b8c24b0020000"))
    x.branch(bytes.fromhex("0f8d"), "member_continue")
    x.emit(bytes.fromhex("8b4504 391488"))
    x.branch(bytes.fromhex("0f84"), "member_yes")
    x.emit(bytes.fromhex("41"))
    x.branch(bytes.fromhex("e9"), "candidate_loop")
    x.label("member_continue")
    x.emit(bytes.fromhex("85ff"))
    x.branch(bytes.fromhex("0f84"), "member_fail")
    x.emit(bytes.fromhex("8bf7"))
    x.branch(bytes.fromhex("e9"), "member_skip")
    x.label("member_yes")
    x.emit(bytes.fromhex("b801000000"))
    x.branch(bytes.fromhex("e9"), "member_return")
    x.label("member_fail")
    x.emit(bytes.fromhex("31c0"))
    x.label("member_return")
    # Return the boolean in saved EAX while restoring all other registers.
    x.emit(bytes.fromhex("8984249c020000 81c480020000 61 c3"))

    # Hook at native negative-prerequisite dispatch. Keep the original path for
    # the six built-in groups, while custom values are checked against their INI list.
    # AI planning reaches this hook before its ordinary final CanBuild pass.
    # Apply the same country masks used by CanBuild so an OR prerequisite can
    # never create a candidate barred by RequiredHouses or ForbiddenHouses.
    entries["country"] = base + len(x.code)
    # cdecl country_allowed(item, house).  It preserves ECX/EDX/EBX because
    # the native prerequisite loop keeps its candidate state in these registers.
    x.emit(bytes.fromhex("535152"))
    x.emit(bytes.fromhex("8b5c2410 8b4c2414"))
    x.emit(bytes.fromhex("85db"))
    x.branch(bytes.fromhex("0f84"), "country_no")
    x.emit(bytes.fromhex("85c9"))
    x.branch(bytes.fromhex("0f84"), "country_no")
    x.emit(bytes.fromhex("8b5134 85d2"))
    x.branch(bytes.fromhex("0f84"), "country_no")
    x.emit(bytes.fromhex("8b8ab8000000 83f91f"))
    x.branch(bytes.fromhex("0f87"), "country_no")
    x.emit(bytes.fromhex("ba01000000 d3e2"))
    # RequiredHouses: -1 is unrestricted, otherwise current country must match.
    x.emit(bytes.fromhex("8b83a00d0000 83f8ff"))
    x.branch(bytes.fromhex("0f84"), "country_forbidden")
    x.emit(bytes.fromhex("85d0"))
    x.branch(bytes.fromhex("0f84"), "country_no")
    x.label("country_forbidden")
    # ForbiddenHouses: -1 is unrestricted, otherwise current country must not match.
    x.emit(bytes.fromhex("8b83a40d0000 83f8ff"))
    x.branch(bytes.fromhex("0f84"), "country_yes")
    x.emit(bytes.fromhex("85d0"))
    x.branch(bytes.fromhex("0f85"), "country_no")
    x.label("country_yes")
    x.emit(bytes.fromhex("5a595b b801000000 c20800"))
    x.label("country_no")
    x.emit(bytes.fromhex("5a595b 31c0 c20800"))

    entries["check"] = base + len(x.code)
    x.emit(bytes.fromhex("83f8f9"))  # cmp eax, -7
    x.branch(bytes.fromhex("0f8f"), "check_native")
    # House is captured by all AI callers. The native checker overwrites its
    # saved ECX stack slot with its loop counter before reaching this hook.
    # Wrapper saves house above the three copied arguments. Account for
    # the checker's 20-byte prologue, its return address, and saved EAX.
    x.emit(bytes.fromhex("50 ff742428"))
    x.emit(bytes.fromhex("ff742420"))  # saved prereq, house, item
    x.call(entries["country"])
    x.emit(bytes.fromhex("85c0"))
    x.branch(bytes.fromhex("0f84"), "check_country_no")
    x.emit(bytes.fromhex("58"))  # restore encoded prerequisite
    # push candidate count, vector, item, encoded prerequisite
    x.emit(bytes.fromhex("ff742420 ff742420 ff742420 50"))
    x.call(entries["member"])
    x.emit(bytes.fromhex("83c410 85c0"))
    x.branch(bytes.fromhex("0f85"), "check_yes")
    x.jump(0x505475)
    x.label("check_yes")
    x.jump(0x505459)
    x.label("check_no")
    x.jump(0x505475)
    x.label("check_country_no")
    x.emit(bytes.fromhex("58"))
    x.jump(0x505475)
    x.label("check_native")
    x.emit(bytes.fromhex("83c00633f683f8057757"))
    x.jump(0x5053D2)

    # Keep per-call state off the read-only code page. Native ret 12
    # consumes the three copies, then our ret 12 consumes the originals.
    for site, (name, _) in HOOKS.items():
        if name.startswith("ai_call_"):
            entries[name] = base + len(x.code)
    x.emit(bytes.fromhex("51 ff742410 ff742410 ff742410"))
    x.call(0x505360)
    x.emit(bytes.fromhex("83c404 c20c00"))

    x.label("generic_section")
    x.emit(GENERIC_SECTION)
    if general_groups:
        x.label("general_section")
        x.emit(b"General\0")
    x.label("empty_string")
    x.emit(EMPTY_STRING)
    blob, _ = x.finish()
    return blob, entries


def _jump(site, target, original):
    return b"\xe9" + struct.pack("<i", target-site-5) + b"\x90"*(len(original)-5)


def _hook_bytes(site, name, target, original):
    opcode = b"\xe8" if name.startswith("ai_call_") else b"\xe9"
    return opcode + struct.pack("<i", target-site-5) + b"\x90"*(len(original)-5)


def _section(data):
    layout = _layout(data)
    if layout[4] != 0x400000 or struct.unpack_from("<I", data, layout[0]+8)[0] != 0x3BDF544E:
        raise ValueError("不支持的游戏镜像")
    return next((s for s in layout[6] if s[0] == SECTION_NAME), None)


def _check_context(data):
    for site, expected in CONTEXT_SIGNATURES.items():
        off = _va_offset(data, site)
        if bytes(data[off:off+len(expected)]) != expected:
            raise ValueError("等效建造条件调用上下文不匹配: %08X" % site)


def _verify(data, enabled=True):
    _check_context(data)
    section = _section(data)
    if not section:
        return False
    _, vs, va, rs, raw, _ = section
    blob, entries = build_payload(0x400000+va)
    if vs != len(blob) or rs < len(blob) or bytes(data[raw:raw+len(blob)]) != blob:
        return False
    for site, (name, original) in HOOKS.items():
        off = _va_offset(data, site)
        expected = _hook_bytes(site, name, entries[name], original) if enabled else original
        if bytes(data[off:off+len(original)]) != expected:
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
            return dict(success=True, patches_applied=0, message="自定义等效建造条件已安装")
        section = _section(data)
        if section and not _verify(data, False):
            _, size, rva, raw_size, raw, _ = section
            legacy, old_entries = build_payload(0x400000 + rva, general_groups=False)
            hooks_ok = all(
                bytes(data[_va_offset(data, site):_va_offset(data, site) + len(original)])
                in (original, _hook_bytes(site, name, old_entries[name], original))
                for site, (name, original) in HOOKS.items())
            blob, _ = build_payload(0x400000 + rva)
            if size != len(legacy) or bytes(data[raw:raw + size]) != legacy or not hooks_ok or len(blob) > raw_size:
                raise ValueError("等效建造条件补丁已损坏或入口冲突")
            data[raw:raw + raw_size] = blob + bytes(raw_size - len(blob))
            layout = _layout(data)
            index = next(i for i, item in enumerate(layout[6]) if item[0] == SECTION_NAME)
            struct.pack_into("<I", data, layout[2] + index * 40 + 8, len(blob))
            for site, (_, original) in HOOKS.items():
                off = _va_offset(data, site)
                data[off:off + len(original)] = original
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data, site)
            if bytes(data[off:off+len(original)]) != original:
                raise ValueError("等效建造条件入口签名不匹配: %08X" % site)
        pe, count, table, (sa, fa), base, sizeoff, sections = _layout(data)
        if section:
            rva = section[2]
        else:
            if len(data) != max(s[4]+s[3] for s in sections if s[3]):
                raise ValueError("拒绝带 overlay 的镜像")
            rva = _align(max(s[2]+max(s[1],s[3]) for s in sections), sa)
            raw = _align(len(data), fa)
            header = table+count*40
            if header+40 > min(s[4] for s in sections if s[3]):
                raise ValueError("PE 节表空间不足")
            blob, _ = build_payload(base+rva)
            rs = _align(len(blob), fa)
            data.extend(bytes(raw-len(data))+blob+bytes(rs-len(blob)))
            struct.pack_into("<8sIIIIIIHHI", data, header, SECTION_NAME, len(blob), rva,
                             rs, raw, 0, 0, 0, 0, 0x60000020)
            struct.pack_into("<H", data, pe+6, count+1)
            struct.pack_into("<I", data, sizeoff, _align(rva+len(blob), sa))
        _, entries = build_payload(base+rva)
        for site, (name, original) in HOOKS.items():
            off = _va_offset(data, site)
            data[off:off+len(original)] = _hook_bytes(site, name, entries[name], original)
        struct.pack_into("<I", data, pe+24+64, pe_checksum(data, pe+24+64))
        replace_verified(path, data, is_applied)
        return dict(success=True, patches_applied=len(HOOKS), message="已安装自定义等效建造条件")
    except Exception as exc:
        return dict(success=False, patches_applied=0, message=str(exc), retryable=transient_error(exc))


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data):
            raise ValueError("等效建造条件补丁缺失或损坏，拒绝撤销")
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data, site)
            data[off:off+len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into("<I", data, pe+24+64, pe_checksum(data, pe+24+64))
        replace_verified(path, data, lambda p, strict=False: _verify(Path(p).read_bytes(), False))
        return dict(success=True, message="自定义等效建造条件已关闭")
    except Exception as exc:
        return dict(success=False, message=str(exc), retryable=transient_error(exc))
