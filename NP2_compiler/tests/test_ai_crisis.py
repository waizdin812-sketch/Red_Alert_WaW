from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                               UC_X86_REG_ESP, UC_X86_REG_EIP)
from NP2_compiler.patch import ai_trigger_modify as ai
from test_ai_coordination import Front


def loss(f, b=0x2028000, tower=False, attacker=None):
    u = f.vm
    typ = 0x2034000
    f.write(typ+0x1706, int(tower))
    for reg, val in ((UC_X86_REG_EAX, typ), (UC_X86_REG_ESI, b),
                     (UC_X86_REG_EDI, f.first if attacker is None else attacker),
                     (UC_X86_REG_ESP, f.sp)):
        u.reg_write(reg, val)
    u.emu_start(f.base+ai.payload.META['exports']['loss_hook'], 0x702e54, count=2000000)
    assert u.reg_read(UC_X86_REG_EIP) == 0x702e54
    assert u.reg_read(UC_X86_REG_ESP) == f.sp
    assert u.reg_read(UC_X86_REG_EAX) == typ
    f.write(b+0x6c, 0)


def incoming(airship=False):
    f = Front()
    f.place(f.me, 190, 190)
    f.write(f.me+0xac, 1)
    f.write(f.me+0x2b4, f.second)
    f.write(f.me+0x5a4, f.second)
    f.write(f.me+0x5d4, f.team)
    f.write(f.team+0x24, f.team+0x200)
    if airship:
        f.airborne.add(f.me)
        f.write(f.combatant+0x3bc, 9)
        f.write(0x2007000+0x2a4, 0x100)
    return f


def test_kirov_and_ground_team_return_and_resume():
    for flying in (True, False):
        f = incoming(flying)
        loss(f, tower=True)
        assert f.counter('audit', 2) == 1
        f.tick(160)
        assert f.read(f.me+0x2b4) == f.first
        assert f.read(f.me+0x5a4) == f.first
        assert not f.request(f.second)
        f.write(f.first+0x6c, 0)
        f.write(f.me+0x2b4, 0)
        f.tick(180)
        assert f.read(f.me+0x2b4) == f.second
        assert f.read(f.me+0x5d4) == f.team


def test_air_only_does_not_recall_bomber():
    f = incoming(True)
    f.airborne.add(f.first)
    loss(f)
    f.tick(160)
    assert f.read(f.me+0x2b4) == f.second


def test_count_unique_losses_and_expire():
    f = Front()
    loss(f, attacker=0)
    loss(f, attacker=f.me)
    assert f.counter('audit', 2) == 0
    loss(f)
    loss(f)
    assert f.counter('audit', 2) == 2
    loss(f, 0x2029000, True)
    assert f.counter('audit', 2) == 2
    f.add(f.scout, f.building_vt, f.owner, 51, 52)
    loss(f, f.scout, True)
    assert f.counter('audit', 2) == 3
    f.write(0xa8ed84, 1100)
    f.add(0x2031000, f.building_vt, f.owner, 51, 52)
    loss(f, 0x2031000, True)
    assert f.counter('audit', 2) == 1


def test_attack_formation_weight_depends_on_actual_invaders_and_size():
    f = Front()
    f.airborne.add(f.first)
    loss(f)
    assert not f.read(f.trigger+0xd1)
    small = f.run()
    f.write(0x2004000+0xa4, 15)
    large = f.run()
    assert large > small > 100
    f.write(0x2007000+0x2a4, 0x100)
    assert f.run() < 100
    f.write(f.first+0x6c, 0)
    f.write(0xa8ed84, 300)
    assert f.run() == 100


def test_request_after_one_loss_and_mutual_distress():
    for mutual in (False, True):
        f = Front()
        f.place(f.first, 52, 87)
        f.add(f.scout, f.unit_vt, f.owner, 50, 47)
        f.range[f.scout] = 9*256
        f.write(f.scout+0xac, 5)
        loss(f, 0x202a000)
        if mutual:
            f.place(f.second, 53, 49)
            loss(f, attacker=f.second)
        f.tick(160)
        if mutual:
            assert f.read(f.me+0x2b4) == f.second
            continue
        assert not f.read(f.me+0x2b4)
        waypoint = f.read(f.me+0x5a4)
        assert waypoint in f.cells.values()
        f.place(f.first, 54, 89)
        f.tick(192)
        assert not f.read(f.me+0x2b4)
        assert f.read(f.me+0x5a4) == waypoint
        f.place(f.me, 50, 86)
        f.tick(196)
        assert f.read(f.me+0x2b4) == f.first
        assert f.counter('strategy_stats', 33) == 1


