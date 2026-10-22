"""Shared match rules: draft validation, countdown, rounds and scoring."""
from math import isfinite
from random import Random
from copy import deepcopy
from .battle import Battle


class Game:
    def __init__(self, store, seed=1, budget=3, gold=12500, preparation_seconds=30,
                 result_seconds=4, max_rounds=18, win_reward=2500, shop_size=5):
        self.store = store
        self.rng_seed = seed
        self.budget = budget
        self.starting_gold = gold
        self.preparation_seconds = preparation_seconds
        self.result_seconds = result_seconds
        self.max_rounds = max_rounds
        self.win_reward = win_reward
        self.shop_size = max(1, int(shop_size))
        self.max_budget = 8
        self.base_starting_hp = 40
        self.shop_refresh_cost = 200
        self.xp_purchase_cost = 400
        self.round_income = 500
        self.interest_step = 1000
        self.loss_streak_income = 100
        self.countries = self._country_ids()
        self.reset()

    def _star_count(self, owner, unit_id, star):
        """Number of copies held at a given star tier."""
        return self.library[owner].get((unit_id, star), 0)

    def _total_count(self, owner, unit_id):
        return sum(self._star_count(owner, unit_id, star) for star in (1, 2, 3))

    def _best_star(self, owner, unit_id):
        return max((star for star in (1, 2, 3) if self._star_count(owner, unit_id, star)), default=0)

    def reset(self):
        self.round = 1
        self.scores = {0: 0, 1: 0}
        self.winner = None
        self.gold = {0: self.starting_gold, 1: self.starting_gold}
        self.base_hp = {0: self.base_starting_hp, 1: self.base_starting_hp}
        self.streak = {0: 0, 1: 0}
        self.xp = {0: 0, 1: 0}
        self.level = {0: 1, 1: 1}
        self.shop_locked = {0: False, 1: False}
        self.free_refresh = {0: True, 1: True}
        self.shop_draws = {0: 0, 1: 0}
        self.commander = {0: 'field_marshal', 1: 'field_marshal'}
        self.tactics = {0: 1, 1: 1}
        self.stats = {0: {}, 1: {}}
        self.scout = {0: [], 1: []}
        self.library = {0: {}, 1: {}}
        self.country = {0: self.countries[0], 1: self.countries[0]}
        self.country_history = {0: [self.countries[0]], 1: [self.countries[0]]}
        self.country_selection_round = {0: 0, 1: 0}
        self._prepare()

    def _country_ids(self):
        """Return country IDs from the same Countries section used by the launcher tech tree."""
        rules = getattr(self.store, 'rules', {})
        countries = rules.get('countries', {}) if isinstance(rules, dict) else {}
        values = list(countries.values())
        # AssetStore stores country sections at the rules root; Catalog stores
        # a compact countries mapping for the authoritative network server.
        if any(str(v).lower() in rules for v in values):
            return [str(v).lower() for v in values if str(v).lower() in rules]
        return [str(v).lower() for v in values] or ['americans']

    def country_options(self, owner=0):
        return list(self.countries)

    def choose_country(self, owner, country):
        if type(owner) is not int or owner not in (0, 1):
            raise ValueError('invalid player')
        if self.phase != 'preparation' or self.ready[owner]:
            raise ValueError('country selection is closed')
        country = str(country).lower()
        if country not in self.countries:
            raise ValueError('unknown country')
        if self.round > 1 and (self.round - 1) % 2 != 0:
            raise ValueError('country can be changed every two rounds')
        if self.country_selection_round[owner] == self.round:
            raise ValueError('country already selected this round')
        self.country[owner] = country
        if self.round == 1:
            self.country_history[owner] = [country]
        elif country not in self.country_history[owner]:
            self.country_history[owner].append(country)
        self.country_selection_round[owner] = self.round
        self.shop[owner] = self._draw_shop(owner)

    def _prepare(self):
        self.battle = Battle(self.rng_seed+self.round)
        self.rosters = {0: [], 1: []}
        self._income()
        # The first-version economy grants one free shop refresh every round;
        # subsequent refreshes retain the original-money refresh cost.
        self.free_refresh = {0: True, 1: True}
        self.shop = {owner: (self.shop[owner] if getattr(self, 'shop_locked', {}).get(owner, False)
                             else self._draw_shop(owner)) for owner in (0, 1)}
        self.shop_locked = {0: False, 1: False}
        self.ready = {0: False, 1: False}
        self.phase = 'preparation'
        self.remaining = float(self.preparation_seconds)

    def _income(self):
        if not hasattr(self, 'streak') or self.round <= 1:
            return
        for owner in (0, 1):
            interest = min(self.gold[owner] // self.interest_step, 3) * 100
            loss_bonus = min(max(0, -self.streak[owner]), 3) * self.loss_streak_income
            self.gold[owner] += self.round_income + interest + loss_bonus

    def refresh(self, owner):
        self._editable(owner)
        if self.shop_locked[owner]:
            raise ValueError('unlock shop before refreshing')
        cost = 0 if self.free_refresh[owner] else self.shop_refresh_cost
        if self.gold[owner] < cost:
            raise ValueError('insufficient credits')
        self.gold[owner] -= cost
        self.free_refresh[owner] = False
        self.shop[owner] = self._draw_shop(owner)

    def lock_shop(self, owner, locked=True):
        self._editable(owner)
        if type(locked) is not bool:
            raise ValueError('invalid lock state')
        self.shop_locked[owner] = locked

    def use_tactic(self, owner, tactic, uid=None):
        if type(owner) is not int or owner not in (0, 1):
            raise ValueError('invalid player')
        if self.phase != 'combat' or self.tactics[owner] <= 0:
            raise ValueError('tactic unavailable')
        tactic = str(tactic).lower()
        unit = next((u for u in self.battle.units if u.owner == owner and u.uid == uid and u.alive), None)
        if tactic in ('repair', 'emergency_repair'):
            if unit is None:
                unit = min((u for u in self.battle.units if u.owner == owner and u.alive),
                           key=lambda u: u.hp/u.max_hp, default=None)
            if unit is None:
                raise ValueError('no valid target')
            unit.hp = min(unit.max_hp, unit.hp + unit.max_hp*.35)
            self.battle._event('tactic', owner=owner, tactic='repair', unit=unit.uid,
                               x=unit.x, y=unit.y, amount=unit.max_hp*.35)
        elif tactic in ('iron_curtain', 'shield'):
            if unit is None:
                raise ValueError('no valid target')
            unit.shield = max(unit.shield, unit.max_hp*.5)
            self.battle._event('tactic', owner=owner, tactic='shield', unit=unit.uid,
                               x=unit.x, y=unit.y, amount=unit.max_hp*.5)
        elif tactic in ('airstrike', 'emp'):
            enemies = [u for u in self.battle.units if u.owner != owner and u.alive]
            if not enemies:
                raise ValueError('no valid target')
            target = min(enemies, key=lambda u: u.hp)
            if tactic == 'airstrike':
                target.hp = max(0., target.hp - 35)
            else:
                target.cooldown += 2
            self.battle._event('tactic', owner=owner, tactic=tactic, unit=target.uid,
                               x=target.x, y=target.y, amount=35 if tactic == 'airstrike' else 2)
        else:
            raise ValueError('unknown tactic')
        self.tactics[owner] -= 1

    def sell(self, owner, unit_id):
        self._editable(owner)
        held = self._total_count(owner, unit_id)
        if held <= self.rosters[owner].count(unit_id):
            raise ValueError('unit is deployed')
        if held <= 0:
            raise ValueError('unit not owned')
        # Sell the strongest copy held, matching the displayed card inventory.
        star = self._best_star(owner, unit_id)
        key = (unit_id, star)
        self.library[owner][key] -= 1
        if not self.library[owner][key]:
            del self.library[owner][key]
        info = self.store.heroes[unit_id]
        self.gold[owner] += max(1, int(info.get('cost', 0) * .8))

    def buy_xp(self, owner, amount=4):
        self._editable(owner)
        if max(self.budget, self.level[owner] + 2) >= self.max_budget:
            raise ValueError('maximum population reached')
        if amount != 4 or self.gold[owner] < self.xp_purchase_cost:
            raise ValueError('invalid experience purchase')
        self.gold[owner] -= self.xp_purchase_cost
        self.xp[owner] += amount
        self.level[owner] = min(self.max_budget, 1 + self.xp[owner] // 4)

    def _draw_shop(self, owner):
        draw = self.shop_draws[owner]
        self.shop_draws[owner] += 1
        rng = Random(self.rng_seed+self.round*104729+owner*7919+draw*15485863)
        countries = self.country_history[owner]
        pool = sorted(uid for uid in self.store.heroes
                      if any(self._unit_belongs_to(uid, country) for country in countries))
        if not pool:
            pool = sorted(self.store.heroes)
        # Weighted sampling without replacement; expensive cards become more
        # frequent as the player's available purchasing power grows.
        selected = []
        affordable = [uid for uid in pool if self.store.heroes[uid].get('cost', 0) <= self.gold[owner]]
        if affordable:
            uid = rng.choice(affordable)
            selected.append(uid)
            pool.remove(uid)
        while pool and len(selected) < self.shop_size:
            level = self.level.get(owner, 1)
            weights = []
            for uid in pool:
                cost = self.store.heroes[uid].get('cost', 0)
                # Original INI Cost remains the purchase price. Level only
                # biases the draw toward cheaper/more expensive original-cost
                # units; it never converts the price to 1-5 tiers.
                affordable_target = level * 750
                level_bias = 1 / (1 + max(0., cost-affordable_target) / 500)
                weights.append(level_bias / (1 + max(0, cost-self.gold[owner])
                                             / max(1, self.starting_gold))**2)
            uid = rng.choices(pool, weights=weights, k=1)[0]
            pool.remove(uid)
            selected.append(uid)
        if selected:
            while len(selected) < self.shop_size:
                selected.append(rng.choice(selected))
        return [dict(id=f'{self.round}:{owner}:{draw}:{index}', unit_id=uid, purchased=False)
                for index, uid in enumerate(selected)]

    def _unit_belongs_to(self, uid, country):
        if not country:
            return True
        if hasattr(self.store, 'unit'):
            info = self.store.unit(uid)
        else:
            rules = getattr(self.store, 'rules', {})
            info = rules.get(uid, {}) if isinstance(rules, dict) else {}
        if not isinstance(info, dict):
            info = {}
        owners = info.get('owner', '')
        if isinstance(owners, (list, tuple, set)):
            owners = ','.join(str(item) for item in owners)
        return country in {item.strip().lower() for item in owners.split(',') if item.strip()}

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
        self.library[owner][(uid, 1)] = self._star_count(owner, uid, 1)+1
        # Three cards of one tier combine into the next tier, so nine
        # originals become a single three-star unit.
        for star in (1, 2):
            key = (uid, star)
            while self.library[owner].get(key, 0) >= 3:
                self.library[owner][key] -= 3
                self.library[owner][(uid, star+1)] = self._star_count(owner, uid, star+1)+1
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
        capacity = min(self.max_budget, max(self.budget, self.level[owner] + 2))
        if len(self.rosters[owner]) >= capacity:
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
        if self.rosters[owner].count(unit_id) >= self._total_count(owner, unit_id):
            raise ValueError('card not owned or already deployed')
        # Deploy the strongest held copy first, exactly as its card displays.
        star = self._best_star(owner, unit_id)
        star_multiplier = 1.75 ** (star-1)
        uid = self.battle.deploy(
            owner, unit_id, x, y,
            damage=info['damage'] * star_multiplier,
            speed=info['speed']*.25,
            range=info['range'],
            hp=info['hp'] * star_multiplier,
            max_hp=info['hp'] * star_multiplier,
            attack_interval=info['cooldown'], facing=2 if owner == 0 else 6,
            weapon=deepcopy(info.get('weapon')), weapons=deepcopy(info.get('weapons')),
            weapon_index=info.get('weapon_index'),
            turret=info.get('turret', False),
            kind=info.get('kind', 'infantry'), gattling=info.get('gattling'),
            rot=info.get('rot'), turret_rot=info.get('turret_rot'),
            armor=info.get('armor', 'none'), star=star)
        unit = self.battle.units[-1]
        unit.threat = max(1, min(3, (int(info.get('cost', 1000)) + 999) // 1000))
        unit.role = info.get('role', 'infantry')
        if unit.weapons:
            for weapon in unit.weapons:
                weapon['damage'] = weapon.get('damage', 0) * star_multiplier
        if unit.weapon:
            unit.weapon['damage'] = unit.weapon.get('damage', 0) * star_multiplier
        unit.ini_strength = info.get('ini_strength', info.get('hp'))
        unit.ini_speed = info.get('ini_speed', info.get('speed'))
        unit.ini_damage = info.get('damage')
        unit.ini_range = info.get('range')
        unit.ini_rof = info.get('cooldown')
        unit.sim_speed_multiplier = .25
        unit.ability = info.get('ability', '')
        unit.max_energy = info.get('max_energy', 100)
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
            self._apply_traits()
            self.phase = 'combat'
            self.remaining = 0.

    def _apply_traits(self):
        """Apply the small, readable first-version faction/role bonuses."""
        def boost_damage(unit, factor):
            unit.damage *= factor
            if unit.weapon:
                unit.weapon['damage'] = unit.weapon.get('damage', 0) * factor
            for weapon in unit.weapons or ():
                weapon['damage'] = weapon.get('damage', 0) * factor

        for owner in (0, 1):
            cards = [self.store.heroes.get(uid, {}) for uid in self.rosters[owner]]
            factions = {}
            roles = {}
            for card in cards:
                factions[card.get('faction', '')] = factions.get(card.get('faction', ''), 0) + 1
                roles[card.get('role', 'infantry')] = roles.get(card.get('role', 'infantry'), 0) + 1
            for unit in self.battle.units:
                if unit.owner != owner:
                    continue
                card = self.store.heroes.get(unit.unit_id, {})
                faction = card.get('faction', '')
                role = card.get('role', 'infantry')
                original_range = unit.range
                original_interval = unit.attack_interval
                if factions.get(faction, 0) >= 2:
                    if faction in ('americans', 'alliance', 'gdi'):
                        unit.speed *= 1.10
                        if factions[faction] >= 4:
                            unit.range += .25
                            unit.attack_interval *= .92
                        if factions[faction] >= 6:
                            unit.shield = max(unit.shield, unit.max_hp*.25)
                    elif faction in ('soviet', 'russians', 'ussr'):
                        unit.max_hp *= 1.10
                        unit.hp = unit.max_hp
                        if factions[faction] >= 4:
                            boost_damage(unit, 1.10)
                        if factions[faction] >= 6:
                            unit.shield = max(unit.shield, unit.max_hp*.20)
                if roles.get(role, 0) >= 2:
                    if role == 'armor':
                        unit.max_hp *= 1.10
                        unit.hp = unit.max_hp
                        if roles[role] >= 4:
                            unit.shield = max(unit.shield, unit.max_hp*.20)
                        if roles[role] >= 6:
                            boost_damage(unit, 1.10)
                    elif role == 'firepower':
                        unit.range += .5
                        if roles[role] >= 4:
                            boost_damage(unit, 1.15)
                        if roles[role] >= 6:
                            unit.max_energy = max(1., unit.max_energy*.75)
                    elif role == 'infantry':
                        unit.attack_interval *= .93
                        if roles[role] >= 4:
                            unit.attack_interval *= .90
                        if roles[role] >= 6:
                            unit.speed *= 1.15
                # Real weapons use their own Range/ROF during targeting and
                # firing. Apply trait modifiers to runtime copies as well.
                range_bonus = unit.range - original_range
                interval_factor = unit.attack_interval / max(1e-9, original_interval)
                seen = set()
                for weapon in [unit.weapon] + list(unit.weapons or ()):
                    if not weapon or id(weapon) in seen:
                        continue
                    seen.add(id(weapon))
                    if 'range' in weapon:
                        weapon['range'] += range_bonus
                    if 'rof_frames' in weapon:
                        weapon['rof_frames'] *= interval_factor

    def tick(self, dt=.1):
        if not isfinite(dt) or not 0 < dt <= .25:
            raise ValueError('invalid tick')
        if self.phase == 'finished':
            return
        if self.phase == 'preparation':
            self.remaining = max(0., self.remaining-dt)
            if self.remaining <= 1e-6:
                self._apply_traits()
                self.phase = 'combat'
            return
        if self.phase == 'combat':
            self.battle.tick(dt)
            for event in self.battle.events:
                if event['type'] == 'attack':
                    source = next((u for u in self.battle.units if u.uid == event.get('source')), None)
                    if source is not None:
                        row = self.stats[source.owner].setdefault(source.unit_id,
                                                                   {'attacks': 0, 'damage': 0., 'deaths': 0})
                        row['attacks'] += 1
                elif event['type'] == 'impact':
                    target = next((u for u in self.battle.units if u.uid == event.get('target')), None)
                    source = next((u for u in self.battle.units if u.uid == event.get('source')), None)
                    if source is not None:
                        row = self.stats[source.owner].setdefault(source.unit_id,
                                                                   {'attacks': 0, 'damage': 0., 'deaths': 0})
                        row['damage'] += event.get('damage', 0)
                elif event['type'] == 'death':
                    victim = next((u for u in self.battle.units if u.uid == event.get('unit')), None)
                    if victim is not None:
                        row = self.stats[victim.owner].setdefault(victim.unit_id,
                                                                   {'attacks': 0, 'damage': 0., 'deaths': 0})
                        row['deaths'] += 1
            if self.battle.time >= 25:
                for unit in self.battle.units:
                    unit.cooldown = max(0., unit.cooldown - dt * .25)
            if self.battle.done:
                finished_units = self.battle.snapshot()['units']
                self.scout = {owner: [dict(unit) for unit in finished_units
                                     if unit['owner'] == 1-owner]
                              for owner in (0, 1)}
                if self.battle.winner is not None:
                    self.scores[self.battle.winner] += 1
                    self.gold[self.battle.winner] += self.win_reward
                    loser = 1 - self.battle.winner
                    self.streak[self.battle.winner] = max(0, self.streak[self.battle.winner]) + 1
                    self.streak[loser] = min(0, self.streak[loser]) - 1
                    survivors = sum(unit.threat for unit in self.battle.units
                                    if unit.alive and unit.owner == self.battle.winner)
                    self.base_hp[loser] = max(0, self.base_hp[loser] - min(10, 2 + survivors))
                else:
                    self.base_hp[0] = max(0, self.base_hp[0] - 1)
                    self.base_hp[1] = max(0, self.base_hp[1] - 1)
                self.phase = 'results'
                self.remaining = float(self.result_seconds)
            return
        for unit in self.battle.units:
            if not unit.alive:
                unit.action_time += dt
        self.remaining = max(0., self.remaining-dt)
        if self.remaining <= 1e-6:
            # A round score is informational; the match ends on base
            # destruction or the configured round limit.  Three wins must not
            # override a still-living base in the two-player ruleset.
            if self.round >= self.max_rounds or min(self.base_hp.values()) <= 0:
                self.phase = 'finished'
                self.winner = (max(self.base_hp, key=self.base_hp.get)
                               if self.base_hp[0] != self.base_hp[1] else
                               (None if self.scores[0] == self.scores[1]
                                else max(self.scores, key=self.scores.get)))
            else:
                self.round += 1
                self.tactics = {0: 1, 1: 1}
                self.stats = {0: {}, 1: {}}
                self._prepare()

    def snapshot(self, viewer=None):
        battle = self.battle.snapshot()
        # Preparation lineups are private until combat begins.
        if self.phase == 'preparation' and viewer in (0, 1):
            battle['units'] = [unit for unit in battle['units'] if unit['owner'] == viewer]
        gold = dict(self.gold)
        shop = {owner: [dict(item) for item in offers] for owner, offers in self.shop.items()}
        # Network snapshots use stable string keys; tuples do not survive JSON.
        library = {owner: {f'{uid}:{star}': count
                           for (uid, star), count in cards.items()}
                   for owner, cards in self.library.items()}
        if viewer in (0, 1):
            gold[1-viewer] = None
            shop[1-viewer] = []
            library[1-viewer] = {}
        scout = self.scout.get(viewer, []) if viewer in (0, 1) else []
        if self.phase == 'preparation' and self.remaining <= 5:
            scout = []
        return dict(phase=self.phase, round=self.round, max_rounds=self.max_rounds, scores=dict(self.scores),
                    winner=self.winner, remaining=round(self.remaining, 2),
                    gold=gold, shop=shop, library=library,
                    win_reward=self.win_reward, ready=dict(self.ready),
                    base_hp=dict(self.base_hp), streak=dict(self.streak),
                    level=dict(self.level), xp=dict(self.xp),
                    shop_locked=dict(self.shop_locked),
                    commander=dict(self.commander), tactics=dict(self.tactics),
                    population={o: min(self.max_budget, max(self.budget, self.level[o]+2)) for o in (0, 1)},
                    stats={o: {u: {k: v for k, v in row.items() if not k.startswith('_')}
                               for u, row in rows.items()} for o, rows in self.stats.items()},
                    scout=scout,
                    armament_countries=list(self.country_history[viewer]) if viewer in (0, 1) else [],
                    country_selection_open=(viewer in (0, 1) and self.phase == 'preparation'
                                            and not self.ready[viewer]
                                            and (self.round - 1) % 2 == 0
                                            and self.country_selection_round[viewer] != self.round),
                    country=dict(self.country), country_options=self.countries,
                    battle=battle)
