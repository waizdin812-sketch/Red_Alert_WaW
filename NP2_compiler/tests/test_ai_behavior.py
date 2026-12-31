"""Exercise tactics by executing the shipped x86 bytes with a tiny engine stub.

The stub supplies units, passability and virtual weapon calls. It never selects
a target, issues a movement order, or edits patch state on behalf of the AI.
"""
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

from NP2_compiler.patch import ai_trigger_modify as ai
from test_ai_strategy import Draw


class Field(Draw):
    me = 0x2020000
    first, second = 0x2010000, 0x2011000
    other_gun, other_type, other_projectile = 0x2021000, 0x2022000, 0x2023000
    unit_vt = 0x7F5C70
    cell_vt = 0x2024000
    sp = 0x203F000

    def read(self, address):
        return int.from_bytes(self.vm.mem_read(address, 4), 'little')

    def __init__(self, reach=9, enemy_reach=5, passable=True):
        super().__init__(0xC82000, flying=False)
        self.airborne = set()
        self.cells = {}
        self.calls = {}
        self.range = {self.me: reach * 256, self.first: enemy_reach * 256,
                      self.second: enemy_reach * 256}
        self.orders = []
        self.write(0xA8EC88, 3)
        self.write(0x200B008, self.me)
        self.write(self.me, self.unit_vt)
        self.write(self.me+0x10, 192)
        self.write(self.me+0x21C, self.owner)
        self.write(self.me+0x90, 1)
        self.write(self.me+0x6C, 300)
        self.write(self.me+0xAC, 1)
        self.write(self.me+0xB4, 0xFFFFFFFF)
        self.write(self.me+0x2B4, self.first)
        self.write(self.me+0x5A4, self.first)
        self.place(self.me, 50, 50)
        self.place(self.first, 58, 50)
        self.place(self.second, 89, 50)

        for typ, gun, proj in [(self.combatant, self.weapons, 0x2007000),
                               (self.other_type, self.other_gun, self.other_projectile)]:
            self.write(typ+0xA0, 300)
            self.write(typ+0x3BC, 4)
            self.write(typ+0x898, gun)
            self.write(gun+0xA0, proj)
            self.write(gun+0xAC, 0x200C000)
            self.write(gun+0xA4, 35)
            self.write(gun+0x9C, 1)
            self.write(gun+0xB0, 20)
            self.write(proj+0x2A4, 0x0101)
        for vt in (self.unit_vt, self.virtual):
            self.virtual_call(vt, 0x2C, 0, lambda obj: 1)
            self.virtual_call(vt, 0x54, 0, lambda obj: int(obj in self.airborne))
            self.virtual_call(vt, 0x84, 0, self.type_for)
            self.virtual_call(vt, 0x330, 0, lambda obj: 0)
            self.virtual_call(vt, 0x324, 1, lambda obj, out: 1)
            self.virtual_call(vt, 0x3F8, 1, lambda obj, slot: self.type_for(obj)+0x898)
            self.virtual_call(vt, 0x2E4, 1, lambda obj, other: 0)
            self.virtual_call(vt, 0x168, 1, lambda obj, slot: self.range[obj])
            self.virtual_call(vt, 0x3C0, 3, lambda *args: 0)
            self.virtual_call(vt, 0x3A8, 2, self.in_range)
            self.virtual_call(vt, 0x1AC, 5, lambda *args: 0 if passable else 3)
            self.virtual_call(vt, 0x500, 0, lambda *args: 1)
            for off, field, argc in [(0x1F0, 0xAC, 1), (0x3C8, 0x2B4, 1), (0x480, 0x5A4, 2)]:
                self.virtual_call(vt, off, argc,
                                  lambda obj, val, *rest, dest=field: self.order(obj, dest, val))
        self.virtual_call(self.cell_vt, 0x2C, 0, lambda obj: 11)
        self.virtual_call(self.cell_vt, 0x48, 1, self.cell_coordinates)
        self.vm.mem_write(0x6F7CA0, bytes.fromhex('b801000000c21c00'))
        self.native_call(0x565730, 1, self.cell)
        self.vm.hook_add(UC_HOOK_CODE, self.dispatch, begin=0x650000, end=0x652FFF)
        self.vm.hook_add(UC_HOOK_CODE, self.dispatch, begin=0x565730, end=0x565730)

    def place(self, unit, x, y):
        self.write(unit+0x9C, x*256)
        self.write(unit+0xA0, y*256)

    def type_for(self, unit):
        return self.combatant if unit == self.me else self.other_type

    def in_range(self, unit, target, slot):
        d2 = sum((self.read(unit+off)-self.read(target+off))**2 for off in (0x9C, 0xA0))
        return int(d2 <= self.range[unit]**2)

    def order(self, obj, field, value):
        self.orders.append((field, value))
        self.write(obj+field, value)
        return 1

    def cell(self, board, xyz):
        key = self.read(xyz), self.read(xyz+4)
        obj = self.cells.setdefault(key, 0x2025000 + len(self.cells)*16)
        self.write(obj, self.cell_vt)
        self.write(obj+4, key[0])
        self.write(obj+8, key[1])
        return obj

    def cell_coordinates(self, cell, out):
        self.write(out, self.read(cell+4))
        self.write(out+4, self.read(cell+8))
        self.write(out+8, 0)
        return out

    def native_call(self, ip, argc, call):
        self.calls[ip] = argc, call
        self.vm.mem_write(ip, bytes([0xC2, 4*argc, 0]))

    def virtual_call(self, vt, off, argc, call):
        ip = 0x651000 + len(self.calls)*16
        self.write(vt+off, ip)
        self.native_call(ip, argc, call)

    def dispatch(self, vm, pc, size, ctx):
        argc, call = self.calls[pc]
        sp = vm.reg_read(UC_X86_REG_ESP)
        args = [self.read(sp+4*(i+1)) for i in range(argc)]
        result = call(vm.reg_read(UC_X86_REG_ECX), *args)
        vm.reg_write(UC_X86_REG_EAX, result)

    def counter(self, name, index):
        return self.read(self.base + ai.payload.META['exports'][name] + 4*index)

    def request(self, obj):
        """Submit one native SetTarget request, model only the accepted write."""
        tail=0x6FCDB5
        self.vm.reg_write(UC_X86_REG_ECX,self.me)
        self.vm.reg_write(UC_X86_REG_ESP,self.sp)
        self.write(self.sp,tail)
        self.write(self.sp+4,obj)
        site=ai.payload.META['exports']['unit_target_hook']
        self.vm.emu_start(self.base+site,tail,count=100000)
        assert self.vm.reg_read(UC_X86_REG_EIP)==tail
        if self.vm.reg_read(UC_X86_REG_ESP)==self.sp+8:
            return False
        assert self.vm.reg_read(UC_X86_REG_ESP)==self.sp-20
        dest=self.read(self.sp+4)
        self.write(self.me+0x2B4,dest)
        return dest==obj

    def tick(self, frame):
        self.write(0xA8ED84, frame)
        self.vm.reg_write(UC_X86_REG_ECX, self.me)
        self.vm.reg_write(UC_X86_REG_ESP, self.sp)
        self.vm.emu_start(self.base+ai.payload.META['exports']['hook'], 0x7360C7,
                          count=12000000)
        assert self.vm.reg_read(UC_X86_REG_EIP) == 0x7360C7


