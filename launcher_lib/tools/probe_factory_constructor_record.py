"""Compare constructor epilogue with recording trampoline, through RET."""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import *
from prototype_factory_ring import payload
from probe_factory_ring_hooks import constructor_exit_trampoline, relative


def main():
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == '0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba'
    pe = pefile.PE(data=raw)
    assert pe.get_data(0xC99FB, 7) == bytes.fromhex('8bc65e5b83c40c')
    states = []
    for patched in (False, True):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(0x400000, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
        u.mem_write(0x400000, pe.get_memory_mapped_image())
        u.mem_map(0x20000000, 0x20000)
        fac, sp, stop, writer, header, records = (0x20008000, 0x2001F000,
            0x20001000, 0x20002000, 0x20003000, 0x20004000)
        def w(a, v): u.mem_write(a, struct.pack('<I', v))
        for index, value in enumerate((0xABC, 0xDEF, 11, 22, 33, stop)): w(sp + index * 4, value)
        regs = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EFLAGS)
        for i, reg in enumerate(regs[:-2]): u.reg_write(reg, 0x11000000 + i)
        u.reg_write(UC_X86_REG_ESI, fac)
        u.reg_write(UC_X86_REG_ESP, sp)
        u.reg_write(UC_X86_REG_EFLAGS, 0x603)
        w(0xA8ED84, 456)
        if patched:
            u.mem_write(writer, payload(header, records, 8))
            u.mem_write(0x20000000, constructor_exit_trampoline(0x20000000, writer))
            u.mem_write(0x4C99FB, relative(b'\xe9', 0x4C99FB, 0x20000000) + b'\x90\x90')
        u.emu_start(0x4C99FB, stop, count=300)
        assert u.reg_read(UC_X86_REG_EIP) == stop
        states.append([u.reg_read(reg) for reg in regs])
        assert u.reg_read(UC_X86_REG_EAX) == fac
        assert u.reg_read(UC_X86_REG_ESP) == sp + 24
        if patched:
            record = struct.unpack('<8I', bytes(u.mem_read(records, 32)))
            assert record == (1, 456, 6, fac, 0, 0, stop, 0)
    assert states[0] == states[1]
    result = dict(sha256=digest, passed=True, record=record,
        limitations=['Synthetic epilogue execution only; constructor body not executed.',
                     'Constructor event is an observed return, not proof registry insertion succeeded.'])
    Path('log/re_factory_constructor_record_20261113.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__': main()
