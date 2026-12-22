"""Allow per-container range bonuses and passenger opt-outs for firing bonuses."""
import struct
from pathlib import Path

from . import container_weapon_bonus_payload as payload
from .fix_rng import _align, _layout, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'container_weapon_bonus'
SECTION_NAME = b'.cwbons'
MARKER = b'WAW_CONTAINER_WEAPON_BONUS_V1\0'
IMAGE_BASE = 0x400000
HOOKS = {
    0x6F72BD: ('bunker', bytes.fromhex('8b 88 54 0f 00 00')),
    0x6F72D8: ('open_topped', bytes.fromhex('8b 82 5c 0f 00 00')),
    0x6FD1CD: ('bunker_rof', bytes.fromhex('d9 81 50 0f 00 00')),
    0x6FD1E4: ('bunker_rof_divisor', bytes.fromhex('d8 b1 50 0f 00 00')),
    0x6FE42A: ('bunker_damage', bytes.fromhex('d8 88 4c 0f 00 00')),
    0x6FE44F: ('open_topped_damage', bytes.fromhex('d8 89 58 0f 00 00')),
}
CONTEXT = {
    0x6F72B8: bytes.fromhex('a1 e0 71 88 00 8b 88 54 0f 00 00 c1 e1 08'),
    0x6F72D2: bytes.fromhex('8b 15 e0 71 88 00 8b 82 5c 0f 00 00 c1 e0 08'),
    0x6FD1C7: bytes.fromhex('8b 0d e0 71 88 00 d9 81 50 0f 00 00 d8 1d 48 17 7e 00'),
    0x6FD1E0: bytes.fromhex('db 44 24 18 d8 b1 50 0f 00 00 e8 11 8d 0c 00'),
    # Keep signatures outside the instructions replaced by the hooks.  The
    # previous signatures overlapped both hook sites, so post-write
    # verification could never succeed even when the original bytes matched.
    0x6FE425: bytes.fromhex('a1 e0 71 88 00'),
    0x6FE449: bytes.fromhex('8b 0d e0 71 88 00'),
}


def _build(base):
    image = bytearray(payload.IMAGE)
    for offset in payload.META['relocs']:
        value = struct.unpack_from('<I', image, offset)[0]
        struct.pack_into('<I', image, offset,
                         (value + base - payload.META['image_base']) & 0xffffffff)
    x = X86(base)
    x.emit(image)
    entries = {}
    for name, site, helper, instructions, continuation in (
        ('bunker', 0x6F72BD, 'bunker_range',
         bytes.fromhex('56 50'), 0x6F72C3),
        ('open_topped', 0x6F72D8, 'open_topped_range',
         bytes.fromhex('56 52'), 0x6F72DE),
        ('bunker_rof', 0x6FD1CD, 'bunker_rof',
         bytes.fromhex('56'), 0x6FD1D3),
    ):
        entries[name] = base + len(x.code)
        x.emit(instructions)
        x.call(base + payload.META['exports'][helper])
        x.emit(bytes.fromhex('83 c4 04' if name == 'bunker_rof' else '83 c4 08'))
        if name == 'bunker':
            x.emit(bytes.fromhex('8b c8'))  # result is ECX, as native read was
        x.jump(continuation)
    entries['bunker_rof_divisor'] = base + len(x.code)
    x.emit(bytes.fromhex('83 ec 0c db 3c 24 56'))  # save pending x87 value as 80-bit
    x.call(base + payload.META['exports']['bunker_rof'])
    x.emit(bytes.fromhex('83 c4 04 db 2c 24 de f1 83 c4 0c'))
    x.jump(0x6FD1EA)
    for name, site, helper, continuation in (
        ('bunker_damage', 0x6FE42A, 'bunker_damage', 0x6FE430),
        ('open_topped_damage', 0x6FE44F, 'open_topped_damage', 0x6FE455),
    ):
        entries[name] = base + len(x.code)
        # Preserve the pending integer damage as an 80-bit value while the C
        # helper resolves the optional multiplier. Multiply and pop back to a
        # single x87 value, matching the original FMUL's stack effect.
        x.emit(bytes.fromhex('83 ec 0c db 3c 24 56'))
        x.call(base + payload.META['exports'][helper])
        x.emit(bytes.fromhex('83 c4 04 db 2c 24 de c9 83 c4 0c'))
        x.jump(continuation)
    x.emit(MARKER)
    return x.finish()[0], entries