def test_stop_at_long_range_and_step_back_only_when_closing():
    f = Field()
    f.tick(160)
    assert f.read(f.me+0x5A4) == 0
    assert f.read(f.me+0x2B4) == f.first
    assert f.counter('kite_stats', 1) == 1
    f.tick(164)
    assert f.counter('kite_stats', 1) == 1
    f.place(f.first, 55, 50)
    f.tick(168)
    assert f.counter('kite_stats', 2) == 1
    assert f.read(f.me+0xAC) == 2
    dest = f.read(f.me+0x5A4)
    assert f.read(dest+4) < 50*256
    f.place(f.me, 47, 50)
    f.tick(172)
    assert f.read(f.me+0x2B4) == f.first
    assert f.counter('kite_stats', 3) == 1


def test_equal_range_does_not_kite():
    f = Field(6, 6)
    f.place(f.first, 53, 50)
    f.tick(160)
    assert f.counter('kite_stats', 2) == 0
    assert f.read(f.me+0x2B4) == f.first


def test_air_threat_overrides_ground_target_if_armed_for_it():
    f = Field()
    f.airborne.add(f.second)
    f.place(f.second, 57, 50)
    f.tick(160)
    assert f.read(f.me+0x2B4) == f.second
    assert f.counter('combat_stats', 0) == 1
    f.write(f.second+0x6C, 0)
    f.tick(176)
    assert f.read(f.me+0x2B4) == f.first


