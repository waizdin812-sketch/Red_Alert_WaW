"""Verified animation attribution repair for the NPSE 359 executable.

This patch records the firing unit id in Anim+0xD0 and its House array index
in Anim+0x124.  Anim+0x180 remains native animation ownership.  The patch is
deliberately limited to the verified impact/trailer/CRC/damage paths.
"""
import struct
from pathlib import Path

from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = "animation_repair"
IMAGE_BASE = 0x400000
TIMESTAMP = 0x3BDF544E
SECTION_NAME = b".animfix"
SECTION_CHARACTERISTICS = 0xE0000020

HOOKS = {
    0x469C93: bytes.fromhex("E8 08 82 FB FF"),
    0x42431D: bytes.fromhex("E8 7E DB FF FF"),
    0x424647: bytes.fromhex("E8 34 4C 06 00"),
    0x425443: bytes.fromhex("E8 08 C9 07 00"),
}


def _layout(data):
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    count = struct.unpack_from("<H", data, pe + 6)[0]
    opt = pe + 24
    table = opt + struct.unpack_from("<H", data, pe + 20)[0]
    base = struct.unpack_from("<I", data, opt + 28)[0]
    sa, fa = struct.unpack_from("<II", data, opt + 32)
    size_off = opt + 56
    sections = []
    for i in range(count):
        off = table + i * 40
        sections.append((bytes(data[off:off + 8]), *struct.unpack_from("<IIII", data, off + 8), off))
    return pe, count, table, base, sa, fa, size_off, sections


def _off(data, va, size=1):
    *_, base, _sa, _fa, _size, sections = _layout(data)
    rva = va - base
    for _name, vs, vaddr, rs, raw, _header in sections:
        if vaddr <= rva and rva + size <= vaddr + rs:
            return raw + rva - vaddr
    raise ValueError("unmapped address 0x%08X" % va)


def _resolver(base):
    x = X86(base)
    x.emit(b"\x9c\x60\x89\xc3\xc7\x44\x24\x1c\0\0\0\0\x85\xdb")
    x.branch(b"\x0f\x8e", "done")
    x.emit(b"\x8b\x35" + struct.pack("<I", 0xB0E840) + b"\x8b\x3d" + struct.pack("<I", 0xB0E844))
    x.emit(b"\x85\xf6")
    x.branch(b"\x0f\x84", "done")
    x.emit(b"\x85\xff")
    x.branch(b"\x0f\x8e", "done")
    x.label("loop")
    x.emit(b"\x39\x1e")
    x.branch(b"\x0f\x85", "next")
    x.emit(b"\x8b\x6e\x04\x85\xed")
    x.branch(b"\x0f\x84", "done")
    x.emit(b"\x39\x5d\x10")
    x.branch(b"\x0f\x85", "done")
    x.emit(b"\x8b\x45\x00\x89\xe9\xff\x50\x2c")
    for kind in (1, 2, 6, 15):
        x.emit(b"\x83\xf8" + bytes((kind,)))
        x.branch(b"\x0f\x84", "found")
    x.branch(b"\xe9", "done")
    x.label("next")
    x.emit(b"\x83\xc6\x08\x4f")
    x.branch(b"\x0f\x85", "loop")
    x.branch(b"\xe9", "done")
    x.label("found")
    x.emit(b"\x80\xbd\x90\x00\x00\x00\x00")
    x.branch(b"\x0f\x84", "done")
    x.emit(b"\x83\x7d\x6c\x00")
    x.branch(b"\x0f\x8e", "done")
    x.emit(b"\x89\x6c\x24\x1c")
    x.label("done")
    x.emit(b"\x61\x9d\xc3")
    return x.finish()[0]