def _jump(site, target, original):
    return b'\xe9' + struct.pack('<i', target - site - 5) + b'\x90' * (len(original) - 5)


def _section(data):
    layout = _layout(data)
    if layout[4] != IMAGE_BASE or struct.unpack_from('<I', data, layout[0] + 8)[0] != 0x3BDF544E:
        raise ValueError('不支持的 NPSE 2.0 #359 镜像')
    section = next((item for item in layout[6] if item[0] == SECTION_NAME), None)
    return layout, section


def _verify(data, enabled=True):
    layout, section = _section(data)
    for start, signature in CONTEXT.items():
        offset = _va_offset(data, start)
        # Context blocks can straddle a patched instruction.  Validate their
        # remaining bytes here and validate each full hook independently below.
        actual = bytes(data[offset:offset + len(signature)])
        for index, value in enumerate(signature):
            va = start + index
            if any(site <= va < site + len(original)
                   for site, (_, original) in HOOKS.items()):
                continue
            if actual[index] != value:
                raise ValueError('载员/碉堡射程 Hook 上下文不匹配')
    if not section:
        return False
    _, size, rva, raw_size, raw, _ = section
    blob, entries = _build(layout[4] + rva)
    if size != len(blob) or raw_size < len(blob) or bytes(data[raw:raw + len(blob)]) != blob:
        return False
    for site, (name, original) in HOOKS.items():
        wanted = _jump(site, entries[name], original) if enabled else original
        off = _va_offset(data, site)
        if bytes(data[off:off + len(original)]) != wanted:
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
            return {'success': True, 'patches_applied': 0, 'message': '载员/碉堡单位级射程补丁已安装'}
        layout, section = _section(data)
        if section and not _verify(data, False):
            raise ValueError('载员/碉堡单位级射程补丁区损坏或冲突')
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data, site)
            if bytes(data[off:off + len(original)]) != original:
                raise ValueError('载员/碉堡射程 Hook 字节不匹配 at %08X' % site)
        pe, count, table, (section_align, file_align), base, sizeoff, sections = layout
        if section:
            rva, raw_size, raw = section[2], section[3], section[4]
            blob, entries = _build(base + rva)
            if len(blob) > raw_size:
                raise ValueError('载员/碉堡射程补丁区空间不足')
            data[raw:raw + raw_size] = blob + bytes(raw_size - len(blob))
        else:
            if len(data) != max(item[4] + item[3] for item in sections if item[3]):
                raise ValueError('拒绝修改带 overlay 的镜像')
            rva = _align(max(item[2] + max(item[1], item[3]) for item in sections), section_align)
            raw = _align(len(data), file_align)
            blob, entries = _build(base + rva)
            raw_size = _align(len(blob), file_align)
            header = table + count * 40
            if header + 40 > min(item[4] for item in sections if item[3]):
                raise ValueError('PE 节表空间不足')
            data.extend(bytes(raw - len(data)) + blob + bytes(raw_size - len(blob)))
            struct.pack_into('<8sIIIIIIHHI', data, header, SECTION_NAME, len(blob), rva,
                             raw_size, raw, 0, 0, 0, 0, 0xE0000020)
            struct.pack_into('<H', data, pe + 6, count + 1)
            struct.pack_into('<I', data, sizeoff, _align(rva + len(blob), section_align))
        for site, (name, original) in HOOKS.items():
            off = _va_offset(data, site)
            data[off:off + len(original)] = _jump(site, entries[name], original)
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, is_applied)
        return {'success': True, 'patches_applied': len(HOOKS), 'message': '已安装载员/碉堡单位级射程补丁'}
    except Exception as exc:
        return {'success': False, 'patches_applied': 0, 'message': str(exc),
                'retryable': transient_error(exc)}


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data):
            raise ValueError('载员/碉堡单位级射程补丁缺失或损坏')
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data, site)
            data[off:off + len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, lambda p, strict=False: _verify(Path(p).read_bytes(), False))
        return {'success': True, 'message': '已关闭载员/碉堡单位级射程补丁'}
    except Exception as exc:
        return {'success': False, 'message': str(exc), 'retryable': transient_error(exc)}
