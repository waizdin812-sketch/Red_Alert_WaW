"""Current-EXE weapon speed arithmetic, separate from projectile trajectory AI."""
import math
import struct
from fractions import Fraction
from functools import lru_cache

LEPTONS_PER_CELL = 256
ENGINE_LEVEL_HEIGHT = 104  # Startup table 0x8127F4..0x81280C -> global 0x89DE70.


def _multiply_chop(a, b):
    exact = Fraction(a)*Fraction(b)
    return _chop(exact)


def _chop(exact):
    rounded = float(exact)
    return math.nextafter(rounded, 0) if abs(Fraction(rounded)) > abs(exact) else rounded


def _float32_chop(value):
    bits = struct.unpack('<I', struct.pack('<f', value))[0]
    rounded = struct.unpack('<f', struct.pack('<I', bits))[0]
    return struct.unpack('<f', struct.pack('<I', bits-1))[0] if abs(rounded) > abs(value) else rounded


def launch_angle(speed, horizontal_distance, height, gravity, lobber=False):
    """0x48A9D0's angle in radians, or None when no solution exists.

    Inputs are integer speed/distance/height and double gravity. This is the
    inner solver; the firing wrapper also resolves pitch sign and quantizes it.
    """
    if height > 0:
        return struct.unpack('<d', bytes.fromhex('127cd3f4d921e93f'))[0]
    if not horizontal_distance or not speed:
        return None
    mul = _multiply_chop
    sub = lambda a, b: _chop(Fraction(a)-Fraction(b))
    add = lambda a, b: _chop(Fraction(a)+Fraction(b))
    div = lambda a, b: _chop(Fraction(a)/Fraction(b))
    speed2 = mul(speed, speed)
    distance2 = mul(horizontal_distance, horizontal_distance)
    base = sub(speed2, mul(height, gravity))
    discriminant = sub(sub(mul(mul(speed2, speed), speed),
                           mul(2, mul(mul(speed2, height), gravity))),
                       mul(mul(gravity, gravity), distance2))
    denominator = mul(2, add(div(mul(height, height), distance2), 1))
    if discriminant < 0 or denominator == 0:
        return None
    root = engine_sqrt(discriminant)
    squared = div(sub(base, root) if lobber else add(base, root), denominator)
    if squared < 0:
        return None
    cosine = div(engine_sqrt(squared), speed)
    index = -int(mul(add(cosine, 1), -2048))
    if not 0 <= index <= 4096:
        return None
    asin_value = _float32_chop(math.asin(index/2048-1))
    return sub(math.pi/2, asin_value)


def launch_pitch(speed, horizontal_distance, height, gravity, lobber=False):
    """0x48A8D0: 16-bit pitch, including the distance+1 sign test."""
    angle = launch_angle(speed, horizontal_distance, height, gravity, lobber)
    if angle is None:
        return None
    if not lobber:
        adjacent = launch_angle(speed, horizontal_distance+1, height, gravity, False)
        # The EXE ignores failure of this second call and compares an unwritten
        # stack local. Do not manufacture a deterministic pitch for that case.
        if adjacent is None:
            return None
        if adjacent < angle:
            angle = -angle
    shifted = _chop(Fraction(angle)-Fraction(math.pi/2))
    return int(_multiply_chop(shifted, -10430.060040584269)) & 65535


def _sine_entry(index):
    # The original x87-generated table has small residuals at pi and 2*pi.
    if index == 4096:
        return 1.2246063538223773e-16
    if index == 8192:
        return -2.4492127076447545e-16
    return _float32_chop(math.sin(index*math.pi/4096))


