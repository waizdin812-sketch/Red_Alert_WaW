from zizouqi.facing import Facing, can_fire_angle


def test_current_divides_before_multiplying_and_retarget_preserves_current():
    facing = Facing()
    facing.set_rot(3)
    assert facing.set_desired(8192, 0)
    assert facing.duration == 10
    assert facing.current(0) == 2
    assert facing.current(1) == 821
    assert facing.current(10) == 8192
    before = facing.current(3)
    assert facing.set_desired(0, 3)
    assert facing.start == before
    assert not facing.set_desired(0, 4)
    assert facing.started == 3


def test_shortest_wrap_and_zero_rate_and_clamp():
    facing = Facing(desired=65500, start=65500)
    facing.set_rot(1)
    facing.set_desired(500, 0)
    assert facing.duration == 2
    assert facing.current(1) == 232
    assert facing.current(2) == 500
    facing.set_rot(0)
    facing.set_desired(25000, 3)
    assert facing.current(3) == 25000
    facing.set_rot(1000)
    assert facing.rate == 127*256


def test_fire_angle_boundaries_wrap_and_omnidirectional_exceptions():
    assert can_fire_angle(2048, 0, {})
    assert not can_fire_angle(2049, 0, {})
    assert can_fire_angle(65535, 0, {})
    assert can_fire_angle(4096, 0, {'projectile_rot': 1})
    assert not can_fire_angle(4097, 0, {'projectile_rot': 1})
    assert can_fire_angle(32768, 0, {'omni_fire': True})
    assert can_fire_angle(32768, 0, {'visceroid': True})