def test_non_aa_flanks_and_resumes_when_threat_is_gone():
    f = Field()
    f.place(f.first, 80, 50)
    f.place(f.second, 60, 50)
    f.airborne.add(f.second)
    f.write(0x2007000+0x2A4, 0x0100)
    f.tick(160)
    assert f.counter('combat_stats', 2) == 1
    assert f.read(f.me+0xAC) == 2
    assert f.read(f.me+0x2B4) == 0
    f.write(f.second+0x6C, 0)
    f.tick(164)
    assert f.read(f.me+0x2B4) == f.first
    assert f.read(f.me+0xAC) == 1


def test_no_flank_keeps_original_order():
    f = Field(passable=False)
    f.place(f.first, 80, 50)
    f.place(f.second, 60, 50)
    f.write(f.other_gun+0xA4, 450)
    f.tick(160)
    assert f.counter('combat_stats', 4) == 1
    assert f.read(f.me+0x2B4) == f.first
    assert f.read(f.me+0x5A4) == f.first


def test_intercept_weaker_enemy_then_release_a_fleeing_target():
    f = Field()
    f.place(f.first, 80, 50)
    f.place(f.second, 60, 50)
    f.tick(160)
    assert f.read(f.me+0x2B4) == f.second
    f.place(f.second, 71, 50)
    f.tick(176)
    assert f.counter('order_stats', 5) == 1
    assert f.read(f.me+0x2B4) == f.first


def test_original_order_leash_requires_prior_contact():
    f = Field()
    f.tick(160)
    f.place(f.me, 57, 50)
    f.place(f.first, 72, 50)
    f.tick(176)
    assert f.counter('order_stats', 14) == 1
    assert f.read(f.me+0x2B4) == 0
    assert f.read(f.me+0xAC) == 2


def test_orphaned_move_is_released_but_guard_is_not():
    f = Field()
    f.write(f.me+0x2B4, 0)
    f.write(f.me+0x5A4, 0)
    f.write(f.me+0xAC, 2)
    for frame in [160, 224, 288]:
        f.tick(frame)
    assert f.counter('order_stats', 15) == 1
    assert f.read(f.me+0xAC) == 15
    f.place(f.first, 80, 50)
    f.write(f.me+0xAC, 5)
    f.orders.clear()
    for frame in [600, 664, 728]:
        f.tick(frame)
    assert not f.orders


def test_airpower_ignores_alternating_retaliation_during_bomb_run():
    # A Jumpjet UnitClass (Category=AirPower) was switching between two
    # moving FVs every 24 frames while still outside its 1.5-cell range.
    f = Field(2, 9)
    f.range[f.me] = 384
    f.write(f.combatant+0x3BC, 9)
    f.airborne.add(f.me)
    f.place(f.first, 49, 53)
    f.place(f.second, 51, 53)
    for frame in range(160, 224):
        f.tick(frame)
        if frame in (168, 192, 216):
            assert not f.request(f.second)
    assert f.read(f.me+0x2B4) == f.first
    assert not f.orders
    assert f.counter('combat_stats', 0) == 0
    assert f.counter('order_stats', 23) == 0
    f.write(f.first+0x6C, 0)
    assert f.request(f.second)


def test_airpower_clear_landing_and_scripted_orders_remain_native():
    f = Field(2, 8)
    f.write(f.combatant+0x3BC, 9)
    f.airborne.add(f.me)
    f.place(f.first, 49, 53)
    f.place(f.second, 51, 53)
    f.tick(160)
    assert f.request(0)
    assert not f.request(f.second)
    assert f.read(f.me+0x2B4) == f.first
    f.airborne.clear()
    assert f.request(f.second)
    f.airborne.add(f.me)
    f.write(f.me+0xAC, 2)
    f.tick(161)
    assert f.request(f.first)
    assert not f.orders


