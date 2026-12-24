"""Extend the AI strategic INI buffers used by long building lists."""
import struct
from pathlib import Path

from .fix_rng import _layout, _va_offset
from .ini_auto_loading_payload import pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'np2_long_ini'
FRAME_SITE = 0x672AE6
FRAME_ORIGINAL = bytes.fromhex('81ecbc000000')
FRAME_REPLACEMENT = bytes.fromhex('81ecbc040000')
BUFFER_SITES = (0x673062, 0x673136, 0x67320B)
BUFFER_ORIGINAL = bytes.fromhex('6880000000')
BUFFER_REPLACEMENT = bytes.fromhex('6848040000')


def is_applied(path, strict=False):
    try:
        data = Path(path).read_bytes()
        return (_read(data, FRAME_SITE, len(FRAME_REPLACEMENT)) == FRAME_REPLACEMENT and
                all(_read(data, site, 5) == BUFFER_REPLACEMENT for site in BUFFER_SITES))
    except OSError:
        if strict:
            raise
        return False
    except (ValueError, IndexError, struct.error):
        return False


def _read(data, address, length):
    offset = _va_offset(data, address)
    return data[offset:offset+length]


def apply(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if is_applied(path):
            return {'success': True, 'patches_applied': 0, 'message': 'AI strategy buffers already extended'}
        if _read(data, FRAME_SITE, len(FRAME_ORIGINAL)) != FRAME_ORIGINAL:
            raise ValueError('AI loader stack-frame signature mismatch')
        for site in BUFFER_SITES:
            if _read(data, site, 5) != BUFFER_ORIGINAL:
                raise ValueError(f'AI string buffer signature mismatch at {site:08X}')
        offset = _va_offset(data, FRAME_SITE)
        data[offset:offset+len(FRAME_ORIGINAL)] = FRAME_REPLACEMENT
        for site in BUFFER_SITES:
            offset = _va_offset(data, site)
            data[offset:offset+5] = BUFFER_REPLACEMENT
        checksum = _layout(data)[0]+24+64
        struct.pack_into('<I', data, checksum, pe_checksum(data, checksum))
        replace_verified(path, data, is_applied)
        return {'success': True, 'patches_applied': 1 + len(BUFFER_SITES), 'message': 'Extended AI strategic list buffers'}
    except Exception as exc:
        return {'success': False, 'patches_applied': 0, 'message': str(exc), 'retryable': transient_error(exc)}


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not is_applied(path):
            raise ValueError('AI long-string patch missing or damaged')
        offset = _va_offset(data, FRAME_SITE)
        data[offset:offset+len(FRAME_REPLACEMENT)] = FRAME_ORIGINAL
        for site in BUFFER_SITES:
            offset = _va_offset(data, site)
            data[offset:offset+5] = BUFFER_ORIGINAL
        checksum = _layout(data)[0]+24+64
        struct.pack_into('<I', data, checksum, pe_checksum(data, checksum))
        replace_verified(path, data, lambda candidate, strict=False: Path(candidate).read_bytes() == data)
        return {'success': True, 'message': 'AI strategic buffers restored'}
    except Exception as exc:
        return {'success': False, 'message': str(exc), 'retryable': transient_error(exc)}
