"""Building supplied cameo overrides, checked against the live local base."""
import struct
from pathlib import Path

from . import cameo_change_payload as payload
from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'cameo_change'
SECTION_NAME = b'.camchg'
HOOKS = {
    # This path is reached when the one-star cameo is selected.
    0xC2C814: ('star', bytes.fromhex('8b861007000085c0')),
    # Ordinary cameo, including star fallback when the type has no star art.
    0xC2C81E: ('normal', bytes.fromhex('8b86f0060000')),
}
MARKER = b'WAW_CAMEO_CHANGE_V1\0'


def build_payload(base):
    image = bytearray(payload.IMAGE)
    delta = base - payload.META['image_base']
    for offset in payload.META['relocs']:
        struct.pack_into('<I', image, offset,
                         (struct.unpack_from('<I', image, offset)[0] + delta) & 0xffffffff)
    x = X86(base)
    x.emit(image)
    entries = {}
    helper = base + payload.META['exports']['find_cameo']
    for name, site, starred in (('star', 0xC2C814, 1), ('normal', 0xC2C81E, 0)):
        original = HOOKS[site][1]
        entries[name] = base + len(x.code)
        x.emit(bytes.fromhex('9c60 6a') + bytes([starred]) + bytes.fromhex('56'))
        x.call(helper)
        x.emit(bytes.fromhex('83c408 85c0'))
        x.branch(bytes.fromhex('0f84'), name + '_original')
        # pushad saved EAX at [ESP+28]. Return the loaded replacement.
        x.emit(bytes.fromhex('8944241c 619d'))
        x.jump(0xC2C824 if starred else site + len(original))
        x.label(name + '_original')
        x.emit(bytes.fromhex('619d'))
        x.emit(original)
        x.jump(site + len(original))
    x.emit(MARKER)
    return x.finish()[0], entries


def _jump(site, target, original):
    return b'\xe9' + struct.pack('<i', target - site - 5) + b'\x90' * (len(original) - 5)


def _verify(data, enabled=True):
    layout = _layout(data)
    if layout[4] != 0x400000 or struct.unpack_from('<I', data, layout[0] + 8)[0] != 0x3BDF544E:
        raise ValueError('不支持的游戏镜像')
    section = next((s for s in layout[6] if s[0] == SECTION_NAME), None)
    if not section:
        return False
    _, virtual_size, rva, raw_size, raw, _ = section
    blob, entries = build_payload(layout[4] + rva)
    if virtual_size != len(blob) or raw_size < len(blob) or bytes(data[raw:raw + len(blob)]) != blob:
        return False
    for site, (name, original) in HOOKS.items():
        expected = _jump(site, entries[name], original) if enabled else original
        offset = _va_offset(data, site)
        if bytes(data[offset:offset + len(original)]) != expected:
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
            return {'success': True, 'patches_applied': 0, 'message': '建筑替换 Cameo 补丁已安装'}
        pe, count, table, (section_align, file_align), base, sizeoff, sections = _layout(data)
        if base != 0x400000 or struct.unpack_from('<I', data, pe + 8)[0] != 0x3BDF544E:
            raise ValueError('不支持的游戏镜像')
        if any(s[0] == SECTION_NAME for s in sections):
            raise ValueError('建筑替换 Cameo 补丁节损坏')
        for site, (_, original) in HOOKS.items():
            if bytes(data[_va_offset(data, site):_va_offset(data, site) + len(original)]) != original:
                raise ValueError('Cameo 入口签名不匹配: %08X' % site)
        if len(data) != max(s[4] + s[3] for s in sections if s[3]):
            raise ValueError('拒绝带 overlay 的镜像')
        rva = _align(max(s[2] + max(s[1], s[3]) for s in sections), section_align)
        raw = _align(len(data), file_align)
        blob, entries = build_payload(base + rva)
        raw_size = _align(len(blob), file_align)
        header = table + count * 40
        if header + 40 > min(s[4] for s in sections if s[3]):
            raise ValueError('PE 节表没有可用空间')
        data.extend(bytes(raw - len(data)) + blob + bytes(raw_size - len(blob)))
        struct.pack_into('<8sIIIIIIHHI', data, header, SECTION_NAME, len(blob), rva,
                         raw_size, raw, 0, 0, 0, 0, 0xE0000020)
        struct.pack_into('<H', data, pe + 6, count + 1)
        struct.pack_into('<I', data, sizeoff, _align(rva + len(blob), section_align))
        for site, (name, original) in HOOKS.items():
            offset = _va_offset(data, site)
            data[offset:offset + len(original)] = _jump(site, entries[name], original)
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, is_applied)
        return {'success': True, 'patches_applied': len(HOOKS), 'message': '已安装建筑替换 Cameo 补丁'}
    except Exception as exc:
        return {'success': False, 'patches_applied': 0, 'message': str(exc),
                'retryable': transient_error(exc)}


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data):
            raise ValueError('建筑替换 Cameo 补丁缺失或损坏')
        for site, (_, original) in HOOKS.items():
            offset = _va_offset(data, site)
            data[offset:offset + len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, lambda p, strict=False: _verify(Path(p).read_bytes(), False))
        return {'success': True, 'message': '建筑替换 Cameo 补丁已关闭'}
    except Exception as exc:
        return {'success': False, 'message': str(exc), 'retryable': transient_error(exc)}
