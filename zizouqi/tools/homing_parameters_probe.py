"""Execute local constructor defaults and selected original INI read blocks."""
import hashlib
import json
import struct

from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDI,
                              UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP)

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack, obj = probe.emulator, 0x30010000, 0x20005000
    uc.reg_write(UC_X86_REG_ESI, obj)
    uc.reg_write(UC_X86_REG_ESP, stack)
    uc.emu_start(0x46BBCE, 0x46BCC2, count=1000)
    defaults = dict(acceleration=struct.unpack('<i', uc.mem_read(obj+0x2D0, 4))[0],
        course_lock_duration=struct.unpack('<i', uc.mem_read(obj+0x2E0, 4))[0],
        very_high=bool(uc.mem_read(obj+0x299, 1)[0]),
        level=bool(uc.mem_read(obj+0x29D, 1)[0]))
    assert defaults == dict(acceleration=3, course_lock_duration=0, very_high=False, level=False)
    uc.reg_write(UC_X86_REG_ESI, obj)
    uc.reg_write(UC_X86_REG_EBX, 0)
    uc.emu_start(0x665DAC, 0x665DD3, count=1000)
    defaults['missile_rot_variation'] = struct.unpack('<d', uc.mem_read(obj+0x598, 8))[0]
    defaults['missile_safety_altitude'] = struct.unpack('<i', uc.mem_read(obj+0x5A0, 4))[0]
    assert defaults['missile_rot_variation'] == .25
    assert defaults['missile_safety_altitude'] == 500
    result, calls = None, []
    def read(uc, address, size, data):
        if address not in (0x5276D0, 0x5295F0):
            return
        sp = uc.reg_read(UC_X86_REG_ESP)
        ret, section, key, default = struct.unpack('<IIII', uc.mem_read(sp, 16))
        text = bytes(uc.mem_read(key, 64)).split(b'\0')[0].decode('ascii')
        if address == 0x5295F0:
            default &= 255
        calls.append(dict(key=text, default=default, section=section))
        uc.reg_write(UC_X86_REG_EAX, (default if result is None else result) & 0xFFFFFFFF)
        uc.reg_write(UC_X86_REG_ESP, sp+16)
        uc.reg_write(UC_X86_REG_EIP, ret)
    uc.hook_add(UC_HOOK_CODE, read)
    records = []
    for key, offset, initial, start, end, fmt in (
            ('CourseLockDuration', 0x2E0, 0, 0x46BF41, 0x46BF5B, '<i'),
            ('Acceleration', 0x2D0, 3, 0x46BF7C, 0x46BF96, '<i'),
            ('VeryHigh', 0x299, 0, 0x46C032, 0x46C052, '<B'),
            ('Level', 0x29D, 0, 0x46C080, 0x46C0A0, '<B')):
        for result in ((None, 0, 1) if fmt == '<B' else (None, -1, 0, 1, 8, 200)):
            probe.write(obj+offset, fmt, initial)
            uc.reg_write(UC_X86_REG_ESI, obj)
            uc.reg_write(UC_X86_REG_EBX, 0x20001000)
            uc.reg_write(UC_X86_REG_EDI, 0x20002000)
            uc.reg_write(UC_X86_REG_ESP, stack)
            calls.clear()
            uc.emu_start(start, end, count=1000)
            actual = struct.unpack(fmt, uc.mem_read(obj+offset, struct.calcsize(fmt)))[0]
            assert actual == (initial if result is None else result)
            assert len(calls) == 1 and calls[0]['key'] == key
            assert calls[0]['default'] == initial
            assert uc.reg_read(UC_X86_REG_ESP) == stack
            records.append(dict(key=key, supplied=result, actual=actual, calls=list(calls)))
    (ROOT/'zizouqi/evidence/engine/homing-parameters-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(), defaults=defaults,
        scope='Local constructor initialization blocks plus original field reads; INI callbacks '
              'supply values or preserve passed defaults; parser itself is not emulated',
        records=records), indent=2)+'\n', encoding='utf-8')
    print(f'{len(records)} current-EXE homing parameter reads and constructor defaults matched')


if __name__ == '__main__':
    main()
