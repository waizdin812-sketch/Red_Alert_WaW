"""Execute relocated #359 decision points, stubbing only surrounding game calls."""
import struct

import pytest

from NP2_compiler.compiler import export_game, release_image
from NP2_compiler.patch import building_unit_change as buildings
from NP2_compiler.patch import combat_rules as rules
from NP2_compiler.patch import emp_passengers, paralyze_deselect

uc = pytest.importorskip('unicorn')
from unicorn.x86_const import (
    UC_X86_REG_EAX as AX, UC_X86_REG_EBX as BX, UC_X86_REG_ECX as CX, UC_X86_REG_EDX as DX,
    UC_X86_REG_ESI as SI, UC_X86_REG_EDI as DI, UC_X86_REG_ESP as SP,
    UC_X86_REG_EBP as BP, UC_X86_REG_EIP as IP,
)

BASE, STACK, END = 0x1200000, 0x180000, 0x190000
OBJ, HOUSE, WH, VTABLE, TYPE = range(0x101000, 0x106000, 0x1000)


class Machine:
    def __init__(self, build):
        self.cpu = uc.Uc(uc.UC_ARCH_X86, uc.UC_MODE_32)
        self.cpu.mem_map(0x100000, 0x1200000)
        blob, self.entries = build(BASE)
        self.cpu.mem_write(BASE, blob)
        self.set(SP, STACK)
        self.set(SI, OBJ)
        self.write(OBJ, VTABLE)
        self.write(OBJ + 0x21C, HOUSE)
        self.write(0x887048, 0x110000)

    def write(self, address, *words):
        self.cpu.mem_write(address, struct.pack('<' + 'I' * len(words), *words))

    def read(self, address):
        return int.from_bytes(self.cpu.mem_read(address, 4), 'little')

    def code(self, address, data):
        self.cpu.mem_write(address, bytes.fromhex(data))

    def set(self, register, value):
        self.cpu.reg_write(register, value)

    def run(self, entry, stop, stack=STACK):
        self.cpu.emu_start(self.entries[entry], stop, count=5000)
        assert self.cpu.reg_read(IP) == stop
        assert self.cpu.reg_read(SP) == stack


@pytest.mark.parametrize('phase', [4, 5, 6, 7, 8, 9, 10])
@pytest.mark.parametrize('vt', [0x7E22A4, 0x7F5C70])
@pytest.mark.parametrize('enabled', [0, 1])
def test_new_target(phase, vt, enabled):
    # V2 runs later in TechnoClass::SetTarget. A strafing aircraft with
    # an enabled projectile skips the reset. Ground vehicles always replay
    # the original store. Neither continuation clears MissionStatus here.
    m = Machine(rules.strafe_retarget.build)
    m.write(OBJ, vt)
    m.write(OBJ + 0xAC, 1)
    m.write(OBJ + 0xBC, phase)
    m.write(OBJ + 0x2FC, 123)
    m.set(BX, 0)
    m.set(DI, HOUSE)
    m.write(vt + 0x2E4, END)
    m.code(END, '31c0 c20400')
    m.write(vt + 0x3F8, END + 16)
    m.code(END + 16, 'b800401000 c20400')  # &weapon slot at VTABLE
    m.write(VTABLE, WH)
    m.write(WH + 0xA0, TYPE)
    m.code(0x5295F0, '8b442404 a300001100 b0%02x c20c00' % enabled)
    airplane = vt == 0x7E22A4 and 6 <= phase <= 9
    retained = airplane and enabled
    m.run('change', 0x6FCE4B if retained else 0x6FCE46)
    assert m.read(0x110000) == (TYPE + 0x24 if airplane else 0)
    assert m.read(OBJ + 0x2FC) == (123 if retained else 0)
    assert m.read(OBJ + 0xBC) == phase
    assert m.cpu.reg_read(DI) == HOUSE


@pytest.mark.parametrize('enabled,remaining', [(0, 10), (1, 10), (1, 0)])
def test_passenger_uses_accepted_timer(enabled, remaining):
    m = Machine(emp_passengers._image)
    m.write(STACK + 0x30, WH)
    m.write(WH + 0x16F, enabled)
    m.set(DI, TYPE)
    m.write(TYPE, remaining)
    m.run('emp', 0xB99154)
    assert m.read(OBJ + 0x504) == remaining
    m.set(AX, OBJ)
    m.run('fire', 0x6FC0DF if enabled and remaining else 0x6FC5CD)
    m.set(AX, HOUSE)  # transferred to another vehicle
    m.run('fire', 0x6FC5CD)


