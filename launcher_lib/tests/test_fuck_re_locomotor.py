"""Verify getter decoding against the pinned EXE, including signed bit patterns."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import pefile
import unicorn
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ESP

ROOT=Path(__file__).resolve().parents[1]

def test_cpp_getters_match_native_instructions(tmp_path):
    executable=tmp_path/'motion'
    subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror',
        str(ROOT/'tools/fuck_re/test_locomotor_driver.cpp'),'-o',str(executable)],check=True)
    raw=(ROOT/'gamemd.exe').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==json.loads((ROOT/'tools/fuck_re/layout.json').read_text())['exe_sha256']
    pe=pefile.PE(data=raw)
    cpu=unicorn.Uc(unicorn.UC_ARCH_X86,unicorn.UC_MODE_32)
    cpu.mem_map(0x400000,0x400000)
    cpu.mem_map(0x100000,0x10000)
    cpu.mem_map(0x200000,0x10000)
    cases=[];expected=[]
    methods=[0x4b4c00,0x4b4c10,0x4b4c20,0x6a4230,0x6a4240,0x6a4250,0x4b6670,0x4b6680,0x4b6690]
    for method in methods:
        code=pe.get_data(method-0x400000,10)
        cpu.mem_write(method,code)
        for values in [(12,34,56),(0xffffffff,0x80000000,0x7fffffff),(0,0,0)]:
            for offset,value in zip((0x54,0x58,0x48),values):
                cpu.mem_write(0x100000+offset,struct.pack('<I',value))
            cpu.mem_write(0x208000,struct.pack('<II',0x300000,0x100000))
            cpu.reg_write(UC_X86_REG_ESP,0x208000)
            cpu.emu_start(method,0x300000,count=20)
            expected.append((1,cpu.reg_read(UC_X86_REG_EAX)))
            cases.append((method,*values,*code))
        patched=bytearray(code);patched[0]=0xe9
        cases.append((method,1,2,3,*patched));expected.append((0,0))
    result=subprocess.run([str(executable)],text=True,capture_output=True,check=True,
        input=''.join(' '.join(map(str,row))+'\n' for row in cases))
    assert [tuple(map(int,row.split())) for row in result.stdout.splitlines()]==expected
