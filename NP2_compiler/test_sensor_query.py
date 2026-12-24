"""Exercise the NPSE query stub and its embedded C detector on a synthetic map."""
import struct

import pytest

from launcher_lib.core.patch import sensor_separation as sonar
from NP2_compiler.compiler import export_game, release_image


def test_sensor_export_and_reenable(tmp_path):
    output = tmp_path / 'sensors.exe'
    export_game(release_image(), output, '359', {'sensor_separation', 'building_unit_change'})
    assert b'SensorsAntiCloak\0' in output.read_bytes()
    assert sonar.is_applied(output)
    assert sonar.remove(output)['success']
    assert not sonar.is_applied(output)
    assert sonar.apply(output)['success']
    assert sonar.is_applied(output)


@pytest.mark.parametrize('underwater,state,flags,distance,owner,transport,cloakgen,expected', [
    (0, 2, 0x200, 3, 1, 0, 0, 1),
    (0, 1, 0x200, 3, 1, 0, 0, 1),
    (0, 2, 0x100, 3, 1, 0, 0, 0),
    (0, 2, 0x200, 6, 1, 0, 0, 0),
    (0, 2, 0x200, 3, 2, 0, 0, 0),
    (0, 2, 0x200, 3, 1, 1, 0, 0),
    (1, 2, 0x200, 3, 1, 0, 0, 0),
    (1, 2, 0x100, 3, 1, 0, 0, 1),
    (0, 0, 0x200, 3, 1, 0, 0, 0),
    (0, 0, 0x200, 3, 1, 0, 1, 1),
    (0, 0, 0x100, 3, 1, 0, 1, 0),
    (0, 0, 0x200, 8, 1, 0, 1, 0),
    (0, 2, 0x300, 3, 1, 0, 0, 1),
    (1, 2, 0x300, 3, 1, 0, 0, 1),
])
def test_detector(underwater, state, flags, distance, owner, transport, cloakgen, expected):
    uc = pytest.importorskip('unicorn')
    from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ESP

    base, end, stack = 0x1200000, 0x10FFF0, 0x10E000
    target, detector, house, cell = 0x101000, 0x102000, 0x103000, 0x104000
    table, items = 0x105000, 0x106000
    blob, _ = sonar.build_payload(base)
    cpu = uc.Uc(uc.UC_ARCH_X86, uc.UC_MODE_32)
    cpu.mem_map(base, (len(blob) + 4095) & ~4095)
    cpu.mem_map(0x100000, 0x10000)
    cpu.mem_map(0xA8E000, 4096)
    cpu.mem_write(base, blob)

    def write(address, *values):
        cpu.mem_write(address, struct.pack('<' + 'I' * len(values), *values))

    # Mock GetType as "return this". No overlapping instance/type fields here.
    write(table + 0x84, table + 0x100)
    cpu.mem_write(table + 0x100, bytes.fromhex('8bc1c3'))
    write(target, table)
    write(target + 0x21C, house)
    write(target + 0x220, state)
    write(target + 0xD69, underwater)
    write(detector, table)
    for offset in (0x6C, 0x74, 0x90):
        write(detector + offset, 1)
    write(detector + 0x9C, distance * 256)
    write(detector + 0x11C, transport)
    write(detector + 0x21C, house)
    write(detector + 0xDF4, 0x534E0006 | flags)
    write(house + 0x30, owner)
    write(cell + 0x78, (1 << owner) if cloakgen else 0)
    write(items, detector)
    write(0xA8EC7C, items)
    write(0xA8EC88, 1)
    write(stack, end, target, 1, cell)
    cpu.reg_write(UC_X86_REG_ESP, stack)
    cpu.emu_start(base + sonar.payload.META['exports']['detect'], end, count=2000)
    assert cpu.reg_read(UC_X86_REG_ESP) == stack + 4
    assert cpu.reg_read(UC_X86_REG_EAX) == expected
