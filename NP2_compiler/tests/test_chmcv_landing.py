"""Self-deploy preview must leave Jumpjet's reservation intact on return."""
import struct

import pytest

from NP2_compiler.compiler import export_game, release_image
from NP2_compiler.patch.fix_rng import _layout, _va_offset
from NP2_compiler.patch.patch_exe import DEFAULT_PATCH_LIST, PATCHES

NAME = 'chmcv_landing'


def preview(image, *, unit_id=b'CHMCV', booked=1, on_bridge=False, allowed=True,
            phase=4, ground_layer=True, repeats=1, stop=False, replace_loco=False):
    """Run the original preview and NP2 marking code with a one-cell map fixture."""
    uc = pytest.importorskip('unicorn')
    from unicorn import x86_const as x86

    cpu = uc.Uc(uc.UC_ARCH_X86, uc.UC_MODE_32)
    cpu.mem_map(0x400000, 0xA00000)
    cpu.mem_map(0x100000, 0x10000)
    unit, kind, loco, cell, building, vtable, stack = (
        0x101000, 0x102000, 0x103004, 0x104000, 0x105000, 0x106000, 0x10F000)

    def put(addr, n):
        cpu.mem_write(addr, struct.pack('<I', n))

    def get(addr):
        return int.from_bytes(cpu.mem_read(addr, 4), 'little')

    def copy_code(va, length):
        off = _va_offset(image, va)
        cpu.mem_write(va, image[off:off + length])

    for va, count in [(0x73FF56, 0x90), (0x54D930, 0xCE), (0x7441B0, 0xC0),
                      (0x54B4D0, 0x6E),
                      (0xC2F81C, 0xC9), (0x7F5C70, 0x130), (0x7ECD68, 0xA0)]:
        copy_code(va, count)
    for name, size, rva, _, raw, _ in _layout(image)[6]:
        if name == b'.chland':
            cpu.mem_write(0x400000 + rva, image[raw:raw + size])

    put(unit, 0x7F5C70)
    put(unit + 0x674, loco)
    put(unit + 0x6C4, kind)
    cpu.mem_write(kind + 0x24, unit_id + b'\0')
    put(kind + 0x404, building)
    put(building, vtable)
    put(loco, 0x7ECD68)
    put(loco + 8, unit)
    put(loco + 0x48, 1)
    put(loco + 0x4C, phase)
    put(loco + 0x8C, booked)
    cpu.mem_write(loco + 0x3C, struct.pack('<iii', 37248, 36992, 416))
    cpu.mem_write(unit + 0x9C, struct.pack('<iii', 37248, 36992, 601))
    put(cell + 0x140, 0x100 if on_bridge else 0)
    layer = cell + (0x128 if on_bridge else 0x124)
    put(layer, 0x82 | (32 if booked else 0))
    put(0xB1D0AC, 208)
    # Map::GetCellAt, GetCellFloorHeight, BuildingType placement result.
    cpu.mem_write(0x565730, b'\xb8' + struct.pack('<I', cell) + b'\xc2\x04\x00')
    cpu.mem_write(0x578080, b'\xb8' + struct.pack('<I', 0 if on_bridge else 416) + b'\xc2\x04\x00')
    put(vtable + 0xA8, 0x107000)
    cpu.mem_write(0x107000, b'\xb0' + bytes([int(allowed)]) + b'\xc2\x08\x00')
    # Unit::Mark updates map occupancy only when listed on the ground layer.
    put(0x7F5C70 + 0x124, 0x107100)
    cpu.mem_write(0x107100, bytes.fromhex('c20400'))
    checked = []

    def surrounding_calls(machine, addr, size, _):
        if addr == 0x107000:
            checked.append(get(layer))
            if replace_loco:
                put(loco + 0x200, 0x7ECD68)
                put(loco + 0x208, unit)
                put(unit + 0x674, loco + 0x200)
        elif addr == 0x107100 and ground_layer:
            mode = get(machine.reg_read(x86.UC_X86_REG_ESP) + 4)
            put(layer, get(layer) | 32 if mode else get(layer) & ~32)

    cpu.hook_add(uc.UC_HOOK_CODE, surrounding_calls, begin=0x107000, end=0x107100)
    regs = {x86.UC_X86_REG_ESP: stack, x86.UC_X86_REG_ESI: unit,
            x86.UC_X86_REG_EDI: unit, x86.UC_X86_REG_EBX: 4, x86.UC_X86_REG_EBP: 123}
    for reg, value in regs.items():
        cpu.reg_write(reg, value)
    for _ in range(repeats):
        put(stack + 0x24, 0x00900091)
        put(stack + 0x28, 4)
        cpu.emu_start(0x73FF56, 0x73FFDF, count=550)
        assert cpu.reg_read(x86.UC_X86_REG_EIP) == 0x73FFDF
        assert all(cpu.reg_read(r) == v for r, v in regs.items())
        assert get(stack + 0x28) == (4 if allowed else 30)
        assert get(stack + 0x24) == 0x00900091
    assert checked == [0x82] * repeats
    if replace_loco:
        assert get(loco + 0x8C) == 0
        return get(loco + 0x28C), get(layer)
    assert get(unit + 0x674) == loco
    if stop:
        # Stop_Moving releases its reservation before asking for a free cell.
        put(stack + 4, loco)
        cpu.emu_start(0x54B4D0, 0x54B53E, count=250)
        assert cpu.reg_read(x86.UC_X86_REG_EIP) == 0x54B53E
    return get(loco + 0x8C), get(layer)


