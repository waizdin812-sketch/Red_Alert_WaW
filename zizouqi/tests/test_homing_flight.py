from copy import deepcopy

import pytest

from zizouqi.assets import AssetStore
from zizouqi.battle import Battle
from zizouqi.flight import HomingFlight
from zizouqi.weapons import total_damage


@pytest.fixture(scope='module')
def missile():
    return AssetStore().heroes['ftiger']['weapon']


def fire(weapon):
    battle = Battle()
    battle.deploy(0, 'ftiger', 5, 5, turret=True, facing=2, turret_facing=2,
                  weapons=[weapon], speed=0)
    battle.deploy(1, 'target', 9, 5, hp=10000, armor='heavy', weapons=[], speed=0)
    battle.tick(1/60)
    assert isinstance(battle.projectiles[0]['_flight'], HomingFlight)
    battle.units[0].cooldown = 999
    return battle


def finish(battle):
    for _ in range(900):
        battle.tick(1/60)
        if not battle.projectiles:
            return next(e for e in battle.events if e['type'] == 'impact')
    pytest.fail('guided flight did not end')


def test_real_missile_uses_flight_snapshots_and_ini_damage(missile):
    battle = fire(missile)
    flight = battle.projectiles[0]['_flight']
    assert battle.snapshot()['projectiles'][0]['position'] == flight.position
    assert battle.units[1].hp == 10000
    shot = battle.projectiles[0]
    shot['impact'] = battle.time  # A provisional time can no longer force impact.
    battle.tick(1/60)
    assert battle.projectiles and battle.units[1].hp == 10000
    impact = finish(battle)
    assert impact['impact_reason'] in ('near_target', 'ground', 'arm', 'approach')
    damage = total_damage(missile['damage'], missile['modifiers']['heavy'])
    assert battle.units[1].hp == 10000-damage


def test_guidance_follows_moving_target(missile):
    battle = fire(missile)
    battle.units[1].x, battle.units[1].y = 10, 7
    impact = finish(battle)
    assert (impact['tx'], impact['ty']) == (10, 7)
    assert battle.units[1].hp < 10000


def test_target_death_uses_its_current_cell_and_never_retargets(missile):
    battle = fire(missile)
    target = battle.units[1]
    target.x, target.y = 10.2, 7.1
    target.alive = False
    flight = battle.projectiles[0]['_flight']
    battle.tick(1/60)
    assert flight.target_lost and flight.target_coords == (2688, 1920, 0)
    impact = finish(battle)
    assert (impact['tx'], impact['ty']) == (10.5, 7.5)
    assert target.hp == 10000


def test_fractional_frames_and_acceleration_are_live_parameters(missile):
    slow = deepcopy(missile)
    slow['acceleration'] = 1
    fast = deepcopy(missile)
    fast['acceleration'] = 20
    a, b, c = fire(slow), fire(slow), fire(fast)
    a.tick(1/60)
    b.tick(1/120)
    b.tick(1/120)
    c.tick(1/60)
    af, bf, cf = (battle.projectiles[0]['_flight'] for battle in (a, b, c))
    assert (af.position, af.velocity) == (bf.position, bf.velocity)
    assert sum(v*v for v in cf.velocity) > sum(v*v for v in af.velocity)


def test_special_launches_remain_explicitly_outside_ordinary_flight(missile):
    for flag in ('arcing', 'vertical', 'dropping', 'inaccurate', 'airburst', 'proximity', 'level'):
        weapon = dict(missile, **{flag: True})
        assert HomingFlight.launch(weapon, (1280, 1280, 100), (2304, 1280, 0), 102, 0, 16384, 1) is None
    assert HomingFlight.launch(missile, (1280, 1280, 0), (2304, 1280, 0), 102, 0, 16384, 1) is None


def test_turning_projectile_snapshot_updates_visual_direction(missile):
    battle = fire(missile)
    battle.units[1].x, battle.units[1].y = 15, 12
    facings = set()
    for _ in range(120):
        battle.tick(1/60)
        facings.update(shot['facing'] for shot in battle.snapshot()['projectiles'])
        if not battle.projectiles:
            break
    assert facings and facings != {2}
