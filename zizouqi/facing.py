"""Integer FacingClass arithmetic from the current executable, in engine frames.

This helper does not imply that vehicle locomotion or firing-angle tolerance has
been reconstructed. Keep simulation heading conversion at the caller boundary.
"""
from dataclasses import dataclass


def signed16(value):
    return (value+32768) % 65536-32768


def truncate_div(value, denominator):
    return value//denominator if value >= 0 else -((-value)//denominator)


def can_fire_angle(current, target, weapon):
    """Unit GetFireError's facing branch, 0x74125C..0x741300."""
    if weapon.get('omni_fire') or weapon.get('visceroid'):
        return True
    tolerance = 4096 if weapon.get('projectile_rot', 0) else 2048
    return abs(signed16(current-target)) <= tolerance


@dataclass
class Facing:
    desired: int = 0
    start: int = 0
    rate: int = 0
    started: int = 0
    duration: int = 0

    def set_rot(self, value):
        # 0x4C9680 clamps the signed input at 127, then takes its low byte.
        self.rate = (min(value, 127) & 255)*256

    def current(self, frame):
        rate = signed16(self.rate)
        left = self.duration if self.started == -1 else max(0, self.duration-(frame-self.started))
        if rate > 0 and left:
            difference = signed16(self.desired-self.start)
            steps = signed16(abs(difference)//rate)
            if steps > 0:
                # 0x4C943B divides first; multiplying first changes rounding.
                return (self.desired-truncate_div(difference, steps)*left) % 65536
        return self.desired

    def set_desired(self, value, frame):
        value %= 65536
        if self.desired == value:
            return False
        self.start = self.current(frame)
        self.desired = value
        rate = signed16(self.rate)
        if rate > 0:
            self.started = frame
            self.duration = abs(signed16(self.desired-self.start))//rate
        return True
