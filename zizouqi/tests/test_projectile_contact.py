import subprocess
import sys

import pytest

from zizouqi.assets import ROOT
from zizouqi.ballistics import target_cell_contact, target_snap


def test_target_cell_contact_height_boundary_vertical_and_negative_coordinates():
    assert target_cell_contact((255, 255), (0, 0), 207)
    assert not target_cell_contact((255, 255), (0, 0), 208)
    assert target_cell_contact((255, 255), (0, 0), 207, 104)
    assert not target_cell_contact((255, 255), (0, 0), 208, 104)
    assert not target_cell_contact((255, 255), (0, 0), 0, 104, vertical=True)
    assert target_cell_contact((-255, -1), (255, 0), 0, 104)
    assert not target_cell_contact((-256, 0), (0, 0), 0, 104)
    assert not target_cell_contact((256, 0), (255, 0), 0, 104)


def test_snap_distance_speed_cell_flag_and_bypass_flags():
    assert target_snap((128, 0, 0), (0, 0, 0), (0., 0., 0.))
    assert target_snap((129, 0, 0), (0, 0, 0), (0., 0., 0.))
    assert not target_snap((130, 0, 0), (0, 0, 0), (0., 0., 0.))
    assert target_snap((200, 0, 0), (0, 0, 0), (100., 0., 0.))
    assert target_snap((201, 0, 0), (0, 0, 0), (100., 0., 0.))
    assert not target_snap((202, 0, 0), (0, 0, 0), (100., 0., 0.))
    assert target_snap((384, 0, 0), (0, 0, 0), (0., 0., 0.), cell_contact=True)
    assert target_snap((1000, 0, 0), (0, 0, 0), (0., 0., 0.), arm_state=1)
    assert not target_snap((0, 0, 0), (0, 0, 0), (0., 0., 0.), arm_state=1, airburst=True)
    assert not target_snap((0, 0, 0), (0, 0, 0), (0., 0., 0.), proximity=True)


@pytest.mark.parametrize('module,expected', [
    ('target_contact_probe', '2592 current-EXE target-cell contact cases matched'),
    ('target_snap_probe', '2592 current-EXE target snap cases matched'),
])
def test_projectile_contact_against_current_exe(module, expected):
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.'+module],
                             cwd=ROOT, capture_output=True, text=True, timeout=45)
    assert process.returncode == 0, process.stdout+process.stderr
    assert expected in process.stdout


def test_world_height_initialization_against_current_exe():
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.world_constants_probe'],
                             cwd=ROOT, capture_output=True, text=True, timeout=45)
    assert process.returncode == 0, process.stdout+process.stderr
    assert '2 current-EXE startup constant chains produce level height 104' in process.stdout
