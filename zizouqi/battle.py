"""Deterministic fixed-step auto-battle; presentation consumes snapshots/events."""
from dataclasses import dataclass, asdict
from math import atan2, hypot, isfinite, pi
from random import Random
from .weapons import choose_weapon, total_damage, SIMULATION_FPS, rearm_frames, firing_speed, gattling_update
from .ballistics import engine_sqrt, LEPTONS_PER_CELL
from .facing import Facing, can_fire_angle
from .geometry import effective_flh_burst, flat_draw_matrix, muzzle_coords
from .flight import ArcingFlight, HomingFlight
from .navigation import cell, next_position


@dataclass
class Unit:
    uid: str
    owner: int
    unit_id: str
    x: float
    y: float
    hp: float = 100
    max_hp: float = 100
    damage: float = 10
    speed: float = 1
    range: float = 3
    cooldown: float = 0
    alive: bool = True
    attack_interval: float = 1
    facing: int = 0
    turret: bool = False
    turret_facing: int = None
    rot: int = None
    turret_rot: int = None
    body_angle: int = None
    turret_angle: int = None
    _body_rotation: Facing = None
    _turret_rotation: Facing = None
    action: str = 'ready'
    action_time: float = 0
    weapon: dict = None
    weapon_index: int = None
    weapons: list = None
    armor: str = 'none'
    role: str = 'infantry'
    windup: dict = None
    burst_index: int = 0
    burst_weapon: str = ''
    _rearm_start: int = -1
    star: int = 1
    _rearm_duration: int = 0
    kind: str = 'infantry'
    gattling: dict = None
    gattling_value: int = 0
    gattling_stage: int = 0
    energy: float = 0.
    max_energy: float = 100.
    ability: str = ''
    shield: float = 0.
    ini_strength: float = None
    ini_speed: float = None
    ini_damage: float = None
    ini_range: float = None
    ini_rof: float = None
    sim_speed_multiplier: float = 1.
    threat: int = 1
    _gattling_frames: float = 0.
    _was_moving: bool = False
    _waypoint: tuple = None


