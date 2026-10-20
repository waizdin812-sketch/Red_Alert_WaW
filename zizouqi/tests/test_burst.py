from random import Random
from zizouqi.battle import Battle
from zizouqi.weapons import rearm_frames


def weapon(**overrides):
    return dict(dict(id='burst', burst=3, burst_delays=[0, 3, -1, -1],
        rof_frames=30, damage=10, range=5, minimum_range=0,
        modifiers={'none': 1}, duration=0, fire_frame=0), **overrides)


def match(descriptor):
    battle = Battle(19)
    battle.deploy(0, 'tank', 0, 0, weapons=[dict(descriptor, slot='primary')])
    battle.deploy(1, 'target', 2, 0, hp=1000, weapons=[])
    return battle


def test_burst_shots_and_full_reload_survive_coarse_network_tick():
    battle = match(weapon())
    battle.tick(.25)
    shots = [event for event in battle.events if event['type'] == 'attack']
    assert [shot['burst_index'] for shot in shots] == [0, 1, 2]
    assert [shot['time'] for shot in shots] == [.017, .033, .083]
    assert battle.units[1].hp == 970
    battle.tick(.25)
    assert not [event for event in battle.events if event['type'] == 'attack']
    battle.tick(.1)
    assert [event['burst_index'] for event in battle.events if event['type'] == 'attack'] == [0, 1]


def test_minimum_range_prevents_damage_and_windup():
    battle = match(weapon(minimum_range=3))
    battle.tick(.25)
    assert battle.units[1].hp == 1000
    assert battle.units[0].windup is None
    assert not battle.events


def test_explicit_delay_zero_and_random_fallback_then_full_rof():
    descriptor = weapon()
    assert rearm_frames(descriptor, 1, Random(1)) == 0
    assert rearm_frames(descriptor, 2, Random(1)) == 3
    assert rearm_frames(descriptor, 3, Random(1)) == 30
    descriptor['burst_delays'] = []
    assert 3 <= rearm_frames(descriptor, 1, Random(1)) <= 5


def test_use_rof_as_burst_delays_overrides_short_delay():
    battle = match(weapon(use_rof_as_burst_delays=True))
    battle.tick(.25)
    assert [event['burst_index'] for event in battle.events if event['type'] == 'attack'] == [0]
    battle.tick(.25)
    assert not [event for event in battle.events if event['type'] == 'attack']
    battle.tick(.1)
    assert [event['burst_index'] for event in battle.events if event['type'] == 'attack'] == [1]
