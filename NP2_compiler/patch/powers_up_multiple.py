"""Allow comma-separated targets in the native PowersUpBuilding comparisons.

The game's native loader stores this property in a 24-byte field. This patch
keeps that storage contract intact and tests each comma-delimited entry when a
plug-in is placed or checked against a building.
"""
import struct
from pathlib import Path

from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = "powers_up_multiple"
SECTION_NAME = b".pwrmul"
STRING_COMPARE = 0x007C8D20
STRING_HOOKS = {
    0x440906: bytes.fromhex("e815843800"),
    0x452695: bytes.fromhex("e886663700"),
}
# Compatibility alias for existing callers/tests which enumerate the two
# original UI-placement call sites.  The AI jump has a longer signature and is
# kept separate deliberately.
HOOKS = STRING_HOOKS
AI_HOOK = (0x506C1E, bytes.fromhex("398e20050000"))
AI_LOOKUP = (0x506BA5, bytes.fromhex("e8067cf5ff"))
CONTEXT = (
    (0x4408F5, bytes.fromhex("8b8f200500008d93880e000083c124")),
    (0x452680, bytes.fromhex("8b8f200500008b74240c83c1248d96880e00005152")),
)
MARKER = b"WAW_POWERS_UP_MULTIPLE_V3\0"
LEGACY_MARKER = b"WAW_POWERS_UP_MULTIPLE_V1\0"


def build_payload(base, ai_compatible=True):
    x = X86(base)
    entry = base
    # cdecl(list, target): compare each token with the target ID using the
    # game's case-insensitive string comparator. The comma is restored before
    # returning, including when the match is found.
    x.emit(bytes.fromhex("56 57 53 8b742410 8b7c2414"))  # save regs; args
    x.label("token")
    x.emit(bytes.fromhex("89f3"))                       # EBX = token start
    x.label("scan")
    x.emit(bytes.fromhex("8a06 84c0"))
    x.branch(bytes.fromhex("0f84"), "last")
    x.emit(bytes.fromhex("3c2c"))
    x.branch(bytes.fromhex("0f84"), "comma")
    x.emit(bytes.fromhex("46"))
    x.branch(bytes.fromhex("e9"), "scan")
    x.label("comma")
    x.emit(bytes.fromhex("c60600 56 57 53"))
    x.call(STRING_COMPARE)
    x.emit(bytes.fromhex("83c408 5e c6062c 85c0"))
    x.branch(bytes.fromhex("0f84"), "yes")
    x.emit(bytes.fromhex("8d7601"))
    x.branch(bytes.fromhex("e9"), "token")
    x.label("last")
    x.emit(bytes.fromhex("57 53"))
    x.call(STRING_COMPARE)
    x.emit(bytes.fromhex("83c408 85c0"))
    x.branch(bytes.fromhex("0f84"), "yes")
    x.emit(bytes.fromhex("b801000000"))
    x.branch(bytes.fromhex("e9"), "done")
    x.label("yes")
    x.emit(bytes.fromhex("31c0"))
    x.label("done")
    x.emit(bytes.fromhex("5b 5f 5e c3"))
    entries = {"compare": entry}

    if ai_compatible:
        # Native FindIndex rejects an entire list before the candidate loop.
        # Resolve the first valid token for the initial placement radius.
        entries["ai_lookup"] = base + len(x.code)
        x.emit(bytes.fromhex("56 57 89ce 89f7"))
        x.label("lookup_scan")
        x.emit(bytes.fromhex("803f00"))
        x.branch(bytes.fromhex("0f84"), "lookup_last")
        x.emit(bytes.fromhex("803f2c"))
        x.branch(bytes.fromhex("0f84"), "lookup_token")
        x.emit(bytes.fromhex("47"))
        x.branch(bytes.fromhex("e9"), "lookup_scan")
        x.label("lookup_token")
        x.emit(bytes.fromhex("c60700 89f1"))
        x.call(0x45E7B0)
        x.emit(bytes.fromhex("c6072c 83f8ff"))
        x.branch(bytes.fromhex("0f85"), "lookup_done")
        x.emit(bytes.fromhex("47 89fe"))
        x.branch(bytes.fromhex("e9"), "lookup_scan")
        x.label("lookup_last")
        x.emit(bytes.fromhex("89f1"))
        x.call(0x45E7B0)
        x.label("lookup_done")
        x.emit(bytes.fromhex("5f5e c3"))

        # Plugin is the second argument at ESP+30h before saving 3 registers.
        # Preserve the native JNE at 506C24 and supply its comparison flags.
        entries["ai_compare"] = base + len(x.code)
        x.emit(bytes.fromhex("505152"))                 # save eax, ecx, edx
        x.emit(bytes.fromhex("8b44243c05"))             # eax = plugin + 0xE88
        x.emit(struct.pack("<I", 0xE88))
        x.emit(bytes.fromhex("8b962005000085d2"))       # edx = candidate->Type
        x.branch(bytes.fromhex("0f84"), "ai_no_match")
        x.emit(bytes.fromhex("83c224"))                 # candidate Type ID
        x.emit(bytes.fromhex("5250"))
        x.call(entry)
        x.emit(bytes.fromhex("83c40885c0"))             # strcmp-style result
        x.branch(bytes.fromhex("e9"), "ai_resume")
        x.label("ai_no_match")
        x.emit(bytes.fromhex("b80100000085c0"))
        x.label("ai_resume")
        x.emit(bytes.fromhex("5a5958"))
        x.jump(0x506C24)

    blob, _ = x.finish()
    return blob, entries


