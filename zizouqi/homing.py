"""Current-EXE homing speed/lock stage; guidance and collision are separate."""
from dataclasses import dataclass
from fractions import Fraction

from .ballistics import (_chop, _multiply_chop, engine_sqrt, engine_sin_cos,
                         engine_atan2, firing_heading, horizontal_velocity,
                         initial_velocity_scale, pitch_velocity, _float32_chop)
from .facing import signed16


def _i32(value):
    return (value+0x80000000) % 0x100000000-0x80000000


def _magnitude(velocity, order=(0, 1, 2)):
    squared = [_multiply_chop(velocity[i], velocity[i]) for i in order]
    return engine_sqrt(_chop(Fraction(_chop(Fraction(squared[0])+Fraction(squared[1])))
                             +Fraction(squared[2])))


def homing_turn_rate(rot, variation, frame, object_id, source, target):
    """0x466BC5..0x466CB4: per-object 15-frame turn variation/near-target gain."""
    seed = _i32(frame+object_id)
    phase_index = abs(seed) % 15 * (-1 if seed < 0 else 1)
    radians = _multiply_chop(_multiply_chop(phase_index, 1/15), 6.283185307179586)
    wave = _multiply_chop(engine_sin_cos(radians), variation)
    base = _chop(Fraction(variation)+1)
    rate = int(_multiply_chop(_chop(Fraction(wave)+Fraction(base)), rot))
    delta = tuple(_i32(s-t) for s, t in zip(source, target))
    if int(_magnitude(delta, (1, 2, 0))) < 256:
        rate = int(_multiply_chop(rate, 1.5))
    return rate


def homing_horizontal_heading(velocity, target_delta, turn):
    """0x5B2493..0x5B2555: quantized yaw before velocity reconstruction.

    turn is a raw 16-bit angular step, not the INI ROT integer. The caller
    converts its varied ROT through the low byte and shifts it left by eight.
    """
    current = firing_heading(velocity[0], velocity[1])
    desired = firing_heading(target_delta[0], target_delta[1])
    difference = signed16(desired-current)
    step = signed16(turn)
    if abs(difference) <= abs(step):
        return desired
    return (current+step if difference >= 0 else current-step) & 65535


def homing_horizontal_velocity(velocity, heading):
    """0x5B2555..0x5B25C0: rebuild XY, preserving the input Z."""
    x, y, z = velocity
    if x == 0 and y == 0:
        x = 100.
    squared = _chop(Fraction(_multiply_chop(x, x))+Fraction(_multiply_chop(y, y)))
    magnitude = engine_sqrt(squared)
    radians = _multiply_chop(signed16(heading)-16383, -9.587672516830327e-05)
    return (_multiply_chop(engine_sin_cos(radians, True), magnitude),
            -_multiply_chop(engine_sin_cos(radians), magnitude), z)


def homing_angle_step(current, desired, turn):
    """0x5B29C0: update a pitch angle and report reaching its tolerance."""
    if abs(signed16(current-desired)) <= abs(signed16(turn)):
        return desired & 65535, True
    step = signed16(turn)
    return (current-step if signed16(desired-current) < 0 else current+step) & 65535, False


def homing_pitch_heading(velocity):
    """0x41C2E0: quantized pitch of a three-dimensional vector."""
    x, y, z = velocity
    horizontal = engine_sqrt(_chop(Fraction(_multiply_chop(x, x))+
                                   Fraction(_multiply_chop(y, y))))
    angle = _chop(Fraction(engine_atan2(z, horizontal))-Fraction(1.5707963267948966))
    return int(_multiply_chop(angle, -10430.060040584269)) & 65535


def homing_pitch_velocity(velocity, pitch):
    """Complete 0x5B2A30 helper, including old quantized-pitch removal."""
    return _pitch_rebuild(velocity, pitch, _magnitude(velocity, (2, 0, 1)))


def _pitch_rebuild(velocity, pitch, magnitude):
    x, y, z = velocity
    old_pitch = homing_pitch_heading(velocity)
    old_radians = _multiply_chop(signed16(old_pitch)-16383, -9.587672516830327e-05)
    if old_radians != 0:
        cosine = engine_sin_cos(old_radians, True)
        x = _chop(Fraction(x)/Fraction(cosine))
        y = _chop(Fraction(y)/Fraction(cosine))
    radians = _multiply_chop(signed16(pitch)-16383, -9.587672516830327e-05)
    cosine = engine_sin_cos(radians, True)
    return (_multiply_chop(cosine, x), _multiply_chop(cosine, y),
            _multiply_chop(engine_sin_cos(radians), magnitude))


def homing_direct_guidance(velocity, target_delta, turn, level=False):
    """0x5B2493..0x5B28F1 when the caller selects direct-target pitch.

    This branch is used for aircraft targets and eligible near-ground targets;
    far-ground terrain avoidance and position advancement belong to the caller.
    """
    heading = homing_horizontal_heading(velocity, target_delta, turn)
    velocity = homing_horizontal_velocity(velocity, heading)
    pitch = homing_pitch_heading(velocity)
    if not level:
        numerator = signed16(turn+256)
        step = abs(numerator)//2 * (-1 if numerator < 0 else 1)
        pitch, _ = homing_angle_step(pitch, homing_pitch_heading(target_delta), step)
    return homing_pitch_velocity(velocity, pitch)


