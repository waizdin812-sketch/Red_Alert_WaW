import json
from types import SimpleNamespace
from zizouqi.game import Game
from zizouqi.client import RemoteGame


def test_second_player_effect_coordinates_and_snapshot_isolation():
    store = SimpleNamespace(heroes={'u': dict(hp=100, cost=100, speed=1,
                                              damage=10, range=3, cooldown=1)})
    state = json.loads(json.dumps(Game(store).snapshot(1)))
    events = [dict(id=i, type=kind, x=20.5, y=3.5)
              for i, kind in enumerate(('death', 'ability', 'tactic', 'move'))]
    state['battle']['events'] = events
    remote = RemoteGame.__new__(RemoteGame)
    remote.client = SimpleNamespace(slot=1, state=state)
    remote.country = {}
    remote.country_options = []
    remote.update()
    for event in remote.state['battle']['events']:
        assert (event['x'], event['y']) == (3.5, 12.5)
    assert all((e['x'], e['y']) == (20.5, 3.5) for e in events)


def test_second_player_population_and_round_limit_follow_server():
    store = SimpleNamespace(heroes={'u': dict(hp=100, cost=100, speed=1,
                                              damage=10, range=3, cooldown=1)})
    game = Game(store, max_rounds=18)
    game.level[1] = 6
    remote = RemoteGame.__new__(RemoteGame)
    remote.client = SimpleNamespace(slot=1, state=json.loads(json.dumps(game.snapshot(1))))
    remote.country = {}
    remote.country_options = []
    remote.update()
    assert remote.state['population'][0] == 8
    assert remote.max_rounds == 18
