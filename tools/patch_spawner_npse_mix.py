"""Enable the existing replacement NPSE MIX slot outside RA2 mode, too.

Run from the game directory with conda run -n waw2 python tools/patch_spawner_npse_mix.py.
The supported DLL has already had ra2mode.mix replaced by NPSE2.0.mix.
"""
from pathlib import Path
import hashlib
import pefile


def main():
    path = Path('CnCNet-Spawner.dll')
    original = path.read_bytes()
    pe = pefile.PE(data=original)
    assert pe.OPTIONAL_HEADER.ImageBase == 0x10000000
    assert pe.get_data(0x26498, 24) == b'NPSE2.0.mix\0cncnet.mix\0\0'
    # Only remove the mode-dependent skip; leave allocation, registration,
    # the second MIX, and both cleanup paths untouched.
    offset = pe.get_offset_from_rva(0x5D98)
    assert pe.get_data(0x5D91, 7) == bytes.fromhex('80 3d e4 fa 05 10 00')
    assert pe.get_data(0x5D9A, 2) == b'\x6a\x28'
    if original[offset:offset + 2] == b'\x90\x90':
        print('Already patched')
        return
    assert original[offset:offset + 2] == b'\x74\x40'
    backup = path.with_name(path.name + '.before-unconditional-npse.bak')
    if backup.exists():
        assert backup.read_bytes() == original, 'Existing backup differs'
    else:
        backup.write_bytes(original)
    patched = bytearray(original)
    patched[offset:offset + 2] = b'\x90\x90'
    assert [i for i, (a, b) in enumerate(zip(original, patched)) if a != b] == [offset, offset + 1]
    path.write_bytes(patched)
    assert path.read_bytes() == patched
    print(f'Patched conditional skip at file offset 0x{offset:X}')
    print(f'SHA256: {hashlib.sha256(patched).hexdigest()}')


if __name__ == '__main__':
    main()
