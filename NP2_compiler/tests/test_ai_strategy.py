"""Execute the relocated AI trigger hook with a small synthetic battlefield."""
import struct

import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EFLAGS, UC_X86_REG_EIP,
)
from NP2_compiler.patch import ai_trigger_modify as ai, ai_traffic_jam as jam
from NP2_compiler.patch.fix_rng import _va_offset
from patch_audit_baseline import baseline


class Draw:
    owner, enemy, trigger = 0x2000000, 0x2001000, 0x2002000
    weapons, combatant, virtual = 0x2006000, 0x2008000, 0x2009000

    def write(self, p, value):
        self.vm.mem_write(p, struct.pack('<I', value))

    def __init__(self, base, flying=True):
        self.base = base
        self.vm = u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(0x400000, 0x800000)
        u.mem_map(self.owner, 0x40000)
        u.mem_map(base, (len(ai.payload.IMAGE)+4095) & -4096)
        u.mem_write(base, ai._image(base))
        self.write(0xa8b238, 5)
        self.write(0xa8ed84, 150)
        self.write(self.owner+0x34, self.owner+0x300)
        self.write(self.enemy+0x34, self.enemy+0x300)
        self.write(self.enemy+0x30, 1)
        # Native IsAlliedWith, GetTotalDamage and virtual type/visibility calls.
        u.mem_write(0x4f9a10, bytes.fromhex('31c0c20400'))
        u.mem_write(0x489180, bytes.fromhex('89c8c20800'))
        for offset, addr, val, pop in [
            (0x2c, 0x650100, 15, 0), (0x324, 0x650120, 1, 4),
            (0x54, 0x650140, int(flying), 0), (0x84, 0x650160, 0x200a000, 0)
        ]:
            self.write(self.virtual+offset, addr)
            u.mem_write(addr, b'\xb8'+struct.pack('<I',val)+b'\xc2'+struct.pack('<H',pop))
        self.write(0x200a000+0xa0, 180)
        self.write(0xa8ec7c, 0x200b000)
        self.write(0xa8ec88, 8)
        for index in range(8):
            ref = 0x2010000 + index*0x1000
            self.write(0x200b000+index*4, ref)
            self.write(ref, self.virtual)
            self.write(ref+0x21c, self.enemy)
            self.write(ref+0x90, 1)
            self.write(ref+0x6c, 170)
            self.write(ref+0x10, 233+index)
        self.write(self.trigger+0xdc, 0x2003000)
        self.write(0x2003000+0xe4, 0x2004000)
        self.write(0x2004000+0x9c, 1)
        self.write(0x2004000+0xa4, 4)
        self.write(0x2004000+0xa8, self.combatant)
        self.write(self.combatant+0x898, self.weapons)
        self.write(self.weapons+0xa0, 0x2007000)
        self.write(self.weapons+0xac, 0x200c000)
        self.write(self.weapons+0xa4, 35)
        self.write(0x2007000+0x2a4, 0x0101)

    def run(self, value=100):
        u = self.vm
        sp = 0x203f000
        self.write(sp+0x14, self.owner)
        self.write(sp+0x20, self.enemy)
        u.mem_write(sp+0x13,b'\x01')
        regs = {UC_X86_REG_ESP:sp, UC_X86_REG_EBX:12, UC_X86_REG_ECX:10001,
                UC_X86_REG_EDX:10002, UC_X86_REG_EBP:17, UC_X86_REG_ESI:self.trigger,
                UC_X86_REG_EFLAGS:0x246}
        for reg, x in regs.items():
            u.reg_write(reg, x)
        u.reg_write(UC_X86_REG_EAX, value)
        before = bytes(u.mem_read(self.owner, 0xd000))
        u.emu_start(self.base+ai.payload.META['exports']['weight_hook'], 0x6f0c72,
                    count=10000000)
        assert u.reg_read(UC_X86_REG_EIP)==0x6f0c72
        assert before == bytes(u.mem_read(self.owner,0xd000))
        assert u.reg_read(UC_X86_REG_EAX)==(value & ~255)|1
        assert all(u.reg_read(reg)==x for reg,x in regs.items())
        return u.reg_read(UC_X86_REG_EDI)


