"""Compare shared Object/Mission CRC to the pinned engine, including NPSE."""
import hashlib
import json
from pathlib import Path
import random
import struct
import subprocess
import pefile
import unicorn
from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_ESP, UC_X86_REG_FPCW, UC_X86_REG_EIP
ROOT = Path(__file__).resolve().parents[1]


def test_base_crc_matches_engine(tmp_path):
    exe = tmp_path / 'base-crc'
    subprocess.run(['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror',
                    str(ROOT / 'tools/fuck_re/test_base_checksum_driver.cpp'), '-o', str(exe)], check=True)
    raw = (ROOT / 'gamemd.exe').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == json.loads((ROOT / 'tools/fuck_re/layout.json').read_text())['exe_sha256']
    pe = pefile.PE(data=raw)
    cpu = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_32)
    image = pe.get_memory_mapped_image()
    cpu.mem_map(0x400000, (len(image) + 0xfff) & ~0xfff)
    cpu.mem_write(0x400000, image)
    cpu.mem_map(0x100000, 0x10000)
    cpu.mem_map(0x200000, 0x10000)
    # Secondary interfaces point at the actual native Fetch_ID (not a stub).
    for address, uid in [(0x103000, 0xf1234567), (0x104000, 0x98765432)]:
        cpu.mem_write(address + 4, struct.pack('<I', 0x105000))
        cpu.mem_write(address + 0x10, struct.pack('<I', uid))
    cpu.mem_write(0x105010, struct.pack('<I', 0x410220))
    rng = random.Random(624)
    rows, expected = [], []
    cpu.mem_write(0x103000, struct.pack('<I', 0x7eb0a8))
    cpu.mem_write(0x104000, struct.pack('<I', 0x7e3ebc))
    # Resolve vtables from pinned layout, keeping actual native RTTI getters.
    layout=json.loads((ROOT / 'tools/fuck_re/layout.json').read_text())
    for addr,typ in ((0x103000,15),(0x104000,6)):
        vt=next(t['vtable'] for t in layout['types'] if t['rtti']==typ)
        cpu.mem_write(addr,struct.pack('<I',vt))
    cpu.mem_write(0x106000,struct.pack('<4I',0x103000,0,0x104000,0x103000))
    cpu.mem_write(0x107000,struct.pack('<4I',*[0x12345678+0x107000+4*i for i in range(4)]))
    cpu.mem_write(0x108000,struct.pack('<4I',0x103000,0x104000,0x103000,0x104000))
    lookup = tmp_path / 'sqrt-table.bin'
    lookup.write_bytes(pe.get_data(0x8650bc-0x400000, 65536))
    for mission in range(8):
        for session in (0, 3, 5):
            for i in range(30):
                data = bytearray(rng.randbytes(0x720))
                def put(at, value):
                    struct.pack_into('<I', data, at, value & 0xffffffff)
                # Exercise both NPSE conditions, null and non-null references.
                put(0, 0x7e46e4 if i % 3 else 0x7e0000)
                data[0x23] = 0xd7 if i % 2 else 0
                put(0x30, 0x103000 if i % 2 else 0)
                put(0x34, 0x104000 if i % 3 else 0)
                put(0x444,0x107000)
                put(0x45c,0x108000)
                put(0x474,0x108000)
                put(0x468,[0,1,2,4,0xffffffff][i%5])
                put(0x480,[4,2,1,0,0xffffffff][i%5])
                put(0xe4,0x106000)
                put(0xe8,[0,1,2,4,0xffffffff][i%5])
                frame = [100, 0x80000000, 0xffffffff][i % 3]
                put(0xc8, [-1, frame - 10, frame + 10][i % 3])
                put(0xd0, [0, 5, 20, 0x80000000, 0xffffffff][i % 5])
                for off in [0x540,0x548] if mission==4 else [0x5a4,0x5a8,0x5d4,0x5d8,0x6c8]:
                    put(off,[0,0x103000,0x104000][(off+i)%3])
                if mission==7:put(0x6c4,0x103000)
                if mission>=5 and i%4==0:
                    for off in (0x558,0x568,0x56c,0x570,0x678,0x67c,0x680):put(off,[0,1,200][i%3])
                cpu.reg_write(UC_X86_REG_FPCW,0xe7f)
                cpu.mem_write(0x100000, bytes(data))
                cpu.mem_write(0xa8b238, struct.pack('<I', session))
                cpu.mem_write(0xa8ed84, struct.pack('<I', frame))
                cpu.mem_write(0x208000, struct.pack('<II', 0x300000, 0x102000))
                cpu.reg_write(UC_X86_REG_ECX, 0x100000)
                cpu.reg_write(UC_X86_REG_ESP, 0x208000)
                cpu.emu_start([0x5f6250,0x5b3970,0x65ab10,0x70c270,0x454260,0x41b610,0x521c90,0x744640][mission], 0x300000, count=100000)
                assert cpu.reg_read(UC_X86_REG_EIP)==0x300000
                assert bytes(cpu.mem_read(0x100000, len(data))) == data
                expected.append((1, *struct.unpack('<3I', cpu.mem_read(0x102000, 12))))
                rows.append(f'{mission} {session} {frame} {data.hex()}')
    # Missing data or an unresolved non-null reference cannot silently hash as zero.
    rows.append('1 0 100 00')
    expected.append((0, *expected[-1][1:]))
    struct.pack_into('<I', data, 0x30, 0xdeadbeef)
    rows.append(f'1 0 100 {data.hex()}')
    expected.append((0, *expected[-1][1:]))
    struct.pack_into('<I',data,0x30,0)
    struct.pack_into('<I',data,0xe4,0xdeadbeef)
    struct.pack_into('<I',data,0xe8,1)
    rows.append(f'2 0 100 {data.hex()}')
    expected.append((0,*expected[-1][1:]))
    result = subprocess.run([str(exe),str(lookup)], input='\n'.join(rows) + '\n', text=True,
                            capture_output=True, check=True)
    assert [tuple(map(int, line.split())) for line in result.stdout.splitlines()] == expected
