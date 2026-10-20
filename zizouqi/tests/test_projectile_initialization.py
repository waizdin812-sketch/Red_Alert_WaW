import subprocess
import sys

import pytest

from zizouqi.assets import ROOT
from zizouqi.ballistics import (
    ballistic_advance, engine_atan2, firing_heading, initial_velocity_scale,
    plane_ground_contact,
    plane_ground_update,
)


def test_atan_stored_constant_and_heading_quadrants():
    assert engine_atan2(1, 0) == 1.5707963705062866
    assert engine_atan2(-1, 0) == -1.5707963705062866
    assert engine_atan2(1024, -1) == 1.5707962830835065
    assert [firing_heading(x, y) for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1))] == [16383, 32767, 49153, 0]


def test_initial_speed_distance_cap_and_steering_override():
    assert initial_velocity_scale(200, (64, 0, 0)) == 31.999999999999993
    assert initial_velocity_scale(200, (1, 0, 0)) == 0
    assert initial_velocity_scale(200, (1024, 0, 0), projectile_rot=40) == 0.9999999999999998
    assert initial_velocity_scale(200, (1024, 0, 0), vertical=True) == 0.9999999999999998
    assert initial_velocity_scale(200, (1024, 0, 0), projectile_rot=40, radial_segments=8) == 200


def test_ground_checks_float_height_before_integer_writeback():
    location, _ = ballistic_advance((0, 0, 0), (0., 0., 5.9), 6)
    assert int(location[2]) == 0
    assert plane_ground_contact(location[2], 0) == (True, 0)
    assert plane_ground_contact(0, 0) == (False, 0)
    assert plane_ground_contact(-99.9, 0) == (True, 0)
    assert plane_ground_contact(-100, 0) == (True, -100)


def test_owned_flat_ground_path_skips_clamp_and_reflection():
    velocity = (70.123456789, -20.2, -35.9)
    assert plane_ground_update(-.1, velocity, has_owner=True) == (False, -.1, velocity)
    contact, height, reflected = plane_ground_update(-.1, velocity)
    assert contact and height == 0
    assert reflected == (52.592586517333984, -15.149998664855957, 26.924997329711914)


@pytest.mark.parametrize('module,expected', [
    ('heading_velocity_probe', '49 atan2, 49 headings, 196 horizontal velocities'),
    ('initial_velocity_probe', '360 current-EXE initial velocity cases matched'),
    ('ground_contact_probe', '524 current-EXE plane ground contact cases matched'),
    ('ground_update_probe', '420 current-EXE flat ground update/writeback cases matched'),
])
def test_initialization_and_ground_against_current_exe(module, expected):
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.'+module],
                             cwd=ROOT, capture_output=True, text=True, timeout=45)
    assert process.returncode == 0, process.stdout+process.stderr
    assert expected in process.stdout
