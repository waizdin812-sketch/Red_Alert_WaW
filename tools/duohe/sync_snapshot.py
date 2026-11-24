"""Reference model for a candidate parallel sync-prefix worker.

Inputs must be captured at the original checksum call boundary. No game
objects, RNG state, virtual methods, or global accumulators are accessed.
The remaining checksum loops and RNG tail stay on the simulation thread.
"""
MASK = 0xFFFFFFFF


def signed(value, bits=32):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def trunc_div(numerator, denominator):
    quotient = abs(numerator) // abs(denominator)
    return -quotient if (numerator < 0) != (denominator < 0) else quotient


def facing_value(fields, frame):
    target, initial, start, unused, duration, speed = fields
    speed = signed(speed, 16)
    if speed <= 0:
        return target
    remaining = duration
    if start != -1:
        elapsed = signed(frame - start)
        if elapsed >= duration:
            return target
        remaining = signed(duration - elapsed)
    if remaining == 0:
        return target
    delta = signed(target - initial, 16)
    steps = signed(abs(delta) // speed, 16)
    if steps <= 0:
        return target
    correction = trunc_div(delta, steps) * remaining
    return (target & 0xFFFF0000) | ((target - correction) & 0xFFFF)


def contribution(item, frame, secondary=False):
    x, y, primary, turret = item
    a = (((facing_value(primary, frame) >> 7) + 1) >> 1) & 255
    b = ((((facing_value(turret, frame) >> 7) + 1) >> 1) & 255) if secondary else 0
    return (trunc_div(x, 10) + (trunc_div(y, 10) << 16) + a + b) & MASK


def ordered_reduce(values):
    result = 0
    for value in values:
        result = (((result << 1) | (result >> 31)) + value) & MASK
    return result


def checksum_prefix(groups, frame):
    return ordered_reduce(contribution(item, frame, index == 1)
                          for index, group in enumerate(groups) for item in group)
