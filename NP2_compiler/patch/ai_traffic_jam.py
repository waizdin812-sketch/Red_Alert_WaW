"""Opt in to the deterministic AI ground-unit traffic recovery routine."""
import struct
from pathlib import Path

from . import ai_trigger_modify
from .fix_rng import _layout, _va_offset
from .ini_auto_loading_payload import pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'ai_traffic_jam'
FLAG_VALUE = 1


def _flag(data):
    if not ai_trigger_modify._verify(data):
        return None
    for name, _, _, _, raw, _ in _layout(data)[6]:
        if name == ai_trigger_modify.SECTION_NAME:
            return raw + ai_trigger_modify.payload.META['exports']['jam_enabled']
    return None


def is_applied(path, strict=False):
    try:
        data = Path(path).read_bytes()
        offset = _flag(data)
        return offset is not None and struct.unpack_from('<I', data, offset)[0] == FLAG_VALUE
    except OSError:
        if strict:
            raise
        return False
    except (ValueError, IndexError, struct.error):
        return False


def _set(path, value):
    data = bytearray(Path(path).read_bytes())
    offset = _flag(data)
    if offset is None:
        raise ValueError('请先安装电脑玩家主行为补丁')
    struct.pack_into('<I', data, offset, value)
    pe = _layout(data)[0]
    struct.pack_into('<I', data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
    replace_verified(path, data, lambda p, strict=False:
                     is_applied(p, strict) == (value == FLAG_VALUE))


def apply(path):
    try:
        if is_applied(path, strict=True):
            return {'success': True, 'patches_applied': 0, 'message': 'AI 堵车恢复已开启'}
        _set(path, FLAG_VALUE)
        return {'success': True, 'patches_applied': 1, 'message': 'AI 堵车恢复已开启'}
    except Exception as exc:
        return {'success': False, 'patches_applied': 0, 'message': str(exc),
                'retryable': transient_error(exc)}


def remove(path):
    try:
        data = Path(path).read_bytes()
        offset = _flag(data)
        if offset is None or struct.unpack_from('<I', data, offset)[0] != FLAG_VALUE:
            raise ValueError('AI 堵车恢复补丁缺失或损坏')
        _set(path, 0)
        return {'success': True, 'message': 'AI 堵车恢复已关闭'}
    except Exception as exc:
        return {'success': False, 'message': str(exc), 'retryable': transient_error(exc)}