def _call(site, target):
    return b"\xe8" + struct.pack("<i", target - site - 5)


def _jump(site, target):
    return b"\xe9" + struct.pack("<i", target - site - 5)


def _section(data):
    pe, count, table, (sa, fa), base, sizeoff, sections = _layout(data)
    if base != 0x400000 or struct.unpack_from("<I", data, pe + 8)[0] != 0x3BDF544E:
        raise ValueError("不支持的游戏镜像")
    return pe, count, table, sa, fa, base, sizeoff, sections


def _verify(data, enabled=True, legacy=False):
    for site, expected in CONTEXT:
        off = _va_offset(data, site)
        if bytes(data[off:off + len(expected)]) != expected:
            raise ValueError("PowersUpBuilding 上下文签名不匹配: %08X" % site)
    pe, count, table, sa, fa, base, sizeoff, sections = _section(data)
    section = next((s for s in sections if s[0] == SECTION_NAME), None)
    if not section:
        return False
    _, vsize, rva, rawsize, raw, _ = section
    blob, entries = build_payload(base + rva, ai_compatible=not legacy)
    marker = LEGACY_MARKER if legacy else MARKER
    if (vsize != len(blob) or rawsize < len(blob) + len(marker)
            or data[raw:raw + len(blob)] != blob
            or data[raw + len(blob):raw + len(blob) + len(marker)] != marker):
        return False
    for site, original in STRING_HOOKS.items():
        off = _va_offset(data, site)
        expected = _call(site, entries["compare"]) if enabled else original
        if bytes(data[off:off + 5]) != expected:
            return False
    if not legacy:
        site, original = AI_HOOK
        off = _va_offset(data, site)
        expected = _jump(site, entries["ai_compare"]) + b"\x90" if enabled else original
        if bytes(data[off:off + len(original)]) != expected:
            return False
        if data[off+6:off+8] != b"\x75\x31":
            return False
        site, original = AI_LOOKUP
        off = _va_offset(data, site)
        if data[off:off+5] != (_call(site, entries["ai_lookup"]) if enabled else original):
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
            return dict(success=True, patches_applied=0, message="PowersUpBuilding 多目标支持已安装")
        pe, count, table, sa, fa, base, sizeoff, sections = _section(data)
        for site, expected in CONTEXT:
            off = _va_offset(data, site)
            if bytes(data[off:off + len(expected)]) != expected:
                raise ValueError("PowersUpBuilding 上下文签名不匹配: %08X" % site)
        existing = next((s for s in sections if s[0] == SECTION_NAME), None)
        is_legacy = bool(existing and _verify(data, legacy=True))
        ai_site, ai_original = AI_HOOK
        ai_off = _va_offset(data, ai_site)
        lookup, signature = AI_LOOKUP
        lookup_off = _va_offset(data, lookup)
        if data[lookup_off:lookup_off+5] != signature or data[ai_off+6:ai_off+8] != b"\x75\x31":
            raise ValueError("PowersUpBuilding AI lookup/branch signature mismatch")
        if existing:
            # Upgrade the short-lived V1 section in place.  V1 has no AI
            # hook, so its original code remains available for validation.
            if not is_legacy:
                raise ValueError("PowersUpBuilding 补丁节已存在但内容无效")
            if bytes(data[ai_off:ai_off + len(ai_original)]) != ai_original:
                raise ValueError("PowersUpBuilding AI 入口签名不匹配: %08X" % ai_site)
            _, _, rva, rawsize, raw, _ = existing
            blob, entries = build_payload(base + rva)
            body = blob + MARKER
            if len(body) > rawsize:
                raise ValueError("PowersUpBuilding V1 节没有足够空间升级")
            data[raw:raw + rawsize] = body + bytes(rawsize - len(body))
            header = next(table + i * 40 for i in range(count)
                          if bytes(data[table + i * 40:table + i * 40 + 8]).rstrip(b"\0") == SECTION_NAME)
            struct.pack_into("<I", data, header + 8, len(blob))
            for site in STRING_HOOKS:
                off = _va_offset(data, site)
                data[off:off + 5] = _call(site, entries["compare"])
            data[lookup_off:lookup_off+5] = _call(lookup, entries["ai_lookup"])
            data[ai_off:ai_off + len(ai_original)] = _jump(ai_site, entries["ai_compare"]) + b"\x90"
            struct.pack_into("<I", data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
            replace_verified(path, data, is_applied)
            return dict(success=True, patches_applied=1,
                        message="已升级 PowersUpBuilding 多目标支持（含 AI）")
        for site, original in STRING_HOOKS.items():
            off = _va_offset(data, site)
            if bytes(data[off:off + len(original)]) != original:
                raise ValueError("PowersUpBuilding 比较入口签名不匹配: %08X" % site)
        if bytes(data[ai_off:ai_off + len(ai_original)]) != ai_original:
            raise ValueError("PowersUpBuilding AI 入口签名不匹配: %08X" % ai_site)
        if len(data) != max(s[4] + s[3] for s in sections if s[3]):
            raise ValueError("拒绝带 overlay 的镜像")
        rva = _align(max(s[2] + max(s[1], s[3]) for s in sections), sa)
        raw = _align(len(data), fa)
        blob, entries = build_payload(base + rva)
        rawsize = _align(len(blob) + len(MARKER), fa)
        header = table + count * 40
        if header + 40 > min(s[4] for s in sections if s[3]):
            raise ValueError("PE 节表没有足够空间")
        body = blob + MARKER
        data.extend(bytes(raw - len(data)) + body + bytes(rawsize - len(body)))
        struct.pack_into("<8sIIIIIIHHI", data, header, SECTION_NAME, len(blob), rva,
                         rawsize, raw, 0, 0, 0, 0, 0x60000020)
        struct.pack_into("<H", data, pe + 6, count + 1)
        struct.pack_into("<I", data, sizeoff, _align(rva + len(blob), sa))
        for site in STRING_HOOKS:
            off = _va_offset(data, site)
            data[off:off + 5] = _call(site, entries["compare"])
        data[lookup_off:lookup_off+5] = _call(lookup, entries["ai_lookup"])
        data[ai_off:ai_off + len(ai_original)] = _jump(ai_site, entries["ai_compare"]) + b"\x90"
        struct.pack_into("<I", data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, is_applied)
        return dict(success=True, patches_applied=len(STRING_HOOKS) + 2,
                    message="已安装 PowersUpBuilding 多目标支持")
    except Exception as exc:
        return dict(success=False, patches_applied=0, message=str(exc),
                    retryable=transient_error(exc))


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        legacy = not _verify(data)
        if legacy and not _verify(data, legacy=True):
            raise ValueError("PowersUpBuilding 多目标补丁缺失或损坏")
        for site, original in STRING_HOOKS.items():
            off = _va_offset(data, site)
            data[off:off + 5] = original
        if not legacy:
            site, original = AI_LOOKUP
            off = _va_offset(data, site)
            data[off:off+5] = original
            site, original = AI_HOOK
            off = _va_offset(data, site)
            data[off:off + len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into("<I", data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, lambda p, strict=False: _verify(Path(p).read_bytes(), False, legacy))
        return dict(success=True, message="PowersUpBuilding 多目标支持已关闭")
    except Exception as exc:
        return dict(success=False, message=str(exc), retryable=transient_error(exc))
