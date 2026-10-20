from copy import deepcopy

import pytest

from zizouqi.assets import AssetStore
from zizouqi.battle import Battle
from zizouqi.ballistics import ballistic_step
from zizouqi.flight import ArcingFlight


@pytest.fixture(scope='module')
def tank():
    return AssetStore().heroes['mtnk']


def fire(tank):
    battle = Battle()
    battle.deploy(0, 'mtnk', 5, 5, turret=True, facing=2, turret_facing=2,
                  weapons=tank['weapons'], speed=0)
    battle.deploy(1, 'target', 9, 5, hp=10000, armor='heavy', weapons=[], speed=0)
    battle.tick(1/60)
    assert battle.events[0]['ballistic']
    battle.units[0].cooldown = 999
    return battle


def test_live_tank_flies_from_flh_with_gravity(tank):
    battle = fire(tank)
    flight = battle.projectiles[0]['_flight']
    assert flight.position == (1430, 1280, 100)
    expected = ballistic_step(flight.position, flight.velocity, tank['weapon']['gravity'])
    battle.tick(1/60)
    assert (flight.position, flight.velocity) == expected
    assert battle.snapshot()['projectiles'][0]['position'] == flight.position
    assert battle.units[1].hp == 10000
    for _ in range(180):
        battle.tick(1/60)
        if not battle.projectiles:
            break
    assert not battle.projectiles
    impact = next(e for e in battle.events if e['type'] == 'impact')
    assert impact['impact_reason'] in ('target_cell', 'ground')
    assert battle.units[1].hp < 10000


def test_moving_target_is_not_guaranteed_damage(tank):
    battle = fire(tank)
    battle.units[1].x, battle.units[1].y = 15, 12
    for _ in range(180):
        battle.tick(1/60)
        if not battle.projectiles:
            break
    assert not battle.projectiles
    assert battle.units[1].hp == 10000
    impact = next(e for e in battle.events if e['type'] == 'impact')
    assert impact['tx'] < 12


def test_failed_launch_solver_is_explicit(tank):
    for speed in (0, -1):
        weapon = deepcopy(tank['weapon'])
        assert ArcingFlight.launch(weapon, (0, 0, 100), (1024, 0, 0), speed, 0) is None


def test_fractional_ticks_do_not_double_flight_steps(tank):
    full, half = fire(tank), fire(tank)
    full.tick(1/60)
    half.tick(1/120)
    half.tick(1/120)
    a, b = full.projectiles[0]['_flight'], half.projectiles[0]['_flight']
    assert (a.position, a.velocity) == (b.position, b.velocity)


def test_decay_changes_live_shot_not_shared_weapon(tank):
    weapon = deepcopy(tank['weapon'])
    weapon.update(degenerates=True, degenerate_amount=7, degenerate_limit=5)
    flight = ArcingFlight.launch(weapon, (1430, 1280, 100), (2304, 1280, 0), 88, 0)
    assert flight is not None
    flight.advance(1/60, 1, weapon, (2304, 1280, 0))
    assert flight.damage == 68
    assert weapon['damage'] == tank['weapon']['damage'] == 75


def test_explosion_damages_nearby_unit_instead_of_departed_target(tank):
    battle = fire(tank)
    battle.units[1].x, battle.units[1].y = 15, 12
    # A unit already in the battle moves into the stored aim location.
    victim = deepcopy(battle.units[1])
    victim.uid = '1-bystander'
    victim.x, victim.y = 9, 5
    battle.units.append(victim)
    for _ in range(180):
        battle.tick(1/60)
        if not battle.projectiles:
            break
    assert battle.units[1].hp == 10000
    assert victim.hp < 10000


def test_owned_ground_path_does_not_invent_a_collision(tank):
    flight = ArcingFlight.launch(tank['weapon'], (1280, 1280, 1), (2304, 1280, 0), 88, 0)
    flight.velocity = (40., 0., -2.)
    assert not flight.advance(1/60, 1, tank['weapon'])
    assert flight.position == (1320, 1280, -7)
    assert flight.velocity == (40., 0., -8.)
    orphan = ArcingFlight.launch(tank['weapon'], (1280, 1280, 1), (2304, 1280, 0), 88, 0,
                                has_owner=False)
    orphan.velocity = (40., 0., -2.)
    assert orphan.advance(1/60, 1, tank['weapon'])
    assert orphan.position == (1320, 1280, 0)
    assert orphan.velocity == (30., 0., 6.)