def test_airpower_guard_yields_to_reachable_target_and_times_out():
    f = Field(2, 8)
    f.write(f.combatant+0x3BC, 9)
    f.airborne.add(f.me)
    f.place(f.first, 49, 53)
    f.place(f.second, 51, 53)
    f.tick(160)
    assert not f.request(f.second)
    f.place(f.second, 51, 51)
    assert f.request(f.second)
    f.tick(161)
    for frame in range(162, 312):
        f.tick(frame)
    assert f.request(f.first)
    assert not f.orders


def test_competing_team_orders_cannot_oscillate_while_aiming():
    f = Field(9, 9)
    f.place(f.second, 50, 58)
    changes = []
    old = f.first
    for frame in range(160, 481):
        f.tick(frame)
        f.request(f.second if frame % 2 else f.first)
        new = f.read(f.me+0x2B4)
        if old != new:
            changes.append(frame)
            old = new
    assert f.counter('order_stats', 11)+f.counter('order_stats', 12) > 80
    assert len(changes) <= 4
    assert all(b-a >= 96 for a, b in zip(changes, changes[1:]))
    assert f.counter('order_stats', 18) == 0
    assert f.read(f.me+0xAC) == 1


def test_dead_or_unshootable_target_cannot_hold_the_lock():
    f = Field(9, 9)
    f.place(f.second, 50, 58)
    f.tick(160)
    assert not f.request(f.second)
    f.write(f.first+0x6C, 0)
    assert f.request(f.second)
    f.tick(161)
    f.write(f.first+0x6C, 300)
    f.airborne.add(f.second)
    f.write(0x2007000+0x2A4, 0x0100)
    assert f.request(f.first)


def test_tactical_order_yields_when_team_supersedes_it():
    f = Field()
    f.place(f.first, 80, 50)
    f.place(f.second, 58, 50)
    f.tick(160)
    assert f.read(f.me+0x2B4)==f.second
    # Simulate a new script step that assigns its focus directly.
    f.write(f.me+0x2B4,f.first)
    for frame in range(164, 260, 4):
        f.tick(frame)
        assert f.read(f.me+0x2B4)==f.first
    assert f.counter('order_stats', 13)==1


def test_clear_then_reacquire_stays_stable_without_blocking_clear():
    f = Field(9, 9)
    f.place(f.second, 50, 58)
    f.tick(160)
    for frame in range(161, 217):
        f.tick(frame)
        assert f.request(0)
        assert f.read(f.me+0x2B4)==0
        assert not f.request(f.second)
        assert f.read(f.me+0x2B4)==f.first
    f.write(f.first+0x6C, 0)
    assert f.request(0)
    assert f.request(f.second)
    assert f.read(f.me+0x2B4)==f.second


def test_flank_rejects_repeated_opportunity_fire_until_waypoint_is_released():
    f = Field()
    f.place(f.first, 80, 50)
    f.place(f.second, 60, 50)
    f.airborne.add(f.second)
    f.write(0x2007000+0x2A4, 0x0100)
    f.tick(160)
    waypoint = f.read(f.me+0x5A4)
    assert waypoint in f.cells.values()
    for frame in range(161, 177):
        f.tick(frame)
        assert not f.request(f.first)
        assert not f.request(f.second)
        assert f.read(f.me+0x2B4) == 0
        assert f.read(f.me+0x5A4) == waypoint
    assert f.counter('order_stats', 20) == 32
    f.write(f.second+0x6C, 0)
    f.tick(180)
    assert f.read(f.me+0x2B4) == f.first
    assert f.read(f.me+0xAC) == 1


def test_targeting_can_resume_immediately_if_a_move_loses_its_destination():
    f = Field()
    f.place(f.first, 54, 50)
    f.tick(160)
    assert f.counter('kite_stats', 2) == 1
    assert not f.request(f.second)
    f.write(f.me+0x5A4, 0)
    assert f.request(f.first)
    assert f.read(f.me+0x2B4) == f.first


