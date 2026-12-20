"""Make MoveSoundWhenIdle=no stop locomotor sound while a unit is idle."""
import struct
from pathlib import Path

from . import move_sound_when_idle_payload as payload
from .fix_rng import _align, _layout, _va_offset
from .ini_auto_loading_payload import pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'move_sound_when_idle'
SECTION_NAME = b'.msidle'
MARKER = b'WAW_MOVE_SOUND_WHEN_IDLE_V1\0'
IMAGE_BASE = 0x400000
SITE = 0x4DAA68
ORIGINAL = bytes.fromhex('38 9E 3C 05 00 00')
CONTEXT_BEFORE = bytes.fromhex('FF 92 84 00 00 00 38 98 92 06 00 00 0F 85 92 00 00 00')
CONTEXT_AFTER = bytes.fromhex('75 7E 8B 06 8B CE FF 90 84 00 00 00')


def _image(base):
    image = bytearray(payload.IMAGE)
    for offset in payload.META['relocs']:
        value = struct.unpack_from('<I', image, offset)[0]
        struct.pack_into('<I', image, offset,
                         (value + base - payload.META['image_base']) & 0xFFFFFFFF)
    return bytes(image) + MARKER


def _hook(base):
    target = base + payload.META['exports']['move_sound_hook']
    return b'\xe9' + struct.pack('<i', target - SITE - 5) + b'\x90'


def _section(data):
    layout = _layout(data)
    if layout[4] != IMAGE_BASE or struct.unpack_from('<I', data, layout[0] + 8)[0] != 0x3BDF544E:
        raise ValueError('不支持的 gamemd.exe 版本')
    return layout, next((item for item in layout[6] if item[0] == SECTION_NAME), None)


def _context(data):
    start = SITE - len(CONTEXT_BEFORE)
    off = _va_offset(data, start)
    if bytes(data[off:off + len(CONTEXT_BEFORE)]) != CONTEXT_BEFORE:
        raise ValueError('MoveSound hook 前置签名不匹配')
    off = _va_offset(data, SITE + len(ORIGINAL))
    if bytes(data[off:off + len(CONTEXT_AFTER)]) != CONTEXT_AFTER:
        raise ValueError('MoveSound hook 后置签名不匹配')


def _verify(data, enabled=True):
    layout, section = _section(data)
    _context(data)
    if section is None:
        return False
    _, size, rva, raw_size, raw, _ = section
    expected = _image(layout[4] + rva)
    if size != len(expected) or raw_size < len(expected) or bytes(data[raw:raw + len(expected)]) != expected:
        return False
    off = _va_offset(data, SITE)
    wanted = _hook(layout[4] + rva) if enabled else ORIGINAL
    return bytes(data[off:off + len(ORIGINAL)]) == wanted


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
            return {'success': True, 'patches_applied': 0, 'message': 'MoveSoundWhenIdle 补丁已安装'}
        layout, section = _section(data)
        _context(data)
        hook_off = _va_offset(data, SITE)
        if section:
            if not _verify(data, False):
                raise ValueError('MoveSoundWhenIdle 补丁节损坏或 Hook 冲突')
            rva, raw_size, raw = section[2], section[3], section[4]
            blob = _image(layout[4] + rva)
            if len(blob) > raw_size:
                raise ValueError('MoveSoundWhenIdle 补丁节空间不足')
            data[raw:raw + raw_size] = blob + bytes(raw_size - len(blob))
        else:
            if bytes(data[hook_off:hook_off + len(ORIGINAL)]) != ORIGINAL:
                raise ValueError('MoveSound hook 字节不匹配')
            pe, count, table, (section_align, file_align), base, sizeoff, sections = layout
            if len(data) != max(item[4] + item[3] for item in sections if item[3]):
                raise ValueError('拒绝修改带 overlay 的镜像')
            rva = _align(max(item[2] + max(item[1], item[3]) for item in sections), section_align)
            raw = _align(len(data), file_align)
            blob = _image(base + rva)
            raw_size = _align(len(blob), file_align)
            header = table + count * 40
            if header + 40 > min(item[4] for item in sections if item[3]):
                raise ValueError('PE 节表空间不足')
            data.extend(bytes(raw - len(data)) + blob + bytes(raw_size - len(blob)))
            struct.pack_into('<8sIIIIIIHHI', data, header, SECTION_NAME, len(blob), rva,
                             raw_size, raw, 0, 0, 0, 0, 0xE0000020)
            struct.pack_into('<H', data, pe + 6, count + 1)
            struct.pack_into('<I', data, sizeoff, _align(rva + len(blob), section_align))
        data[hook_off:hook_off + len(ORIGINAL)] = _hook(IMAGE_BASE + rva)
        pe = _layout(data)[0]
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, is_applied)
        return {'success': True, 'patches_applied': 1, 'message': 'MoveSoundWhenIdle 补丁已安装'}
    except Exception as exc:
        return {'success': False, 'patches_applied': 0, 'message': str(exc),
                'retryable': transient_error(exc)}


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data):
            raise ValueError('MoveSoundWhenIdle 补丁缺失或损坏')
        off = _va_offset(data, SITE)
        data[off:off + len(ORIGINAL)] = ORIGINAL
        pe = _layout(data)[0]
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, lambda candidate, strict=False:
                         _verify(Path(candidate).read_bytes(), False))
        return {'success': True, 'message': 'MoveSoundWhenIdle 补丁已关闭'}
    except Exception as exc:
        return {'success': False, 'message': str(exc), 'retryable': transient_error(exc)}
