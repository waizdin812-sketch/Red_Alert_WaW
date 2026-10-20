"""Flat-arena ordinary arcing flight, composed from verified EXE helpers."""
from dataclasses import dataclass, field

from .ballistics import (arcing_launch_velocity, ballistic_advance, plane_ground_update,
                         target_cell_contact, target_snap, select_lobber)
from .fuse import ProjectileFuse, projectile_fuse_gate
from .weapons import degenerate_damage, SIMULATION_FPS
from .homing import (HomingSpeed, HomingApproach, homing_fireat_velocity,
    homing_move_to_velocity, homing_turn_rate, homing_guidance, homing_proximity,
    homing_approach_gain, homing_post_move_contact, homing_lost_target_cell, homing_cell_coords)


@dataclass
class HomingFlight:
    """Ordinary guided shots on the arena's empty flat ground, in engine frames."""
    position: tuple
    velocity: tuple
    aim: tuple
    fuse: ProjectileFuse
    damage: int
    maximum: int
    object_id: int
    target_coords: tuple
    speed_state: HomingSpeed = field(default_factory=HomingSpeed)
    approach: HomingApproach = field(default_factory=HomingApproach)
    target_lost: bool = False
    remainder: float = 0.
    ended: bool = False
    reason: str = ''

    @classmethod
    def launch(cls, weapon, source, aim, speed, frame, heading, object_id):
        if (source is None or source[2] <= 0 or speed is None or weapon.get('projectile_rot', 0) <= 0
                or weapon.get('arcing') or weapon.get('vertical') or weapon.get('dropping')
                or weapon.get('inaccurate') or weapon.get('airburst') or weapon.get('proximity')
                or weapon.get('level') or weapon.get('radial_fire_segments', 0)):
            return None
        delta = tuple(t-s for s, t in zip(source, aim))
        velocity = homing_move_to_velocity(homing_fireat_velocity(
            speed, delta, heading, weapon['projectile_rot']))
        return cls(tuple(source), velocity, tuple(aim),
            ProjectileFuse.for_projectile(source, aim, frame, weapon.get('arm_frames', 0)),
            weapon['damage'], speed, object_id, tuple(aim))

    def lose_target(self, position):
        if not self.target_lost:
            pair = homing_lost_target_cell(position)
            self.target_coords = homing_cell_coords(pair) if pair is not None else None
            self.target_lost = True

    def advance(self, dt, frame, weapon, target=None):
        self.remainder += dt*SIMULATION_FPS
        while self.remainder >= 1-1e-9 and not self.ended:
            self.remainder -= 1
            if not self.target_lost:
                if target is not None:
                    self.target_coords = tuple(target)
                else:
                    self.lose_target(self.target_coords)
            aim = self.target_coords
            previous = self.position
            self.velocity = self.speed_state.update(self.velocity, self.maximum,
                weapon.get('acceleration', 3), weapon.get('course_lock_duration', 0), frame)
            # Invalid aim uses the engine coordinate sentinel. In this arena
            # it can only result from losing a target in empty cell (0, 0).
            turn_aim = aim if aim is not None else (0, 0, 0)
            turn = homing_turn_rate(weapon['projectile_rot'],
                weapon.get('missile_rot_variation', .25), frame, self.object_id, previous, turn_aim)
            raw_turn = 0 if self.speed_state.course_locked else (turn & 255) << 8
            self.position, self.velocity, distance = homing_guidance(
                previous, self.velocity, aim, raw_turn, lambda point: 0,
                very_high=weapon.get('very_high', False))
            self.position, contact = homing_proximity(
                self.position, self.velocity, distance, previous[2], aim)
            reason = ('ground' if previous[2] <= 0 else 'near_target') if contact else ''
            if aim is None and previous[2] >= weapon.get('missile_safety_altitude', 500):
                contact, reason = True, 'safety_altitude'
            if self.approach.update(homing_approach_gain(previous, self.position, turn_aim),
                    self.speed_state.course_locked, very_high=weapon.get('very_high', False)):
                contact, reason = True, 'approach'
            if not contact and homing_post_move_contact(self.position, self.position[2], aim,
                    aa=weapon.get('aa', False), ag=weapon.get('ag', True)):
                contact, reason = True, 'post_move'
            if contact and self.position[2] < 0:
                self.position = (*self.position[:2], 0)
            arm = self.fuse.check(self.position, frame)
            state, detonate, snap = projectile_fuse_gate(arm,
                projectile_rot=weapon['projectile_rot'], contact=contact, has_target=aim is not None)
            if detonate:
                if snap and target_snap(self.position, aim, self.velocity, arm_state=state):
                    self.position = tuple(aim)
                self.ended, self.reason = True, reason or 'arm'
            elif weapon.get('degenerates'):
                self.damage = degenerate_damage(self.damage, weapon.get('degenerate_amount', 0),
                                                weapon.get('degenerate_limit', 5))
        return self.ended


@dataclass
class ArcingFlight:
    position: tuple
    velocity: tuple
    aim: tuple
    fuse: ProjectileFuse
    damage: int
    has_owner: bool = True
    remainder: float = 0.
    ended: bool = False
    reason: str = ''

    @classmethod
    def launch(cls, weapon, source, aim, speed, frame, has_owner=True):
        if (source is None or speed is None or not weapon.get('arcing')
                or weapon.get('projectile_rot', 0) != 0 or weapon.get('vertical')
                or weapon.get('dropping') or weapon.get('inaccurate')
                or weapon.get('airburst') or weapon.get('proximity')
                or weapon.get('radial_fire_segments', 0)):
            return None
        velocity = arcing_launch_velocity(speed, tuple(t-s for s, t in zip(source, aim)),
            weapon['gravity'], select_lobber(weapon.get('lobber', False), source, aim))
        if velocity is None:
            return None
        return cls(tuple(source), velocity, tuple(aim),
                   ProjectileFuse.for_projectile(source, aim, frame, weapon.get('arm_frames', 0)),
                   weapon['damage'], has_owner=has_owner)

    def advance(self, dt, frame, weapon, target=None):
        self.remainder += dt*SIMULATION_FPS
        while self.remainder >= 1-1e-9 and not self.ended:
            self.remainder -= 1
            candidate, self.velocity = ballistic_advance(self.position, self.velocity, weapon['gravity'])
            ground, height, self.velocity = plane_ground_update(candidate[2], self.velocity,
                elasticity=weapon.get('elasticity', .75), has_owner=self.has_owner)
            self.position = (int(candidate[0]), int(candidate[1]), int(height))
            cell = target_cell_contact(self.position, self.aim, self.position[2])
            arm = self.fuse.check(self.position, frame) if weapon.get('ranged') else 0
            state, detonate, snap = projectile_fuse_gate(arm, ranged=weapon.get('ranged', False),
                contact=ground or cell, has_target=target is not None, cell_contact=cell)
            if detonate:
                if snap and target_snap(self.position, target, self.velocity, cell, state):
                    self.position = tuple(target)
                self.ended = True
                self.reason = 'ground' if ground else 'target_cell' if cell else 'arm'
            elif weapon.get('degenerates'):
                self.damage = degenerate_damage(self.damage, weapon.get('degenerate_amount', 0),
                                                weapon.get('degenerate_limit', 5))
        return self.ended
