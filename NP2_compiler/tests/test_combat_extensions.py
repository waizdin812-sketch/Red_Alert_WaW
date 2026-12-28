"""Exercise #359 bridges with deterministic game method stubs."""
import struct
import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
from NP2_compiler.patch import combat_extensions as ext, paralyze_deselect, emp_passengers

BASE, U, ME, SP = 0x1000000, 0x2000000, 0x2002000, 0x2010000


class Scene:
    def __init__(self, patch):
        self.u = u = Uc(UC_ARCH_X86, UC_MODE_32)
        for start, size in [(0x400000, 0x900000), (BASE, 0x20000), (U, 0x20000)]:
            u.mem_map(start, size)
        self.p = patch
        code, self.labels = patch.build(BASE)
        u.mem_write(BASE, code)
        self.calls = []
        self.mock = {}
        u.hook_add(UC_HOOK_CODE, self.on_call)
        self.write(U+0x21c, ME)

    def write(self, addr, val):
        self.u.mem_write(addr, struct.pack('<I', val))

    def read(self, addr):
        return int.from_bytes(self.u.mem_read(addr, 4), 'little')

    def on_call(self, u, addr, size, data):
        if addr in self.mock:
            self.calls.append(addr)
            value, pop = self.mock[addr]
            sp = u.reg_read(UC_X86_REG_ESP)
            u.reg_write(UC_X86_REG_EAX, value)
            u.reg_write(UC_X86_REG_EIP, self.read(sp))
            u.reg_write(UC_X86_REG_ESP, sp + 4 + pop)

    def run(self, name, end=None):
        va, raw = self.p.sites[name]
        end = end or va+len(raw)
        self.u.reg_write(UC_X86_REG_ESI, U)
        self.u.reg_write(UC_X86_REG_ESP, SP)
        self.u.emu_start(self.labels[name], end, count=5000)
        assert self.u.reg_read(UC_X86_REG_EIP) == end
        assert self.u.reg_read(UC_X86_REG_ESP) == SP


def test_sensor_per_draw_not_per_frame():
    s = Scene(ext.team_sensor)
    s.mock = {0x50b730:(0,0), 0x4dc340:(0,0)}
    for _ in range(2):
        s.run('begin')
        for team in (1,1,2,0,2):
            s.write(U+0x5d4,team)
            s.run('draw')
    assert s.calls.count(0x4dc340)==6
    s.mock[0x50b730]=(1,0)
    s.run('draw')
    s.run('draw')
    assert s.calls.count(0x4dc340)==8


@pytest.mark.parametrize('removed', [0,1])
def test_spawn_owner_survives_temporary_detach(removed):
    s=Scene(ext.spawn_cloak)
    s.write(SP+0x28,removed)
    s.write(U+0x2d4,ME)
    s.run('owner')
    assert s.read(U+0x2d4)==(0 if removed else ME)
    s.write(ME+0x48,1)
    s.write(ME+0x3c,ME+0x200)
    s.write(ME+0x200,ME+0x300)
    s.write(ME+0x300,U)
    s.u.reg_write(UC_X86_REG_ECX,ME)
    s.u.reg_write(UC_X86_REG_EBP,U)
    s.mock[0x6b7c60]=(0,4)
    s.run('manager')
    assert len(s.calls)==removed
    # The owner itself is not in its spawnee array. Passing it to native
    # UnlinkPointer during cloaking would kill every aircraft in the group.
    s.write(ME+0x24,U)
    s.write(ME+0x48,0)
    s.u.reg_write(UC_X86_REG_ECX,ME)
    s.run('manager')
    assert len(s.calls)==2*removed
    s.u.reg_write(UC_X86_REG_EBP,U+0x400)
    s.u.reg_write(UC_X86_REG_ECX,ME)
    s.run('manager')
    assert len(s.calls)==2*removed+1


@pytest.mark.parametrize('duration',[0,15])
@pytest.mark.parametrize('opt_in',[False,True])
def test_passengers_depend_on_active_emp(duration,opt_in):
    s=Scene(emp_passengers._patch)
    s.u.reg_write(UC_X86_REG_EAX,ME)
    s.write(ME+0x92,0xe701 if opt_in else 0xe700)
    s.write(ME+0x504,duration)
    s.run('fire',0x6fc0df if duration and opt_in else None)


@pytest.mark.parametrize('decloak',[0,1])
def test_warhead_decloak(decloak):
    s=Scene(paralyze_deselect._patch)
    s.write(SP+0xd0,ME)
    s.write(0x887048,ME)
    s.write(U,ME)
    s.write(ME+0xfc,ME+0x400)
    s.mock={0x5295f0:(decloak,12), ME+0x400:(0,0)}
    s.run('damage')
    assert s.calls.count(ME+0x400)==decloak


@pytest.mark.parametrize('ticks',[30,32767])
def test_parasite_only_deselects_at_attachment(ticks):
    s=Scene(paralyze_deselect._patch)
    attacker,slot,gun,wh=ME+0x400,ME+0x500,ME+0x600,ME+0x800
    s.u.reg_write(UC_X86_REG_EBP,ME)
    s.u.reg_write(UC_X86_REG_ECX,attacker)
    s.write(attacker,ME+0x1000)
    s.write(ME+0x13f8,ME+0x2000)
    s.write(slot,gun)
    s.write(gun+0xac,wh)
    s.write(wh+0x170,ticks)
    s.write(ME+0x83,1)
    s.write(ME+0x21c,ME+0x3000)
    s.write(ME+0x31ed,1)
    s.write(ME,ME+0x4000)
    s.write(ME+0x4150,ME+0x5000)
    s.mock={ME+0x2000:(slot,4),ME+0x5000:(0,0)}
    s.run('attach')
    assert s.calls.count(ME+0x5000)==int(ticks==32767)

@pytest.mark.parametrize('limited', [False, True])
def test_super_grant_and_sidebar(limited):
    s = Scene(ext.super_limits)
    s.write(U+0x28, ME+0x400)
    s.write(U+0x2c, ME)
    s.write(ME+0x460, 17)
    s.write(0x887048, ME if limited else 0)
    s.write(U+0x3c, 2)
    s.write(U+0x44, 3)
    s.mock = {0x5276d0:(2,12), 0x6cbee0:(11,0)}
    s.u.reg_write(UC_X86_REG_ECX, U)
    s.run('icon')
    assert s.read(SP+0x38) == (0 if limited else 11)
    assert s.u.reg_read(UC_X86_REG_BL) == int(limited)
    s.u.reg_write(UC_X86_REG_ECX, ME+0x400)
    s.run('grant')
    assert s.u.reg_read(UC_X86_REG_EDX) == (0 if limited else 17)
    assert s.read(U+0x44) == 3
