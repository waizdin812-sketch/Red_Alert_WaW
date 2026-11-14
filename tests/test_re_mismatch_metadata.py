import struct
import subprocess
import sys
import pytest
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_ESP,UC_X86_REG_EIP
from tools.re_mismatch_metadata import trampoline
from tools.decode_factory_ring import decode


def test_equal_skips_reads_and_first_mismatch_is_latched():
    subprocess.run([sys.executable,'-c',
        'from tests.test_re_mismatch_metadata import emulate_latch; emulate_latch()'],check=True)


def emulate_latch():
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    for address,size in ((0x64c000,0x1000),(0x20000000,0x4000),(0x8b4000,0x1000),
                         (0xa8e000,0x1000),(0xb04000,0x1000)):
        u.mem_map(address,size)
    entry,meta=0x20000000,0x20001000
    u.mem_write(entry,trampoline(entry,meta))
    u.reg_write(UC_X86_REG_ESP,0x20003f00)
    def execute(local,remote,index):
        u.reg_write(UC_X86_REG_EAX,index)
        u.reg_write(UC_X86_REG_EDX,local);u.reg_write(UC_X86_REG_ESI,remote)
        target=0x64c6f8 if local==remote else 0x64cc61
        u.emu_start(entry,target,count=200)
        assert u.reg_read(UC_X86_REG_EIP)==target
    execute(42,42,0xffffffff)  # invalid event address is never dereferenced
    assert bytes(u.mem_read(meta,40))==bytes(40)
    u.mem_write(0x8b4204,b'\x01\x00\x02'+struct.pack('<I',100)+bytes(6)+b'\x05')
    u.mem_write(0xa8ed84,struct.pack('<I',110))
    u.mem_write(0xb04880,b'\xff')
    execute(1,2,0)
    first=bytes(u.mem_read(meta,40))
    assert struct.unpack('<10I',first)==(1,110,1,2,0x8b4204,100,2,1,5,255)
    execute(3,4,0xffffffff)  # latched path must not reread event either
    assert bytes(u.mem_read(meta,40))==first


def capture():
    data=bytearray(128+2*32)
    struct.pack_into('<8s6I32s',data,0,b'WAWFRNG\0',2,2,32,64,128,len(data),bytes(32))
    struct.pack_into('<10I',data,80,1,110,1,2,0x8b4204,100,2,1,5,255)
    return data


def test_metadata_decode_without_factory_history():
    result=decode(capture())
    assert result['records']==[]
    assert result['first_mismatch']['source_frame']==95
    assert result['first_mismatch']['selected_report_if_mismatch']=='history-slots'


@pytest.mark.parametrize('offset,value',[(80,2),(88,2),(104,256),(108,256),(112,256),(116,256)])
def test_invalid_metadata_rejected(offset,value):
    data=capture();struct.pack_into('<I',data,offset,value)
    with pytest.raises(ValueError):decode(data)
