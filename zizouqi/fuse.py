"""BulletData construction and Arm-state checks from the current executable."""
from dataclasses import dataclass

from .ballistics import engine_sqrt


def _i32(value):
    value &= 0xFFFFFFFF
    return value if value < 0x80000000 else value-0x100000000


def _distance(a, b):
    delta = [_i32(x-y) for x, y in zip(a, b)]
    return int(engine_sqrt(sum(float(value)*value for value in delta)))


def projectile_fuse_gate(arm_state, projectile_rot=0, ranged=False, dropping=False,
                         owner_jumpjet=False, contact=False, has_target=True,
                         cell_contact=False):
    """0x467C0C..0x467CCA: effective Arm state, detonation and snap eligibility.

    The Arm result is supplied only when ROT>0 or Ranged selects its check.
    Snap eligibility precedes Airburst/Proximity and distance checks. Contact
    means the earlier collision flag; this does not calculate collision itself.
    """
    state = arm_state if projectile_rot > 0 or ranged else 0
    if owner_jumpjet and state == 2:
        state = 1
    detonate = bool(contact or (not dropping and state != 0))
    snap = bool(detonate and has_target and (state == 1 or cell_contact))
    return state, detonate, snap


@dataclass
class ProjectileFuse:
    start_frame: int
    arm_frames: int
    lifetime_frames: int
    target: tuple
    previous_distance: int

    @classmethod
    def launch(cls, source, target, frame, arm_frames, lifetime_frames):
        """0x4E1130. The lifetime timer cannot be shorter than Arm."""
        return cls(frame, arm_frames, max(arm_frames, lifetime_frames),
                   tuple(target), _distance(source, target))

    @classmethod
    def for_projectile(cls, source, target, frame, arm_frames, target_is_aircraft=False):
        """MoveTo 0x468A3F: aircraft targets bypass the Arm delay."""
        return cls.launch(source, target, frame, 0 if target_is_aircraft else arm_frames, 0x7FFFFFFF)

    def check(self, position, frame):
        """0x4E11F0: 0=continue, 1=near target, 2=overshooting nearby.

        A paused timer (start=-1) uses its stored duration without counting.
        The near-target and overshoot returns leave previous_distance intact.
        """
        elapsed = _i32(frame-self.start_frame)
        if ((self.start_frame == -1 and self.arm_frames != 0)
                or (self.start_frame != -1 and elapsed < self.arm_frames
                    and _i32(self.arm_frames-elapsed) != 0)):
            return 0
        distance = _distance(position, self.target)//2
        if distance < 32:
            return 1
        if distance < 256 and distance > self.previous_distance:
            return 2
        self.previous_distance = distance
        return 0
