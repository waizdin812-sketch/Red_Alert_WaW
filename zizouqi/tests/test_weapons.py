from zizouqi.battle import Battle
from zizouqi.assets import AssetStore
from zizouqi.presentation import Sprites
from zizouqi.weapons import firing_speed


def test_shell_damage_waits_for_impact_and_survives_shooter_death():
    battle = Battle()
    battle.deploy(0, 'tank', 0, 0, damage=100, hp=1,
                  weapon=dict(projectile='120mm', speed=2, duration=.6))
    battle.deploy(1, 'gun', 2, 0, damage=1)
    battle.tick(.1)
    assert not battle.units[0].alive
    assert battle.units[1].hp == 100
    assert not battle.done
    assert battle.projectiles
    for _ in range(10):
        battle.tick(.1)
    assert battle.units[1].hp == 0
    assert battle.done and battle.winner is None


def test_real_tank_parts_and_weapon_effects_render():
    store = AssetStore()
    sprites = Sprites(store)
    assert store.heroes['mtnk']['kind'] == 'vehicle'
    assert store.heroes['mtnk']['weapon']['projectile'] == '120mm'
    cannon = store.heroes['mtnk']['weapon']
    assert cannon['raw']['weapon']['speed'] == '40'
    assert cannon['range'] == 5.75 and cannon['gravity'] == 6
    assert cannon['engine_speed'] == 102 and cannon['speed'] == 102*60/256
    assert firing_speed(cannon, 512) == 60
    assert firing_speed(cannon, 1280) == 95
    for distance, expected_speed in ((2, 60), (5, 95)):
        battle = Battle()
        battle.deploy(0, 'mtnk', 0, 0, weapons=[cannon], speed=0)
        battle.deploy(1, 'target', distance, 0, hp=10000, speed=0, weapons=[])
        battle.tick(1/60)
        attack = next(event for event in battle.events if event['type'] == 'attack')
        assert attack['launch_speed'] == expected_speed
        assert abs(attack['travel']-distance/(expected_speed*60/256)) < 1e-12
        assert cannon['engine_speed'] == 102
    tank = sprites.image('mtnk', facing=2)
    assert tank and not tank.isNull()
    assert len(sprites.sheets['mtnk']) >= 2
    for name in ('120mm', 'gunfire', 's_bang48'):
        frame = sprites.effect(name, 0)
        assert frame and not frame.isNull(), name


def test_real_cannon_without_image_flies_and_inviso_with_image_is_immediate():
    store = AssetStore()
    cannon = store.heroes['ftiger']['weapon']
    assert cannon['raw']['weapon']['projectile'] == 'cannoninviso'
    assert cannon['has_projectile'] and not cannon['inviso'] and cannon['projectile'] == ''
    assert cannon['arm_frames'] == 200
    for inviso in (False, True):
        weapon = dict(cannon, inviso=inviso, projectile='120mm' if inviso else '')
        battle = Battle()
        battle.deploy(0, 'ftiger', 0, 0, weapon=weapon, speed=0)
        battle.deploy(1, 'target', 2, 0, hp=10000, armor='heavy', speed=0, weapons=[])
        battle.tick(1/60)
        attack = next(event for event in battle.events if event['type'] == 'attack')
        if inviso:
            assert attack['travel'] == 0 and not battle.projectiles
            assert battle.units[1].hp < 10000
        else:
            assert attack['travel'] > 0 and battle.projectiles
            assert battle.units[1].hp == 10000
