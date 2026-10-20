from math import hypot

import pytest

from zizouqi.battle import Battle
from zizouqi.navigation import cell


def assert_clear(battle):
    live = [unit for unit in battle.units if unit.alive]
    assert len({cell(unit.x, unit.y) for unit in live}) == len(live)
    for index, unit in enumerate(live):
        assert 0 <= unit.x < 24 and 0 <= unit.y < 16
        assert all(hypot(unit.x-other.x, unit.y-other.y) >= .8-1e-8 for other in live[index+1:])


def test_vehicle_deployment_reserves_entire_cell():
    battle = Battle()
    battle.deploy(0, 'tank', 2.1, 3.1, kind='vehicle')
    with pytest.raises(ValueError, match='cell occupied'):
        battle.deploy(0, 'tank', 2.9, 3.9, kind='vehicle')
    with pytest.raises(ValueError, match='cell occupied'):
        battle.deploy(1, 'infantry', 2.2, 3.8)


def test_vehicle_routes_around_stationary_blockers():
    battle = Battle()
    battle.deploy(0, 'mover', 1.5, 7.5, kind='vehicle', speed=3, range=1, damage=0)
    battle.deploy(0, 'blocker', 3.5, 7.5, kind='vehicle', speed=0, weapons=[])
    battle.deploy(0, 'blocker', 3.5, 6.5, kind='vehicle', speed=0, weapons=[])
    battle.deploy(1, 'target', 10.5, 7.5, kind='vehicle', weapons=[], speed=0, hp=10000)
    for _ in range(120):
        battle.tick(.1)
        assert_clear(battle)
    assert battle.units[0].x > 8.5


def test_opposing_tanks_cannot_enter_one_cell_or_cross_each_other():
    battle = Battle()
    for owner, x in ((0, 3.5), (1, 8.5)):
        for y in (6.5, 7.5, 8.5):
            battle.deploy(owner, 'tank', x, y, kind='vehicle', speed=4,
                          range=1, damage=0, hp=10000)
    for _ in range(80):
        battle.tick(.1)
        assert_clear(battle)
