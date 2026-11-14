"""Exercise the actual NP2 receive wrapper with deterministic UDP fixtures."""
import hashlib
import json
from pathlib import Path
import socket
import struct
import zlib

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_EAX

ROOT = Path(__file__).resolve().parents[1]

def run_case(header=0x12345678, key=0x23456789, source_port=1234,
             source_ip='10.0.0.2', short=False, ignore_port=False):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    for name in ('gamemd.exe', 'CnCNet-Spawner-NP2.dll'):
        pe = pefile.PE(str(ROOT/name))
        base = pe.OPTIONAL_HEADER.ImageBase
        uc.mem_map(base, (pe.OPTIONAL_HEADER.SizeOfImage+4095)//4096*4096)
        uc.mem_write(base, pe.get_memory_mapped_image())
    uc.mem_map(0x20000000,0x20000)
    def put(address, value):
        uc.mem_write(address,struct.pack('<I',value))
    put(0x10032220,0x81F7B4)
    put(0x1006E11C,0x12345678)
    put(0x1006E120,0x23456789)
    uc.mem_write(0x10061D10,b'\0\0')
    uc.mem_write(0x1003221C,bytes([int(ignore_port)]))
    uc.mem_write(0x10061CC8,struct.pack('<I',socket.htons(1234))+socket.inet_aton('10.0.0.2'))
    payload = b'NP2 deterministic packet fixture'
    key_bytes = struct.pack('<I',key)
    packet = struct.pack('<II',header,zlib.crc32(payload)) + bytes(
        byte ^ key_bytes[i % 4] for i,byte in enumerate(payload))
    if short:
        packet = packet[:8]
    calls = []
    def recv_stub(engine,address,size,data):
        sp = engine.reg_read(UC_X86_REG_ESP)
        ret,sock,buf,length,flags,source,source_len = struct.unpack('<7I',bytes(engine.mem_read(sp,28)))
        assert length >= len(packet)
        engine.mem_write(buf,packet)
        engine.mem_write(source,struct.pack('<H',2)+struct.pack('>H',source_port)+socket.inet_aton(source_ip)+b'\0'*8)
        put(source_len,16)
        engine.reg_write(UC_X86_REG_EAX,len(packet))
        engine.reg_write(UC_X86_REG_ESP,sp+28)
        engine.reg_write(UC_X86_REG_EIP,ret)
        calls.append('recvfrom fixture')
    uc.hook_add(UC_HOOK_CODE,recv_stub,begin=0x1000DA2F,end=0x1000DA2F)
    sp=0x20008000
    stop=0x2001F000
    output=0x20010000
    source=0x20011000
    length=0x20011100
    uc.mem_write(sp,struct.pack('<7I',stop,1,output,1024,0,source,length))
    uc.reg_write(UC_X86_REG_ESP,sp)
    uc.emu_start(0x1000B7F0,stop,timeout=5000000,count=1000000)
    assert uc.reg_read(UC_X86_REG_EIP)==stop
    result=uc.reg_read(UC_X86_REG_EAX)
    return dict(return_value=result if result < 2**31 else result-2**32,
                payload_matches=bytes(uc.mem_read(output,len(payload)))==payload,
                source_after=bytes(uc.mem_read(source,16)).hex(),
                source_is_player_one=bytes(uc.mem_read(source+2,6))==b'\0\0\1\0\0\0',calls=calls)

def main():
    cases={
        'valid':run_case(),
        'wrong_header':run_case(header=0x87654321),
        'wrong_key':run_case(key=0x23456788),
        'short_packet':run_case(short=True),
        'wrong_source_port':run_case(source_port=2345),
        'wrong_source_ip':run_case(source_ip='10.0.0.3'),
        'ignore_source_port':run_case(source_port=2345,ignore_port=True),
    }
    assert cases['valid']['source_is_player_one'] and cases['valid']['payload_matches']
    for name in ('wrong_header','wrong_key','short_packet'):
        assert cases[name]['return_value']==-1
    for name in ('wrong_source_port','wrong_source_ip'):
        assert not cases[name]['source_is_player_one'] and cases[name]['return_value']>0
    assert cases['ignore_source_port']['source_is_player_one']
    report=dict(scope='original x86 receive and CRC code, stubbed recvfrom, direct mode; no actual network traffic',
                dll_sha256=hashlib.sha256((ROOT/'CnCNet-Spawner-NP2.dll').read_bytes()).hexdigest(),cases=cases)
    output = ROOT/'log/multiplayer_receive_emulation.json'
    output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    main()
