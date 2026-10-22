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
    assert all(len(offers) == 5 for offers in game.shop.values())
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
    assert game.library[0] == {('hero', 1): 1}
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
        assert game.library == {0: {('hero', 1): 1}, 1: {('hero', 1): 1}}
        assert game.gold[0] == (10000 if round_number == 1 else 13300)
        assert game.gold[1] == (10000 if round_number == 1 else 10900)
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
            assert len(game.shop[0]) == 5 and not any(o['purchased'] for o in game.shop[0])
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
    assert len({offer['unit_id'] for offer in game.shop[0]}) == 5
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


def test_three_round_wins_do_not_override_base_health_victory(store):
    game = Game(store, result_seconds=.1, max_rounds=18)
    game.round = 3
    game.scores = {0: 3, 1: 0}
    game.base_hp = {0: 34, 1: 12}
    game.phase = 'results'
    game.remaining = .1
    game.tick(.1)
    assert game.phase == 'preparation'
    assert game.winner is None
    assert game.base_hp == {0: 34, 1: 12}


def test_added_country_keeps_previous_armaments(store):
    store.rules = {'countries': {'0': 'red', '1': 'blue'},
                   'red': {}, 'blue': {},
                   'a': {'owner': 'red'}, 'b': {'owner': 'blue'}}
    base = dict(store.heroes['hero'], cost=1)
    store.heroes = {'a': dict(base), 'b': dict(base)}
    game = Game(store)
    game.choose_country(0, 'red')
    game.round = 3
    game._prepare()
    game.choose_country(0, 'blue')
    assert {o['unit_id'] for o in game.shop[0]} == {'a', 'b'}
    offers = list(game.shop[0])
    with pytest.raises(ValueError):
        game.choose_country(0, 'red')
    assert game.shop[0] == offers


def test_traits_modify_runtime_weapon_range_and_rof_without_changing_catalog(store):
    weapon = dict(damage=10, range=3, rof_frames=100)
    store.heroes['hero'].update(faction='americans', role='infantry',
                                weapon=dict(weapon), weapons=[dict(weapon)])
    game = Game(store, budget=4)
    game.library[0][('hero', 1)] = 4
    for x in range(4):
        game.deploy(0, 'hero', x, 1)
    game._apply_traits()
    unit = game.battle.units[0]
    assert unit.weapons[0]['range'] == pytest.approx(3.25)
    assert unit.weapons[0]['rof_frames'] == pytest.approx(100*.92*.93*.90)
    assert store.heroes['hero']['weapons'][0] == weapon


def test_experience_purchase_stops_at_population_cap(store):
    game = Game(store)
    for _ in range(5):
        game.buy_xp(0)
    assert game.snapshot(0)['population'][0] == 8
    balance, experience = game.gold[0], game.xp[0]
    with pytest.raises(ValueError, match='maximum population'):
        game.buy_xp(0)
    assert (game.gold[0], game.xp[0]) == (balance, experience)


def test_nine_purchases_required_for_three_stars(store):
    game = Game(store, gold=100000)
    for index in range(9):
        if not any(not o['purchased'] for o in game.shop[0]):
            game.refresh(0)
        buy(game)
        if index == 3:
            assert game._best_star(0, 'hero') == 2
            assert game._total_count(0, 'hero') == 2
    assert game._best_star(0, 'hero') == 3
    assert game._total_count(0, 'hero') == 1