def spinup_field():
    # AGTNK has six slots. Its 1-damage warm-up against 50% armor
    # rounds down, but the next weapon in the same lane can hit.
    f = Field(9, 9)
    f.place(f.second, 50, 58)
    f.write(f.weapons+0xA4, 1)
    f.write(f.combatant+0x80C, 6)
    f.write(f.combatant+0xCD5, 1)
    f.write(f.combatant+0xCD8, 3)
    f.write(f.combatant+0x898+28*2, f.other_gun)
    f.virtual_call(f.unit_vt, 0x3F8, 1, lambda obj, slot: f.type_for(obj)+0x898+28*slot)
    f.vm.mem_write(0x489180, bytes.fromhex('89c8d1e8c20800'))
    return f


def test_preparing_a_missile_keeps_the_current_target():
    f = spinup_field()
    f.tick(160)
    assert not f.request(f.second)
    assert f.counter('order_stats', 24) > 0
    assert f.read(f.me+0x2B4) == f.first


def test_warmup_cannot_fake_a_weapon_against_immune_armor():
    f = spinup_field()
    f.vm.mem_write(0x489180, bytes.fromhex('31c0c20800'))
    f.tick(160)
    assert f.request(f.second)
    assert f.counter('order_stats', 24) == 0


def test_passenger_weapon_or_wrong_stage_does_not_grant_a_lock():
    for flag, slot in [(0, 2), (1, 3)]:
        f = spinup_field()
        f.write(f.combatant+0xCD5, flag)
        f.write(f.combatant+0x898+28*2, 0)
        f.write(f.combatant+0x898+28*slot, f.other_gun)
        f.tick(160)
        assert f.request(f.second)
        assert f.counter('order_stats', 24) == 0


def test_grace_when_target_crosses_range_boundary_does_not_freeze_unit():
    f = Field(9, 9)
    f.place(f.second, 50, 58)
    f.tick(160)
    f.place(f.first, 69, 50)
    f.tick(225)
    assert f.request(f.second)
    f.tick(226)
    f.place(f.first, 58, 50)
    f.place(f.second, 50, 60)
    assert not f.request(f.first)
    f.tick(262)
    assert f.request(f.first)


def test_ammo_guard_does_not_order_fire_or_block_reloading():
    f = Field(9, 9)
    f.place(f.second, 50, 58)
    f.tick(160)
    errors = {f.first: 1, f.second: 1}
    f.virtual_call(f.unit_vt, 0x3C0, 3, lambda obj, v, *args: errors[v])
    for frame in range(161, 197):
        f.tick(frame)
        assert not f.request(f.second)
    assert f.counter('order_stats', 25) >= 36
    assert f.request(0)
    assert not f.request(f.second)
    assert f.read(f.me+0x2B4) == 0
    errors[f.second] = 0
    assert f.request(f.second)
    assert f.read(f.me+0x2B4) == f.second


def test_rescue_and_attack_move_protect_enemies_but_honor_own_units():
    for mission in (21, 29):
        f = Field(9, 9)
        f.place(f.second, 50, 58)
        f.write(f.me+0xAC, mission)
        f.tick(160)
        for frame in range(161, 204):
            f.tick(frame)
            if frame % 8 == 0:
                assert f.request(0)
                assert not f.request(f.second)
                assert f.read(f.me+0x2B4) == f.first
        assert f.read(f.me+0xAC) == mission
        f.write(f.second+0x21C, f.owner)
        assert f.request(f.second)


def test_wounded_unit_drops_stale_intercept_before_rejoining():
    f = Field()
    f.place(f.first, 80, 50)
    f.place(f.second, 60, 50)
    # Two healthy units cover this one, satisfying the withdrawal threshold.
    for i in range(2):
        friend = 0x2012000+0x1000*i
        f.write(0x200B00C+4*i, friend)
        f.write(friend, f.unit_vt)
        f.write(friend+0x6C, 300)
        f.write(friend+0x21C, f.owner)
        f.place(friend, 48, 50+i)
        f.range[friend] = 9*256
    f.write(0xA8EC88, 5)
    f.tick(160)
    assert f.read(f.me+0x2B4) == f.second
    f.write(f.me+0x6C, 90)
    f.tick(164)
    assert f.counter('stats', 1) == 1
    assert f.counter('order_stats', 13) == 1
    assert f.read(f.me+0xAC) == 2
    assert not f.request(f.first)
    f.place(f.second, 70, 50)
    f.tick(320)
    assert f.counter('stats', 2) == 1
    f.write(f.me+0x2B4, f.first)
    f.write(f.me+0xAC, 1)
    f.tick(336)
    assert f.read(f.me+0x2B4) == f.first
    assert f.counter('order_stats', 13) == 1


