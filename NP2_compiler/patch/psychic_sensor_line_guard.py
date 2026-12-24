"""Skip line rendering when its ABuffer pixel source is no longer readable."""
import struct
from pathlib import Path

from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'psychic_sensor_line_guard'
SECTION_NAME = b'.psylin'
IMAGE_BASE = 0x400000
TIMESTAMP = 0x3BDF544E

ABUFFER_POINTER = 0x87E8A4
IS_BAD_READ_PTR_IAT = 0x7E115C
HOOKS = {
    0x4C081A: (
        'line_guard',
        bytes.fromhex('85c0894424380f84fa050000'),
    ),
    0x4C0CCF: (
        'pixel_guard',
        bytes.fromhex('668338007414'),
    ),
    0x4C0D32: (
        'wrap_pixel',
        bytes.fromhex('8b691883c0023bc57303034120'),
    ),
}

# The line renderer gets its input pixel pointer from ABufferClass, then locks
# the destination Surface. These signatures bind the guard to that exact path.
CONTEXT_SIGNATURES = {
    0x4114B0: bytes.fromhex(
        '8b542408568bf157528b5424108b4e14528b01ff505c8b4e14'
        '8bf88b01ff50608b46108b4e1c03c73bc1'
    ),
    0x4C0750: bytes.fromhex(
        '83ec208b4424245355568b28578b78048b442438894c'
    ),
    0x4C0813: bytes.fromhex('57558b01ff505c'),
    0x4C0826: bytes.fromhex('8a44244884c00f84f3020000'),
    0x4C0CC5: bytes.fromhex('8b6c2440803c2a00741a'),
    0x4C0E17: bytes.fromhex('8b4c24188b01ff50608b442444'),
    IS_BAD_READ_PTR_IAT: bytes.fromhex('30fb4000'),
}


def build_payload(base, legacy=False):
    x = X86(base)
    entries = {'line_guard': base}

    # The destination Surface has already been locked at this point. Preserve
    # the native failure path when Lock returned null.
    x.emit(bytes.fromhex('85c089442438'))
    x.branch(bytes.fromhex('0f84'), 'lock_failed')
    x.emit(b'\x60')  # preserve native registers across the Win32 calls

    # Check the ABuffer object before reading its backing-buffer fields.
    x.emit(b'\xa1' + struct.pack('<I', ABUFFER_POINTER))
    x.emit(bytes.fromhex('85c0'))
    x.branch(bytes.fromhex('0f84'), 'skip_line')
    x.emit(b'\x6a\x30\x50\xff\x15' + struct.pack('<I', IS_BAD_READ_PTR_IAT))
    x.emit(bytes.fromhex('85c0'))
    x.branch(bytes.fromhex('0f85'), 'skip_line')
    # Validate the ring once per line. +0x10 is a moving origin, whereas
    # +0x18 and +0x1C are the backing allocation's bounds.
    x.emit(b'\xa1' + struct.pack('<I', ABUFFER_POINTER))
    x.emit(bytes.fromhex('8b48188b501c2bd1'))  # ECX = start; EDX = size
    x.branch(bytes.fromhex('0f82'), 'skip_line')
    x.emit(bytes.fromhex('3b5020'))
    x.branch(bytes.fromhex('0f85'), 'skip_line')
    x.emit(bytes.fromhex('83fa02'))
    x.branch(bytes.fromhex('0f82'), 'skip_line')
    x.emit(bytes.fromhex('8b4424343bc1'))
    x.branch(bytes.fromhex('0f82'), 'skip_line')
    x.emit(bytes.fromhex('2bc18d5afe3bc3'))
    x.branch(bytes.fromhex('0f87'), 'skip_line')
    x.emit(bytes.fromhex('5251ff15') + struct.pack('<I', IS_BAD_READ_PTR_IAT))
    x.emit(bytes.fromhex('85c0'))
    x.branch(bytes.fromhex('0f85'), 'skip_line')

    x.emit(b'\x61')
    x.jump(0x4C0826)

    # This Bresenham branch wraps EAX within ABuffer's ring. Check the current
    # word against its readable interval before the native compare dereferences.
    entries['pixel_guard'] = base + len(x.code)
    x.label('pixel_guard')
    x.emit(bytes.fromhex('5152'))
    x.emit(b'\x8b\x0d' + struct.pack('<I', ABUFFER_POINTER))
    x.emit(bytes.fromhex('85c9'))
    x.branch(bytes.fromhex('0f84'), 'invalid_pixel')
    x.emit(bytes.fromhex('8b5118'))
    x.emit(bytes.fromhex('39d0'))
    x.branch(bytes.fromhex('0f82'), 'invalid_pixel')
    x.emit(bytes.fromhex('8b511c83ea02'))
    x.emit(bytes.fromhex('39d0'))
    x.branch(bytes.fromhex('0f87'), 'invalid_pixel')
    x.emit(bytes.fromhex('5a59'))
    x.emit(bytes.fromhex('66833800'))
    x.branch(bytes.fromhex('0f84'), 'skip_pixel')
    x.jump(0x4C0CD5)
    x.label('invalid_pixel')
    x.emit(bytes.fromhex('5a59'))
    x.jump(0x4C0E17)
    x.label('skip_pixel')
    x.jump(0x4C0CE9)

    # X always advances by one word. On a descending line, an X-only
    # step from the last word can cross the upper bound too.
    if not legacy:
        entries['wrap_pixel'] = base + len(x.code)
        x.emit(bytes.fromhex('8b691883c0023bc5'))
        x.branch(bytes.fromhex('0f82'), 'wrap_below')
        x.emit(bytes.fromhex('3b411c'))
        x.branch(bytes.fromhex('0f82'), 'wrap_done')
        x.emit(bytes.fromhex('2b4120'))
        x.jump(0x4C0D3F)
        x.label('wrap_below')
        x.emit(bytes.fromhex('034120'))
        x.label('wrap_done')
        x.jump(0x4C0D3F)

    # A failed Surface::Lock needs no unlock. An invalid source discovered
    # after a successful lock must follow the native Unlock-and-return path.
    x.label('lock_failed')
    x.jump(0x4C0E20)
    x.label('skip_line')
    x.emit(b'\x61')
    x.jump(0x4C0E17)
    x.emit(b'WAW_PSYCHIC_SENSOR_LINE_GUARD_V1\0' if legacy
           else b'WAW_PSYCHIC_SENSOR_LINE_GUARD_V2\0')
    return x.finish()[0], entries


