"""Keep marked sidebar entries visible while refusing their production clicks."""
import struct
from pathlib import Path

from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .animation_unit_rules import type_flag_reader
from .patch_io import replace_verified, transient_error

NAME = 'only_show_cameo'
SECTION_NAME = b'.onlycam'
KEY = b'OnlyShowCameo'
# EDI is the TechnoType. The native instruction loads the sidebar selection.
SITE = 0x6AADA1
ORIGINAL = bytes.fromhex('8b8424b0000000')
CLICK_RETURN = 0x6AB94F
CONTINUE = SITE + len(ORIGINAL)


def build_payload(base):
    x = X86(base)
    reader = type_flag_reader(KEY, art=False)
    # Inline the self-contained reader first. It uses fixed game addresses.
    x.emit(reader)
    entry = base + len(x.code)
    x.emit(bytes.fromhex('9c60'))             # preserve flags and registers
    x.emit(bytes.fromhex('8bcf'))             # ECX = EDI, TechnoType
    x.call(base)                              # type_flag_reader
    x.emit(bytes.fromhex('85c0'))
    x.branch(bytes.fromhex('0f85'), 'blocked')
    x.emit(bytes.fromhex('619d'))
    # Original `mov eax,[esp+0xb0]`.
    x.emit(ORIGINAL)
    x.jump(CONTINUE)
    x.label('blocked')
    x.emit(bytes.fromhex('619d'))
    x.jump(CLICK_RETURN)
    x.emit(b'WAW_ONLY_SHOW_CAMEO_V1\0')
    blob, _ = x.finish()
    return blob, entry


def _jump(base):
    _, entry = build_payload(base)
    return b'\xe9' + struct.pack('<i', entry - SITE - 5) + b'\x90' * (len(ORIGINAL) - 5)


def _verify(data, enabled=True):
    pe, _, _, _, image_base, _, sections = _layout(data)
    if image_base != 0x400000 or struct.unpack_from('<I', data, pe + 8)[0] != 0x3BDF544E:
        raise ValueError('不支持的游戏镜像')
    section = next((s for s in sections if s[0] == SECTION_NAME), None)
    if not section:
        return False
    _, vs, rva, rs, raw, _ = section
    blob, _ = build_payload(image_base + rva)
    if vs != len(blob) or rs < len(blob) or bytes(data[raw:raw + len(blob)]) != blob:
        return False
    expected = _jump(image_base + rva) if enabled else ORIGINAL
    off = _va_offset(data, SITE)
    return bytes(data[off:off + len(ORIGINAL)]) == expected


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
            return {'success': True, 'patches_applied': 0, 'message': 'OnlyShowCameo 已安装'}
        pe, count, table, (section_align, file_align), base, sizeoff, sections = _layout(data)
        if base != 0x400000 or struct.unpack_from('<I', data, pe + 8)[0] != 0x3BDF544E:
            raise ValueError('不支持的游戏镜像')
        old = next((s for s in sections if s[0] == SECTION_NAME), None)
        if old:
            rva, raw, raw_size = old[2], old[4], old[3]
            blob, _ = build_payload(base + rva)
            if old[1] != len(blob) or bytes(data[raw:raw + len(blob)]) != blob:
                raise ValueError('OnlyShowCameo 补丁区损坏')
        else:
            off = _va_offset(data, SITE)
            if bytes(data[off:off + len(ORIGINAL)]) != ORIGINAL:
                raise ValueError('OnlyShowCameo 入口签名不匹配')
            if len(data) != max(s[4] + s[3] for s in sections if s[3]):
                raise ValueError('拒绝带 overlay 的镜像')
            rva = _align(max(s[2] + max(s[1], s[3]) for s in sections), section_align)
            raw = _align(len(data), file_align)
            blob, _ = build_payload(base + rva)
            raw_size = _align(len(blob), file_align)
            header = table + count * 40
            if header + 40 > min(s[4] for s in sections if s[3]):
                raise ValueError('PE 节表没有可用空间')
            data.extend(bytes(raw - len(data)) + blob + bytes(raw_size - len(blob)))
            struct.pack_into('<8sIIIIIIHHI', data, header, SECTION_NAME, len(blob), rva,
                             raw_size, raw, 0, 0, 0, 0, 0x60000020)
            struct.pack_into('<H', data, pe + 6, count + 1)
            struct.pack_into('<I', data, sizeoff, _align(rva + len(blob), section_align))
        off = _va_offset(data, SITE)
        data[off:off + len(ORIGINAL)] = _jump(base + rva)
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, is_applied)
        return {'success': True, 'patches_applied': 1, 'message': '已安装 OnlyShowCameo'}
    except Exception as exc:
        return {'success': False, 'patches_applied': 0, 'message': str(exc),
                'retryable': transient_error(exc)}


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data):
            raise ValueError('OnlyShowCameo 补丁缺失或损坏')
        off = _va_offset(data, SITE)
        data[off:off + len(ORIGINAL)] = ORIGINAL
        pe = _layout(data)[0]
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, lambda p, strict=False: _verify(Path(p).read_bytes(), False))
        return {'success': True, 'message': 'OnlyShowCameo 已关闭'}
    except Exception as exc:
        return {'success': False, 'message': str(exc), 'retryable': transient_error(exc)}