def test_passive_retaliation_cannot_ping_pong_with_an_active_team_order():
    # Austin II, seed 9301. A distant harvester and a nearby civilian
    # shooting at the same infantryman took turns as his target.
    f = Field(6, 6)
    civilian = 0x2035000
    f.write(civilian+0x30, 5)
    f.write(civilian+0x34, civilian+0x300)
    f.write(civilian+0x300+0x1A6, 1)
    f.write(f.second+0x21C, civilian)
    f.write(f.second+0x2B4, f.me)
    f.write(f.me+0x5D4, 0x2036000)
    f.place(f.first, 91, 50)
    f.place(f.second, 50, 52)
    f.tick(160)
    for frame in range(161, 197):
        f.tick(frame)
        f.request(f.second if frame % 2 else f.first)
        assert f.read(f.me+0x2B4) == f.first
    assert f.request(0)
    assert not f.request(f.second)
    assert f.request(f.first)
    f.write(f.first+0x6C, 0)
    assert f.request(f.second)
    assert f.read(f.me+0x2B4) == f.second


def test_lost_detour_never_repeatedly_clears_the_restored_team_target():
    f = Field()
    f.place(f.first, 80, 50)
    f.place(f.second, 60, 50)
    f.airborne.add(f.second)
    f.write(0x2007000+0x2A4, 0x0100)
    f.tick(160)
    assert f.read(f.me+0x5A4) in f.cells.values()
    # The team has consumed the waypoint and restored its attack. The
    # previous detour must not clear that order again every 16 frames.
    f.write(f.me+0x5A4, 0)
    assert f.request(f.first)
    f.write(f.me+0xAC, 1)
    f.write(f.me+0x5A4, f.first)
    f.orders.clear()
    for frame in range(161, 241):
        f.tick(frame)
        assert f.read(f.me+0x2B4) == f.first
        assert f.read(f.me+0x5A4) == f.first
    assert not f.orders
    assert f.counter('order_stats', 13) == 1


def test_team_keeps_live_detour_only_for_the_same_attack_order():
    # Execute the real dispatch point. With no patch installed the native
    # code at 6EB7B7 immediately starts the sequence that clears a waypoint.
    from unicorn.x86_const import (UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_EBX,
                                  UC_X86_REG_EDX, UC_X86_REG_EFLAGS)
    f = Field()
    team = 0x2036000
    f.write(f.me+0x5D4, team)
    f.write(team+0x40, f.first)
    f.place(f.first, 80, 50)
    f.place(f.second, 60, 50)
    f.airborne.add(f.second)
    f.write(0x2007000+0x2A4, 0x0100)
    f.tick(160)
    waypoint = f.read(f.me+0x5A4)
    assert waypoint in f.cells.values()
    site, native, keep = 0x6EB7B7, 0x6EB7BD, 0x6EB807
    if site in ai.HOOKS:
        name, original = ai.HOOKS[site]
        f.vm.mem_write(site, ai._jump(site, f.base, name, original))
    else:
        f.vm.mem_write(site, bytes.fromhex('8b166a038bce'))

    def stop(vm, ip, size, user):
        if ip in (native, keep):
            vm.emu_stop()
    f.vm.hook_add(UC_HOOK_CODE, stop, begin=site, end=keep)

    def run(expected):
        regs = {UC_X86_REG_ESI: f.me, UC_X86_REG_EDI: team, UC_X86_REG_EBX: 0x100,
                UC_X86_REG_ESP: f.sp, UC_X86_REG_ECX: 0x300, UC_X86_REG_EDX: 0x400,
                UC_X86_REG_EAX: 2, UC_X86_REG_EFLAGS: 0x246}
        for reg, value in regs.items():
            f.vm.reg_write(reg, value)
        f.vm.emu_start(site, 0, count=100000)
        assert f.vm.reg_read(UC_X86_REG_EIP) == expected
        if expected == native:
            regs.update({UC_X86_REG_EDX: f.unit_vt, UC_X86_REG_ECX: f.me, UC_X86_REG_ESP: f.sp-4})
            assert f.read(f.sp-4) == 3
        for reg, value in regs.items():
            assert f.vm.reg_read(reg) == value
        assert f.read(f.me+0x5A4) == waypoint

    run(keep)
    f.write(team+0x40, f.second)
    run(native)
    f.write(team+0x40, f.first)
    f.write(f.owner+0x1EC, 1)
    run(native)
    f.write(f.owner+0x1EC, 0)
    f.write(f.first+0x6C, 0)
    run(native)
    f.write(f.first+0x6C, 300)
    f.write(0xA8B238, 0)
    run(native)
    f.write(0xA8B238, 5)
    f.write(0xA8ED84, 475)
    run(native)
    f.write(0xA8ED84, 161)
    waypoint = 0
    f.write(f.me+0x5A4, 0)
    run(native)