def homing_guidance_orientation(position, velocity, target_delta, turn,
                                horizontal_distance, target_distance, terrain_query,
                                aircraft=False, airburst=False, very_high=False,
                                level=False, level_height=104):
    """0x5B2493..0x5B28F1, after the caller has advanced position.

    terrain_query returns effective ground/bridge height at the supplied point.
    Target delta and distances are those computed before height correction.
    """
    quantized_turn = (((turn & 0xFFFFFFFF) >> 7)+1) >> 1 & 255
    direct = (aircraft or (not airburst and horizontal_distance <= (6 if very_high else 3)*256)
              or quantized_turn <= 1)
    if direct:
        return tuple(position), homing_direct_guidance(velocity, target_delta, turn, level)
    heading = homing_horizontal_heading(velocity, target_delta, turn)
    velocity = homing_horizontal_velocity(velocity, heading)
    pitch = homing_pitch_heading(velocity)
    ahead = tuple(_i32(p+6*int(v)) for p, v in zip(position, velocity))
    ground_height = terrain_query(ahead)
    if not level:
        clearance = 10 if airburst or very_high else min(5, int(target_distance/256))
        difference = _i32(position[2]-_i32(clearance*level_height)-ground_height)
        if difference < -20:
            position = (*position[:2], _i32(position[2]+18))
        elif difference > 20:
            position = (*position[:2], _i32(position[2]-18))
        half_height = int(level_height/2)
        desired = 0x2000 if difference < -half_height else 0x4800 if difference > half_height else 0x4000
        signed_turn = signed16(turn)
        half_turn = abs(signed_turn)//2 * (-1 if signed_turn < 0 else 1)
        pitch, _ = homing_angle_step(pitch, desired, half_turn)
    return tuple(position), homing_pitch_velocity(velocity, pitch)


def homing_guidance(position, velocity, target, turn, terrain_query,
                    aircraft=False, airburst=False, very_high=False, level=False,
                    level_height=104):
    """Complete 0x5B20F0 guidance with explicit external terrain queries.

    None represents the original invalid-coordinate sentinel. The return is
    (position, velocity, proximity_distance); this function does not detonate.
    """
    if target is None:
        pitch, _ = homing_angle_step(homing_pitch_heading(velocity), 0x2000, turn)
        velocity = _pitch_rebuild(velocity, pitch, _magnitude(velocity))
        position = tuple(_i32(p+int(v)) for p, v in zip(position, velocity))
        return position, velocity, _i32(int(_magnitude(velocity)))
    position = tuple(_i32(p+int(v)) for p, v in zip(position, velocity))
    delta = tuple(_i32(t-p) for t, p in zip(target, position))
    horizontal = int(engine_sqrt(_chop(Fraction(_multiply_chop(delta[0], delta[0]))+
                                      Fraction(_multiply_chop(delta[1], delta[1])))))
    distance = int(_magnitude(delta))
    position, velocity = homing_guidance_orientation(position, velocity, delta, turn,
        horizontal, distance, terrain_query, aircraft, airburst, very_high, level, level_height)
    z = 0 if airburst else abs(delta[2])//4 * (-1 if delta[2] < 0 else 1)
    return position, velocity, _i32(int(_magnitude((delta[0], delta[1], z))))


def homing_proximity(position, velocity, distance, height, target, airburst=False):
    """0x466DB1..0x466E6B contact gate, before later collision/Arm checks.

    Height is the bullet's virtual height query, not the pending position Z.
    None represents the original invalid target-coordinate sentinel.
    """
    threshold = _multiply_chop(_magnitude(velocity), .5)
    contact = threshold >= distance or height <= 0
    if contact and height > 0 and not airburst and target is not None:
        position = tuple(target)
    return tuple(position), contact


def homing_safety_contact(target, height, safety_altitude):
    """0x466E6B..0x466EB6: invalid aim's inclusive safety-height gate."""
    return target is None and height >= safety_altitude


