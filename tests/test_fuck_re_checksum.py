"""Compare accumulator state with native code, not with an alternate CRC library."""
import hashlib
import json
from pathlib import Path
import random
import struct
import subprocess
import pefile
import unicorn
from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_ESP

ROOT=Path(__file__).resolve().parents[1]

def test_native_accumulator_matches_exe(tmp_path):
    executable=tmp_path/'checksum'
    subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror',
        str(ROOT/'tools/fuck_re/test_checksum_driver.cpp'),'-o',str(executable)],check=True)
    raw=(ROOT/'gamemd.exe').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==json.loads((ROOT/'tools/fuck_re/layout.json').read_text())['exe_sha256']
    pe=pefile.PE(data=raw)
    cpu=unicorn.Uc(unicorn.UC_ARCH_X86,unicorn.UC_MODE_32)
    cpu.mem_map(0x4a1000,0x2000)
    cpu.mem_write(0x4a1000,pe.get_data(0xa1000,0x2000))
    cpu.mem_map(0x81f000,0x2000)
    cpu.mem_write(0x81f7b4,pe.get_data(0x41f7b4,1024))
    cpu.mem_map(0x100000,0x10000)
    cpu.mem_map(0x200000,0x10000)
    rng=random.Random(359)
    # Mix 4-byte and bool inputs at all pending-byte boundaries, resetting only
    # between groups as the native SYNC writer does.
    operations=[(1,255)]*5+[(0,0xffffffff),(1,0),(0,0x12345678),(2,0)]
    operations += [(rng.choices([0,1,2,3,4],[24,24,2,25,25])[0],rng.getrandbits(32)) for _ in range(500)]
    expected=[]
    for kind,value in operations:
        if kind==2:cpu.mem_write(0x100000,bytes(16))
        else:
            argument=value
            if kind==4:
                cpu.mem_write(0x101000,str(value).encode()+b'\0');argument=0x101000
            cpu.mem_write(0x208000,struct.pack('<II',0x300000,argument))
            cpu.reg_write(UC_X86_REG_ECX,0x100000)
            cpu.reg_write(UC_X86_REG_ESP,0x208000)
            cpu.emu_start({0:0x4a1d50,1:0x4a1ca0,3:0x4a1d30,4:0x4a1db0}[kind],0x300000,count=10000)
        expected.append(struct.unpack('<3I',cpu.mem_read(0x100000,12)))
    result=subprocess.run([str(executable)],input=''.join(f'{k} {v}\n' for k,v in operations),
        capture_output=True,text=True,check=True)
    actual=[tuple(map(int,line.split())) for line in result.stdout.splitlines()]
    assert actual==expected
