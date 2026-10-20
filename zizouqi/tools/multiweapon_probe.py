"""Execute multiple-turret selection, elite fallback and connected GetFLH."""
import hashlib
import itertools
import json
import struct

from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.geometry import muzzle_coords
from zizouqi.weapons import turret_weapon_index


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack = probe.emulator, 0x30010000
    unit, typ, vt, heading, render, out = (
        0x20005000, 0x20006000, 0x20008000, 0x20009000, 0x2000A000, 0x2000B000)
    probe.write(unit, '<I', vt)
    probe.write(unit+0x6C4, '<I', typ)
    probe.write(unit+0x6E0, '<B', 0)
    probe.write(unit+0x2EC, '<i', -1)
    probe.write(typ+0x808, '<i', 18)
    probe.write(typ+0xCD5, '<B', 0)
    probe.write(vt+0x3F8, '<I', 0x70E140)
    for slot, address, pointer, cleanup in (
            (0x84, 0x10000100, typ, 0), (0x2A8, 0x10000120, heading, 4),
            (0xAC, 0x10000140, render, 4)):
        probe.write(vt+slot, '<I', address)
        uc.mem_write(address, b'\xb8'+struct.pack('<I', pointer)+
            (b'\xc2'+struct.pack('<H', cleanup) if cleanup else b'\xc3'))
    elite = False
    def veteran(uc, address, size, data):
        if address == 0x750010:
            sp = uc.reg_read(UC_X86_REG_ESP)
            uc.reg_write(UC_X86_REG_EAX, int(elite))
            uc.reg_write(UC_X86_REG_ESP, sp+4)
            uc.reg_write(UC_X86_REG_EIP, struct.unpack('<I', uc.mem_read(sp, 4))[0])
    uc.hook_add(UC_HOOK_CODE, veteran)
    selections = []
    for index in (-2, -1, *range(18)):
        probe.write(unit+0x138, '<i', index)
        probe.write(stack, '<II', 0x10000000, 0)
        uc.reg_write(UC_X86_REG_ECX, unit)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.emu_start(0x746CD0, 0x10000000, count=10000)
        value = uc.reg_read(UC_X86_REG_EAX)
        value = value if value < 2**31 else value-2**32
        assert value == turret_weapon_index(index)
        assert uc.reg_read(UC_X86_REG_ESP) == stack+8
        selections.append(dict(current=index, selected=value))
    getters, flhs = [], []
    position = (1536, 2048, 0)
    probe.write(render, '<iii', *position)
    for index, elite, elite_present in itertools.product(range(18), (False, True), (False, True)):
        normal, upgraded = typ+0x898+index*28, typ+0xA94+index*28
        normal_flh, elite_flh = (64+index*10, 48-index, 180+index), (70+index*10, 55-index, 200+index)
        probe.write(normal, '<Iiii', 0x20010000+index*4, *normal_flh)
        probe.write(upgraded, '<Iiii', 0x20011000+index*4 if elite_present else 0, *elite_flh)
        probe.write(stack, '<II', 0x10000000, index)
        uc.reg_write(UC_X86_REG_ECX, unit)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.emu_start(0x70E140, 0x10000000, count=10000)
        selected = upgraded if elite and elite_present else normal
        assert uc.reg_read(UC_X86_REG_EAX) == selected
        assert uc.reg_read(UC_X86_REG_ESP) == stack+8
        getters.append(dict(index=index, elite=elite, elite_present=elite_present,
                            selected=hex(selected)))
        flh = elite_flh if elite and elite_present else normal_flh
        for angle in range(0, 65536, 8192):
            probe.write(heading, '<I', angle)
            probe.write(stack, '<IIIiii', 0x10000000, out, index, 0, 0, 0)
            uc.reg_write(UC_X86_REG_ECX, unit)
            uc.reg_write(UC_X86_REG_ESP, stack)
            uc.emu_start(0x6F3AD0, 0x10000000, count=100000)
            actual = struct.unpack('<iii', uc.mem_read(out, 12))
            assert actual == muzzle_coords(position, flh, angle)
            assert uc.reg_read(UC_X86_REG_ESP) == stack+24
            flhs.append(dict(index=index, elite=elite, elite_present=elite_present,
                             angle=angle, flh=flh, position=actual))
    (ROOT/'zizouqi/evidence/engine/multiweapon-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Original Unit SelectWeapon multi-turret/non-gattling branch, GetWeapon with '
              'original array accessors, and connected GetFLH; veteran/type/heading/render '
              'queries are fixtures; no locomotor matrix or passenger mode transition',
        selections=selections, getters=getters, flhs=flhs), indent=2)+'\n', encoding='utf-8')
    print(f'{len(selections)} multiple-turret selections, {len(getters)} weapon lookups '
          f'and {len(flhs)} connected FLH current-EXE cases matched')


if __name__ == '__main__':
    main()
