"""Keep EBolt ownership symmetric for living OpenTopped passengers (NPSE 359)."""
import struct
from pathlib import Path

from .fix_rng import _layout, _va_offset
from .ini_auto_loading_payload import pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'tesla_transport'
SITE = 0x4C2BFA
ORIGINAL = bytes.fromhex('750a')
PATCHED = bytes.fromhex('9090')
# SetOwner retains the Unit type / IsAlive checks. Only InLimbo ceases to
# reject a living passenger: creation already writes Unit.ElectricBolt.
CONTEXT_SIGNATURES = {
    0x4C2BD0: bytes.fromhex('568b742408578bf985f6742a8b068bceff502c83f801751e8a869000000084c074148a868100000084c0'),
    0x4C2BFC: bytes.fromhex('8b4c2410897720894f245f5ec20800'),
    0x6FD5F2: bytes.fromhex('8b86dc06000085c0750f53568bcf89bedc060000e8c555dcff'),
    0x4C2C10: bytes.fromhex('8b412033d23bc274098990dc060000895120c3'),
    0x4C299F: bytes.fromhex('8b482083c02085c97410c781dc06000000000000c70000000000'),
}


def _state(data):
    layout = _layout(data)
    if layout[4] != 0x400000 or struct.unpack_from('<I', data, layout[0] + 8)[0] != 0x3BDF544E:
        raise ValueError('不支持的磁暴载员补丁镜像')
    for address, expected in CONTEXT_SIGNATURES.items():
        offset = _va_offset(data, address)
        if data[offset:offset + len(expected)] != expected:
            raise ValueError('磁暴电弧上下文不匹配: %08X' % address)
    offset = _va_offset(data, SITE)
    value = bytes(data[offset:offset + 2])
    if value not in (ORIGINAL, PATCHED):
        raise ValueError('磁暴载员补丁入口冲突')
    return value == PATCHED


def is_applied(path, strict=False):
    try:
        return _state(Path(path).read_bytes())
    except OSError:
        if strict:
            raise
        return False
    except (ValueError, IndexError, struct.error):
        return False


def _set(path, enabled):
    try:
        data = bytearray(Path(path).read_bytes())
        if _state(data) == enabled:
            return dict(success=True, patches_applied=0, message='磁暴载员补丁状态无需改变')
        offset = _va_offset(data, SITE)
        data[offset:offset + 2] = PATCHED if enabled else ORIGINAL
        checksum = _layout(data)[0] + 24 + 64
        struct.pack_into('<I', data, checksum, pe_checksum(data, checksum))
        replace_verified(path, data, lambda p, strict=False: _state(Path(p).read_bytes()) == enabled)
        return dict(success=True, patches_applied=1, message='磁暴载员修复已' + ('启用' if enabled else '关闭'))
    except Exception as exc:
        return dict(success=False, patches_applied=0, message=str(exc), retryable=transient_error(exc))


def apply(path):
    return _set(path, True)


def remove(path):
    return _set(path, False)
