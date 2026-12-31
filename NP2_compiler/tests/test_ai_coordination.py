"""Multi-house tests against the same relocated image that the compiler emits."""
from unicorn import UC_HOOK_CODE

from test_ai_behavior import Field


class Front(Field):
    building_vt = 0x2024800
    ally, scout, team = 0x202D000, 0x202E000, 0x202F000

    def __init__(self):
        super().__init__()
        self.virtual_call(self.building_vt, 0x2C, 0, lambda obj: 6)
        self.write(self.me+0xAC, 5)
        self.write(self.me+0x2B4, 0)
        self.write(self.me+0x5A4, 0)
        self.write(self.ally+0x30, 2)
        self.write(self.ally+0x34, self.ally+0x300)
        self.write(0xA8022C, 0x200B080)
        self.write(0xA80238, 3)
        for i, h in enumerate([self.owner, self.enemy, self.ally]):
            self.write(0x200B080+i*4, h)
        # House 0 and house 2 are allied, house 1 is their common enemy.
        self.native_call(0x4F9A10, 1,
            lambda h, i: int((self.read(h+0x30), i) in [(0, 2), (2, 0)]))
        self.vm.hook_add(UC_HOOK_CODE, self.dispatch, begin=0x4F9A10, end=0x4F9A10)
        for i in range(4):
            at = 0x2028000+i*0x1000
            self.add(at, self.building_vt, self.ally if i>=2 else self.owner,
                     50+2*(i%2), 88 if i>=2 else 50)

    def add(self, at, vt, owner, x, y):
        i = self.read(0xA8EC88)
        self.write(self.read(0xA8EC7C)+i*4, at)
        self.write(0xA8EC88, i+1)
        self.write(at, vt)
        self.write(at+0x90, 1)
        self.write(at+0x6C, 300)
        self.write(at+0x21C, owner)
        self.write(at+0x10, 400+i)
        self.place(at,x,y)

    def report(self):
        self.place(self.first, 76, 50)
        # Seven cells is in range and outside the kiting band.
        self.add(self.scout, self.unit_vt, self.ally, 69, 50)
        self.write(self.scout+0x10, 224)
        self.write(self.scout+0x2B4, self.first)
        self.write(self.scout+0xAC, 1)
        self.write(self.scout+0x5D4, self.team)
        self.write(self.team+0x24, self.team+0x200)
        self.write(self.team+0x48, 2)
        self.range[self.scout] = 9*256
        original = self.me
        self.me = self.scout
        self.tick(160)
        self.me = original


def test_ground_defender_responds_to_ground_intruder_despite_air_alarm():
    f = Front()
    f.airborne.add(f.first)
    f.place(f.second, 57, 50)
    f.write(0x2007000+0x2A4, 0x0100)
    f.tick(160)
    assert f.counter('strategy_stats', 9)
    assert f.counter('strategy_stats', 12)==1
    assert f.counter('strategy_stats', 24)==1
    assert f.read(f.me+0x2B4)==f.second
    f.write(f.second+0x6C, 0)
    f.tick(164)
    assert f.counter('strategy_stats', 16)==1
    assert f.read(f.me+0x2B4)==0


def test_nearby_spare_picks_up_ally_signal_without_joining_team():
    f = Front()
    f.place(f.me, 70, 50)
    f.report()
    f.tick(176)
    assert f.counter('strategy_stats', 10)==1
    assert f.counter('strategy_stats', 11)==1
    assert f.counter('strategy_stats', 25)==1
    assert f.counter('strategy_stats', 26)==1
    assert f.read(f.me+0x2B4)==f.first
    assert f.read(f.me+0x5D4)==0
    assert f.read(f.scout+0x5D4)==f.team
    assert f.read(f.scout+0x21C)==f.ally


def test_last_guard_stays_home_even_with_an_active_ally():
    f = Front()
    f.report()
    f.tick(176)
    assert f.counter('strategy_stats', 10)==1
    assert f.counter('strategy_stats', 11)==0
    assert f.read(f.me+0x2B4)==0
    assert f.read(f.me+0xAC)==5


def test_danger_is_shared_by_location_and_decays_by_game_frame():
    f = Field()
    f.place(f.me,56,50)
    f.place(f.first,84,50)
    f.tick(160)
    f.write(f.me+0x6C,160)
    f.tick(176)
    f.write(f.me+0x6C,110)
    f.tick(192)
    assert f.counter('strategy_stats',13)==2
    # A second unit of the same house approaches the expensive region.
    f.write(f.me+0x10,384)
    f.write(f.me+0x6C,300)
    f.place(f.me,50,50)
    f.tick(272)
    assert f.counter('strategy_stats',15)==1
    assert f.read(f.me+0xAC)==2
    f.tick(480)
    assert f.read(f.me+0x2B4)==f.first
    f.write(f.me+0x10,576)
    f.tick(5008)
    assert f.counter('strategy_stats',15)==1
    assert f.read(f.me+0x2B4)==f.first


def test_ally_under_assault_without_combat_units_gets_help():
    f = Front()
    f.place(f.first, 50, 87)
    f.place(f.second, 58, 88)
    third = 0x2033000
    f.add(third, f.virtual, f.enemy, 57, 88)
    f.range[third] = 5*256
    # Another guard can stay home.
    f.add(f.scout, f.unit_vt, f.owner, 50, 47)
    f.range[f.scout] = 9*256
    f.write(f.scout+0xAC, 5)
    f.tick(160)
    assert f.counter('strategy_stats',32) == 1
    assert f.read(f.me+0x2B4)==f.first
    assert f.read(f.scout+0x2B4)==0
    f.place(f.me, 50, 81)
    f.tick(164)
    assert f.counter('strategy_stats',33) == 1
    # Human-controlled allies no longer issue AI requests.
    f.write(f.ally+0x1ec, 1)
    f.tick(224)
    f.tick(240)  # finish the current kiting step
    assert f.read(f.me+0x2B4)==0


