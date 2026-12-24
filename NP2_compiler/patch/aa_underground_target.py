"""Prevent anti-air-only weapons from firing at underground targets."""
import struct
from pathlib import Path

from .fix_rng import _align, _layout, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = "aa_underground_target"
SECTION_NAME = b".aaund"
SITE = 0x6FC339
CONTINUE = 0x6FC33F
FIRE_ERROR_CANT = 0x6FCD29
ORIGINAL = bytes.fromhex("8a 87 4f 01 00 00")
CONTEXT_BEFORE = bytes.fromhex("8b 38 85 ff 89 7c 24 10 0f 84 f0 09 00 00")
CONTEXT_AFTER = bytes.fromhex("84 c0 74 13 8b 8e 1c 02 00 00")
IMAGE_BASE = 0x400000
IMAGE_TIMESTAMP = 0x3BDF544E


def build_payload(base):
    """Return a trampoline using the verified #359 GetFireError context.

    At SITE, EDI is the selected WeaponTypeClass and EBP is the target.
    BulletTypeClass::AA is at Projectile+0xA8 and InWhichLayer is vtable+0x74.
    """
    x = X86(base)
    x.emit(bytes.fromhex("9c 60"))  # preserve flags and all general registers
    x.emit(bytes.fromhex("8b 87 a0 00 00 00"))  # projectile = weapon->Projectile
    x.emit(bytes.fromhex("85 c0"))
    x.branch(bytes.fromhex("0f 84"), "allow")
    x.emit(bytes.fromhex("80 b8 a8 00 00 00 00"))  # projectile->AA
    x.branch(bytes.fromhex("0f 84"), "allow")
    x.emit(bytes.fromhex("f7 45 14 01 00 00 00"))  # target AbstractFlags::Techno
    x.branch(bytes.fromhex("0f 84"), "allow")
    x.emit(bytes.fromhex("8b 45 00 8b cd ff 50 74"))  # target->InWhichLayer()
    x.emit(bytes.fromhex("85 c0"))
    x.branch(bytes.fromhex("0f 84"), "deny")  # Layer::Underground == 0
    x.label("allow")
    x.emit(bytes.fromhex("61 9d"))
    x.emit(ORIGINAL)
    x.jump(CONTINUE)
    x.label("deny")
    x.emit(bytes.fromhex("61 9d"))
    x.jump(FIRE_ERROR_CANT)
    x.emit(b"WAW_AA_UNDERGROUND_TARGET_V1\0")
    return x.finish()[0]


def _section(data):
    pe, _, _, _, image_base, _, sections = _layout(data)
    if image_base != IMAGE_BASE or struct.unpack_from("<I", data, pe + 8)[0] != IMAGE_TIMESTAMP:
        raise ValueError("不支持的 NPSE 2.0 #359 游戏镜像")
    return next((item for item in sections if item[0] == SECTION_NAME), None)


def _hook(base):
    blob = build_payload(base)
    return b"\xe9" + struct.pack("<i", base - SITE - 5) + b"\x90"


def _verify(data, enabled=True):
    section = _section(data)
    if not section:
        return False
    _, virtual_size, rva, raw_size, raw_offset, _ = section
    base = IMAGE_BASE + rva
    blob = build_payload(base)
    if (virtual_size != len(blob) or raw_size < len(blob)
            or bytes(data[raw_offset:raw_offset + len(blob)]) != blob):
        return False
    off = _va_offset(data, SITE)
    expected = _hook(base) if enabled else ORIGINAL
    before = _va_offset(data, SITE - len(CONTEXT_BEFORE))
    return (bytes(data[before:before + len(CONTEXT_BEFORE)]) == CONTEXT_BEFORE
            and bytes(data[off:off + len(ORIGINAL)]) == expected
            and bytes(data[off + len(ORIGINAL):off + len(ORIGINAL) + len(CONTEXT_AFTER)]) == CONTEXT_AFTER)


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
            return {"success": True, "patches_applied": 0, "message": "防空武器地下目标修复已安装"}
        section = _section(data)
        off = _va_offset(data, SITE)
        before = _va_offset(data, SITE - len(CONTEXT_BEFORE))
        if bytes(data[before:before + len(CONTEXT_BEFORE)]) != CONTEXT_BEFORE:
            raise ValueError("防空武器地下目标 Hook 前置上下文不匹配")
        if bytes(data[off:off + len(ORIGINAL)]) != ORIGINAL:
            raise ValueError("防空武器地下目标 Hook 签名不匹配")
        if bytes(data[off + len(ORIGINAL):off + len(ORIGINAL) + len(CONTEXT_AFTER)]) != CONTEXT_AFTER:
            raise ValueError("防空武器地下目标 Hook 上下文不匹配")

        pe, count, table, (section_align, file_align), image_base, sizeoff, sections = _layout(data)
        if section:
            _, old_size, rva, raw_size, raw_offset, _ = section
            blob = build_payload(image_base + rva)
            if old_size != len(blob) or raw_size < len(blob):
                raise ValueError("防空武器地下目标补丁区损坏")
            if bytes(data[raw_offset:raw_offset + len(blob)]) != blob:
                raise ValueError("防空武器地下目标补丁区与其他补丁冲突")
        else:
            if len(data) != max(item[4] + item[3] for item in sections if item[3]):
                raise ValueError("拒绝修改带 overlay 的 gamemd.exe")
            rva = _align(max(item[2] + max(item[1], item[3]) for item in sections), section_align)
            raw_offset = _align(len(data), file_align)
            blob = build_payload(image_base + rva)
            raw_size = _align(len(blob), file_align)
            header = table + count * 40
            if header + 40 > min(item[4] for item in sections if item[3]):
                raise ValueError("PE 节表没有足够空间添加防空武器地下目标补丁")
            data.extend(bytes(raw_offset - len(data)) + blob + bytes(raw_size - len(blob)))
            struct.pack_into("<8sIIIIIIHHI", data, header, SECTION_NAME, len(blob), rva,
                             raw_size, raw_offset, 0, 0, 0, 0, 0x60000020)
            struct.pack_into("<H", data, pe + 6, count + 1)
            struct.pack_into("<I", data, sizeoff, _align(rva + len(blob), section_align))
        off = _va_offset(data, SITE)
        data[off:off + len(ORIGINAL)] = _hook(image_base + rva)
        struct.pack_into("<I", data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, is_applied)
        return {"success": True, "patches_applied": 1, "message": "已安装防空武器地下目标修复"}
    except Exception as exc:
        return {"success": False, "patches_applied": 0, "message": str(exc),
                "retryable": transient_error(exc)}


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data):
            raise ValueError("防空武器地下目标补丁缺失或损坏，拒绝撤销")
        off = _va_offset(data, SITE)
        data[off:off + len(ORIGINAL)] = ORIGINAL
        pe = _layout(data)[0]
        struct.pack_into("<I", data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, lambda candidate, strict=False: _verify(Path(candidate).read_bytes(), False))
        return {"success": True, "message": "防空武器地下目标修复已关闭"}
    except Exception as exc:
        return {"success": False, "message": str(exc), "retryable": transient_error(exc)}
