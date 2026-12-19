"""Compare the exported PE geometry code to gamemd.exe, including signed wrap."""
import itertools
import random
import struct

from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP
from test_sync_snapshot import OriginalEngine


def cases():
    # Exercise both booleans independently, especially the conditional INC.
    for x, y, requested, flag, adjust in itertools.product(
            range(4, 18), range(4, 18), (0, 1), (0, 2), (-2, 0, 3)):
        yield x, y, 4, 4, 0, 20, 4, requested, flag, adjust
    rng = random.Random(578540)
    edges = [-2**31, -2**30, -1, 0, 1, 2**30, 2**31-1]
    for _ in range(512):
        yield (rng.randint(-32768, 32767), rng.randint(-32768, 32767),
               *(rng.choice(edges) for _ in range(5)), rng.randrange(2),
               rng.randrange(256), rng.randint(-128, 127))


def test_geometry_exports_match_engine(windows_dll):
    uc = OriginalEngine().uc
    pe = windows_dll
    base = pe.OPTIONAL_HEADER.ImageBase
    uc.mem_map(base, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
    for section in pe.sections:
        uc.mem_write(base + section.VirtualAddress, section.get_data())
    exports = {e.name.decode(): base + e.address for e in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    cell, region, stack, stop = 0x2000000, 0x2001000, 0x3008000, 0x300F000
    rows, out = 0x2010000, 0x2040000

    def call(entry, *args):
        uc.mem_write(stack, struct.pack('<' + 'I' * (1 + len(args)), stop, *args))
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.emu_start(entry, stop, count=500000)
        return uc.reg_read(UC_X86_REG_EAX)

    expected = []
    for i, (x, y, ox, oy, lm, um, ue, requested, flag, adjust) in enumerate(cases()):
        uc.mem_write(cell + 0x24, struct.pack('<hh', x, y))
        uc.mem_write(cell + 0x11b, struct.pack('<bB', adjust, flag))
        uc.mem_write(region + 0xf4, struct.pack('<i4x4i', ox, lm, oy, um, ue))
        uc.reg_write(UC_X86_REG_ECX, region)
        expected.append(call(0x578540, cell, requested) & 255)
        row = struct.pack('<hhiiiiiBb2x', x, y, ox, oy, lm, um, ue,
                          flag if requested else 0, adjust if requested else 0)
        uc.mem_write(rows + i * len(row), row)
        assert call(exports['path_geometry_one'], rows + i * len(row), out) == 0
        assert struct.unpack('<i', uc.mem_read(out, 4))[0] == expected[-1]
    assert set(expected) == {0, 1}
    assert call(exports['path_geometry_batch'], rows, len(expected), out) == 0
    assert list(struct.unpack(f'<{len(expected)}i', uc.mem_read(out, len(expected)*4))) == expected