class Battle:
    def __init__(self, seed=1):
        self.rng = Random(seed)
        self.time = 0.
        self.units = []
        self.done = False
        self.winner = None
        self.reason = None
        self.events = []
        self._event_id = 0
        self._serial = 0
        self.projectiles = []

    def deploy(self, owner, unit_id, x, y, **stats):
        if self.done or self.time > 0:
            raise ValueError('battle already started or ended')
        if 'hp' in stats:
            stats.setdefault('max_hp', stats['hp'])
        stats.setdefault('turret_facing', stats.get('facing', 0))
        unit = Unit(f'{owner}-{self._serial}', owner, unit_id, float(x), float(y), **stats)
        if any(other.alive and 'vehicle' in (unit.kind, other.kind)
               and cell(other.x, other.y) == cell(unit.x, unit.y) for other in self.units):
            raise ValueError('cell occupied')
        if unit.rot is not None:
            unit.body_angle = unit.facing*8192
            unit._body_rotation = Facing(desired=unit.body_angle, start=unit.body_angle)
            unit._body_rotation.set_rot(unit.rot)
            unit.turret_angle = unit.turret_facing*8192
            unit._turret_rotation = Facing(desired=unit.turret_angle, start=unit.turret_angle)
            unit._turret_rotation.set_rot(unit.turret_rot if unit.turret_rot is not None else unit.rot)
        self._serial += 1
        self.units.append(unit)
        return unit.uid

    def _target(self, unit):
        enemies = [other for other in self.units if other.alive and other.owner != unit.owner
                   and (unit.weapons is None or self._weapon(unit, other) is not None)]
        if not enemies:
            return None
        if unit.role == 'assault':
            backline = 13.5 if unit.owner == 0 else 2.5
            return min(enemies, key=lambda other: (abs(other.y-backline),
                                                   hypot(other.x-unit.x, other.y-unit.y), other.uid))
        if unit.role == 'firepower':
            return min(enemies, key=lambda other: (other.hp / max(1, other.max_hp),
                                                   hypot(other.x-unit.x, other.y-unit.y), other.uid))
        return min(enemies, key=lambda other: (hypot(other.x-unit.x, other.y-unit.y), other.uid))

    @staticmethod
    def _weapon(unit, target):
        return (choose_weapon(unit.weapons, target.armor,
                              gattling_stage=unit.gattling_stage if unit.gattling else None,
                              weapon_index=unit.weapon_index) if unit.weapons is not None
                else unit.weapon or {})

    def _impact_hits(self, shot):
        weapon = shot.get('weapon', {})
        target = next((u for u in self.units if u.uid == shot.get('target')), None)
        if 'modifiers' not in weapon:
            return [(target, shot['damage'])] if target and target.alive else []
        hits = []
        radius = weapon.get('cell_spread', 0)
        for victim in self.units:
            if not victim.alive:
                continue
            distance = hypot(victim.x-shot['tx'], victim.y-shot['ty'])
            if ((shot.get('ballistic') or victim is not target)
                    and (distance > radius if radius > 0 else distance > 1e-9)):
                continue
            damage = total_damage(shot.get('damage', weapon['damage']), weapon['modifiers'].get(victim.armor, 0),
                                  int(distance*256) if radius else 0,
                                  radius, weapon.get('percent_at_max', 1), weapon.get('maximum', 10000))
            hits.append((victim, damage))
        return hits

    def _event(self, kind, **fields):
        self._event_id += 1
        self.events.append(dict(id=self._event_id, time=round(self.time, 3),
                                type=kind, **fields))

    @staticmethod
    def _action(unit, action):
        if unit.action != action:
            unit.action = action
            unit.action_time = 0.

    def _rotate(self, unit, angle=None, moving=False):
        if unit._body_rotation is None:
            if angle is not None:
                heading = ((angle+4096)//8192) % 8
                unit.turret_facing = heading
                if not unit.turret or moving:
                    unit.facing = heading
            return
        frame = int(self.time*SIMULATION_FPS+1e-7)
        if angle is not None:
            if not unit.turret or moving:
                unit._body_rotation.set_desired(angle, frame)
            unit._turret_rotation.set_desired(angle, frame)
        unit.body_angle = unit._body_rotation.current(frame)
        unit.turret_angle = (unit._turret_rotation.current(frame) if unit.turret else unit.body_angle)
        unit.facing = ((unit.body_angle+4096)//8192) % 8
        unit.turret_facing = ((unit.turret_angle+4096)//8192) % 8

    def tick(self, dt=.1):
        if not isfinite(dt) or not 0 < dt <= .25:
            raise ValueError('tick must be between zero and .25 seconds')
        if self.done:
            return
        self.events = []
        # The network/UI tick can span several engine frames. Preserve all
        # per-frame shot/impact events for consumers of the outer tick.
        remaining = dt
        while remaining > 1e-9 and not self.done:
            step = min(remaining, 1/SIMULATION_FPS)
            self._step(step)
            remaining -= step

    def _step(self, dt):
        self.time += dt
        alive = [unit for unit in self.units if unit.alive]
        targets = {unit.uid: self._target(unit) for unit in alive}
        moves = []
        # All destinations use positions from the beginning of this tick.
        for unit in self.units:
            unit.action_time += dt
            if not unit.alive:
                continue
            unit.cooldown = max(0., unit.cooldown-dt)
            target = targets[unit.uid]
            if target is None:
                self._rotate(unit)
                self._action(unit, 'ready')
                unit.windup = None
                continue
            weapon = self._weapon(unit, target) or {}
            weapon_id = weapon.get('id', '')
            if weapon_id != unit.burst_weapon:
                unit.burst_index = 0
                unit.burst_weapon = weapon_id
            unit.weapon = weapon
            dx, dy = target.x-unit.x, target.y-unit.y
            distance = hypot(dx, dy)
            attack_range = weapon.get('range', unit.range)
            angle = int(atan2(dx, -dy)*32768/pi) % 65536 if distance > 1e-9 else None
            self._rotate(unit, angle, moving=distance > attack_range+1e-6)
            if unit.windup and (unit.windup['target'] != target.uid or
                               not weapon.get('minimum_range', 0)-1e-6 <= distance <= attack_range+1e-6):
                unit.windup = None
                self._action(unit, 'ready')
            if unit.windup:
                continue
            if distance > attack_range + 1e-6:
                step = min(unit.speed*dt, max(0., (distance-attack_range)/2))
                moves.append((unit, unit.x+dx/distance*step, unit.y+dy/distance*step))
                self._action(unit, 'walk')
            elif unit.action not in ('fireup', 'secondaryfire') or unit.action_time >= weapon.get('duration', .4):
                self._action(unit, 'ready')
        for unit, x, y in moves:
            target = targets[unit.uid]
            weapon = unit.weapon or {}
            x, y = next_position(unit, target, hypot(x-unit.x, y-unit.y),
                                 weapon.get('range', unit.range), self.units)
            if hypot(x-unit.x, y-unit.y) > 1e-9:
                angle = int(atan2(x-unit.x, unit.y-y)*32768/pi) % 65536
                self._rotate(unit, angle, moving=True)
                if not getattr(unit, '_was_moving', False):
                    self._event('move', unit=unit.uid, unit_id=unit.unit_id, x=x, y=y)
                unit.x, unit.y = x, y
                unit._was_moving = True
            else:
                unit._was_moving = False
                self._action(unit, 'ready')
        moving_ids = {unit.uid for unit, _, _ in moves}
        for unit in alive:
            if unit.uid not in moving_ids:
                unit._was_moving = False
        hits = []
        for shot in list(self.projectiles):
            flight = shot.get('_flight')
            if flight is not None:
                target = next((u for u in self.units if u.uid == shot['target']), None)
                target_coords = ((int(target.x*256), int(target.y*256), 0)
                                 if target and target.alive else None)
                if target and not target.alive and isinstance(flight, HomingFlight):
                    flight.lose_target((int(target.x*256), int(target.y*256), 0))
                ended = flight.advance(dt, int(self.time*SIMULATION_FPS+1e-7), shot['weapon'], target_coords)
                shot['damage'] = flight.damage
                if ended:
                    shot['tx'], shot['ty'] = (v/256 for v in flight.position[:2])
                    shot['impact_z'] = flight.position[2]/256
                    shot['impact_reason'] = flight.reason
            else:
                ended = self.time + 1e-9 >= shot['impact']
            if ended:
                self.projectiles.remove(shot)
                hits.extend(self._impact_hits(shot))
                self._event('impact', **{k:v for k,v in shot.items()
                                        if k not in ('id', 'time', 'type', 'impact') and not k.startswith('_')})
        for unit in alive:
            target = targets[unit.uid]
            weapon = self._weapon(unit, target) if target is not None else None
            if weapon is None:
                continue
            if unit.body_angle is not None:
                dx, dy = target.x-unit.x, target.y-unit.y
                target_angle = int(atan2(dx, -dy)*32768/pi) % 65536
                if not can_fire_angle(unit.turret_angle if unit.turret else unit.body_angle,
                                      target_angle, weapon):
                    unit.windup = None
                    self._action(unit, 'ready')
                    continue
            if (target is not None and weapon.get('minimum_range', 0)-1e-6
                    <= hypot(target.x-unit.x, target.y-unit.y)
                    <= weapon.get('range', unit.range)+1e-6 and unit.cooldown <= 1e-9):
                if unit.windup is None:
                    if (not unit.burst_index and unit.weapons is not None and unit.action in ('fireup', 'secondaryfire')
                            and unit.action_time+1e-9 < weapon.get('duration', .1)):
                        continue
                    unit.windup = dict(target=target.uid, fire_at=self.time+
                        weapon.get('fire_frame', 0)*weapon.get('frame_delay', 1)/SIMULATION_FPS)
                    self._action(unit, weapon.get('action', 'fireup'))
                    unit.action_time = 0.
                if self.time+1e-9 < unit.windup['fire_at']:
                    continue
                unit.windup = None
                flies = (weapon.get('has_projectile', True) and not weapon['inviso']
                         if 'inviso' in weapon else
                         weapon.get('projectile', '') not in ('', 'none', 'invisible'))
                speed = weapon.get('speed', 20)
                launch_speed = None
                if 'engine_speed' in weapon:
                    dx = int((target.x-unit.x)*LEPTONS_PER_CELL)
                    dy = int((target.y-unit.y)*LEPTONS_PER_CELL)
                    launch_speed = firing_speed(weapon, int(engine_sqrt(dx*dx+dy*dy)))
                    speed = launch_speed*SIMULATION_FPS/LEPTONS_PER_CELL
                travel = (hypot(target.x-unit.x, target.y-unit.y) /
                          max(.1, speed)) if flies else 0
                shot_index = unit.burst_index
                muzzle = None
                if (weapon.get('muzzle_locomotor') in (
                        '{4a582741-9839-11d1-b709-00a024ddafd1}',
                        '{4a582744-9839-11d1-b709-00a024ddafd1}')
                        and not weapon.get('use_alternate_flh', False)):
                    frame = int(self.time*SIMULATION_FPS+1e-7)
                    shot_index = effective_flh_burst(shot_index, frame,
                        unit._rearm_start, unit._rearm_duration)
                    body = unit.body_angle if unit.body_angle is not None else unit.facing*8192
                    heading = (unit.turret_angle if unit.turret_angle is not None
                               else unit.turret_facing*8192) if unit.turret else body
                    muzzle = muzzle_coords(
                        (int(unit.x*LEPTONS_PER_CELL), int(unit.y*LEPTONS_PER_CELL), 0),
                        weapon['muzzle_flh'], heading, draw_matrix=flat_draw_matrix(body),
                        body_angle=body, turret_offset=weapon.get('turret_offset', 0),
                        burst_index=shot_index)
                unit.burst_index = (shot_index+1) % max(1, weapon.get('burst', 1))
                unit.cooldown = (rearm_frames(weapon, shot_index+1, self.rng)/SIMULATION_FPS
                                 if 'rof_frames' in weapon else unit.attack_interval)
                unit._rearm_start = int(self.time*SIMULATION_FPS+1e-7)
                unit._rearm_duration = round(unit.cooldown*SIMULATION_FPS)
                flight = (ArcingFlight.launch(weapon, muzzle,
                    (int(target.x*256), int(target.y*256), 0), launch_speed,
                    int(self.time*SIMULATION_FPS+1e-7)) if flies else None)
                if flies and flight is None:
                    body = unit.body_angle if unit.body_angle is not None else unit.facing*8192
                    heading = (unit.turret_angle if unit.turret_angle is not None
                               else unit.turret_facing*8192) if unit.turret else body
                    flight = HomingFlight.launch(weapon, muzzle,
                        (int(target.x*256), int(target.y*256), 0), launch_speed,
                        int(self.time*SIMULATION_FPS+1e-7), heading, self._event_id+1)
                self._event('attack', source=unit.uid, target=target.uid,
                            x=unit.x, y=unit.y, tx=target.x, ty=target.y,
                            damage=weapon.get('damage', unit.damage), weapon=weapon, travel=travel,
                            launch_speed=launch_speed,
                            muzzle=muzzle,
                            ballistic=flight is not None,
                            facing=unit.turret_facing if unit.turret else unit.facing,
                            burst_index=shot_index)
                unit.energy = min(unit.max_energy, unit.energy + 20)
                shot = dict(self.events[-1], impact=self.time+travel)
                if flight is not None:
                    shot['_flight'] = flight
                    self.projectiles.append(shot)
                elif travel:
                    self.projectiles.append(shot)
                else:
                    hits.extend(self._impact_hits(shot))
                    self._event('impact', x=target.x, y=target.y, tx=target.x,
                                ty=target.y, weapon=weapon)
        for target, damage in hits:
            absorbed = min(target.shield, damage)
            target.shield -= absorbed
            target.hp = min(target.max_hp, max(0., target.hp-(damage-absorbed)))
        # A deliberately small first-version ability vocabulary keeps combat
        # readable while allowing rules/art data to provide the unit identity.
        for unit in alive:
            if unit.energy < unit.max_energy or not unit.ability:
                continue
            unit.energy = 0.
            if unit.ability == 'repair':
                ally = min((u for u in self.units if u.alive and u.owner == unit.owner),
                           key=lambda u: (u.hp/u.max_hp, u.uid), default=None)
                if ally is not None:
                    # Sudden-death phase suppresses sustain so armour/support
                    # compositions cannot stall the 35-second timeout.
                    healing = max(.35, 1. - max(0., self.time-25.)/20.)
                    amount = ally.max_hp*.25*healing
                    ally.hp = min(ally.max_hp, ally.hp + amount)
                    self._event('ability', source=unit.uid, target=ally.uid,
                                ability=unit.ability, amount=amount,
                                x=ally.x, y=ally.y)
            elif unit.ability == 'shield':
                unit.shield = max(unit.shield, unit.max_hp*.25)
                self._event('ability', source=unit.uid, ability=unit.ability,
                            amount=unit.shield, x=unit.x, y=unit.y)
            elif unit.ability == 'volley':
                target = targets.get(unit.uid)
                if target is not None and target.alive:
                    for victim in self.units:
                        if victim.alive and victim.owner != unit.owner and hypot(victim.x-target.x, victim.y-target.y) <= 1.5:
                            victim.hp = max(0., victim.hp-unit.damage*.5)
                    self._event('ability', source=unit.uid, target=target.uid,
                                ability=unit.ability, amount=unit.damage*.5,
                                x=target.x, y=target.y)
            elif unit.ability == 'emp':
                target = targets.get(unit.uid)
                if target is not None and target.alive:
                    target.cooldown += 2.0
                    self._event('ability', source=unit.uid, target=target.uid,
                                ability=unit.ability, amount=2.0,
                                x=target.x, y=target.y)
            elif unit.ability == 'barrage':
                target = targets.get(unit.uid)
                if target is not None and target.alive:
                    amount = unit.damage * .65
                    for victim in self.units:
                        if (victim.alive and victim.owner != unit.owner and
                                hypot(victim.x-target.x, victim.y-target.y) <= 2.0):
                            absorbed = min(victim.shield, amount)
                            victim.shield -= absorbed
                            victim.hp = max(0., victim.hp-(amount-absorbed))
                    self._event('ability', source=unit.uid, target=target.uid,
                                ability=unit.ability, amount=amount,
                                x=target.x, y=target.y)
            elif unit.ability == 'assault':
                # Heroic infantry briefly gains mobility and damage instead of
                # receiving the generic armour shield.
                unit.sim_speed_multiplier = max(unit.sim_speed_multiplier, 1.35)
                self._event('ability', source=unit.uid, ability=unit.ability,
                            amount=unit.damage*.15, x=unit.x, y=unit.y)
        for unit in alive:
            if unit.hp <= 0:
                unit.alive = False
                self._action(unit, 'die1')
                self._event('death', unit=unit.uid, unit_id=unit.unit_id, x=unit.x, y=unit.y)
            if unit.gattling:
                target = targets[unit.uid]
                weapon = unit.weapon or {}
                attacking = (target is not None and target.alive and
                             weapon.get('minimum_range', 0)-1e-6 <= hypot(target.x-unit.x, target.y-unit.y)
                             <= weapon.get('range', unit.range)+1e-6)
                unit._gattling_frames += dt*SIMULATION_FPS
                while unit._gattling_frames >= 1-1e-7:
                    unit._gattling_frames -= 1
                    unit.gattling_value, unit.gattling_stage = gattling_update(
                        unit.gattling_value, unit.gattling_stage, unit.gattling, attacking)
        owners = {unit.owner for unit in self.units if unit.alive}
        if len(owners) <= 1 and not self.projectiles:
            self.done = True
            self.winner = next(iter(owners), None)
            self.reason = 'elimination'
        elif self.time >= 35:
            self.done = True
            self.reason = 'timeout'

    @staticmethod
    def _projectile_snapshot(shot):
        flight = shot['_flight']
        facing = shot.get('facing', 0)
        if isinstance(flight, HomingFlight) and any(flight.velocity[:2]):
            vx, vy = flight.velocity[:2]
            facing = ((int(atan2(vx, -vy)*32768/pi)+4096)//8192) % 8
        return dict(id=shot['id'], position=flight.position, velocity=flight.velocity,
                    weapon=shot['weapon'], facing=facing)

    def snapshot(self):
        return dict(time=round(self.time, 3), done=self.done, winner=self.winner,
                    reason=self.reason, units=[{key:value for key,value in asdict(unit).items()
                                               if not key.startswith('_')} for unit in self.units],
                    events=list(self.events), projectiles=[self._projectile_snapshot(shot)
                        for shot in self.projectiles if shot.get('_flight') is not None])