def _bridge(base, kind, resolver_va, legacy=False):
    x = X86(base)
    if kind == "impact":
        x.call(0x421EA0)
        x.emit(b"\x9c\x60\x85\xc0")
        x.branch(b"\x0f\x84", "done")
        x.emit(b"\x8b\x96\xb0\x00\x00\x00\x85\xd2")
        x.branch(b"\x0f\x84", "done")
        x.emit(b"\x8b\x8a\x1c\x02\x00\x00\x85\xc9")
        x.branch(b"\x0f\x84", "no_house")
        x.emit(b"\x8b\x49\x30")
        x.branch(b"\xe9", "house")
        x.label("no_house")
        x.emit(b"\x83\xc9\xff")
        x.label("house")
        x.emit(b"\x8b\x52\x10\x85\xd2")
        x.branch(b"\x0f\x8e", "done")
        x.emit(b"\x89\x90\xd0\x00\x00\x00\x89\x88\x24\x01\x00\x00")
        x.label("done")
        x.emit(b"\x61\x9d")
        x.jump(0x469C98)
    elif kind == "trailer":
        x.call(0x421EA0)
        x.emit(b"\x9c\x60\x85\xc0")
        x.branch(b"\x0f\x84", "done")
        x.emit(b"\x8b\x96\xd0\x00\x00\x00\x85\xd2")
        x.branch(b"\x0f\x8e", "done")
        x.emit(b"\x89\x90\xd0\x00\x00\x00\x8b\x8e\x24\x01\x00\x00\x89\x88\x24\x01\x00\x00")
        x.label("done")
        x.emit(b"\x61\x9d")
        x.jump(0x424322)
    elif kind == "damage":
        x.emit(b"\x9c\x60\x8b\x86\xd0\x00\x00\x00\x85\xc0")
        x.branch(b"\x0f\x8e", "original")
        # SourceObject is a pointer, while Anim+D0 is only a persisted ID.
        # Do not pass the integer ID as a native object address.
        if legacy:
            x.emit(b"\x89\x44\x24\x28")
        x.call(resolver_va)
        x.emit(b"\x89\x44\x24" + (b'\x28' if legacy else b'\x24'))
        x.emit((b"\x8b\x86" if legacy else b"\x8b\x8e") + b"\x24\x01\x00\x00")
        x.emit(b"\x8b\x15" + struct.pack("<I", 0xA8022C) + b"\x85\xd2")
        x.branch(b"\x0f\x84", "original")
        x.emit(b"\x3b\x0d" + struct.pack("<I", 0xA80238))
        x.branch(b"\x0f\x83", "original")
        x.emit(b"\x8b\x04\x8a\x85\xc0")
        x.branch(b"\x0f\x84", "original")
        x.emit(b"\x89\x44\x24" + (b'\x34' if legacy else b'\x30'))
        if legacy:
            x.emit(b'\x61\x9d')
            x.jump(0x489280)
        x.label("original")
        x.emit(b"\x61\x9d")
        if legacy:
            x.jump(0x489280)
        else:
            x.call(0x489280)
            x.jump(0x42464c)
    elif kind == "crc":
        x.call(0x4A1D50)
        x.emit(b"\x9c\x60\x83\xbe\xd0\x00\x00\x00\x00")
        x.branch(b"\x0f\x8e", "done")
        x.emit(b"\xff\xb6\x24\x01\x00\x00\x89\xf9")
        x.call(0x4A1D50)
        x.label("done")
        x.emit(b"\x61\x9d")
        x.jump(0x425448)
    return x.finish()[0]


def _payload(base, legacy=False):
    code = bytearray(_resolver(base))
    entries = {}
    for site, kind in zip(HOOKS, ('impact', 'trailer', 'damage', 'crc')):
        entries[site] = base + len(code)
        code.extend(_bridge(entries[site], kind, base, legacy))
    return bytes(code), entries


def _verify(data, enabled=True, legacy=False):
    pe, _, _, base, _, _, _, sections = _layout(data)
    if base != IMAGE_BASE or struct.unpack_from('<I', data, pe+8)[0] != TIMESTAMP:
        return False
    for name, vs, rva, rs, raw, _ in sections:
        if name != SECTION_NAME:
            continue
        code, entries = _payload(base+rva, legacy)
        if vs != len(code) or rs < vs or raw+rs > len(data) or data[raw:raw+vs] != code:
            return False
        for site, original in HOOKS.items():
            expected = b'\xe9' + struct.pack('<i', entries[site]-site-5) if enabled else original
            off = _off(data, site, len(expected))
            if data[off:off+len(expected)] != expected:
                return False
        return True
    return False