def test_factory_move_without_destination_remains_native_until_untethered():
    f = Field()
    f.write(f.me+0x418, 1)
    f.write(f.me+0x2B4, 0)
    f.write(f.me+0x5A4, 0)
    f.write(f.me+0xAC, 2)
    for frame in (160, 224, 288, 352):
        f.tick(frame)
    assert not f.orders
    assert f.read(f.me+0xAC) == 2
    f.write(f.me+0x418, 0)
    for frame in (416, 480, 544):
        f.tick(frame)
    assert f.read(f.me+0xAC) == 15


def test_reissued_advance_cannot_push_a_firing_unit_through_range():
    f=Field(9,5)
    f.place(f.first,59,50)
    for frame in range(160,336,4):
        f.write(f.me+0x5A4,f.first)
        f.tick(frame)
        assert f.read(f.me+0x5A4)==0
        assert f.read(f.me+0x2B4)==f.first
    assert f.counter('kite_stats',2)==0


def test_keep_standoff_before_shorter_gun_reaches_us():
    for distance in (6,7):
        f=Field(9,5)
        f.place(f.first,50+distance,50)
        for frame in range(160,176,4):
            f.tick(frame)
        assert f.counter('kite_stats',2)==1
        dest=f.read(f.me+0x5A4)
        assert dest in f.cells.values()
        x,y=f.read(dest+4),f.read(dest+8)
        assert (8*256)**2 <= ((50+distance)*256-x)**2+(50*256-y)**2 < (9*256)**2


def test_salvo_finishes_before_kiting_and_no_room_means_fire():
    for free in (True, False):
        f=Field(9,5,passable=free)
        f.place(f.first,55,50)
        f.write(f.me+0x3B8,1)
        f.tick(160)
        assert f.read(f.me+0x2B4)==f.first
        assert f.counter('kite_stats',2)==0
        f.write(f.me+0x3B8,0)
        f.tick(164)
        assert f.counter('kite_stats',2)==int(free)
        if not free:
            assert f.read(f.me+0x2B4)==f.first


def test_reloading_long_gun_has_time_to_finish_turning():
    f=Field(10,5)
    f.place(f.first,58,50)
    f.write(f.me+0x2EC,159)
    f.write(f.me+0x2F4,80)
    f.tick(160)
    assert f.counter('kite_stats',2)==1
    f.tick(200)
    assert f.read(f.me+0xAC)==2
    f.place(f.me,48,50)
    f.tick(204)
    assert f.read(f.me+0x2B4)==f.first
    assert not f.read(f.me+0x5A4)


def test_ready_long_gun_gets_a_shot_instead_of_retreat_loop():
    f=Field(10,6)
    f.place(f.first,56,50)
    f.write(f.me+0x2EC,80)
    f.write(f.me+0x2F4,80)
    for frame in range(160,200,4):
        f.tick(frame)
        assert f.read(f.me+0x2B4)==f.first
        assert not f.read(f.me+0x5A4)
    f.write(f.me+0x2EC,199)
    f.tick(200)
    assert f.counter('kite_stats',2)==1
    assert f.read(f.me+0x5A4) in f.cells.values()
