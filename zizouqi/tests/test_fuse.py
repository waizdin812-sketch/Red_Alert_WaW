import subprocess
import sys

from zizouqi.assets import ROOT
from zizouqi.fuse import ProjectileFuse, projectile_fuse_gate
from zizouqi.weapons import degenerate_damage


def test_arm_delay_near_target_and_distance_trend():
    fuse = ProjectileFuse.launch((1024, 0, 0), (0, 0, 0), 100, 5, 1)
    assert fuse.lifetime_frames == 5
    assert fuse.check((0, 0, 0), 104) == 0 and fuse.previous_distance == 1024
    assert fuse.check((63, 0, 0), 105) == 1 and fuse.previous_distance == 1024
    assert fuse.check((128, 0, 0), 106) == 0
    previous = fuse.previous_distance
    assert fuse.check((256, 0, 0), 107) == 2 and fuse.previous_distance == previous


def test_aircraft_arm_override_paused_timer_and_frame_wrap():
    normal = ProjectileFuse.for_projectile((1024, 0, 0), (0, 0, 0), 100, 200)
    aircraft = ProjectileFuse.for_projectile((1024, 0, 0), (0, 0, 0), 100, 200, True)
    assert normal.arm_frames == 200 and aircraft.arm_frames == 0
    assert normal.lifetime_frames == aircraft.lifetime_frames == 2147483647
    normal.start_frame = -1
    assert normal.check((0, 0, 0), 10000) == 0
    aircraft.start_frame = 2147483640
    assert aircraft.check((0, 0, 0), -2147483640) == 1


def test_fuse_against_current_exe():
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.fuse_probe'],
                             cwd=ROOT, capture_output=True, text=True, timeout=45)
    assert process.returncode == 0, process.stdout+process.stderr
    assert '12 current-EXE fuse initializations, 300 Arm checks and 12 MoveTo selections matched' in process.stdout


def test_arm_caller_dropping_and_jumpjet_correction():
    assert projectile_fuse_gate(1) == (0, False, False)
    assert projectile_fuse_gate(1, ranged=True) == (1, True, True)
    assert projectile_fuse_gate(2, projectile_rot=40) == (2, True, False)
    assert projectile_fuse_gate(2, projectile_rot=40, owner_jumpjet=True) == (1, True, True)
    assert projectile_fuse_gate(1, ranged=True, dropping=True) == (1, False, False)
    assert projectile_fuse_gate(1, ranged=True, dropping=True, contact=True) == (1, True, True)
    assert projectile_fuse_gate(0, contact=True, cell_contact=True) == (0, True, True)
    assert projectile_fuse_gate(1, ranged=True, has_target=False) == (1, True, False)


def test_damage_degenerates_only_to_selected_floor():
    assert degenerate_damage(100) == 99
    assert degenerate_damage(5) == 5
    assert degenerate_damage(4) == 4
    assert degenerate_damage(100, amount=-10, limit=200) == 99
    assert degenerate_damage(100, amount=20, limit=90) == 90
    assert degenerate_damage(80, amount=20, limit=90) == 80


def test_fuse_caller_and_damage_degeneration_against_current_exe():
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.fuse_gate_probe'],
                             cwd=ROOT, capture_output=True, text=True, timeout=45)
    assert process.returncode == 0, process.stdout+process.stderr
    assert '864 current-EXE fuse caller/detonation gate cases matched' in process.stdout
    assert '225 current-EXE projectile damage degeneration cases matched' in process.stdout
