from .patch_io import transient_error
"""Verified animation attribution repair for the NPSE 359 executable.

This patch records the firing unit id in Anim+0xD0 and its House array index
in Anim+0x124.  Anim+0x180 remains native animation ownership.  The patch is
deliberately limited to the verified impact/trailer/CRC/damage paths.
"""
import os
import struct
import tempfile

from .ini_auto_loading_payload import X86, pe_checksum

NAME = "animation_repair"
IMAGE_BASE = 0x400000
TIMESTAMP = 0x3BDF544E
SECTION_NAME = b".animfix\0"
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


def _bridge(base, kind, resolver_va=None):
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
        x.emit(b"\x89\x44\x24\x28")
        if resolver_va is not None:
            x.call(resolver_va)
            x.emit(b"\x89\x44\x24\x28")
        x.emit(b"\x8b\x86\x24\x01\x00\x00")
        x.emit(b"\x8b\x15" + struct.pack("<I", 0xA8022C) + b"\x85\xd2")
        x.branch(b"\x0f\x84", "original")
        x.emit(b"\x3b\x0d" + struct.pack("<I", 0xA80238))
        x.branch(b"\x0f\x83", "original")
        x.emit(b"\x8b\x04\x8a\x85\xc0")
        x.branch(b"\x0f\x84", "original")
        x.emit(b"\x89\x44\x24\x34\x61\x9d")
        x.jump(0x489280)
        x.label("original")
        x.emit(b"\x61\x9d")
        x.jump(0x489280)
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


def is_applied(path, strict=False):
    try:
        with open(path, "rb") as stream:
            data = bytearray(stream.read())
        _pe, _n, _table, base, _sa, _fa, _size, sections = _layout(data)
        if base != IMAGE_BASE or struct.unpack_from("<I", data, _pe + 8)[0] != TIMESTAMP:
            return False
        return any(name.rstrip(b"\0") == SECTION_NAME.rstrip(b"\0") for name, *_ in sections)
    except OSError:
        if strict: raise
        return False
    except (ValueError, struct.error):
        return False


def apply(path):
    result = {"success": False, "message": "", "patches_applied": 0}
    tmp = None
    try:
        with open(path, "rb") as stream:
            data = bytearray(stream.read())
        pe, count, table, base, sa, fa, size_off, sections = _layout(data)
        if base != IMAGE_BASE or struct.unpack_from("<I", data, pe + 8)[0] != TIMESTAMP:
            raise ValueError("仅支持已验证的 NPSE 359 镜像")
        if is_applied(path):
            return {"success": True, "message": "动画归属补丁已存在", "patches_applied": 0}
        for va, expected in HOOKS.items():
            off = _off(data, va, len(expected))
            if bytes(data[off:off + len(expected)]) != expected:
                raise ValueError("动画入口签名不匹配: 0x%08X" % va)
        new_rva = ((max(v + max(s, r) for _, s, v, r, _, _ in sections) + sa - 1) // sa) * sa
        raw = ((len(data) + fa - 1) // fa) * fa
        stub = b"".join(_bridge(IMAGE_BASE + new_rva + len(b""), k) for k in ())
        blobs = {}
        resolver_blob = _resolver(IMAGE_BASE + new_rva)
        resolver_va = IMAGE_BASE + new_rva
        stub = resolver_blob
        cursor = len(resolver_blob)
        for kind in ("impact", "trailer", "damage", "crc"):
            blob = _bridge(IMAGE_BASE + new_rva + cursor, kind, resolver_va)
            blobs[kind] = IMAGE_BASE + new_rva + cursor
            cursor += len(blob)
            stub += blob
        raw_size = ((len(stub) + fa - 1) // fa) * fa
        data.extend(b"\0" * (raw - len(data)))
        data.extend(stub + b"\0" * (raw_size - len(stub)))
        header = table + count * 40
        if header + 40 > min(s[4] for s in sections):
            raise ValueError("PE 节表没有空间")
        struct.pack_into("<8sIIIIIIHHI", data, header, SECTION_NAME, len(stub), new_rva, raw_size, raw, 0, 0, 0, 0, SECTION_CHARACTERISTICS)
        struct.pack_into("<H", data, pe + 6, count + 1)
        struct.pack_into("<I", data, size_off, ((new_rva + len(stub) + sa - 1) // sa) * sa)
        for va, kind in ((0x469C93, "impact"), (0x42431D, "trailer"), (0x424647, "damage"), (0x425443, "crc")):
            off = _off(data, va, 5)
            data[off:off + 5] = b"\xE9" + struct.pack("<i", blobs[kind] - (va + 5))
        struct.pack_into("<I", data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        fd, tmp = tempfile.mkstemp(prefix=".animfix-", suffix=".tmp", dir=os.path.dirname(os.path.abspath(path)))
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.replace(tmp, path)
        return {"success": True, "message": "已写入动画归属补丁", "patches_applied": 1}
    except Exception as exc:
        result['retryable'] = transient_error(exc)
        if tmp and os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
        result["message"] = "动画归属补丁失败: %s" % exc
        return result