@pytest.mark.parametrize('immune', [0, 1])
@pytest.mark.parametrize('source', ['upgrade', 'crate'])
def test_cloak_grant(source, immune):
    m = Machine(rules.cloak_immunity.build)
    m.code(0xC2E90C, '8bc1c3')
    m.set(DX, OBJ)
    m.write(OBJ + 0xE5, immune)
    m.code(0xC2F5FE, '84c97508 fec1 888ed2030000')
    m.run(source, 0xC2F60A if source == 'upgrade' else 0x482956)
    assert m.read(OBJ + 0x3D2) == 1 - immune


@pytest.mark.parametrize('duration', [0, 50, 32767])
def test_attach_calls_deselect_only_for_lock(duration):
    m = Machine(paralyze_deselect._build)
    m.set(CX, TYPE)
    m.set(BP, OBJ)
    m.write(TYPE, VTABLE)
    m.write(VTABLE + 0x3F8, END)
    m.code(END, '8bc1c20400')
    m.write(VTABLE + 0xAC, WH)
    m.write(WH + 0x170, duration)
    m.write(HOUSE + 0x1ED, 1)
    m.write(OBJ + 0x82, 0x101)
    m.write(VTABLE + 0x150, END + 16)
    m.code(END + 16, 'c6818300000000c3')
    m.run('attach', 0x62AB34)
    assert m.read(OBJ + 0x82) == (1 if duration == 32767 else 0x101)


@pytest.mark.parametrize('enabled', [0, 1])
def test_damage_reveal(enabled):
    m = Machine(paralyze_deselect._build)
    m.write(STACK + 0xD0, WH)
    m.code(0x5295F0, '8b442404 a300001100 b0%02x c20c00' % enabled)
    m.write(VTABLE + 0xFC, END)
    m.code(END, 'ff4140c3')
    m.run('damage', 0x702823)
    assert m.read(0x110000) == WH + 0x24
    assert m.read(OBJ + 0x40) == enabled


@pytest.mark.parametrize('enabled', [0, 1])
def test_bounty_uses_victim_section(enabled):
    m = Machine(rules.bounty_rules.build)
    m.write(STACK, OBJ)
    m.write(VTABLE + 0x84, END)
    m.code(END, '8bc1c3')
    m.set(DX, TYPE)
    m.set(SI, HOUSE)
    m.set(AX, 7)
    m.write(TYPE + 0xBC, 7)
    m.code(0x5295F0, '8b442404 a300001100 b0%02x c20c00' % enabled)
    m.run('civilian', 0xB95E51 if enabled else 0xB95E55)
    assert m.read(0x110000) == OBJ + 0x24


def test_tower_payout_owner():
    m = Machine(rules.bounty_rules.build)
    m.write(OBJ, 0x7E3EBC)
    m.write(STACK + 0xDC, OBJ)
    m.run('recipient', 0xB95D47)
    assert m.cpu.reg_read(DI) == HOUSE


@pytest.mark.parametrize('patch', [rules.cloak_immunity, rules.strafe_retarget, rules.bounty_rules])
def test_reenable(patch, tmp_path):
    target = tmp_path / 'out.exe'
    export_game(release_image(), target, '359', {patch.NAME})
    assert patch.remove(target)['success']
    assert not patch.is_applied(target)
    assert patch.apply(target)['success']
    assert patch.is_applied(target)


def building_machine(vehicle, human, production):
    def build(base):
        return buildings._image(base), {
            name: base + offset for name, offset in buildings.payload.META['exports'].items()
        }

    m = Machine(build)
    tower, items, key, source, dest = 0x111000, 0x112000, 0x113000, 0x114000, 0x115000
    types = 0xA83CE0 if vehicle else 0xA8E348
    m.write(types + 4, items)
    m.write(types + 16, 2)
    m.write(items, source, dest, tower, OBJ)
    m.write(0xA8EC7C, items + 12)
    m.write(0xA8EC88, 1)
    m.write(HOUSE + 0x6C, items + 8)
    m.write(HOUSE + 0x78, 1)
    m.write(tower, 0x7E3EBC)
    m.write(tower + 0x520, TYPE)
    for unit in [tower, OBJ]:
        m.write(unit + 0x21C, HOUSE)
        m.write(unit + 0x6C, 50)
        m.write(unit + 0x74, 1)
        m.write(unit + 0x90, 1)
    m.write(OBJ, 0x7F5C70 if vehicle else 0x7EB058)
    m.write(OBJ + 0xAC, 2)
    m.write(OBJ + (0x6C4 if vehicle else 0x6C0), source)
    for t, letter, hp in [(source, 65, 100), (dest, 66, 200)]:
        m.write(t, 0x7F6218 if vehicle else 0x7EB610)
        m.write(t + 0x24, letter)
        m.write(t + 0xA0, hp)
    m.cpu.mem_write(key, (b'ProductionChangeTo.' if production else b'UnitChangeTo.') + b'A\0')
    m.code(0x50B730, 'b0%02x c3' % human)
    m.code(0x526960, 'b801000000 c20400')
    m.code(0x526CC0, 'b800301100 c20800')
    m.code(0x528A10, '8b442410 c70042000000 c21400')
    m.code(0x7C8D20, '8b442404 8b542408 8b00 2b02 c3')
    for fn in [0x502A80, 0x5025F0]:
        m.code(fn, 'c20800')
    for fn in [0x4FF550, 0x4FF700]:
        m.code(fn, 'c20400')
    m.set(CX, HOUSE)
    return m, tower, source, dest


