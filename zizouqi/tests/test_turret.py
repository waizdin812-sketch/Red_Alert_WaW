from types import SimpleNamespace
import numpy as np
from launcher_lib.utils.basereader import MixReader
from zizouqi.battle import Battle
from zizouqi.client import RemoteGame


def model(color, x, y, z):
    return dict(limbs=[dict(x_size=1, y_size=1, z_size=1, norm_type=2,
        min_bounds=[x, y, z], max_bounds=[x+1, y+1, z+1], scale=1,
        voxels={(0, 0): [dict(z=0, color=color, normal=0)]})])


def test_attached_yaw_keeps_hull_fixed_and_shared_canvas():
    palette = [0]*768
    palette[10*3:10*3+3] = [0, 255, 0]
    palette[20*3:20*3+3] = [255, 0, 0]
    args = dict(canvas_size=64, external_palette=palette,
                extra_vxls=[model(20, 14, 0, 8)], crop=False)
    body = model(10, -16, 0, 0)
    zero = MixReader.render_vxl(body, **args)
    turned = MixReader.render_vxl(body, turret_rotation_deg=90, **args)
    assert zero.size == turned.size == (64, 64)
    a, b = np.array(zero), np.array(turned)
    hull_a, hull_b = np.all(a == [0, 255, 0, 255], axis=2), np.all(b == [0, 255, 0, 255], axis=2)
    assert hull_a.any() and np.array_equal(hull_a, hull_b)
    turret_a, turret_b = np.all(a == [255, 0, 0, 255], axis=2), np.all(b == [255, 0, 0, 255], axis=2)
    assert turret_a.any() and turret_b.any() and not np.array_equal(turret_a, turret_b)
    legacy = MixReader.render_vxl(body, **dict(args, crop=True))
    assert legacy.size != zero.size
    assert np.array_equal(np.array(legacy), a[zero.getbbox()[1]-4:zero.getbbox()[3]+4,
                                              zero.getbbox()[0]-4:zero.getbbox()[2]+4])


def test_stationary_turret_aim_does_not_rotate_hull_and_moving_hull_turns():
    battle = Battle()
    battle.deploy(0, 'tank', 0, 0, facing=2, turret=True, range=3)
    battle.deploy(1, 'target', 0, 2, weapons=[])
    battle.tick(1/60)
    tank = battle.units[0]
    assert tank.facing == 2 and tank.turret_facing == 4
    assert next(e for e in battle.events if e['type'] == 'attack')['facing'] == 4
    battle.units[1].y = 8
    battle.tick(1/60)
    assert tank.facing == tank.turret_facing == 4 and tank.y > 0
    snapshot = battle.snapshot()['units'][0]
    assert snapshot['turret'] and snapshot['turret_facing'] == 4


def test_slot_one_rotates_body_and_turret_independently_without_mutating_server_state():
    unit = dict(uid='1-0', unit_id='tank', owner=1, x=20, y=10, facing=2, turret_facing=4,
                body_angle=16384, turret_angle=30000)
    event = dict(type='attack', x=20, y=10, tx=10, ty=5, facing=2, muzzle=[5270, 2500, 100])
    projectile = dict(id=2, position=[5270, 2500, 100], velocity=[20., -30., 12.], facing=2)
    state = dict(winner=None, phase='combat', round=1, remaining=0,
        battle=dict(winner=None, units=[unit], events=[event], projectiles=[projectile]),
        **{key: {'0': {}, '1': {}} for key in ('scores', 'gold', 'ready', 'shop', 'library')})
    client = SimpleNamespace(state=state, slot=1, changed=SimpleNamespace(connect=lambda callback: None))
    remote = RemoteGame(client)
    remote.update()
    shown = remote.snapshot()['battle']['units'][0]
    assert (shown['facing'], shown['turret_facing']) == (6, 0)
    assert (shown['x'], shown['y']) == (4, 6)
    assert (shown['body_angle'], shown['turret_angle']) == (49152, 62768)
    assert unit['facing'] == 2 and unit['turret_facing'] == 4
    assert remote.snapshot()['battle']['events'][0]['muzzle'] == (874, 1596, 100)
    assert event['muzzle'] == [5270, 2500, 100]
    shown_shot = remote.snapshot()['battle']['projectiles'][0]
    assert shown_shot['position'] == (874, 1596, 100)
    assert shown_shot['velocity'] == (-20., 30., 12.)
    assert shown_shot['facing'] == 6
    assert projectile['position'] == [5270, 2500, 100]
    assert projectile['velocity'] == [20., -30., 12.]


def turning_battle(**weapon):
    battle = Battle()
    battle.deploy(0, 'tank', 0, 0, turret=True, rot=8, turret_rot=2, facing=2,
        weapons=[dict(dict(id='gun', slot='primary', damage=10, modifiers={'none': 1},
                           range=5, rof_frames=60, duration=0, fire_frame=0), **weapon)])
    battle.deploy(1, 'target', 0, 2, hp=1000, weapons=[])
    return battle


def test_ini_turn_rate_delays_shot_until_facing_tolerance():
    battle = turning_battle()
    battle.tick(.25)
    tank = battle.units[0]
    assert tank.body_angle == 16384
    assert 16384 < tank.turret_angle < 32768-2048
    assert battle.units[1].hp == 1000
    assert not [event for event in battle.events if event['type'] == 'attack']
    battle.tick(.25)
    shot = next(event for event in battle.events if event['type'] == 'attack')
    assert shot['time'] == .483
    assert battle.units[1].hp == 990
    assert tank.body_angle == 16384 and tank.turret_angle != tank.body_angle
    assert not any(key.startswith('_') for key in battle.snapshot()['units'][0])


def test_homing_projectile_has_wider_angle_and_omni_fire_bypasses_angle():
    homing = turning_battle(projectile_rot=1)
    homing.tick(.25)
    homing.tick(.25)
    assert next(e for e in homing.events if e['type'] == 'attack')['time'] == .417
    omni = turning_battle(omni_fire=True)
    omni.tick(1/60)
    assert omni.units[0].turret_angle == 16384
    assert omni.units[1].hp == 990
