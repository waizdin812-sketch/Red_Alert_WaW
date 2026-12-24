"""Apply country VeteranDefenses building type lists to produced buildings."""
import struct
from pathlib import Path

from . import veteran_defenses_payload as payload
from .fix_rng import _align, _layout, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'veteran_defenses'
SECTION_NAME = b'.vdef'
IMAGE_BASE = 0x400000
BUILDING_CTOR = 0x43BA48
HOOKS = {
    BUILDING_CTOR: ('building_ctor', bytes.fromhex('8a a8 10 17 00 00')),
}
CONTEXT_SIGNATURES = {
    0x43BA41: bytes.fromhex('3b c3 89 5a 08 74 1b 8a a8 10 17 00 00 8d 54 24 18'),
}
MARKER = b'WAW_COUNTRY_VETERAN_DEFENSES_V2\0'


def _image(base):
    image = bytearray(payload.IMAGE)
    delta = base - payload.META['image_base']
    for offset in payload.META['relocs']:
        struct.pack_into('<I', image, offset, (struct.unpack_from('<I', image, offset)[0] + delta) & 0xFFFFFFFF)

    x = X86(base + len(image))
    site = BUILDING_CTOR
    name, original = HOOKS[site]
    entries = {name: x.base_va + len(x.code)}
    x.emit(bytes.fromhex('9c 60'))
    x.emit(bytes.fromhex('50 56'))  # apply_veterancy(Building=ESI, BuildingType=EAX)
    x.call(base + payload.META['exports']['apply_veterancy'])
    x.emit(bytes.fromhex('83 c4 08 61 9d'))
    x.emit(original)
    x.jump(site + len(original))

    return bytes(image) + x.finish()[0] + MARKER, entries


def _jump(site, target, original):
    return b'\xe9' + struct.pack('<i', target - site - 5) + b'\x90' * (len(original) - 5)


def _section(data):
    layout = _layout(data)
    if layout[4] != IMAGE_BASE or struct.unpack_from('<I', data, layout[0] + 8)[0] != 0x3BDF544E:
        raise ValueError('VeteranDefenses patch does not support this game image')
    return next((section for section in layout[6] if section[0] == SECTION_NAME), None)


def _check_context(data):
    for start, signature in CONTEXT_SIGNATURES.items():
        offset = _va_offset(data, start)
        for index, expected in enumerate(signature):
            va = start + index
            if any(site <= va < site + len(original) for site, (_, original) in HOOKS.items()):
                continue
            if data[offset + index] != expected:
                raise ValueError('VeteranDefenses hook context mismatch at %08X' % va)


def _verify(data, enabled=True):
    _check_context(data)
    section = _section(data)
    if not section:
        return False
    _, virtual_size, virtual_address, raw_size, raw_offset, _ = section
    base = IMAGE_BASE + virtual_address
    blob, entries = _image(base)
    if (virtual_size != len(blob) or raw_size < len(blob)
            or bytes(data[raw_offset:raw_offset + len(blob)]) != blob):
        return False
    for site, (name, original) in HOOKS.items():
        actual = bytes(data[_va_offset(data, site):_va_offset(data, site) + len(original)])
        expected = _jump(site, entries[name], original) if enabled else original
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
            return dict(success=True, patches_applied=0, message='VeteranDefenses type-list patch is already installed')

        pe, count, table, (section_alignment, file_alignment), image_base, size_offset, sections = _layout(data)
        section = _section(data)
        if section:
            _, old_size, rva, raw_size, raw_offset, _ = section
            blob, entries = _image(image_base + rva)
            if old_size != len(blob) or raw_size < len(blob) or bytes(data[raw_offset:raw_offset + len(blob)]) != blob:
                raise ValueError('VeteranDefenses patch payload is damaged or conflicts with another patch')
            for site, (_, original) in HOOKS.items():
                offset = _va_offset(data, site)
                if bytes(data[offset:offset + len(original)]) != original:
                    raise ValueError('VeteranDefenses hook conflicts at %08X' % site)
        else:
            for site, (_, original) in HOOKS.items():
                offset = _va_offset(data, site)
                if bytes(data[offset:offset + len(original)]) != original:
                    raise ValueError('VeteranDefenses hook signature mismatch at %08X' % site)
            rva = _align(max(item[2] + max(item[1], item[3]) for item in sections), section_alignment)
            raw_offset = _align(len(data), file_alignment)
            blob, entries = _image(image_base + rva)
            raw_size = _align(len(blob), file_alignment)
            header = table + count * 40
            if header + 40 > min(item[4] for item in sections if item[3]):
                raise ValueError('PE section table has no room for VeteranDefenses payload')
            data.extend(bytes(raw_offset - len(data)) + blob + bytes(raw_size - len(blob)))
            struct.pack_into('<8sIIIIIIHHI', data, header, SECTION_NAME, len(blob), rva,
                             raw_size, raw_offset, 0, 0, 0, 0, 0xE0000020)
            struct.pack_into('<H', data, pe + 6, count + 1)
            struct.pack_into('<I', data, size_offset, _align(rva + len(blob), section_alignment))

        for site, (name, original) in HOOKS.items():
            offset = _va_offset(data, site)
            data[offset:offset + len(original)] = _jump(site, entries[name], original)
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, is_applied)
        return dict(success=True, patches_applied=len(HOOKS), message='VeteranDefenses type-list patch installed')
    except Exception as exc:
        return dict(success=False, patches_applied=0, message=str(exc), retryable=transient_error(exc))


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data):
            raise ValueError('VeteranDefenses patch is missing or damaged; refusing removal')
        for site, (_, original) in HOOKS.items():
            offset = _va_offset(data, site)
            data[offset:offset + len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, lambda candidate, strict=False: _verify(Path(candidate).read_bytes(), False))
        return dict(success=True, message='VeteranDefenses type-list patch disabled')
    except Exception as exc:
        return dict(success=False, message=str(exc), retryable=transient_error(exc))
