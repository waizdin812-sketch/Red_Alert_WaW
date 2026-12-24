"""Eject an occupied tank bunker before it starts converting into its truck."""
import struct
from pathlib import Path

from .fix_rng import _align, _layout, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'bunker_undeploy_eject'
SECTION_NAME = b'.bunkout'
IMAGE_BASE = 0x400000
TIMESTAMP = 0x3BDF544E
SITE = 0x447113
CONTINUE = 0x447119
ORIGINAL = bytes.fromhex('8A 86 E9 06 00 00')
BEFORE = bytes.fromhex('56 8B F1')
AFTER = bytes.fromhex('84 C0 0F 84 A4 00 00 00')
UNLOAD_BUNKER = 0x4593A0
MARKER = b'WAW_BUNKER_UNDEPLOY_EJECT_V1\0'


def build_payload(base):
    x = X86(base)
    x.emit(bytes.fromhex('9C 60'))                    # preserve flags/registers
    x.emit(bytes.fromhex('8B 86 E4 02 00 00'))       # EAX = Building+Occupant
    x.emit(bytes.fromhex('85 C0'))
    x.branch(bytes.fromhex('0F 84'), 'resume')
    x.emit(bytes.fromhex('8B CE'))                    # ECX = Building
    x.call(UNLOAD_BUNKER)                             # use native ejection logic
    x.label('resume')
    x.emit(bytes.fromhex('61 9D'))
    x.emit(ORIGINAL)
    x.jump(CONTINUE)
    x.emit(MARKER)
    return x.finish()[0]


def _section(data):
    pe, _, _, _, image_base, _, sections = _layout(data)
    if image_base != IMAGE_BASE or struct.unpack_from('<I', data, pe + 8)[0] != TIMESTAMP:
        raise ValueError('不支持的 NPSE 2.0 #359 游戏镜像')
    return pe, sections, next((item for item in sections if item[0] == SECTION_NAME), None)


def _context(data, enabled=False):
    before = _va_offset(data, SITE - len(BEFORE))
    start = _va_offset(data, SITE)
    after = _va_offset(data, CONTINUE)
    if bytes(data[before:before + len(BEFORE)]) != BEFORE:
        raise ValueError('碉堡收起 Hook 前置签名不匹配')
    if not enabled and bytes(data[start:start + len(ORIGINAL)]) != ORIGINAL:
        raise ValueError('碉堡收起 Hook 签名不匹配')
    if bytes(data[after:after + len(AFTER)]) != AFTER:
        raise ValueError('碉堡收起 Hook 后置签名不匹配')


def _hook(base):
    return b'\xE9' + struct.pack('<i', base - SITE - 5) + b'\x90'


def _verify(data, enabled=True):
    pe, sections, section = _section(data)
    _context(data, enabled=enabled)
    if section is None:
        return False
    _, size, rva, raw_size, raw, _ = section
    blob = build_payload(IMAGE_BASE + rva)
    if size != len(blob) or raw_size < len(blob) or bytes(data[raw:raw + len(blob)]) != blob:
        return False
    off = _va_offset(data, SITE)
    return bytes(data[off:off + len(ORIGINAL)]) == (_hook(IMAGE_BASE + rva) if enabled else ORIGINAL)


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
            return {'success': True, 'patches_applied': 0, 'message': '坦克碉堡收起弹出乘员补丁已安装'}
        _context(data)
        pe, count, table, (section_align, file_align), image_base, sizeoff, sections = _layout(data)
        section = next((item for item in sections if item[0] == SECTION_NAME), None)
        if section:
            _, old_size, rva, raw_size, raw, _ = section
            blob = build_payload(image_base + rva)
            if old_size != len(blob) or raw_size < len(blob) or bytes(data[raw:raw + len(blob)]) != blob:
                raise ValueError('碉堡收起补丁区损坏或冲突')
        else:
            if len(data) != max(item[4] + item[3] for item in sections if item[3]):
                raise ValueError('拒绝修改带 overlay 的游戏镜像')
            rva = _align(max(item[2] + max(item[1], item[3]) for item in sections), section_align)
            raw = _align(len(data), file_align)
            blob = build_payload(image_base + rva)
            raw_size = _align(len(blob), file_align)
            header = table + count * 40
            if header + 40 > min(item[4] for item in sections if item[3]):
                raise ValueError('PE 节表没有足够空间添加碉堡收起补丁')
            data.extend(bytes(raw - len(data)) + blob + bytes(raw_size - len(blob)))
            struct.pack_into('<8sIIIIIIHHI', data, header, SECTION_NAME, len(blob), rva,
                             raw_size, raw, 0, 0, 0, 0, 0x60000020)
            struct.pack_into('<H', data, pe + 6, count + 1)
            struct.pack_into('<I', data, sizeoff, _align(rva + len(blob), section_align))
        off = _va_offset(data, SITE)
        data[off:off + len(ORIGINAL)] = _hook(image_base + rva)
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, is_applied)
        return {'success': True, 'patches_applied': 1, 'message': '已安装坦克碉堡收起弹出乘员补丁'}
    except Exception as exc:
        return {'success': False, 'patches_applied': 0, 'message': str(exc),
                'retryable': transient_error(exc)}


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data):
            raise ValueError('坦克碉堡收起补丁缺失或损坏')
        off = _va_offset(data, SITE)
        data[off:off + len(ORIGINAL)] = ORIGINAL
        pe = _layout(data)[0]
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, lambda candidate, strict=False:
                         _verify(Path(candidate).read_bytes(), False))
        return {'success': True, 'message': '坦克碉堡收起弹出乘员补丁已关闭'}
    except Exception as exc:
        return {'success': False, 'message': str(exc), 'retryable': transient_error(exc)}
