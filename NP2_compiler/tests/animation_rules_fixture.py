"""Supply game object types and INI values to native animation patch tests."""
import struct
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP


def install_unit_rules(uc, unit, fields):
    table, typ, ini, get_type = 0x20012000, 0x20013000, 0x20014000, 0x20015000

    def write(address, value):
        uc.mem_write(address, struct.pack('<I', value))

    def read(address):
        return struct.unpack('<I', uc.mem_read(address, 4))[0]

    def string(address):
        return bytes(uc.mem_read(address, 64)).split(b'\0', 1)[0].decode('ascii')

    write(unit, table)
    write(table+0x84, get_type)
    write(0x887048, ini)
    write(ini, 0x7E1AF4)
    uc.mem_write(typ+0x24, b'FIRER\0')

    def native(engine, address, size, data):
        sp = engine.reg_read(UC_X86_REG_ESP)
        if address == get_type:
            assert engine.reg_read(UC_X86_REG_ECX) == unit
            value, consumed = typ, 4
        elif address == 0x5295F0:
            key = string(read(sp+8))
            allowed = (0x887180, ini) if key == 'DebrisFromWarhead' else (
                (0x887180,) if key in ('AnimeFromWarhead','InfantryFromWarhead') else (ini,))
            assert engine.reg_read(UC_X86_REG_ECX) in allowed
            assert read(sp+12) == 0
            value = int(fields.get((string(read(sp+4)), string(read(sp+8))), False))
            consumed = 16
        else:
            return
        engine.reg_write(UC_X86_REG_EIP, read(sp))
        engine.reg_write(UC_X86_REG_ESP, sp+consumed)
        engine.reg_write(UC_X86_REG_EAX, value)

    uc.hook_add(UC_HOOK_CODE, native)