def homing_lost_target_cell(position, target_in_air=False, removing_all=False):
    """LoseTarget and target-removal notification; startup empty cell is (0, 0)."""
    cell = tuple(signed16(abs(p)//256 * (-1 if p < 0 else 1)) for p in position[:2])
    return None if removing_all or target_in_air or cell == (0, 0) else cell


def homing_cell_coords(cell, terrain_height=0, bridge_height=0):
    """Cell virtual +0x48/+0x58; terrain/bridge heights are query results."""
    return (signed16(cell[0])*256+128, signed16(cell[1])*256+128,
            _i32(terrain_height+bridge_height))


def homing_bridge_crossing(position, previous, current_bridge, previous_bridge,
                           terrain_height, bridge_offset, pending_detonation=False):
    """0x467032..0x4670C3, with explicit map query results.

    Returns pending position and whether this branch adds bridge contact.
    Original map flags use bit 0x100. Terrain height is queried at position.
    """
    position = tuple(position)
    if pending_detonation or not (current_bridge or previous_bridge):
        return position, False
    plane = _i32(terrain_height+bridge_offset)
    if (position[2] > plane and previous[2] < plane or
            position[2] < plane and previous[2] > plane):
        return (*position[:2], plane), True
    return position, False


def homing_fireat_velocity(speed, delta, heading, projectile_rot):
    """FireAt's normal nonarcing homing launch, with heading query supplied.

    Excludes radial fire, Dropping, Vertical, inaccurate scatter and the special
    building-height aim override. The caller supplies the final FLH aim delta.
    """
    velocity = horizontal_velocity(initial_velocity_scale(speed, delta, projectile_rot), heading)
    pitch = 16383
    height = delta[2]
    if abs(height) > 200:
        horizontal = int(engine_sqrt(_chop(Fraction(_multiply_chop(delta[0], delta[0]))+
                                          Fraction(_multiply_chop(delta[1], delta[1])))))
        angle = engine_atan2(_float32_chop(abs(height)-20.), _float32_chop(max(.05, horizontal)))
        if height < 0:
            angle = -angle
        pitch = int(_multiply_chop(_chop(Fraction(angle)-Fraction(1.5707963267948966)),
                                   -10430.060040584269)) & 65535
    return pitch_velocity(pitch, velocity[0], velocity[1], _magnitude(velocity))


def homing_post_move_contact(position, height, target=None, aa=False, ag=False,
                             level=False, cell_on_floor=False, target_in_air=False,
                             target_distance=0, level_height=104):
    """Common Bullet check 0x468C86..0x468D7F after optional cliff/wall checks.

    Virtual height, cell/target classification and engine distance are supplied
    query results. This excludes the earlier 0x4CC360 obstacle algorithm.
    """
    if height <= _i32(-level_height*4):
        return True
    if target is not None and aa and position[2] < target[2] and height < 0:
        return True
    if level and cell_on_floor:
        return True
    return bool(ag and target is not None and target_in_air and target_distance < 128)


def homing_move_to_velocity(velocity):
    """0x468A98..0x468B5D: positive ROT normalizes MoveTo velocity to one."""
    velocity = tuple(velocity)
    if not any(velocity):
        velocity = (100., 0., 0.)
    denominator = _magnitude(velocity, (2, 1, 0))
    ratio = _chop(Fraction(1)/Fraction(denominator))
    return tuple(_multiply_chop(ratio, component) for component in velocity)


def homing_approach_gain(previous, position, target):
    """0x466EB6..0x466FAA: difference of truncated approximate 3D distances."""
    old = tuple(_i32(p-t) for p, t in zip(previous, target))
    new = tuple(_i32(p-t) for p, t in zip(position, target))
    return _i32(_i32(int(_magnitude(old, (2, 1, 0))))-
                _i32(int(_magnitude(new, (2, 1, 0)))))


@dataclass
class HomingApproach:
    samples: int = 0
    accumulated: float = 0.

    def update(self, gain, course_locked=False, airburst=False, very_high=False):
        """0x466FAA..0x467032; gain is old minus new integer aim distance."""
        if course_locked:
            return False
        if self.samples < 60:
            self.samples = _i32(self.samples+1)
            self.accumulated = _chop(Fraction(self.accumulated)+Fraction(gain))
            return False
        decayed = _multiply_chop(self.accumulated, .9833333333333333)
        self.accumulated = _chop(Fraction(decayed)+Fraction(gain))
        return 0 <= self.accumulated < 60 and not airburst and not very_high


@dataclass
class HomingSpeed:
    course_locked: bool = True
    lock_counter: int = 0

    def update(self, velocity, maximum, acceleration=3, lock_duration=0, frame=0):
        """0x4668D9..0x466B0C, before target lookup and guidance.

        Speeds are leptons/frame. Preserve unchanged vectors exactly and retain
        the original signed integer half-acceleration for deceleration.
        """
        velocity = tuple(velocity)
        speed = _magnitude(velocity)
        if lock_duration == 0:
            if maximum >= 40 or maximum <= _chop(Fraction(speed)+Fraction(.5)):
                self.course_locked = False
        elif self.lock_counter < lock_duration:
            self.lock_counter = _i32(self.lock_counter+1)
            if self.lock_counter >= lock_duration:
                self.course_locked = False
        effective = acceleration
        if self.course_locked and lock_duration == 0:
            effective = 1 if frame % 2 == 0 else 0
        if speed < maximum:
            new_speed = min(maximum, _chop(Fraction(speed)+Fraction(effective)))
        elif speed > maximum:
            half = abs(effective)//2 * (-1 if effective < 0 else 1)
            new_speed = max(0., _chop(Fraction(speed)-Fraction(half)))
        else:
            return velocity
        if not any(velocity):
            velocity = (100., 0., 0.)
        denominator = _magnitude(velocity, (2, 1, 0))
        ratio = _chop(Fraction(new_speed)/Fraction(denominator))
        return tuple(_multiply_chop(ratio, component) for component in velocity)
