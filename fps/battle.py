"""First-person movement and screen-space combat on a loaded scenario."""

import math

import cv2
import numpy as np

from fps.ground import Ground


DIMENSIONS = {
    'infantry': (0.34, 0.82),
    'units': (0.84, 0.69),
    'aircraft': (1.05, 0.55),
    'structures': (1.70, 1.85),
}
COLORS = {
    'infantry': (156, 113, 72), 'units': (99, 107, 79),
    'aircraft': (118, 139, 150), 'structures': (122, 115, 110),
}


class Battle:
    def __init__(self, scenario, infantry):
        self.scenario = scenario
        self.infantry = infantry
        self.weapon_id, self.weapon = scenario.weapon(infantry)
        self.ground = Ground(scenario.terrain)
        points = [scenario.waypoints.get('0'), *scenario.waypoints.values()]
        x, y = next((p for p in points if p in scenario.terrain), next(iter(scenario.terrain)))
        self.x, self.y = x + 0.5, y + 0.5
        self.yaw = self.pitch = self.cooldown = 0.
        self.scope = False
        self.speed = float(scenario.rules[infantry].get('speed', 4)) / 2
        self.health = [
            max(1., float(scenario.rules.get(u.unit_type, {}).get('strength', 100)) * u.health_fraction)
            for u in scenario.units
        ]
        self.remaining = len(self.health)

    def move(self, forward, side, dt):
        length = max(1, math.hypot(forward, side))
        step = self.speed * dt / length
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        dx, dy = step * (c * forward - s * side), step * (s * forward + c * side)
        for x, y in ((self.x + dx, self.y), (None, self.y + dy)):
            if x is None:
                x = self.x
            if abs(self.ground.elevation(x, y) - self.ground.elevation(self.x, self.y)) <= 0.5:
                self.x, self.y = x, y
        self.cooldown = max(0., self.cooldown - dt)

    def frame(self, width, height):
        fov = 24 if self.scope else 78
        rgb, depth = self.ground.view(self.x, self.y, self.yaw, self.pitch, width, height, fov)
        owners = np.full((height, width), -1, dtype=int)
        focal = width * 0.5 / math.tan(math.radians(fov/2))
        horizon = height/2 + math.tan(self.pitch) * focal
        eye = self.ground.elevation(self.x, self.y) + 0.7
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        for idx, u in enumerate(self.scenario.units):
            if self.health[idx] <= 0:
                continue
            dx, dy = u.x + 0.5 - self.x, u.y + 0.5 - self.y
            d = c * dx + s * dy
            if d < 0.1 or d > 100:
                continue
            z = self.ground.elevation(u.x, u.y)
            if not math.isfinite(z):
                continue
            cx = width/2 + focal * (c * dy - s * dx) / d
            w, h = DIMENSIONS[u.category]
            base = horizon + focal * (eye-z) / d
            left, right = max(0, int(cx-focal*w/(2*d))), min(width, math.ceil(cx+focal*w/(2*d)))
            top, bottom = max(0, int(base-focal*h/d)), min(height, math.ceil(base))
            if left >= right or top >= bottom:
                continue
            region = np.s_[top:bottom, left:right]
            visible = depth[region] > d
            rgb[region][visible] = COLORS[u.category]
            owners[region][visible] = idx
            depth[region][visible] = d
        cy, cx = height//2, width//2
        target = owners[cy,cx]
        distance = depth[cy,cx]
        color = (255, 205, 85) if target >= 0 else (225, 233, 225)
        cv2.drawMarker(rgb, (cx, cy), color, cv2.MARKER_CROSS, 11, 1)
        return rgb, target, distance

    def shoot(self, target, distance):
        if self.cooldown > 0 or not self.weapon:
            return
        self.cooldown = max(1., float(self.weapon.get('rof', 1))) / 15
        if target < 0 or self.health[target] <= 0 or distance > float(self.weapon.get('range', 0)):
            return
        self.health[target] -= float(self.weapon.get('damage', 0))
        if self.health[target] <= 0:
            self.remaining -= 1
