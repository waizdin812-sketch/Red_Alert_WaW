import subprocess
import sys

from zizouqi.assets import AssetStore, ROOT
from zizouqi.battle import Battle
from zizouqi.audio import BattleAudio


def test_original_gattling_instruction_probe():
    process = subprocess.run([sys.executable, '-m', 'zizouqi.tools.gattling_probe'],
                             cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert process.returncode == 0, process.stdout+process.stderr
    assert '360 current-EXE gattling rise/decay cases matched' in process.stdout


def test_american_grizzly_fires_rocket_salvo_then_shells_and_cycles():
    store = AssetStore()
    card = store.heroes['agtnk']
    slots = {weapon['slot']: weapon for weapon in card['weapons']}
    assert slots['weapon3']['id'] == 'grizzlymissile'
    assert slots['weapon3']['muzzle_flh'] == [130, -50, 140]
    assert slots['weapon5']['id'] == 'a105mm'
    battle = Battle()
    battle.deploy(0, 'agtnk', 4.5, 7.5, weapons=card['weapons'], gattling=card['gattling'],
                  kind='vehicle', speed=0, hp=10000)
    battle.deploy(1, 'target', 9.5, 7.5, weapons=[], hp=100000, armor='heavy', speed=0)
    shots = []
    for _ in range(480):
        battle.tick(1/60)
        shots.extend(event for event in battle.events if event['type'] == 'attack')
    real = [event for event in shots if not event['weapon']['inviso']]
    assert [event['weapon']['id'] for event in real[:4]] == ['grizzlymissile']*4
    assert real[4]['weapon']['id'] == 'a105mm'
    assert all(event['ballistic'] and event['travel'] > 0 for event in real)
    assert all(not event['weapon']['beam'] for event in shots)
    assert any(event['weapon']['id'] == 'grizzlymissile' for event in real[5:])
    assert battle.units[1].hp < 100000

    audio = BattleAudio(store)
    reports = []
    audio.play = reports.append
    audio.consume(real[0])
    audio.consume(real[4])
    assert 'slfvhoverattack' in reports
    assert 'grizzlytankattack' in reports