def test_vanilla_preview_leaves_stale_occupancy():
    assert preview(release_image().read_bytes()) == (0, 0xA2)


@pytest.fixture(scope='module')
def fixed(tmp_path_factory):
    path = tmp_path_factory.mktemp('landing') / 'gamemd.exe'
    assert NAME in PATCHES, 'self-deploy reservation repair is missing'
    export_game(release_image(), path, '5903', [NAME])
    return path.read_bytes()


@pytest.mark.parametrize('allowed', [False, True])
@pytest.mark.parametrize('ground_layer,on_bridge', [(True, False), (False, False), (True, True)])
def test_preserve_reservation(fixed, allowed, ground_layer, on_bridge):
    assert preview(fixed, allowed=allowed, ground_layer=ground_layer,
                   on_bridge=on_bridge, repeats=3) == (1, 0xA2)


@pytest.mark.parametrize('on_bridge', [False, True])
def test_next_stop_releases_the_selected_units_own_cell(fixed, on_bridge):
    args = dict(stop=True, on_bridge=on_bridge)
    # With no preview the original client can free the cell. Adding an extra
    # local preview must leave the next synchronized query in exactly that state.
    stock = release_image().read_bytes()
    assert preview(stock, repeats=0, **args) == (0, 0x82)
    assert preview(stock, repeats=1, **args) == (0, 0xA2)
    assert preview(fixed, repeats=3, **args) == (0, 0x82)


def test_reservation_is_not_transferred_to_a_different_locomotor(fixed):
    assert preview(fixed, replace_loco=True, ground_layer=False) == (0, 0x82)


@pytest.mark.parametrize('args', [
    dict(unit_id=b'CHMCV2'), dict(unit_id=b'SCHP'),
    dict(booked=0, ground_layer=False), dict(phase=0),
])
def test_other_cases_keep_native_behavior(fixed, args):
    assert preview(fixed, **args) == preview(release_image().read_bytes(), **args)


def test_export_detection_removal_and_conflict(tmp_path):
    assert NAME not in DEFAULT_PATCH_LIST
    assert NAME in PATCHES, 'self-deploy reservation repair is missing'
    patch = PATCHES[NAME]
    target = tmp_path / 'game.exe'
    export_game(release_image(), target, '5903', [NAME])
    assert patch.is_applied(target, strict=True)
    assert 'chmcv_deploy_facing' not in PATCHES
    original = target.read_bytes()
    assert patch.apply(target)['patches_applied'] == 0
    assert patch.remove(target)['success']
    assert not patch.is_applied(target)
    assert preview(target.read_bytes()) == (0, 0xA2)
    assert patch.apply(target)['success']
    assert target.read_bytes() == original
    data = bytearray(original)
    data[_va_offset(data, 0x73FF9C)] ^= 1
    target.write_bytes(data)
    assert not patch.is_applied(target)
    assert not patch.apply(target)['success']
    assert target.read_bytes() == data
