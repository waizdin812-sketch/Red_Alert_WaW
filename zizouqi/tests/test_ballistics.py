from zizouqi.ballistics import engine_sqrt, calculate_speed, launch_angle, launch_pitch, pitch_velocity, ballistic_step
from zizouqi.ballistics import arcing_launch_velocity
from zizouqi.ballistics import select_lobber


def test_engine_sqrt_truncates_table_and_accepts_negative():
    assert engine_sqrt(0) == 0
    assert engine_sqrt(-4) == engine_sqrt(4) == 2
    assert engine_sqrt(1+1/8192) == 1+511/8388608


def test_nonsteering_speed_uses_range_gravity_and_floater_not_ini_speed():
    assert calculate_speed(40, 1536, 6) == 105
    assert calculate_speed(200, 1536, 6) == 105
    assert calculate_speed(40, 1536, 6, floater=True) == 74
    assert calculate_speed(100, 1536, 6, projectile_rot=1) == 100
    assert calculate_speed(100, 1536, 6, has_projectile=False) == 100
    assert calculate_speed(0, 1536, 10, floater=True) == 95


def test_launch_solver_distinguishes_lobber_and_unreachable_target():
    ordinary = launch_angle(102, 768, 0, 6)
    lobbed = launch_angle(102, 768, 0, 6, True)
    assert 0 < ordinary < lobbed
    assert launch_angle(20, 2048, 0, 6) is None
    # The EXE ignores failure of the distance+1 test at this range boundary.
    assert launch_angle(1, 1, 0, 1) is not None
    assert launch_pitch(1, 1, 0, 1) is None
    pitch = launch_pitch(102, 768, 0, 6)
    vx, vy, vz = pitch_velocity(pitch, 102., 0., 102.)
    assert 0 < vx < 102 and vy == 0 and vz > 0


def test_launch_chain_against_current_exe():
    import subprocess
    import sys
    from zizouqi.assets import ROOT
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.launch_angle_probe'],
                             cwd=ROOT, capture_output=True, text=True, timeout=45)
    assert process.returncode == 0, process.stdout+process.stderr
    assert '864 angles, 862 pitches, 646 velocities' in process.stdout


def test_gravity_precedes_movement_and_sublepton_position_is_discarded():
    location, velocity = ballistic_step((100, 100, 100), (.9, -.9, 3.5), 6)
    assert location == (100, 99, 97)
    assert velocity == (.9, -.9, -2.5)
    assert ballistic_step(location, velocity, 6)[0] == (100, 98, 88)


def test_ballistic_steps_against_current_exe():
    import subprocess
    import sys
    from zizouqi.assets import ROOT
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.ballistic_step_probe'],
                             cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert process.returncode == 0, process.stdout+process.stderr
    assert '1500 current-EXE gravity/position steps matched' in process.stdout


def test_arcing_launch_solves_with_capped_speed_and_retains_failure():
    assert launch_pitch(20, 1, 0, 1) is not None
    assert arcing_launch_velocity(20, (1, 0, 0), 1) is None
    ordinary = arcing_launch_velocity(102, (768, 512, 0), 6)
    lobbed = arcing_launch_velocity(102, (768, 512, 0), 6, lobber=True)
    assert ordinary is not None and lobbed is not None
    assert ordinary[0] > lobbed[0] > 0
    assert ordinary[1] > lobbed[1] > 0
    assert lobbed[2] > ordinary[2] > 0


def test_connected_arcing_launch_against_current_exe():
    import subprocess
    import sys
    from zizouqi.assets import ROOT
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.arcing_launch_probe'],
                             cwd=ROOT, capture_output=True, text=True, timeout=45)
    assert process.returncode == 0, process.stdout+process.stderr
    assert '224 current-EXE connected arcing launch cases matched' in process.stdout


def test_lobber_elevated_target_uses_integer_approximate_distance():
    assert not select_lobber(False, (0, 0, 0), (128, 0, 128))
    assert select_lobber(False, (0, 0, 0), (129, 0, 129))
    assert not select_lobber(False, (0, 0, 0), (129, 0, 128))
    assert select_lobber(True, (0, 0, 100), (1000, 0, 0))
    assert select_lobber(False, (0, 0, 0), has_weapon=False)


def test_complete_lobber_selector_against_current_exe():
    import subprocess
    import sys
    from zizouqi.assets import ROOT
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.lobber_probe'],
                             cwd=ROOT, capture_output=True, text=True, timeout=45)
    assert process.returncode == 0, process.stdout+process.stderr
    assert '80 current-EXE complete Lobber selector cases matched' in process.stdout
