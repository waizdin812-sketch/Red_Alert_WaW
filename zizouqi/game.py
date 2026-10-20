"""Shared match rules: draft validation, countdown, rounds and scoring."""
from math import isfinite
from random import Random
from .battle import Battle


class Game:
    def __init__(self, store, seed=1, budget=5, gold=12500, preparation_seconds=30,
                 result_seconds=4, max_rounds=5, win_reward=2500):
        self.store = store
        self.rng_seed = seed
        self.budget = budget
        self.starting_gold = gold
        self.preparation_seconds = preparation_seconds
        self.result_seconds = result_seconds
        self.max_rounds = max_rounds
        self.win_reward = win_reward
        self.reset()

    def reset(self):
        self.round = 1
        self.scores = {0: 0, 1: 0}
        self.winner = None
        self.gold = {0: self.starting_gold, 1: self.starting_gold}
        self.library = {0: {}, 1: {}}
        self._prepare()

    def _prepare(self):
        self.battle = Battle(self.rng_seed+self.round)
        self.rosters = {0: [], 1: []}
        self.shop = {owner: self._draw_shop(owner) for owner in (0, 1)}
        self.ready = {0: False, 1: False}
        self.phase = 'preparation'
        self.remaining = float(self.preparation_seconds)

    def _draw_shop(self, owner):
        rng = Random(self.rng_seed+self.round*104729+owner*7919)
        pool = sorted(self.store.heroes)
        # Weighted sampling without replacement; expensive cards become more
        # frequent as the player's available purchasing power grows.
        selected = []
        affordable = [uid for uid in pool if self.store.heroes[uid].get('cost', 0) <= self.gold[owner]]
        if affordable:
            uid = rng.choice(affordable)
            selected.append(uid)
            pool.remove(uid)
        while pool and len(selected) < 10:
            weights = [1 / (1 + max(0, self.store.heroes[uid].get('cost', 0)
                                      - self.gold[owner])/max(1, self.starting_gold))**2
                       for uid in pool]
            uid = rng.choices(pool, weights=weights, k=1)[0]
            pool.remove(uid)
            selected.append(uid)
        if selected:
            while len(selected) < 10:
                selected.append(rng.choice(selected))
        return [dict(id=f'{self.round}:{owner}:{index}', unit_id=uid, purchased=False)
                for index, uid in enumerate(selected)]

    def cards(self, owner=0):
        return [dict(self.store.heroes[offer['unit_id']], offer_id=offer['id'],
                     purchased=offer['purchased']) for offer in self.shop[owner]]

    def buy(self, owner, offer_id):
        self._editable(owner)
        offer = next((item for item in self.shop[owner] if item['id'] == offer_id), None)
        if offer is None or offer['purchased']:
            raise ValueError('offer unavailable')
        uid = offer['unit_id']
        cost = self.store.heroes[uid].get('cost', 0)
        if cost > self.gold[owner]:
            raise ValueError('insufficient credits')
        self.gold[owner] -= cost
        self.library[owner][uid] = self.library[owner].get(uid, 0)+1
        offer['purchased'] = True
        return uid

    def _editable(self, owner):
        if type(owner) is not int or owner not in (0, 1):
            raise ValueError('invalid player')
        if self.phase != 'preparation':
            raise ValueError('deployment is closed')
        if self.ready[owner]:
            raise ValueError('cancel ready before editing')

    def deploy(self, owner, unit_id, x, y):
        self._editable(owner)
        if not isinstance(unit_id, str):
            raise ValueError('invalid unit')
        unit_id = unit_id.lower()
        info = self.store.heroes.get(unit_id)
        if info is None:
            raise ValueError('unknown unit')
        if len(self.rosters[owner]) >= self.budget:
            raise ValueError('roster full')
        if (type(x) not in (int, float) or type(y) not in (int, float)
                or not isfinite(x) or not isfinite(y)):
            raise ValueError('invalid position')
        if not (0 <= y < 16 and (0 <= x < 12 if owner == 0 else 12 <= x < 24)):
            raise ValueError('outside deployment zone')
        x, y = int(x)+.5, int(y)+.5
        if any(unit.owner == owner and unit.x == x and unit.y == y
               for unit in self.battle.units):
            raise ValueError('cell occupied')
        if self.rosters[owner].count(unit_id) >= self.library[owner].get(unit_id, 0):
            raise ValueError('card not owned or already deployed')
        uid = self.battle.deploy(
            owner, unit_id, x, y, damage=info['damage'], speed=info['speed']*.25,
            range=info['range'], hp=info['hp'], max_hp=info['hp'],
            attack_interval=info['cooldown'], facing=2 if owner == 0 else 6,
            weapon=info.get('weapon'), weapons=info.get('weapons'),
            weapon_index=info.get('weapon_index'),
            turret=info.get('turret', False),
            kind=info.get('kind', 'infantry'), gattling=info.get('gattling'),
            rot=info.get('rot'), turret_rot=info.get('turret_rot'),
            armor=info.get('armor', 'none'))
        self.rosters[owner].append(unit_id)
        return uid

    def withdraw(self, owner, uid):
        self._editable(owner)
        unit = next((u for u in self.battle.units if u.uid == uid and u.owner == owner), None)
        if unit is None:
            raise ValueError('unit not owned')
        self.battle.units.remove(unit)
        self.rosters[owner].remove(unit.unit_id)

    def set_ready(self, owner, ready=True):
        if type(owner) is not int or owner not in (0, 1):
            raise ValueError('invalid player')
        if self.phase != 'preparation' or type(ready) is not bool:
            raise ValueError('invalid ready command')
        if ready and not self.rosters[owner]:
            raise ValueError('deploy at least one unit')
        self.ready[owner] = ready
        if all(self.ready.values()):
            self.phase = 'combat'
            self.remaining = 0.

    def tick(self, dt=.1):
        if not isfinite(dt) or not 0 < dt <= .25:
            raise ValueError('invalid tick')
        if self.phase == 'finished':
            return
        if self.phase == 'preparation':
            self.remaining = max(0., self.remaining-dt)
            if self.remaining <= 1e-6:
                self.phase = 'combat'
            return
        if self.phase == 'combat':
            self.battle.tick(dt)
            if self.battle.done:
                if self.battle.winner is not None:
                    self.scores[self.battle.winner] += 1
                    self.gold[self.battle.winner] += self.win_reward
                self.phase = 'results'
                self.remaining = float(self.result_seconds)
            return
        for unit in self.battle.units:
            if not unit.alive:
                unit.action_time += dt
        self.remaining = max(0., self.remaining-dt)
        if self.remaining <= 1e-6:
            if self.round >= self.max_rounds or max(self.scores.values()) >= 3:
                self.phase = 'finished'
                self.winner = (None if self.scores[0] == self.scores[1]
                               else max(self.scores, key=self.scores.get))
            else:
                self.round += 1
                self._prepare()

    def snapshot(self, viewer=None):
        battle = self.battle.snapshot()
        # Preparation lineups are private until combat begins.
        if self.phase == 'preparation' and viewer in (0, 1):
            battle['units'] = [unit for unit in battle['units'] if unit['owner'] == viewer]
        gold = dict(self.gold)
        shop = {owner: [dict(item) for item in offers] for owner, offers in self.shop.items()}
        library = {owner: dict(cards) for owner, cards in self.library.items()}
        if viewer in (0, 1):
            gold[1-viewer] = None
            shop[1-viewer] = []
            library[1-viewer] = {}
        return dict(phase=self.phase, round=self.round, scores=dict(self.scores),
                    winner=self.winner, remaining=round(self.remaining, 2),
                    gold=gold, shop=shop, library=library,
                    win_reward=self.win_reward, ready=dict(self.ready), battle=battle)
