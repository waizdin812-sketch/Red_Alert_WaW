"""Execute ordinary Receive/RemoveGunner with original state mapping helpers."""
import hashlib
import itertools
import json
import struct

from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.weapons import gunner_weapon_state


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack = probe.emulator, 0x30010000
    vehicle, typ, passenger, passenger_type, vv, pv = (
        0x20005000, 0x20006000, 0x20008000, 0x20009000, 0x2000B000, 0x2000C000)
    probe.write(vehicle, '<I', vv)
    probe.write(passenger, '<I', pv)
    for vtable, address, result in ((vv, 0x10000100, typ), (pv, 0x10000120, passenger_type)):
        probe.write(vtable+0x84, '<I', address)
        uc.mem_write(address, b'\xb8'+struct.pack('<I', result)+b'\xc3')
    mapping = tuple((i*7+3) % 18 for i in range(18))
    for index, value in enumerate(mapping):
        probe.write(typ+0x814+index*4, '<i', value)
    # Timed-bomb transfer is a separate path and is deliberately absent here.
    probe.write(vehicle+0x274, '<I', 0)
    probe.write(passenger+0x274, '<I', 0)
    records = []
    for mode, charge, before in itertools.product(
            (-2, -1, *range(18), 18, 100), (False, True), ((0, 0), (5, 9), (-1, -1))):
        for action, address, argument in (
                ('receive', 0x746420, passenger), ('remove', 0x7464E0, passenger),
                ('remove_null', 0x7464E0, 0)):
            probe.write(typ+0x810, '<B', charge)
            probe.write(passenger_type+0x688, '<i', mode)
            probe.write(vehicle+0x138, '<i', before[0])
            probe.write(vehicle+0x124, '<i', before[1])
            probe.write(stack, '<II', 0x10000000, argument)
            uc.reg_write(UC_X86_REG_ECX, vehicle)
            uc.reg_write(UC_X86_REG_ESP, stack)
            uc.emu_start(address, 0x10000000, count=10000)
            actual = (struct.unpack('<i', uc.mem_read(vehicle+0x138, 4))[0],
                      struct.unpack('<i', uc.mem_read(vehicle+0x124, 4))[0])
            expected = gunner_weapon_state(mode if action == 'receive' else 0,
                                           mapping, *before, charge_turret=charge)
            assert actual == expected, (mode, charge, before, action, actual, expected)
            assert uc.reg_read(UC_X86_REG_ESP) == stack+8
            records.append(dict(mode=mode, charge=charge, before=before, action=action, result=actual))
    (ROOT/'zizouqi/evidence/engine/gunner-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Complete Unit ReceiveGunner/RemoveGunner with no timed bomb; original '
              '0x70DC70 and 0x7178B0 execute; type virtual queries are fixtures; '
              'passenger container and bomb transfer are excluded',
        mapping=mapping, records=records), indent=2)+'\n', encoding='utf-8')
    print(f'{len(records)} current-EXE ordinary gunner transition cases matched')


if __name__ == '__main__':
    main()
