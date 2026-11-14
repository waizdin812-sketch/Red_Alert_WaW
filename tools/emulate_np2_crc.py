"""Execute original NP2 CRC code in an isolated Unicorn x86 emulator."""
import hashlib
import json
from pathlib import Path
import struct
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_ECX

ROOT = Path(__file__).resolve().parents[1]

def main():
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    identities = {}
    for name in ('gamemd.exe', 'CnCNet-Spawner-NP2.dll'):
        data = (ROOT/name).read_bytes()
        identities[name] = hashlib.sha256(data).hexdigest()
        pe = pefile.PE(data=data)
        base = pe.OPTIONAL_HEADER.ImageBase
        uc.mem_map(base, (pe.OPTIONAL_HEADER.SizeOfImage+4095)//4096*4096)
        uc.mem_write(base, pe.get_memory_mapped_image())
    uc.mem_map(0x20000000, 0x10000)
    stop = 0x2000F000
    def put(address, value):
        uc.mem_write(address, struct.pack('<I',value))
    # Supply runtime pointer globals explicitly; no game or DLL initialization
    # is claimed by this harness. CRC and rejection machine code are original.
    put(0x100322D8, (~0x401000)&0xffffffff)
    put(0x10032220, 0x81F7B4)
    put(0x10032028, 0xA8B238)
    put(0xA8B238, 3)
    put(0x1006E11C, 123456)
    visited = []
    def boundary(engine, address, size, data):
        if address in (0x1000BA20, 0x1000BFD0):
            visited.append(hex(address))
            engine.emu_stop()
    uc.hook_add(UC_HOOK_CODE, boundary, begin=0x1000BA20, end=0x1000BFD0)
    def call(address):
        put(0x20008000, stop)
        uc.reg_write(UC_X86_REG_ESP,0x20008000)
        uc.reg_write(UC_X86_REG_ECX,0)
        visited.clear()
        uc.emu_start(address,stop,timeout=20000000,count=100000000)
        if address == 0x1000C010 and uc.reg_read(UC_X86_REG_ESP) != 0x20008004:
            raise RuntimeError('snapshot did not return')
        return list(visited)
    call(0x1000C010)
    cases = []
    for address in (0x702E44,0x70300F,0x70337D,0x7015D2,0x4F9628,0x502866,0x5C9A2A):
        index = (address-0x401000)//0x4000
        original = bytes(uc.mem_read(address,1))
        uc.mem_write(0x1006E118,bytes([index]))
        before = call(0x1000BE10)
        uc.mem_write(address,bytes([original[0]^1]))
        uc.mem_write(0x1006E118,bytes([index]))
        changed = call(0x1000BE10)
        call(0x1000C010)
        uc.mem_write(0x1006E118,bytes([index]))
        rebased = call(0x1000BE10)
        cases.append(dict(address=hex(address),block=index,unchanged=before,
                          changed_after_snapshot=changed,changed_before_snapshot=rebased))
        assert before == ['0x1000bfd0'] and changed == ['0x1000ba20'] and rebased == before
        uc.mem_write(address,original)
        call(0x1000C010)
    report = dict(identities=identities, scope='isolated original x86 functions; explicit runtime globals; one-byte mutations at hook sites; not a live match', cases=cases)
    output = ROOT/'log/multiplayer_crc_emulation.json'
    output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__ == '__main__':
    main()
