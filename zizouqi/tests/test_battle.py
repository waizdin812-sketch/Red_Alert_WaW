from zizouqi.battle import Battle


def test_diagonal_range_boundary_terminates_and_lethal_attacks_trade():
    battle = Battle()
    for owner, x, y in ((0, 3.5, 3.5), (1, 22.5, 1.5)):
        battle.deploy(owner, 'hero', x, y, hp=100, damage=100,
                      speed=2, range=2)
    for _ in range(200):
        battle.tick()
        if battle.done:
            break
    assert battle.done
    assert battle.winner is None
    assert all(not unit.alive for unit in battle.units)


def test_weapon_interval_is_used_after_every_shot():
    battle = Battle()
    battle.deploy(0, 'fast', 0, 0, attack_interval=.2, damage=10)
    battle.deploy(1, 'target', 1, 0, hp=1000, damage=0)
    battle.tick(.1)
    battle.tick(.1)
    battle.tick(.1)
    assert battle.units[1].hp == 980
