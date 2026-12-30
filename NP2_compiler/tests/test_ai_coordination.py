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
        self.write(0x200B000+i*4, at)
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