def carrier(open_top=True):
    f = incoming()
    f.write(f.me+0xac, 11)
    f.write(f.me+0x2b4, 0)
    f.write(f.me+0x5a4, 0)
    f.write(f.combatant+0x3bc, 8)
    f.write(f.combatant+0x898, 0)
    f.write(f.combatant+0x5e0, 9)
    f.write(f.combatant+0x5e4, int(open_top))
    f.write(f.me+0x114, 1)
    f.write(f.me+0x118, f.scout)
    f.write(f.scout, f.virtual)
    f.write(f.scout+0x11c, f.me)
    f.write(f.scout+0x90, 1)
    f.write(f.scout+0x81, 1)
    f.write(f.scout+0x6c, 100)
    f.range[f.scout] = 10*256
    loss(f)
    return f


def test_partially_loaded_waiting_transport_and_release():
    for opened in (True, False):
        f = carrier(opened)
        f.tick(160)
        if not opened:
            assert not f.read(f.me+0x5a4)
            continue
        assert f.read(f.me+0x5a4) in f.cells.values()
        f.place(f.me, 50, 50)
        f.tick(168)
        assert f.read(f.me+0xac) == 5
        assert not f.read(f.me+0x5a4)
        f.write(f.first+0x6c, 0)
        f.tick(192)
        assert f.read(f.me+0xac) == 11
        assert f.read(f.me+0x5d4) == f.team


def test_passenger_band_uses_effective_power_and_live_links():
    for damage in (1, 200):
        f = carrier()
        f.place(f.me, 50, 50)
        f.write(f.combatant+0x898, f.weapons)
        f.write(f.weapons+0xa4, damage)
        f.range[f.me] = 4*256
        f.tick(160)
        assert bool(f.read(f.me+0x5a4)) == (damage == 200)
    f = carrier()
    f.write(f.scout+0x11c, 0)
    f.tick(160)
    assert not f.read(f.me+0x5a4)



def test_idle_production_uses_native_limits_and_preserves_pending_orders():
    from unicorn.x86_const import UC_X86_REG_ECX
    for kind, array in [(16, 0xa8e348), (40, 0xa83ce0), (3, 0xa8b218)]:
        f = Front()
        loss(f, tower=True)
        b, bt, vt = 0x2029000, 0x2036000, 0x2038000
        f.write(b+0x520, bt)
        f.write(bt+0xeb8, kind)
        f.write(f.owner+0x24, vt)
        f.write(array+4, bt+4)
        f.write(bt+4, f.combatant)
        f.write(array+16, 1)
        f.write(f.combatant, vt)
        f.write(f.combatant+0x610, 500)
        f.virtual_call(vt, 0x18, 1, lambda *args: money)
        f.virtual_call(vt, 0x84, 1, lambda *args: 500)
        f.virtual_call(vt, 0x94, 4, lambda *args: b)
        for addr, code in [(0x4fbd80, 'a100000302c20800'), (0x65adc0, 'b801000000c3'),
                           (0x4f7870, 'a104000302c20c00')]:
            f.vm.mem_write(addr, bytes.fromhex(code))

        def query(frame):
            f.write(0xa8ed84, frame)
            f.write(f.sp, kind)
            f.write(f.sp+4, 0)
            for reg, value in [(UC_X86_REG_ESP, f.sp), (UC_X86_REG_ESI, b),
                               (UC_X86_REG_ECX, f.owner)]:
                f.vm.reg_write(reg, value)
            f.vm.emu_start(f.base+ai.payload.META['exports']['factory_hook'],
                           0x450332, count=1000000)
            assert f.vm.reg_read(UC_X86_REG_EIP) == 0x450332
            assert f.vm.reg_read(UC_X86_REG_ESP) == f.sp+8
            return f.vm.reg_read(UC_X86_REG_EAX)

        f.write(0x2030004, 1)
        money = 499
        assert not query(160)
        money = 500
        assert query(200) == f.combatant
        f.write(0x2030004, 0)
        assert not query(240)
        f.write(0x2030000, 0x1234)
        assert query(280) == 0x1234


def test_passenger_contact_controls_kiting_without_hull_target():
    for reach, naval in [(4, False), (10, False), (4, True), (10, True)]:
        f = carrier()
        f.write(f.combatant+0xcce, int(naval))
        f.place(f.me, 54, 50)
        f.range[f.scout] = reach*256
        f.write(f.scout+0x2b4, f.first)
        f.write(f.me+0xac, 5)
        f.tick(1200)
        assert bool(f.counter('kite_stats', 2)) == (reach == 10)


def test_existing_attack_team_marches_and_retains_membership():
    f = incoming()
    f.place(f.first, 52, 87)
    loss(f, 0x202a000)
    f.tick(160)
    assert f.read(f.me+0x5a4) in f.cells.values()
    assert not f.read(f.me+0x2b4)
    assert not f.request(f.first)
    f.tick(1100)
    assert f.read(f.me+0x5d4) == f.team
    assert f.read(f.me+0x2b4) == f.second
