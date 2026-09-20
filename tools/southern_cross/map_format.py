"""Small strict map codec. No map or terrain is used as a generation template."""
from pathlib import Path
import base64
import configparser
import struct

import lzo

ROOT = Path(__file__).resolve().parents[2]
TILE = struct.Struct('<HHiBBB')


def read_ini(path):
    ini = configparser.ConfigParser(interpolation=None, strict=False)
    ini.optionxform = str
    text = Path(path).read_bytes().decode('latin1')
    ini.read_string('\n'.join(s for s in text.splitlines() if not s.lstrip().startswith('=')))
    return ini


def pack5(raw):
    blocks = []
    for start in range(0, len(raw), 8192):
        block = raw[start:start + 8192]
        packed = lzo.compress(block, 1, False)
        blocks.append(struct.pack('<HH', len(packed), len(block)) + packed)
    text = base64.b64encode(b''.join(blocks)).decode('ascii')
    return {str(i // 70 + 1): text[i:i + 70] for i in range(0, len(text), 70)}


def unpack5(section):
    packed = base64.b64decode(''.join(section[k] for k in sorted(section, key=int)), validate=True)
    result = bytearray()
    pos = 0
    while pos < len(packed):
        if pos + 4 > len(packed):
            raise ValueError('Truncated Format5 header')
        size, expected = struct.unpack_from('<HH', packed, pos)
        pos += 4
        if not size or not expected or expected > 8192 or pos + size > len(packed):
            raise ValueError('Invalid Format5 block')
        block = lzo.decompress(packed[pos:pos + size], False, expected)
        if len(block) != expected:
            raise ValueError('Invalid Format5 output size')
        result.extend(block)
        pos += size
    return bytes(result)


def cells(width, height):
    # A diamond row has alternately width and width-1 cells.
    for row in range(1, height * 2 + 1):
        s = width + row
        for d in range(1 - width, width):
            if (s + d) % 2 == 0:
                yield (s + d) // 2, (s - d) // 2


def encode_tiles(tiles):
    return pack5(b''.join(TILE.pack(x, y, *tile) for (x, y), tile in sorted(tiles.items())))


def write_ini(path, sections):
    text = '; Southern Cross - original generated development scenario\n'
    text += '\n'.join('[' + name + ']\n' + '\n'.join(
        f'{key}={value}' for key, value in entries.items()) + '\n'
        for name, entries in sections.items())
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(text.replace('\n', '\r\n').encode('ascii'))


def waypoint_name(index):
    result = ''
    index += 1
    while index:
        index, remainder = divmod(index - 1, 26)
        result = chr(65 + remainder) + result
    return result
