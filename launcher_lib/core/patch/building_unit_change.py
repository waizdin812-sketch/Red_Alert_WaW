"""Convert matching player infantry and ground units when a building is added."""
import struct
from pathlib import Path

from . import building_unit_change_payload as payload
from .fix_rng import _align, _layout, _va_offset
from .ini_auto_loading_payload import pe_checksum
from .patch_io import replace_verified, transient_error

NAME = "building_unit_change"
SECTION_NAME = b".bldchg"
IMAGE_BASE = 0x400000
HOOKS = {
    0x6F6D8F: bytes.fromhex("e8ecbce0ff"),
    0x4F7870: bytes.fromhex("83ec3c8a442444"),
}


def _image(base):
    image = bytearray(payload.IMAGE)
    delta = base - payload.META["image_base"]
    for offset in payload.META["relocs"]:
        value = struct.unpack_from("<I", image, offset)[0]
        struct.pack_into("<I", image, offset, (value + delta) & 0xFFFFFFFF)
    for offset in payload.META.get("absolute_calls", ()):
        value = struct.unpack_from("<I", image, offset)[0]
        struct.pack_into("<I", image, offset,
                         (value - delta) & 0xFFFFFFFF)
    return bytes(image)


def _target(site, base):
    name = "can_build_hook" if site == 0x4F7870 else "building_register_hook"
    return base + payload.META["exports"][name]


def _call(site, target):
    # Register is a returning fastcall wrapper. Only CanBuild replaces an
    # entry prologue and jumps back to the original function body.
    opcode = b"\xe9" if site == 0x4F7870 else b"\xe8"
    return (opcode + struct.pack("<i", target - site - 5)
            + b"\x90" * (len(HOOKS[site]) - 5))


def _section(data):
    layout = _layout(data)
    if layout[4] != IMAGE_BASE or struct.unpack_from("<I", data, layout[0] + 8)[0] != 0x3BDF544E:
        raise ValueError("不支持的 gamemd.exe 版本")
    return next((section for section in layout[6] if section[0] == SECTION_NAME), None)


def _verify(data, enabled=True):
    section = _section(data)
    if not section:
        return False
    _, virtual_size, virtual_address, raw_size, raw_offset, _ = section
    blob = _image(IMAGE_BASE + virtual_address) + b"WAW_BUILDING_UNIT_CHANGE_V1\0"
    if (virtual_size != len(blob) or raw_size < len(blob)
            or bytes(data[raw_offset:raw_offset + len(blob)]) != blob):
        return False
    for site, original in HOOKS.items():
        actual = bytes(data[_va_offset(data, site):_va_offset(data, site) + len(original)])
        expected = _call(site, _target(site, IMAGE_BASE + virtual_address)) if enabled else original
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
            return {"success": True, "patches_applied": 0,
                    "message": "建筑转换单位补丁已安装"}
        section = _section(data)
        if section and not _verify(data, False):
            raise ValueError("建筑转换单位补丁节损坏或 Hook 冲突")
        for site, original in HOOKS.items():
            offset = _va_offset(data, site)
            if bytes(data[offset:offset + len(original)]) != original:
                raise ValueError("建筑注册 Hook 签名不匹配: %08X" % site)
        pe, count, table, (section_alignment, file_alignment), base, size_offset, sections = _layout(data)
        if section:
            virtual_address = section[2]
            raw_offset = section[4]
            raw_size = section[3]
            blob = _image(base + virtual_address) + b"WAW_BUILDING_UNIT_CHANGE_V1\0"
            if len(blob) > raw_size:
                raise ValueError("建筑转换单位补丁节空间不足")
            data[raw_offset:raw_offset + raw_size] = blob + bytes(raw_size - len(blob))
        else:
            if len(data) != max(item[4] + item[3] for item in sections if item[3]):
                raise ValueError("拒绝修改带 overlay 的 gamemd.exe")
            virtual_address = _align(max(item[2] + max(item[1], item[3]) for item in sections), section_alignment)
            raw_offset = _align(len(data), file_alignment)
            blob = _image(base + virtual_address) + b"WAW_BUILDING_UNIT_CHANGE_V1\0"
            raw_size = _align(len(blob), file_alignment)
            header = table + count * 40
            if header + 40 > min(item[4] for item in sections if item[3]):
                raise ValueError("PE 节表没有足够空间添加建筑转换单位补丁")
            data.extend(bytes(raw_offset - len(data)) + blob + bytes(raw_size - len(blob)))
            struct.pack_into("<8sIIIIIIHHI", data, header, SECTION_NAME, len(blob),
                             virtual_address, raw_size, raw_offset, 0, 0, 0, 0, 0xE0000020)
            struct.pack_into("<H", data, pe + 6, count + 1)
            struct.pack_into("<I", data, size_offset,
                             _align(virtual_address + len(blob), section_alignment))
        destination = base + virtual_address
        for site in HOOKS:
            offset = _va_offset(data, site)
            data[offset:offset + len(HOOKS[site])] = _call(site, _target(site, destination))
        struct.pack_into("<I", data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, is_applied)
        return {"success": True, "patches_applied": len(HOOKS),
                "message": "已安装建筑转换单位补丁"}
    except Exception as exc:
        return {"success": False, "patches_applied": 0, "message": str(exc),
                "retryable": transient_error(exc)}


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data):
            raise ValueError("建筑转换单位补丁缺失或损坏，拒绝撤销")
        for site, original in HOOKS.items():
            offset = _va_offset(data, site)
            data[offset:offset + len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into("<I", data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, lambda candidate, strict=False: _verify(Path(candidate).read_bytes(), False))
        return {"success": True, "message": "建筑转换单位补丁已关闭"}
    except Exception as exc:
        return {"success": False, "message": str(exc),
                "retryable": transient_error(exc)}
