"""Original FireFLH matrix arithmetic, with explicit caller-owned transforms."""
from fractions import Fraction

from .ballistics import _chop, _float32_chop, _multiply_chop, engine_sin_cos

IDENTITY = (1., 0., 0., 0., 0., 1., 0., 0., 0., 0., 1., 0.)
_DIRECTION_RADIANS = -0.19634954084936207


def _add(a, b):
    return _chop(Fraction(a)+Fraction(b))


def _translate(matrix, point):
    x, y, z = (_float32_chop(value) for value in point)
    for row in range(3):
        a, b, c, d = matrix[row*4:row*4+4]
        if row == 0:
            value = _add(_add(_multiply_chop(y, b), _multiply_chop(z, c)), _multiply_chop(x, a))
        else:
            value = _add(_add(_multiply_chop(x, a), _multiply_chop(y, b)), _multiply_chop(z, c))
        matrix[row*4+3] = _float32_chop(_add(value, d))


def _rotate_z(matrix, radians):
    radians = _float32_chop(radians)
    cosine, sine = engine_sin_cos(radians, True), engine_sin_cos(radians)
    for row in range(3):
        a, b = matrix[row*4:row*4+2]
        matrix[row*4] = _float32_chop(_add(_multiply_chop(b, sine), _multiply_chop(a, cosine)))
        matrix[row*4+1] = _float32_chop(_add(_multiply_chop(b, cosine), -_multiply_chop(a, sine)))


def _heading_radians(angle):
    direction = (((angle & 65535) >> 10)+1 >> 1) & 31
    return _multiply_chop(direction-8, _DIRECTION_RADIANS)


def flat_draw_matrix(body_angle):
    """0x55A730, also used by flat, untilted Drive locomotion."""
    matrix = list(IDENTITY)
    _rotate_z(matrix, _heading_radians(body_angle))
    return tuple(matrix)


def effective_flh_burst(index, frame, rearm_start=-1, rearm_duration=0, paused_remaining=0):
    """WAW 0xC2D17D: GetFLH may reset the live CurrentBurstIndex."""
    if rearm_start != -1 and (rearm_duration > 0 or paused_remaining > 0):
        elapsed = (frame-rearm_start-1+0x80000000) % 0x100000000-0x80000000
        if elapsed > rearm_duration:
            return 0
    return index


def muzzle_coords(position, flh, weapon_angle, *, draw_matrix=None, body_angle=0,
                  turret_offset=0, burst_index=0):
    """0x6F3AD0 ordinary weapon FLH after slot and effective burst selection.

    draw_matrix is the locomotor's float32 3x4 matrix, not a fabricated facing
    rotation. Without it the original fallback uses identity and absolute
    weapon heading. Angles are raw 16-bit engine facings. Position is the
    render-coordinate virtual query; output Y mirrors matrix-space Y.
    """
    matrix = list(IDENTITY if draw_matrix is None else draw_matrix)
    angle = _heading_radians(weapon_angle)
    if draw_matrix is not None:
        angle = _add(angle, -_heading_radians(body_angle))
    _translate(matrix, (turret_offset, 0, 0))
    _rotate_z(matrix, angle)
    _translate(matrix, (flh[0], -flh[1] if burst_index & 1 else flh[1], flh[2]))
    offsets = (int(matrix[3]), int(-matrix[7]), int(matrix[11]))
    return tuple((p+offset+0x80000000) % 0x100000000-0x80000000
                 for p, offset in zip(position, offsets))