def is_applied(path, strict=False, include_legacy=False):
    try:
        with open(path, "rb") as stream:
            data = bytearray(stream.read())
        return _verify(data) or (include_legacy and _verify(data, legacy=True))
    except OSError:
        if strict: raise
        return False
    except (ValueError, struct.error):
        return False


def apply(path):
    result = {"success": False, "message": "", "patches_applied": 0}
    try:
        with open(path, "rb") as stream:
            data = bytearray(stream.read())
        pe, count, table, base, sa, fa, size_off, sections = _layout(data)
        if base != IMAGE_BASE or struct.unpack_from("<I", data, pe + 8)[0] != TIMESTAMP:
            raise ValueError("仅支持已验证的 NPSE 359 镜像")
        if is_applied(path):
            return {"success": True, "message": "动画归属补丁已存在", "patches_applied": 0}
        section = next((s for s in sections if s[0] == SECTION_NAME), None)
        if section:
            if not any(_verify(data, enabled, legacy) for enabled, legacy in ((False,False),(True,True),(False,True))):
                raise ValueError('旧版动画兼容补丁节损坏或入口冲突')
            _, _, new_rva, raw_size, raw, header = section
            stub, entries = _payload(base+new_rva)
            if len(stub) > raw_size: raise ValueError('动画兼容补丁节空间不足')
            struct.pack_into('<I', data, header+8, len(stub))
            data[raw:raw+raw_size] = stub.ljust(raw_size, b'\0')
        else:
            for va, expected in HOOKS.items():
                off = _off(data, va, len(expected))
                if bytes(data[off:off + len(expected)]) != expected:
                    raise ValueError("动画入口签名不匹配: 0x%08X" % va)
            new_rva = ((max(v + max(s, r) for _, s, v, r, _, _ in sections) + sa - 1) // sa) * sa
            raw = ((len(data) + fa - 1) // fa) * fa
            stub, entries = _payload(base+new_rva)
            raw_size = ((len(stub) + fa - 1) // fa) * fa
            header = table + count * 40
            if header + 40 > min(s[4] for s in sections if s[3]):
                raise ValueError("PE 节表没有空间")
            data.extend(b'\0' * (raw-len(data)) + stub.ljust(raw_size, b'\0'))
            struct.pack_into("<8sIIIIIIHHI", data, header, SECTION_NAME, len(stub), new_rva, raw_size, raw, 0, 0, 0, 0, SECTION_CHARACTERISTICS)
            struct.pack_into("<H", data, pe + 6, count + 1)
            struct.pack_into("<I", data, size_off, ((new_rva + len(stub) + sa - 1) // sa) * sa)
        for va, entry in entries.items():
            off = _off(data, va, 5)
            data[off:off + 5] = b"\xE9" + struct.pack("<i", entry - (va + 5))
        struct.pack_into("<I", data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, is_applied)
        return {"success": True, "message": "已写入动画归属补丁", "patches_applied": 1}
    except Exception as exc:
        result['retryable'] = transient_error(exc)
        result["message"] = "动画归属补丁失败: %s" % exc
        return result


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        legacy = not _verify(data)
        if legacy and not _verify(data, legacy=True):
            raise ValueError('动画兼容补丁缺失或损坏')
        for site, original in HOOKS.items():
            off = _off(data, site, len(original))
            data[off:off+len(original)] = original
        checksum = _layout(data)[0]+24+64
        struct.pack_into('<I', data, checksum, pe_checksum(data, checksum))
        replace_verified(path, data, lambda p, strict=False: _verify(Path(p).read_bytes(), False, legacy))
        return dict(success=True, message='旧版动画兼容补丁已关闭')
    except Exception as exc:
        return dict(success=False, message=str(exc), retryable=transient_error(exc))