def engine_sin_cos(radians, cosine=False):
    """0x4CACB0/0x4CAD00 table lookup, including signed index rounding."""
    scaled = int(_multiply_chop(radians, 2607.594482421875))
    index = (abs(scaled)//2 * (-1 if scaled < 0 else 1)) % 8192
    if cosine:
        index += 2048
    if scaled & 1 and index < (10239 if cosine else 8191):
        index += 1
    return _sine_entry(index)


def pitch_velocity(pitch, horizontal_x, horizontal_y, magnitude):
    """FireAt 0x6FEF6E: apply quantized pitch to a horizontal velocity."""
    signed = pitch if pitch < 32768 else pitch-65536
    radians = _multiply_chop(signed-16383, -9.587672516830327e-05)
    cosine = engine_sin_cos(radians, True)
    return (_multiply_chop(cosine, horizontal_x),
            _multiply_chop(cosine, horizontal_y),
            _multiply_chop(engine_sin_cos(radians), magnitude))


def ballistic_advance(position, velocity, gravity):
    """Floating candidate position used by collision before integer writeback."""
    updated = (velocity[0], velocity[1], _chop(Fraction(velocity[2])-Fraction(gravity)))
    location = tuple(_chop(Fraction(p)+Fraction(v)) for p, v in zip(position, updated))
    return location, updated


def ballistic_step(position, velocity, gravity):
    """Nonvertical Bullet AI 0x46718F..0x467494, before collision.

    Gravity changes vertical velocity first. The next location is truncated to
    integer leptons each frame; sub-lepton position fractions are discarded.
    """
    location, updated = ballistic_advance(position, velocity, gravity)
    return tuple(int(value) for value in location), updated


def plane_ground_contact(height, ground_height):
    """0x4675DA..0x467666 with no bridges, collision object or owner object.

    Ordinary ground collision uses the floating candidate height. The position
    clamp retains deep penetration, matching the original 100-lepton threshold.
    """
    contact = height < ground_height
    return contact, ground_height if contact and height > ground_height-100 else height


def plane_ground_update(height, velocity, ground_height=0, elasticity=.75, has_owner=False):
    """0x4675DA..0x4677A8 on a flat cell, with no bridge/object flags.

    An existing owner bypasses the clamp and matrix path. With no owner,
    Contact scales all three float32 velocity components and then inverts Z.
    """
    if has_owner:
        return False, height, tuple(velocity)
    contact, height = plane_ground_contact(height, ground_height)
    if contact:
        scale = _float32_chop(elasticity)
        velocity = tuple(_float32_chop(_multiply_chop(_float32_chop(v), scale))
                         for v in velocity)
        velocity = (velocity[0], velocity[1], -velocity[2])
    return contact, height, tuple(velocity)


def _initial_speed(speed, delta, projectile_rot=0, vertical=False, radial_segments=0):
    x, y, z = delta
    squared = _chop(Fraction(_multiply_chop(z, z))+Fraction(_multiply_chop(y, y)))
    squared = _chop(Fraction(squared)+Fraction(_multiply_chop(x, x)))
    limit = int(engine_sqrt(squared))//2
    initial = min(speed, limit)
    if (projectile_rot > 0 or vertical) and radial_segments == 0:
        initial = 1
    return initial


def initial_velocity_scale(speed, delta, projectile_rot=0, vertical=False, radial_segments=0):
    """FireAt 0x6FE98A..0x6FEABF, before heading/pitch rotations."""
    initial = _initial_speed(speed, delta, projectile_rot, vertical, radial_segments)
    return _multiply_chop(_chop(Fraction(initial)/100), 100)


@lru_cache(maxsize=1)
def _atan_table():
    step, value, result = 0.024413354694843292, 0., []
    for _ in range(4097):
        result.append(_float32_chop(math.atan(value)))
        value = _float32_chop(value+step)
    return tuple(result)


def engine_atan2(y, x):
    """0x4CAE30, including float32 inputs and the accumulated atan table."""
    x, y = _float32_chop(x), _float32_chop(y)
    # Stored float constant at 0x7E897C, not an x87 conversion of pi/2.
    half_pi = 1.5707963705062866
    if x == 0:
        return 0. if y == 0 else math.copysign(half_pi, y)
    ratio = _chop(Fraction(y)/Fraction(x))
    index = abs(int(_chop(Fraction(ratio)/Fraction(0.024413354694843292))))
    angle = _atan_table()[index] if index <= 4096 else half_pi
    if x < 0:
        angle = _chop(Fraction(math.pi)-Fraction(angle))
    return -angle if y < 0 else angle


def firing_heading(dx, dy):
    """FireAt 0x6FE902: nonsteering, nondropping projectile heading."""
    shifted = _chop(Fraction(engine_atan2(-dy, dx))-Fraction(math.pi/2))
    return int(_multiply_chop(shifted, -10430.060040584269)) & 65535


def horizontal_velocity(scale, heading):
    """FireAt 0x6FEBEB..0x6FEC8F: rotate the initial horizontal vector."""
    magnitude = engine_sqrt(_multiply_chop(scale, scale)) if scale else 100.
    signed = heading if heading < 32768 else heading-65536
    radians = _multiply_chop(signed-16383, -9.587672516830327e-05)
    return (_multiply_chop(engine_sin_cos(radians, True), magnitude),
            -_multiply_chop(engine_sin_cos(radians), magnitude), 0.)


def arcing_launch_velocity(speed, delta, gravity, lobber=False):
    """Ordinary nonsteering FireAt launch chain, given its final aim delta.

    Excludes FLH, inaccurate scatter, radial fire and source/target selection.
    Returns None for a failed or indeterminate pitch solver, not a fake arc.
    """
    dx, dy, height = delta
    distance = int(engine_sqrt(_chop(Fraction(_multiply_chop(dx, dx))+
                                    Fraction(_multiply_chop(dy, dy)))))
    pitch = launch_pitch(_initial_speed(speed, delta), distance, height, gravity, lobber)
    if pitch is None:
        return None
    horizontal = horizontal_velocity(initial_velocity_scale(speed, delta), firing_heading(dx, dy))
    squared = _chop(Fraction(_multiply_chop(horizontal[0], horizontal[0]))+
                    Fraction(_multiply_chop(horizontal[1], horizontal[1])))
    magnitude = engine_sqrt(squared)
    return pitch_velocity(pitch, horizontal[0], horizontal[1], magnitude)


def select_lobber(configured, source, target=None, has_weapon=True):
    """0x70D590: weapon flag plus the steep elevated-target override."""
    if not has_weapon or configured:
        return True
    if target is None or target[2] <= source[2]:
        return False
    dx, dy = source[0]-target[0], source[1]-target[1]
    return int(engine_sqrt(float(dx)*dx+float(dy)*dy)) < target[2]-source[2]


def target_cell_contact(position, target, height_above_ground, level_height=ENGINE_LEVEL_HEIGHT, vertical=False):
    """Bullet AI 0x4677D3..0x467890's first target-cell detonation test.

    Height is the value returned by the object's virtual height query, not
    absolute world Z. Bridge/building and other collision paths are separate.
    """
    def cell(value):
        return ((abs(value)//256)*(-1 if value < 0 else 1)) & 65535
    return (not vertical and height_above_ground < 2*level_height
            and all(cell(p) == cell(t) for p, t in zip(position[:2], target[:2])))


def target_snap(position, target, velocity, cell_contact=False, arm_state=0,
                airburst=False, proximity=False):
    """0x467CCA..0x467E53, when the caller has selected the snap checks.

    The target coordinate is the virtual +0x58 query used by the EXE. Passing
    this predicate does not itself trigger detonation or select a damage victim.
    """
    if airburst or proximity:
        return False
    if arm_state == 1:
        return True
    total_z = target[2]+position[2]
    midpoint_z = (abs(total_z)//2)*(-1 if total_z < 0 else 1)
    dx, dy, dz = position[0]-target[0], position[1]-target[1], midpoint_z-target[2]
    distance = int(engine_sqrt(dx*dx+dy*dy+dz*dz))
    if cell_contact:
        distance //= 3
    squared_speed = _chop(Fraction(_multiply_chop(velocity[0], velocity[0]))+
                          Fraction(_multiply_chop(velocity[1], velocity[1])))
    squared_speed = _chop(Fraction(squared_speed)+Fraction(_multiply_chop(velocity[2], velocity[2])))
    threshold = max(128., engine_sqrt(squared_speed)*2)
    return distance <= threshold


def engine_sqrt(value):
    """0x4CAC40's float32 mantissa table, reconstructed entry-for-entry.

    This routine uses abs() even for negative inputs. It is not math.sqrt's
    domain behavior. The table stores truncated, not rounded, mantissas.
    """
    if value == 0:
        return 0.
    value = abs(value)
    bits = struct.unpack('<I', struct.pack('<f', value))[0]
    if struct.unpack('<f', struct.pack('<I', bits))[0] > value:
        bits -= 1
    exponent = (bits >> 23)-127
    mantissa = bits & 0x7FFFFF
    if exponent & 1:
        mantissa |= 0x800000
    index = mantissa >> 10
    normalized = (1+(index & 8191)/8192)*(2 if index >= 8192 else 1)
    table_entry = int((math.sqrt(normalized)-1)*8388608)
    result = table_entry+((exponent//2+127) << 23)
    return struct.unpack('<f', struct.pack('<I', result))[0]


def calculate_speed(ini_speed, range_leptons, gravity, projectile_rot=0,
                    floater=False, has_projectile=True):
    """0x7729F0: return weapon Speed in leptons per engine frame."""
    if not has_projectile or projectile_rot != 0:
        return ini_speed
    effective_gravity = gravity*(.5 if floater else 1)
    # The current CRT conversion helper leaves FPCW=0xE7F: 53-bit arithmetic
    # with rounding toward zero. Both multiplies and the float32 store obey it.
    value = _multiply_chop(_multiply_chop(range_leptons, effective_gravity), 1.2)
    return int(engine_sqrt(value))