def _jump(site, target, original):
    return b'\xe9' + struct.pack('<i', target - site - 5) + b'\x90' * (len(original) - 5)


def _section(data):
    layout = _layout(data)
    if layout[4] != IMAGE_BASE or struct.unpack_from('<I', data, layout[0] + 8)[0] != TIMESTAMP:
        raise ValueError('仅支持已验证的 NPSE 359 游戏镜像')
    return next((section for section in layout[6] if section[0] == SECTION_NAME), None)


def _check_context(data):
    for address, expected in CONTEXT_SIGNATURES.items():
        offset = _va_offset(data, address)
        if bytes(data[offset:offset + len(expected)]) != expected:
            raise ValueError('心灵探测线绘制上下文不匹配: %08X' % address)


def _verify(data, enabled=True, legacy=False):
    _check_context(data)
    section = _section(data)
    if not section:
        return False
    _, virtual_size, rva, raw_size, raw_offset, _ = section
    blob, entries = build_payload(IMAGE_BASE + rva, legacy)
    if virtual_size != len(blob) or raw_size < len(blob):
        return False
    if bytes(data[raw_offset:raw_offset + len(blob)]) != blob:
        return False
    for address, (name, original) in HOOKS.items():
        offset = _va_offset(data, address)
        expected = _jump(address, entries[name], original) if enabled and name in entries else original
        if bytes(data[offset:offset + len(original)]) != expected:
            return False
    return True


def is_applied(path, strict=False, include_legacy=False):
    try:
        data = Path(path).read_bytes()
        return _verify(data) or (include_legacy and _verify(data, legacy=True))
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
            return dict(success=True, patches_applied=0, message='心灵探测线缓冲区保护已安装')

        section = _section(data)
        legacy_enabled = bool(section and _verify(data, legacy=True))
        if section and not (legacy_enabled or _verify(data, False) or _verify(data, False, legacy=True)):
            raise ValueError('心灵探测线保护节损坏或入口冲突')
        for address, (_, original) in HOOKS.items():
            offset = _va_offset(data, address)
            if not legacy_enabled and bytes(data[offset:offset + len(original)]) != original:
                raise ValueError('心灵探测线保护入口签名不匹配: %08X' % address)

        pe, count, table, (section_alignment, file_alignment), image_base, size_offset, sections = _layout(data)
        if section:
            rva = section[2]
            raw = section[4]
            blob, _ = build_payload(image_base + rva)
            if len(blob) > section[3]:
                raise ValueError('已有心灵探测线保护节空间不足')
            data[raw:raw + len(blob)] = blob
            struct.pack_into('<I', data, section[5] + 8, len(blob))
        else:
            if len(data) != max(item[4] + item[3] for item in sections if item[3]):
                raise ValueError('拒绝修改带有 overlay 的游戏镜像')
            rva = _align(max(item[2] + max(item[1], item[3]) for item in sections), section_alignment)
            raw = _align(len(data), file_alignment)
            blob, _ = build_payload(image_base + rva)
            raw_size = _align(len(blob), file_alignment)
            header = table + count * 40
            if header + 40 > min(item[4] for item in sections if item[3]):
                raise ValueError('PE 节表空间不足')
            data.extend(bytes(raw - len(data)) + blob + bytes(raw_size - len(blob)))
            struct.pack_into('<8sIIIIIIHHI', data, header, SECTION_NAME, len(blob), rva,
                             raw_size, raw, 0, 0, 0, 0, 0x60000020)
            struct.pack_into('<H', data, pe + 6, count + 1)
            struct.pack_into('<I', data, size_offset, _align(rva + len(blob), section_alignment))

        _, entries = build_payload(image_base + rva)
        for address, (name, original) in HOOKS.items():
            offset = _va_offset(data, address)
            data[offset:offset + len(original)] = _jump(address, entries[name], original)
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, is_applied)
        return dict(success=True, patches_applied=len(HOOKS), message='已安装心灵探测线缓冲区保护')
    except Exception as exc:
        return dict(success=False, patches_applied=0, message=str(exc),
                    retryable=transient_error(exc))


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        legacy = not _verify(data)
        if legacy and not _verify(data, legacy=True):
            raise ValueError('心灵探测线保护缺失或损坏，拒绝撤销')
        for address, (_, original) in HOOKS.items():
            offset = _va_offset(data, address)
            data[offset:offset + len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, lambda candidate, strict=False:
                         _verify(Path(candidate).read_bytes(), False, legacy=legacy))
        return dict(success=True, message='心灵探测线缓冲区保护已停用')
    except Exception as exc:
        return dict(success=False, message=str(exc), retryable=transient_error(exc))