@pytest.mark.parametrize("base", [0xc82000,0x1100000])
def test_aa_mixed_vs_ground_and_country_preference(base):
    d=Draw(base)
    boosted=d.run()
    assert 100 < boosted <= 255
    d.write(0x2007000+0x2a4,0x0100)
    assert 0 < d.run() < 100
    # Changing enemy composition takes effect only at the next census.
    d.write(0xa8ec88, 0)
    assert d.run() < 100
    d.write(0xa8ed84, 410)
    assert d.run()==100
    d.write(d.trigger+0xa0,1)
    assert d.run()==112
    d.write(d.trigger+0x98,5)
    assert d.run()==100


def test_national_preference_comes_from_a_completed_draw():
    d=Draw(0xc82000)
    d.write(0xa8ec88,0)
    d.write(d.trigger+0xa0,1)
    assert d.run()==112
    assert d.run()==112
    d.write(0xa8ed84,500)
    assert d.run()==120
    # New scenario/rewind cannot inherit the previous style.
    d.write(0xa8ed84,10)
    assert d.run()==112


def test_weight_preserves_zero_priority_and_scripted_cases():
    d=Draw(0xc82000)
    for w in [0,5000,5050]:
        assert d.run(w)==w
    assert d.run(4999)==4999
    for off in (0x1ec,0x1ed,0x1f5):
        d.write(d.owner+off,1)
        assert d.run()==100
        d.write(d.owner+off,0)
    d.write(0xa8b238,0)
    assert d.run()==100
    for mode in (3,4,5):
        d.write(0xa8b238,mode)
        assert d.run()>100
    d.write(0x2004000+0x9c,7)
    assert d.run()==100
    d.write(0x2004000+0x9c,1)
    d.write(d.weapons+0x144,1)
    assert d.run()==100


@pytest.mark.parametrize('address', [0x6f0c4b,0x6f0c6c,0x6f0c72,0x6fcdb0,0x51b1f0,
                                    0x6eb7b7,0x6eb7d7,0x6eb807])
def test_incompatible_dispatch_refused(tmp_path,address):
    raw=bytearray(baseline().read_bytes())
    raw[_va_offset(raw,address)]^=0x01
    dst=tmp_path/'game.exe'
    dst.write_bytes(raw)
    assert not ai.apply(dst)['success']
    assert dst.read_bytes()==raw


def test_reenable_with_optional_traffic_flag(tmp_path):
    dst=tmp_path/'game.exe'
    dst.write_bytes(baseline().read_bytes())
    assert ai.apply(dst)['success']
    assert jam.apply(dst)['success']
    initial=dst.read_bytes()
    assert ai.remove(dst)['success']
    assert ai.apply(dst)['success']
    assert jam.is_applied(dst)
    assert dst.read_bytes()==initial


@pytest.mark.parametrize('hook,tail,klass', [
    ('infantry_target_hook',0x51b1f5,0x7eb058),
    ('unit_target_hook',0x6fcdb5,0x7f5c70),
])
def test_target_filter_preserves_clear_and_native_stack(hook,tail,klass):
    d=Draw(0xc82000)
    u=d.vm
    unit=0x2020000
    sp=0x203f000
    d.write(unit,klass)
    d.write(unit+0x21c,d.owner)
    d.write(unit+0x90,1)
    d.write(unit+0x6c,200)
    d.write(unit+0x2b4,0x2010000)
    d.write(sp+4,0)
    u.reg_write(UC_X86_REG_ECX,unit)
    u.reg_write(UC_X86_REG_ESP,sp)
    u.emu_start(d.base+ai.payload.META['exports'][hook],tail,count=5000)
    assert u.reg_read(UC_X86_REG_EIP)==tail
    assert u.reg_read(UC_X86_REG_ECX)==unit
    assert u.reg_read(UC_X86_REG_ESP)==sp-(12 if klass==0x7eb058 else 20)


def test_complete_relocation_at_two_load_addresses():
    meta=ai.payload.META
    for newbase in [0xb80000,0x1210000]:
        raw=ai._image(newbase)
        for off in meta['relocs']:
            a=struct.unpack_from('<I',raw,off)[0]
            assert newbase<=a<=newbase+len(raw)
        for off in meta.get('absolute_calls',[]):
            dest=newbase+off+4+struct.unpack_from('<i',raw,off)[0]
            assert dest in (0x4f9a10,0x6f7ca0,0x489180,0x565730,0x6ea500,0x6ea870)