@pytest.mark.parametrize('vehicle', [False, True])
@pytest.mark.parametrize('human', [0, 1])
def test_placement_converts_in_place(vehicle, human):
    m, tower, source, dest = building_machine(vehicle, human, False)
    m.write(STACK, END, tower, 0)
    m.run('building_register_hook', END, STACK + 12)
    assert m.read(OBJ + (0x6C4 if vehicle else 0x6C0)) == (dest if human else source)
    assert m.read(OBJ + 0x6C) == (100 if human else 50)
    assert m.read(OBJ + 0xAC) == 2


@pytest.mark.parametrize('vehicle', [False, True])
@pytest.mark.parametrize('human,hide', [(1, True), (1, False), (0, True), (0, False)])
def test_can_build_passes_original_prerequisites(vehicle, human, hide):
    m, tower, source, dest = building_machine(vehicle, human, True)
    candidate = source if hide else dest
    m.write(STACK, END, candidate, 1, 0)
    if hide and human:
        m.run('can_build_hook', END, STACK + 16)
        assert m.cpu.reg_read(AX) == 0
    else:
        m.run('can_build_hook', 0x4F7877, STACK - 0x3C)
        assert m.read(STACK + 4) == (source if human else candidate)
        assert m.cpu.reg_read(AX) & 255 == 1


@pytest.mark.parametrize('rank', [0, 1, 2])
@pytest.mark.parametrize('eligible', [0, 1])
def test_tower_native_rank_gate(rank, eligible):
    from NP2_compiler.patch.fix_rng import _va_offset

    # Execute #359's actual rank dispatch against a building and three
    # distinct eligibility bytes. The other two ranks have the opposite flag.
    m = Machine(rules.bounty_rules.build)
    data = release_image().read_bytes()
    for address, size in [(0xB963D0, 63), (0x74FF90, 39), (0x750010, 24),
                          (0x7E2AC8, 4), (0x7E37B4, 4)]:
        start = _va_offset(data, address)
        m.cpu.mem_write(address, data[start:start + size])
    m.write(STACK + 0xDC, OBJ)
    m.write(OBJ, 0x7E3EBC)
    m.cpu.mem_write(OBJ + 0x150, struct.pack('<f', rank))
    m.write(TYPE + 0xA90, VTABLE)
    m.cpu.mem_write(VTABLE + 0x55, bytes(eligible if i == rank else 1 - eligible for i in range(3)))
    m.set(AX, TYPE)
    m.entries['rank'] = 0xB963D0
    m.run('rank', 0xB95D38)
    assert m.cpu.reg_read(AX) & 255 == eligible


@pytest.mark.parametrize('flag', [0, 1])
def test_emp_warhead_parse(flag):
    m = Machine(emp_passengers._image)
    m.set(SI, WH)
    m.set(DI, HOUSE)
    m.set(BP, WH)  # constructor receives the warhead in EBP
    m.write(WH + 0x16E, 0x4321FFFF)
    m.run('init', 0x75D020)
    assert m.read(WH + 0x16E) == 0x43210000
    m.set(BP, TYPE)  # LoadFromINI keeps the section name in EBP
    m.code(0x5295F0, 'b0%02x c20c00' % flag)
    m.run('parse', 0x75D7B2)
    assert m.read(WH + 0x16E) == 0x43210000 + flag * 256


@pytest.mark.parametrize('cloak,sub', [(1, 1), (0, 1), (1, 0), (0, 0)])
def test_sensor_channels(cloak, sub):
    from NP2_compiler.patch import sensor_separation as sensors

    m = Machine(sensors.build_payload)
    m.set(AX, 6)
    m.set(SI, HOUSE)
    m.set(BP, TYPE)
    m.code(0x5295F0, 'c20c00')
    values = {b'Sensors': 1, b'SensorsAntiCloak': cloak, b'SensorsAntiSub': sub}

    def read_flag(cpu, address, size, data):
        key = m.read(cpu.reg_read(SP) + 8)
        m.set(AX, values[bytes(cpu.mem_read(key, 20)).split(b'\0')[0]])

    m.cpu.hook_add(uc.UC_HOOK_CODE, read_flag, begin=0x5295F0, end=0x5295F0)
    m.run('config', 0x7142FB)
    assert m.read(TYPE + 0x5F0) == 6 * cloak
    assert m.read(TYPE + 0xDF4) == 0x534E0006 | sub << 8 | cloak << 9
