import pytest
from zizouqi.assets import AssetStore
from zizouqi.battle import Battle
from zizouqi.weapons import choose_weapon, total_damage


@pytest.fixture(scope='module')
def real_store():
    return AssetStore()


def test_tanya_uses_actual_secondary_for_infantry_and_bomb_for_tanks(real_store):
    weapons = real_store.heroes['tany']['weapons']
    assert choose_weapon(weapons, 'heroinf')['id'] == 'doublepistols'
    assert choose_weapon(weapons, 'heroinf')['damage'] == 125
    assert choose_weapon(weapons, 'heavy')['id'] == 'tysapper'
    assert choose_weapon(weapons, 'heavy')['damage'] == 1500
    assert choose_weapon(weapons, 'heroinf', elite=True)['id'] == 'doublepistolse'


def test_actual_attack_waits_for_secondary_fire_frame(real_store):
    battle = Battle()
    battle.deploy(0, 'tany', 0, 0, weapons=real_store.heroes['tany']['weapons'], armor='heroinf')
    battle.deploy(1, 'target', 1, 0, hp=850, max_hp=850, weapons=[], armor='heroinf')
    battle.tick(1/60)
    assert battle.units[0].action == 'secondaryfire'
    assert battle.units[1].hp == 850
    battle.tick(1/60)
    assert battle.units[1].hp == 850
    battle.tick(1/60)
    assert battle.units[1].hp == 725
    attacks = [event for event in battle.events if event['type'] == 'attack']
    assert attacks[0]['weapon']['id'] == 'doublepistols'


def test_damage_arithmetic_against_current_exe():
    import subprocess
    import sys
    from zizouqi.assets import ROOT
    # Keep the research-only native emulator out of the Qt test process.
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.damage_probe'],
                             cwd=ROOT, capture_output=True, text=True, timeout=45)
    assert process.returncode == 0, process.stdout+process.stderr
    assert '820 current-EXE damage calls completed' in process.stdout


def test_damage_multiplier_obeys_engine_round_toward_zero():
    assert total_damage(100, .3) == 29
    assert total_damage(100, .7) == 69
    assert total_damage(100, .5) == 50