@pytest.mark.parametrize("soldier",[False,True])
def test_native_reversal_guard_real_code(soldier):
    # Run the actual relocated prologue and the native-target filter.
    # Only the engine's virtual methods and the weapon query are stubbed.
    d=Draw(0xc82000, flying=False)
    u=d.vm
    vt=0x7eb058 if soldier else 0x7f5c70
    me=0x2020000
    a,b=0x2010000,0x2011000
    sp=0x203f000
    d.write(me,vt)
    d.write(me+0x10,201)
    d.write(me+0x21c,d.owner)
    d.write(me+0x6c,220)
    d.write(me+0x90,1)
    d.write(me+0xac,1)
    d.write(d.combatant+0xa0,220)
    d.write(d.combatant+0x3bc,4)
    d.write(d.weapons+0xb0,20)
    d.write(d.weapons+0x9c,1)
    for i,(off,val,pop) in enumerate([
        (0x84,d.combatant,0), (0x330,0,0),(0x3f8,d.combatant+0x898,4),
        (0x2e4,0,4), (0x168,2560,4), (0x3c0,0,12), (0x3a8,1,8)
    ]):
        pos=0x651000+i*16
        d.write(vt+off,pos)
        u.mem_write(pos,b'\xb8'+struct.pack('<I',val)+b'\xc2'+struct.pack('<H',pop))
    u.mem_write(0x6f7ca0,bytes.fromhex('b801000000c21c00'))
    # 150+201 is not a decision tick. Allocate its state, then exercise
    # the actual target request paths, with no synthetic state offsets.
    u.reg_write(UC_X86_REG_ECX,me)
    u.reg_write(UC_X86_REG_ESP,sp)
    exports=ai.payload.META['exports']
    site='infantry_hook' if soldier else 'hook'
    resume=0x51bab7 if soldier else 0x7360c7
    u.emu_start(d.base+exports[site],resume,count=12000000)
    assert u.reg_read(UC_X86_REG_EIP)==resume
    site='infantry_target_hook' if soldier else 'unit_target_hook'
    resume=0x51b1f5 if soldier else 0x6fcdb5
    # Stop on the native continuation or the caller's return address.
    from unicorn import UC_HOOK_CODE
    ret=0x652000
    def stop(vm,ip,size,ctx):
        if ip in (ret,resume):
            vm.emu_stop()
    u.hook_add(UC_HOOK_CODE,stop)

    def request(old,new):
        u.reg_write(UC_X86_REG_ECX,me)
        u.reg_write(UC_X86_REG_ESP,sp)
        d.write(sp,ret)
        d.write(sp+4,new)
        d.write(me+0x2b4,old)
        u.emu_start(d.base+exports[site],0,count=50000)
        ip=u.reg_read(UC_X86_REG_EIP)
        assert ip in (resume,ret)
        if ip==ret:
            assert u.reg_read(UC_X86_REG_ESP)==sp+8
        return ip==resume

    assert request(a,b)
    assert not request(b,a)
    assert request(b,0)
    assert request(0,a)
    d.write(d.owner+0x1ec,1)
    assert request(b,a)
    d.write(d.owner+0x1ec,0)
    d.write(b+0x6c,0)
    assert request(b,a)


def test_armor_aware_draw_and_later_stages_use_the_opponents_actual_armor():
    results = []
    for kind, armor in [(1, 4), (15, 0)]:
        d = Draw(0xc82000, flying=False)
        d.write(0x650101, kind)
        d.write(0x200a000+0x9c, armor)
        d.write(0x2007000+0x2a4, 0x0100)
        # Synthetic AP warhead does 140 vs armor 4 and 20 vs armor 0.
        d.vm.mem_write(0x489180, bytes.fromhex(
            '8b442404 83f804 b88c000000 7405 b814000000 c20800'))
        results.append(d.run())
        d.write(d.combatant+0x898, 0)
        d.write(d.combatant+0x898+28*2, d.weapons)
        assert d.run() == 100  # A plain transport cannot use a passenger gun.
        d.write(d.combatant+0x80c, 6)
        d.write(d.combatant+0xcd5, 1)
        d.write(d.combatant+0xcd8, 3)
        assert d.run() == results[-1]
    assert results == [157, 60]
