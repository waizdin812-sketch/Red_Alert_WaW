import hashlib
import json
from pathlib import Path
import random
import struct
import subprocess
import pefile
import unicorn
from unicorn.x86_const import UC_X86_REG_ECX,UC_X86_REG_ESP
ROOT=Path(__file__).resolve().parents[1]

def test_object_sequences_match_native(tmp_path):
    exe=tmp_path/'object-crc'
    subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror',
        str(ROOT/'tools/fuck_re/test_object_checksum_driver.cpp'),'-o',str(exe)],check=True)
    raw=(ROOT/'gamemd.exe').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==json.loads((ROOT/'tools/fuck_re/layout.json').read_text())['exe_sha256']
    pe=pefile.PE(data=raw);cpu=unicorn.Uc(unicorn.UC_ARCH_X86,unicorn.UC_MODE_32)
    cpu.mem_map(0x400000,0x500000);cpu.mem_write(0x400000,pe.get_memory_mapped_image()[:0x500000])
    cpu.mem_map(0x100000,0x10000);cpu.mem_map(0x200000,0x10000)
    cpu.mem_map(0x110000,0x1000)
    cpu.mem_write(0x110000,bytes(i*7%256 for i in range(1512)))
    rng=random.Random(43);rows=[];expected=[]
    for typ,method in [(28,0x6a4710),(27,0x691e00),(33,0x6e8750),(30,0x6b57f0),(55,0x4c59a0),(54,0x555070),(26,0x6914e0),(9,0x46c560),(5,0x4289d0),(3,0x41cdb0),(7,0x464b30),(16,0x524840),(40,0x747f70),(21,0x5fea50),(25,0x644700),(32,0x6ce910),(37,0x71e140),(42,0x74b690)]:
        rows.append('0 00');cpu.mem_write(0x102000,bytes(16))
        for i in range(20):
            data=bytearray(rng.randbytes(0x1800))
            if typ==16:struct.pack_into('<I',data,0xe3c,0x110000 if i%2 else 0)
            # Bound each native fixed-size string, including BuildingType labels.
            for off in (0xe5c,0xe88,0x1714):data[off+3]=0
            for offset,text in [(0x24,b'ID'),(0x64,b'Name'),(0x3d,b'UIName')]:
                data[offset:offset+len(text)+1]=text+b'\0'
            cpu.mem_write(0x100000,bytes(data))
            cpu.mem_write(0x208000,struct.pack('<II',0x300000,0x102000))
            cpu.reg_write(UC_X86_REG_ECX,0x100000);cpu.reg_write(UC_X86_REG_ESP,0x208000)
            cpu.emu_start(method,0x300000,count=1000000)
            assert cpu.reg_read(unicorn.x86_const.UC_X86_REG_EIP)==0x300000
            assert bytes(cpu.mem_read(0x100000,len(data)))==data
            expected.append((1,*struct.unpack('<3I',cpu.mem_read(0x102000,12))))
            rows.append(f'{typ} {data.hex()}')
    # Unsupported and truncated objects must leave the running accumulator intact.
    rows+=['1 00','28 00'];expected += [(0,*expected[-1][1:])]*2
    result=subprocess.run([str(exe)],input='\n'.join(rows)+'\n',text=True,capture_output=True,check=True)
    assert [tuple(map(int,line.split())) for line in result.stdout.splitlines()]==expected