def test_non_aa_breaks_ground_lock_under_jumpjet():
    f = Field()
    f.airborne.add(f.second)
    f.place(f.second, 50, 51)
    f.write(0x2007000+0x2A4, 0x0100)
    f.tick(160)
    assert f.counter('strategy_stats',30)==1
    assert f.read(f.me+0xAC)==2
    assert not f.read(f.me+0x2B4)
    dest=f.read(f.me+0x5A4)
    assert f.read(dest+8)<51*256
    f.tick(164)
    assert f.read(f.me+0x5A4)==dest
    f.write(f.second+0x6C,0)
    f.tick(176)
    assert f.read(f.me+0x2B4)==f.first
    assert f.counter('strategy_stats',31)==1


def test_idle_ground_guard_evades_and_blocked_guard_does_not_lose_orders():
    for free in (True,False):
        f=Field(passable=free)
        f.airborne.add(f.second)
        f.place(f.second,50,50)
        f.write(0x2007000+0x2A4,0x0100)
        if free:
            f.write(f.me+0xAC,5)
            f.write(f.me+0x2B4,0)
            f.write(f.me+0x5A4,0)
        f.tick(160)
        assert f.counter('strategy_stats',30)==int(free)
        if not free:
            assert f.read(f.me+0x2B4)==f.first

def wave_field(ally_count):
    f=Front()
    f.vm.mem_map(0x2100000,0x80000)
    # Expand the vector without overlapping the native house array.
    for j in range(7):
        f.write(0x2170000+4*j, f.read(0x200b000+4*j))
    f.write(0xa8ec7c,0x2170000)
    f.place(f.first,150,150)
    f.place(f.second,151,150)
    f.write(f.me+0x6c,0)
    for off,pop,fn in [(0x84,0,f.type_for),(0x54,0,lambda obj:0),
                       (0x324,1,lambda obj,out:1),(0x2e4,1,lambda obj,target:0),(0x3f8,1,lambda obj,slot:0)]:
        f.virtual_call(f.building_vt,off,pop,fn)
    goal=0x2160000
    groups=[]
    for side,h in enumerate([f.owner,f.ally]):
        units=[]
        for i in range(18 if not side else ally_count):
            at=0x2100000+side*0x20000+i*4096
            f.add(at,f.unit_vt,h,50+i%6,50+side*38+i//6)
            f.write(at+0x10,800+side*256+i*16)
            f.write(at+0xac,5)
            f.range[at]=9*256
            units.append(at)
        groups.append(units)
    f.add(goal,f.building_vt,f.enemy,105,68)
    f.range[goal]=1
    for t in (640,704,768,784):
        for units in groups:
            for at in units:
                f.me=at
                f.tick(t)
    return f,groups,goal


def test_two_armies_launch_one_wave_and_leave_guards():
    f,groups,goal=wave_field(16)
    assert f.counter('strategy_stats',35)==1
    for units in groups:
        assert [f.read(at+0x2b4) for at in units] == [0,0]+[goal]*(len(units)-2)


def test_no_solo_wave_if_partner_cannot_muster():
    f,groups,goal=wave_field(11)
    assert f.counter('strategy_stats',35)==0
    assert all(f.read(at+0x2b4)!=goal for units in groups for at in units)

def test_three_failed_air_moves_resume_ground_and_call_spare_aa():
    f=Front()
    f.write(f.me+0xAC,1)
    f.write(f.me+0x2B4,f.first)
    f.airborne.add(f.second)
    f.place(f.second,50,51)
    f.write(0x2007000+0x2A4,0x0100)
    f.add(f.scout, f.unit_vt, f.owner, 54, 51)
    f.range[f.scout]=7*256
    f.write(f.scout+0xAC,5)
    for frame in range(160,305,4):
        if frame==164:
            f.write(f.me+0x2B4,f.first)
            f.write(f.me+0x5A4,0)
        f.tick(frame)
        if frame<304:
            assert not f.counter('strategy_stats',40)
    assert f.counter('strategy_stats',30)==3
    assert f.counter('strategy_stats',40)==1
    assert f.counter('strategy_stats',41)==1
    assert f.read(f.me+0x2B4)==f.first
    assert f.read(f.scout+0x2B4)==f.second
    for frame in range(308,600,4):
        f.tick(frame)
    assert f.counter('strategy_stats',30)==3


def test_aa_outside_current_range_does_not_run():
    f=Field(reach=4,enemy_reach=8)
    f.airborne.add(f.second)
    f.place(f.second,50,56)
    f.tick(160)
    assert not f.counter('strategy_stats',30)


def test_blocked_air_escape_without_support_keeps_target():
    f=Field(passable=False)
    f.airborne.add(f.second)
    f.place(f.second,50,51)
    f.write(0x2007000+0x2A4,0x0100)
    for frame in range(160,228,4):
        f.tick(frame)
    assert f.counter('strategy_stats',40)==1
    assert not f.counter('strategy_stats',41)
    assert f.read(f.me+0x2B4)==f.first
