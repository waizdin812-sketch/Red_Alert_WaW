"""Compare the actual portable renderer against the pinned engine machine code."""
import hashlib
import json
import random
import struct
import subprocess
from pathlib import Path
import pefile
import unicorn
from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_ESP

ROOT=Path(__file__).resolve().parents[1]

def test_cpp_facing_matches_engine(tmp_path):
    executable=tmp_path/'facing'
    subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror',
        str(ROOT/'tools/fuck_re/test_facing_driver.cpp'),'-o',str(executable)],check=True)
    raw=(ROOT/'gamemd.exe').read_bytes()
    layout=json.loads((ROOT/'tools/fuck_re/layout.json').read_text())
    assert hashlib.sha256(raw).hexdigest()==layout['exe_sha256']
    pe=pefile.PE(data=raw)
    cpu=unicorn.Uc(unicorn.UC_ARCH_X86,unicorn.UC_MODE_32)
    cpu.mem_map(0x4c9000,0x1000)
    cpu.mem_write(0x4c93d0,pe.get_data(0xc93d0,0xa0))
    cpu.mem_map(0xa8e000,0x1000)
    cpu.mem_map(0x100000,0x10000)
    cpu.mem_map(0x200000,0x10000)
    rng=random.Random(1125)
    cases=[(5,16384,0,0,0,10,1024),(0,32768,0,0xffffffff,0,12,1),
        (0xffffffff,65535,1,0xfffffffe,0,100,2)]
    for _ in range(1000):
        cases.append((rng.getrandbits(32),rng.getrandbits(32),rng.getrandbits(32),
            rng.choice([0xffffffff,rng.getrandbits(32)]),0,
            rng.getrandbits(32),rng.choice([0,1,2,1024,32767,32768,65535])))
    expected=[]
    from tools.fuck_re.decode_history import native_facing
    for frame,*fields in cases:
        state=struct.pack('<6I',*fields)
        cpu.mem_write(0x100000,state)
        cpu.mem_write(0xa8ed84,struct.pack('<I',frame))
        cpu.mem_write(0x208000,struct.pack('<II',0x4c946f,0x101000))
        cpu.reg_write(UC_X86_REG_ECX,0x100000)
        cpu.reg_write(UC_X86_REG_ESP,0x208000)
        cpu.emu_start(0x4c93d0,0x4c946f,count=150)
        expected.append(struct.unpack('<I',cpu.mem_read(0x101000,4))[0])
        assert native_facing(state,0,frame)==expected[-1]
        assert bytes(cpu.mem_read(0x100000,24))==state
    run=subprocess.run([str(executable)],input=''.join(' '.join(map(str,c))+'\n' for c in cases),
        text=True,capture_output=True,check=True)
    assert list(map(int,run.stdout.split()))==expected
