from types import SimpleNamespace
import pytest
from zizouqi.game import Game


@pytest.fixture
def store():
    return SimpleNamespace(heroes={'hero': dict(
        hp=100, cost=2500, speed=8, damage=100, range=3, cooldown=.2)})


def buy(game, owner=0):
    offer = next(item for item in game.shop[owner] if not item['purchased'])
    return game.buy(owner, offer['id'])


def test_budget_withdraw_ownership_and_phase(store):
    game = Game(store, gold=2500)
    assert game.library == {0: {}, 1: {}}
    assert all(len(offers) == 10 for offers in game.shop.values())
    with pytest.raises(ValueError, match='not owned'):
        game.deploy(0, 'hero', 1, 1)
    offer = game.shop[0][0]['id']
    with pytest.raises(ValueError, match='unavailable'):
        game.buy(1, offer)
    game.buy(0, offer)
    with pytest.raises(ValueError, match='unavailable'):
        game.buy(0, offer)
    uid = game.deploy(0, 'hero', 1, 1)
    assert game.gold[0] == 0
    with pytest.raises(ValueError, match='insufficient'):
        buy(game)
    with pytest.raises(ValueError, match='not owned'):
        game.deploy(0, 'hero', 2, 2)
    with pytest.raises(ValueError, match='not owned'):
        game.withdraw(1, uid)
    game.withdraw(0, uid)
    assert game.gold[0] == 0
    assert game.library[0] == {'hero': 1}
    game.deploy(0, 'hero', 1, 1)
    buy(game, 1)
    game.deploy(1, 'hero', 22, 1)
    game.set_ready(0)
    with pytest.raises(ValueError, match='cancel ready'):
        game.deploy(0, 'hero', 2, 2)
    game.set_ready(1)
    with pytest.raises(ValueError, match='closed'):
        game.withdraw(0, uid)


def test_countdown_round_reset_and_match_finish(store):
    game = Game(store, preparation_seconds=.2, result_seconds=.1, max_rounds=2)
    buy(game)
    buy(game, 1)
    old_offer = game.shop[0][1]['id']
    for round_number in (1, 2):
        assert game.round == round_number
        assert game.library == {0: {'hero': 1}, 1: {'hero': 1}}
        assert game.gold[0] == 10000+(round_number-1)*game.win_reward
        assert game.gold[1] == 10000
        game.deploy(0, 'hero', 1, 1)
        assert game.snapshot(1)['battle']['units'] == []
        assert game.snapshot(1)['gold'][0] is None
        assert game.snapshot(1)['library'][0] == {}
        assert game.snapshot(1)['shop'][0] == []
        game.tick(.1)
        game.tick(.1)
        assert game.phase == 'combat'
        game.tick(.1)
        assert game.phase == 'results'
        assert game.scores[0] == round_number
        game.tick(.1)
        if round_number == 1:
            with pytest.raises(ValueError, match='unavailable'):
                game.buy(0, old_offer)
            assert len(game.shop[0]) == 10 and not any(o['purchased'] for o in game.shop[0])
    assert game.phase == 'finished'
    assert game.winner == 0
    game.reset()
    assert game.library == {0: {}, 1: {}} and game.gold == {0: 12500, 1: 12500}


@pytest.mark.parametrize('x,y', [(float('nan'), 1), (1, float('inf')), ('1',1), (True,1), (12,1)])
def test_invalid_deployment_coordinates(store, x, y):
    game = Game(store)
    buy(game)
    with pytest.raises(ValueError):
        game.deploy(0, 'hero', x, y)


def test_duplicate_cards_allow_exactly_owned_count(store):
    game = Game(store)
    buy(game)
    buy(game)
    game.deploy(0, 'hero', 1, 1)
    game.deploy(0, 'hero', 2, 1)
    with pytest.raises(ValueError, match='not owned'):
        game.deploy(0, 'hero', 3, 1)


def test_shop_is_distinct_and_has_affordable_offer(store):
    store.heroes = {str(i):dict(store.heroes['hero'], cost=1000 if i == 0 else 50000)
                    for i in range(20)}
    game = Game(store, gold=1000)
    assert len({offer['unit_id'] for offer in game.shop[0]}) == 10
    assert any(store.heroes[o['unit_id']]['cost'] <= 1000 for o in game.shop[0])

def test_country_selection_filters_owner_and_locks_one_round(store):
    store.rules = {
        'countries': {'0': 'red', '1': 'blue'},
        'red': {}, 'blue': {},
        'a': {'owner': 'red'}, 'b': {'owner': 'blue'},
    }
    store.heroes = {
        'a': {'cost': 1, 'hp': 100, 'speed': 1, 'damage': 1, 'range': 3, 'cooldown': 1},
        'b': {'cost': 1, 'hp': 100, 'speed': 1, 'damage': 1, 'range': 3, 'cooldown': 1},
    }
    game = Game(store, gold=10)
    game.choose_country(0, 'blue')
    assert all(item['unit_id'] == 'b' for item in game.shop[0])
    game.round = 2
    game._prepare()
    try:
        game.choose_country(0, 'red')
    except ValueError as exc:
        assert str(exc) == 'country can be changed every two rounds'
    else:
        raise AssertionError('country changed before the two-round boundary')
