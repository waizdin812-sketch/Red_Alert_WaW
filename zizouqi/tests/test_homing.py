"""Homing component arithmetic and original instruction execution checks."""
import subprocess
import sys
from types import SimpleNamespace

import pytest

from zizouqi.assets import ROOT
from zizouqi.homing import HomingSpeed, homing_turn_rate
from zizouqi.weapons import compile_weapons


def test_homing_ini_compiler_preserves_constructor_defaults_and_overrides():
    store = SimpleNamespace(art={}, unit=lambda uid: {'primary': 'missile'}, rules={
        'missile': {'projectile': 'guided', 'speed': '40', 'damage': '73'},
        'guided': {'rot': '20'}})
    weapon = compile_weapons(store, 'unit')[0]
    assert (weapon['acceleration'], weapon['course_lock_duration'], weapon['very_high'],
            weapon['level'], weapon['missile_rot_variation'], weapon['missile_safety_altitude']) == (
                3, 0, False, False, .25, 500)
    store.rules['guided'].update(acceleration='7', courselockduration='12', veryhigh='yes',
                                 level='yes', aa='yes', ag='no', subjecttowalls='yes')
    store.rules['general'] = {'missilerotvar': '.125', 'missilesafetyaltitude': '750'}
    weapon = compile_weapons(store, 'unit')[0]
    assert (weapon['acceleration'], weapon['course_lock_duration'], weapon['very_high'],
            weapon['level'], weapon['missile_rot_variation'], weapon['missile_safety_altitude']) == (
                7, 12, True, True, .125, 750)
    assert weapon['aa'] and not weapon['ag'] and weapon['subject_to_walls']
    assert weapon['damage'] == 73


def test_default_lock_accelerates_on_even_frames_only():
    state = HomingSpeed()
    assert state.update((1., 0., 0.), 20, frame=1) == (1., 0., 0.)
    assert state.course_locked
    assert state.update((1., 0., 0.), 20, frame=2) == (2., 0., 0.)
    assert state.course_locked


def test_explicit_lock_counter_expires_and_preserves_configured_acceleration():
    state = HomingSpeed()
    assert state.update((1., 0., 0.), 40, 3, 2, 0) == (4., 0., 0.)
    assert state.course_locked and state.lock_counter == 1
    state.update((4., 0., 0.), 40, 3, 2, 1)
    assert not state.course_locked and state.lock_counter == 2


def test_deceleration_uses_truncated_half_acceleration():
    state = HomingSpeed(False)
    assert state.update((100., 0., 0.), 40, 3) == (98.99999999999999, 0., 0.)


def test_turn_variation_repeats_every_fifteen_frames():
    source, target = (0, 0, 0), (1024, 0, 0)
    rates = [homing_turn_rate(40, .3, frame, 123, source, target) for frame in range(30)]
    assert rates[:15] == rates[15:]
    assert len(set(rates)) > 1
    assert homing_turn_rate(40, 0, 0, 0, source, (128, 0, 0)) == 60
    assert homing_turn_rate(40, 0, 0, 0, source, (256, 0, 0)) == 40


@pytest.mark.parametrize('module,expected', [
    ('homing_speed_probe', '3000 current-EXE homing speed/course-lock cases matched'),
    ('homing_turn_probe', '1920 current-EXE homing turn-rate cases matched'),
    ('homing_yaw_probe', '392 current-EXE homing horizontal heading and velocity cases matched'),
    ('homing_angle_probe', '729 current-EXE homing angle step cases matched'),
    ('homing_pitch_probe', '644 current-EXE homing pitch velocity cases matched'),
    ('homing_direct_probe', '784 current-EXE connected homing direct guidance cases matched'),
    ('homing_guidance_probe', '16 connected homing trajectories matched (480 frames)'),
    ('homing_terrain_probe', '1268 current-EXE connected homing terrain cases matched'),
    ('homing_full_probe', '1652 current-EXE complete homing guidance cases matched'),
    ('homing_launch_probe', '560 current-EXE homing launch/MoveTo cases and lock initialization matched'),
    ('homing_proximity_probe', '960 current-EXE homing proximity/contact cases matched'),
    ('homing_approach_probe', '960 current-EXE homing approach cases matched'),
    ('homing_collision_probe', '56 safety-altitude and 432 bridge-crossing current-EXE cases matched'),
    ('homing_post_move_probe', '1344 current-EXE post-move collision cases matched'),
    ('homing_parameters_probe', '18 current-EXE homing parameter reads and constructor defaults matched'),
    ('homing_target_loss_probe', '384 target-loss and 24 cell-coordinate current-EXE cases matched'),
])
def test_homing_original_instruction_probes(module, expected):
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.'+module],
                             cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert process.returncode == 0, process.stdout+process.stderr
    assert expected in process.stdout
