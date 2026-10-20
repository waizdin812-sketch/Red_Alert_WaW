import subprocess
import sys

from zizouqi.assets import AssetStore, ROOT
from zizouqi.battle import Battle
from zizouqi.geometry import effective_flh_burst


def test_current_exe_flh_matrix_locomotor_and_timer_paths():
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.flh_probe'],
                             cwd=ROOT, capture_output=True, text=True, timeout=45)
    assert process.returncode == 0, process.stdout+process.stderr
    assert '1536 current-EXE FLH matrix cases matched' in process.stdout
    assert '1536 current-EXE walking/flat driving FLH cases matched' in process.stdout
    assert '48 current-EXE FLH rearm/burst reset cases matched' in process.stdout


def test_flh_rearm_reset_has_one_frame_grace_and_preserves_inactive_timer():
    assert effective_flh_burst(3, 96, 90, 5) == 3
    assert effective_flh_burst(3, 97, 90, 5) == 0
    assert effective_flh_burst(3, 1000, -1, 5) == 3
    assert effective_flh_burst(3, 1000, 90, 0) == 3


def test_real_tank_muzzle_follows_turret_independently_of_hull():
    cannon = AssetStore().heroes['mtnk']['weapon']
    assert cannon['muzzle_flh'] == [150, 0, 100]
    battle = Battle()
    battle.deploy(0, 'mtnk', 5, 5, weapons=[cannon], turret=True,
                  facing=2, turret_facing=0, rot=5, turret_rot=5, speed=0)
    battle.deploy(1, 'target', 5, 2, hp=10000, weapons=[], speed=0)
    battle.tick(1/60)
    shot = next(event for event in battle.events if event['type'] == 'attack')
    assert battle.units[0].body_angle == 16384
    assert battle.units[0].turret_angle == 0
    assert shot['muzzle'] == (1280, 1130, 100)


def test_live_burst_alternates_lateral_muzzle_and_special_flh_is_explicitly_pending():
    cannon = dict(AssetStore().heroes['mtnk']['weapon'], muzzle_flh=[150, 40, 100],
                  burst=2, burst_delays=[3], rof_frames=60, duration=0, fire_frame=0)
    for alternate in (False, True):
        battle = Battle()
        battle.deploy(0, 'mtnk', 5, 5, weapons=[dict(cannon, use_alternate_flh=alternate)],
                      facing=2, turret_facing=2, speed=0)
        battle.deploy(1, 'target', 8, 5, hp=10000, weapons=[], speed=0)
        battle.tick(.1)
        shots = [event for event in battle.events if event['type'] == 'attack']
        assert [shot['burst_index'] for shot in shots] == [0, 1]
        assert [shot['muzzle'] for shot in shots] == (
            [None, None] if alternate else [(1430, 1240, 100), (1430, 1320, 100)])


def test_effect_canvas_uses_event_world_muzzle():
    from PyQt5.QtGui import QColor, QImage
    from PyQt5.QtWidgets import QApplication
    from zizouqi.desktop import WeaponEffect
    app = QApplication.instance() or QApplication([])

    class Flash:
        def effect(self, *args):
            frame = QImage(3, 3, QImage.Format_ARGB32)
            frame.fill(QColor('red'))
            return frame

    effect = WeaponEffect(dict(type='attack', x=1, y=1, tx=10, ty=10,
                               muzzle=(800, 720, 80), travel=1,
                               weapon=dict(muzzle=['flash'], projectile='')), Flash())
    assert effect.advance_effect(0)
    image = effect.pixmap().toImage()
    assert image.pixelColor(99, 79) == QColor('red')
    assert image.pixelColor(32, 16).alpha() == 0
    assert app is not None
