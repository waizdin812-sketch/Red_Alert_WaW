"""Decode the original isometric tile grid without changing packed INI values."""

import base64
import ctypes
import ctypes.util
import struct
from collections import namedtuple
from functools import lru_cache


Tile = namedtuple("Tile", "index subtile level ice")
CELL = struct.Struct("<HHiBBB")


@lru_cache(maxsize=1)
def _decoder():
    lib = ctypes.CDLL(ctypes.util.find_library("lzo2") or "lzo2.dll")
    decode = lib.lzo1x_decompress_safe
    decode.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p,
                       ctypes.POINTER(ctypes.c_size_t), ctypes.c_void_p)
    decode.restype = ctypes.c_int
    return decode


def read_terrain(map_bytes):
    lines = {}
    active = False
    for line in map_bytes.splitlines():
        line = line.strip()
        if line.startswith(b"["):
            active = line.lower() == b"[isomappack5]"
        elif active:
            key, _, value = line.partition(b"=")
            if key.isdigit():
                lines[int(key)] = value.strip()
    if not lines:
        raise ValueError("Map has no IsoMapPack5 terrain")
    packed = base64.b64decode(b"".join(lines[i] for i in sorted(lines)), validate=True)
    offset = 0
    raw = bytearray()
    while offset < len(packed):
        size, expected = struct.unpack_from("<HH", packed, offset)
        offset += 4
        chunk = packed[offset:offset + size]
        if len(chunk) != size or not size or not expected:
            raise ValueError("Invalid IsoMapPack5 chunk")
        dest = ctypes.create_string_buffer(expected)
        actual = ctypes.c_size_t(expected)
        if _decoder()(chunk, size, dest, ctypes.byref(actual), None) or actual.value != expected:
            raise ValueError("Invalid LZO terrain block")
        raw.extend(dest.raw)
        offset += size
    # FinalAlert maps may end with a few zero padding bytes.
    tail = len(raw) % CELL.size
    if tail:
        if any(raw[-tail:]):
            raise ValueError("Incomplete terrain cell")
        del raw[-tail:]
    return {(x, y): Tile(index, subtile, level, ice)
            for x, y, index, subtile, level, ice in CELL.iter_unpack(raw)
            if x or y}


def read_overlay(map_bytes, section):
    """Read a 512 by 512 overlay plane from its numbered LCW blocks."""
    lines = {}
    active = False
    for line in map_bytes.splitlines():
        line = line.strip()
        if line.startswith(b"["):
            active = line.lower() == b"[" + section.lower() + b"]"
        elif active:
            key, _, value = line.partition(b"=")
            if key.isdigit():
                lines[int(key)] = value.strip()
    if not lines:
        return b""
    packed = base64.b64decode(b"".join(lines[i] for i in sorted(lines)), validate=True)
    result = bytearray()
    offset = 0
    while offset < len(packed):
        size, expected = struct.unpack_from("<HH", packed, offset)
        offset += 4
        block = packed[offset:offset + size]
        offset += size
        if not block or len(block) != size:
            raise ValueError("Truncated overlay block")
        decoded = bytearray()
        relative = block[0] == 0
        pos = int(relative)
        while pos < len(block):
            op = block[pos]
            pos += 1
            if op == 0x80:
                break
            if 0x80 < op < 0xc0:
                count = op & 63
                decoded.extend(block[pos:pos + count])
                pos += count
            elif op == 0xfe:
                count, value = struct.unpack_from("<HB", block, pos)
                pos += 3
                decoded.extend(bytes([value]) * count)
            else:
                if op < 0x80:
                    count = (op >> 4) + 3
                    source = len(decoded) - (((op & 15) << 8) | block[pos])
                    pos += 1
                else:
                    count = (op & 63) + 3
                    if op == 0xff:
                        count = struct.unpack_from("<H", block, pos)[0]
                        pos += 2
                    source = struct.unpack_from("<H", block, pos)[0]
                    pos += 2
                    if relative:
                        source = len(decoded) - source
                if not 0 <= source < len(decoded):
                    raise ValueError("Invalid overlay back-reference")
                for i in range(count):
                    decoded.append(decoded[source + i])
            if len(decoded) > expected or pos > len(block):
                raise ValueError("Invalid overlay command length")
        if len(decoded) != expected:
            raise ValueError("Incomplete overlay block")
        result.extend(decoded)
    if len(result) != 512 * 512:
        raise ValueError("Invalid overlay grid dimensions")
    return bytes(result)
