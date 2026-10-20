import subprocess
import sys

import pytest

from zizouqi.assets import AssetStore, ROOT
from zizouqi.flight import HomingFlight
from zizouqi.game import Game
from zizouqi.weapons import choose_weapon, gunner_weapon_state


@pytest.fixture(scope='module')
def store():
    return AssetStore()


def test_multiple_turret_original_instructions():
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.multiweapon_probe'],
        cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert process.returncode == 0, process.stdout+process.stderr
    assert '20 multiple-turret selections, 72 weapon lookups and 576 connected FLH' in process.stdout


def test_gunner_transition_original_instructions():
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.gunner_probe'],
        cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert process.returncode == 0, process.stdout+process.stderr
    assert '396 current-EXE ordinary gunner transition cases matched' in process.stdout


def test_empty_ifv_uses_numbered_weapon_flh_instead_of_primary(store):
    card = store.heroes['fv']
    assert card['weapon_index'] == 0
    assert len([w for w in card['weapons'] if w['slot'].startswith('weapon')]) == 18
    assert card['weapon']['slot'] == 'weapon1'
    assert card['weapon']['muzzle_flh'] == [64, 48, 180]
    selected = choose_weapon(card['weapons'], 'heavy', weapon_index=0)
    assert selected is card['weapon']
    assert choose_weapon(card['weapons'], 'heavy', weapon_index=-1) is selected
    elite = choose_weapon(card['weapons'], 'heavy', elite=True, weapon_index=0)
    assert elite['id'] == 'hovermissilee' and elite['muzzle_flh'] == [64, 48, 180]
    without_elite_slot = [w for w in card['weapons'] if w['slot'] != 'eliteweapon1']
    assert choose_weapon(without_elite_slot, 'heavy', elite=True, weapon_index=0) is selected
    for info in store.heroes.values():
        if info.get('weapon_index') is not None:
            assert info['damage'] == info['weapon']['damage']
            assert info['range'] == info['weapon']['range']
            assert info['cooldown'] == info['weapon']['rof_frames']/60


def test_gunner_mode_selects_matching_real_weapon_and_flh(store):
    weapons = store.heroes['fv']['weapons']
    index, turret = gunner_weapon_state(4, tuple(range(18)))
    assert (index, turret) == (4, 4)
    selected = choose_weapon(weapons, 'none', weapon_index=index)
    assert selected['id'] == 'crmp5'
    assert selected['muzzle_flh'] == [92, 45, 160]
    index, turret = gunner_weapon_state(0, tuple(range(18)), index, turret)
    assert choose_weapon(weapons, 'none', weapon_index=index)['id'] == 'hovermissile'


def test_ifv_game_deployment_launches_physical_guided_projectile(store):
    # A one-card fixture retains the real IFV INI and normal purchase/deploy flow.
    from types import SimpleNamespace
    game = Game(SimpleNamespace(heroes={'fv': store.heroes['fv']}))
    uid = game.buy(0, game.shop[0][0]['id'])
    game.deploy(0, uid, 9.5, 5.5)
    uid = game.buy(1, game.shop[1][0]['id'])
    game.deploy(1, uid, 13.5, 5.5)
    game.set_ready(0)
    game.set_ready(1)
    for _ in range(120):
        game.tick(1/60)
        if game.battle.projectiles:
            break
    assert game.battle.units[0].weapon_index == 0
    shot = game.battle.projectiles[0]
    assert shot['weapon']['slot'] == 'weapon1'
    assert shot['muzzle'][2] == 180
    assert isinstance(shot['_flight'], HomingFlight)
