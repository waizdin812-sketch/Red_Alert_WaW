import struct
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_EAX,
                             UC_X86_REG_ESP, UC_X86_REG_EBX, UC_X86_REG_EDI)
from NP2_compiler.patch import observer_flags as flags


def test_country_lookup_and_fallback():
    image, labels = flags.build(0x1000000)
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(0x1000000, 0x20000)
    u.mem_map(0x6aa000, 0x1000)
    u.mem_write(0x1000000, image)
    assert len(flags.FLAGS) == 22
    for key in list(flags.FLAGS) + ['Americans', 'YuriCountry', 'ArashX', 'Neutral', '']:
        u.mem_write(0x1010024, key.swapcase().encode()+bytes(1))
        u.mem_write(0x10100b8, struct.pack('<I', 4))
        for reg, value in ((UC_X86_REG_EAX, 0x1010000), (UC_X86_REG_ESI, 21),
                           (UC_X86_REG_EBX, 33), (UC_X86_REG_EDI, 17),
                           (UC_X86_REG_ESP, 0x1018000)):
            u.reg_write(reg, value)
        hit = key in flags.FLAGS
        end = 0x6aa1db if hit else 0x6aa16a
        u.emu_start(labels['flag'], end, count=5000)
        assert u.reg_read(UC_X86_REG_EIP) == end
        assert u.reg_read(UC_X86_REG_ESP) == 0x1018000
        assert u.reg_read(UC_X86_REG_EBX) == 33
        assert u.reg_read(UC_X86_REG_EDI) == 17
        assert u.reg_read(UC_X86_REG_EAX) == (0 if hit else 4)
        ptr = u.reg_read(UC_X86_REG_ESI)
        if hit:
            assert u.mem_read(ptr, 32+45*21) == flags.FLAGS[key]
        else:
            assert ptr == 21
