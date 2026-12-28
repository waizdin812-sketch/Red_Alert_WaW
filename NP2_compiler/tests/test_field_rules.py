"""Exercise installed x86 paths and their on-disk compatibility."""
import shutil
import struct

import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_ESI
from NP2_compiler.compiler import release_image
from NP2_compiler.patch import animation_damage_record as damage
from NP2_compiler.patch.damage_guards import quiet_radiation, parachute_mutation
from NP2_compiler.patch.field_rules import particle_faces
from NP2_compiler.patch import no_power_radar


@pytest.mark.parametrize('first', [quiet_radiation, damage])
def test_radiation_stacks_with_ownership(tmp_path, first):
    target = tmp_path / 'game.exe'
    shutil.copyfile(release_image(), target)
    second = damage if first is quiet_radiation else quiet_radiation
    for patch in [first, second, parachute_mutation, particle_faces, no_power_radar]:
        result = patch.apply(target)
        assert result['success'], result
        assert patch.is_applied(target)
    assert first.is_applied(target)
    assert quiet_radiation.remove(target)['success']
    assert damage.is_applied(target)


def execute(patch, setup):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0x400000, 0x400000)
    uc.mem_map(0x10000000, 0x10000)
    data, labels = patch.build(0x10000000)
    uc.mem_write(0x10000000, data)
    uc.reg_write(UC_X86_REG_ESP, 0x600000)
    uc.reg_write(UC_X86_REG_ECX, 0x610000)
    uc.reg_write(UC_X86_REG_ESI, 0x610000)
    setup(uc, labels)
    return uc.reg_read(UC_X86_REG_EIP)


@pytest.mark.parametrize('path,offset,skip,native', [
    ('team', 0x20, 0x4d7458, 0x4d744c), ('unit', 0xc8, 0x702bfe, 0x702a38)])
@pytest.mark.parametrize('same', [True, False])
def test_radiation_only_blocks_matching_damage(path, offset, skip, native, same):
    def setup(uc, labels):
        uc.emu_start(labels['start'], 0x4da61f, count=12)
        uc.reg_write(UC_X86_REG_ESP, 0x600000)
        uc.mem_write(0x600000 + offset, struct.pack('<I', 0x600014 if same else 0x600018))
        uc.emu_start(labels[path], skip if same else native, count=15)
    assert execute(quiet_radiation, setup) == (skip if same else native)


@pytest.mark.parametrize('state,death,blocked', [(0x84,9,True),(0x8d,9,True),(0x84,1,False),(0,9,False)])
def test_mutation_parachute_state(state, death, blocked):
    stop = 0x620000 if blocked else 0x517fa6
    def setup(uc, labels):
        uc.mem_write(0x600000, struct.pack('<4I', 0x620000, 0, 0, 0x630000))
        uc.mem_write(0x630120, struct.pack('<I', death))
        if state:
            uc.mem_write(0x610000 + state, bytes([1]))
        uc.emu_start(labels['guard'], stop, count=24)
        assert uc.reg_read(UC_X86_REG_ESP) == (0x600020 if blocked else 0x5fff40)
    assert execute(parachute_mutation, setup) == stop
