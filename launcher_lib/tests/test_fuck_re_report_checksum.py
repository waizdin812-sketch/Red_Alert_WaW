"""Replay complete report-class routines against their pinned native entry points."""
import hashlib
import json
from pathlib import Path
import random
import struct
import subprocess

import pefile
import unicorn
from unicorn import x86_const as x86

ROOT=Path(__file__).resolve().parents[1]
# Pointers actually dereferenced by the EXE, including non-nullable members.
REFERENCES={4:[0xcc],8:[],12:[0x58,0x6c],13:[0x34],14:[],19:[0xe0,0xe4],22:[],23:[],
            24:[0xe0,0xe4],34:[0x24,0x2c,0x38,0x54,0x70],35:[0xc4,0xd0,0xe0,0xe4],
            38:[0x24,0x28],39:[0xa4,0xa8,0xac,0xb0],41:[0x104,0x108,0x10c],44:[0x24,0x28],
            45:[],46:[],47:[0x28,0x30,0x4c,0x50],48:[0x28,0x30],49:[0xa0,0xac],50:[],51:[],53:[]}
REQUIRED={12:[0x58,0x6c],13:[0x34],34:[0x24,0x2c],38:[0x24],39:[0xa4],41:[0x104,0x10c],44:[0x24]}


def test_report_categories(tmp_path):
    exe=tmp_path/'report-crc'
    subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror',
                    str(ROOT/'tools/fuck_re/test_report_checksum_driver.cpp'),'-o',str(exe)],check=True)
    raw=(ROOT/'gamemd.exe').read_bytes()
    layout=json.loads((ROOT/'tools/fuck_re/layout.json').read_text())
    assert hashlib.sha256(raw).hexdigest()==layout['exe_sha256']
    image=pefile.PE(data=raw).get_memory_mapped_image()
    cpu=unicorn.Uc(unicorn.UC_ARCH_X86,unicorn.UC_MODE_32)
    cpu.mem_map(0x400000,(len(image)+4095)&~4095);cpu.mem_write(0x400000,image)
    cpu.mem_map(0x100000,0x110000)
    def write(a,v):cpu.mem_write(a,struct.pack('<I',v))
    types={t['rtti']:t for t in layout['types']}
    write(0x150000,types[14]['vtable']);write(0x150004,0x151000);write(0x151010,0x410220)
    write(0x150010,123);write(0x1500b8,11)
    for a in range(0x160000,0x160040,4):write(a,0x51723+a)
    for a in range(0x161000,0x161010,4):write(a,0x150000)
    # The Factory routine also prints debug messages. Suppress only that
    # unrelated log sink in the independent machine-code reference.
    cpu.mem_write(0x4068e0,b'\xc3')
    rows=[];expected=[];rng=random.Random(42)
    for typ,refs in REFERENCES.items():
        rows.append('0 0 0 00');cpu.mem_write(0x180000,bytes(16))
        method=struct.unpack('<I',cpu.mem_read(types[typ]['vtable']+0x34,4))[0]
        for i in range(8):
            data=bytearray(rng.randbytes(types[typ]['size']))
            def put(off,value):struct.pack_into('<I',data,off,value)
            put(0,types[typ]['vtable'])
            if typ==12:put(4,0x151000)
            if typ in (14,23,35,39,45,46,49,50):
                for off in [0x24,0x3d,0x64]+([0x1a0] if typ==14 else []):data[off+2]=0
            ref_offsets=refs+([0x30,0x34] if typ in (4,8,19,22,24,41) else [])
            for j,off in enumerate(ref_offsets):put(off,0x150000 if (i+j)%2 or off in REQUIRED.get(typ,[]) else 0)
            if typ==8:data[0x23]=0xd7 if i%2 else 0
            if typ==13:
                put(0x5700,0x7e3880);put(0x5708,0x160000);put(0x5714,i%5)
            if typ==24:put(0xc0,0x161000);put(0xcc,i%5)
            session=[0,3,5][i%3];frame=(i*0x76543210)&0xffffffff
            write(0xa8b238,session);write(0xa8ed84,frame)
            cpu.mem_write(0x100000,bytes(data));write(0x200000,0x300000);write(0x200004,0x180000)
            cpu.reg_write(x86.UC_X86_REG_ESP,0x200000);cpu.reg_write(x86.UC_X86_REG_ECX,0x100000)
            cpu.emu_start(method,0x300000,count=1000000)
            assert cpu.reg_read(x86.UC_X86_REG_EIP)==0x300000
            assert bytes(cpu.mem_read(0x100000,len(data)))==data
            rows.append(f'{typ} {session} {frame} {data.hex()}')
            expected.append((typ,i,(1,*struct.unpack('<3I',cpu.mem_read(0x180000,12)))))
    result=subprocess.run([exe],input='\n'.join(rows)+'\n',text=True,capture_output=True,check=True)
    assert len(result.stdout.splitlines())==len(expected)
    for line,(typ,i,state) in zip(result.stdout.splitlines(),expected):
        assert tuple(map(int,line.split()))==state,(typ,i,line,state)
