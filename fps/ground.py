"""First-person height-field renderer. Positions are in original map cells."""

import math

import numpy as np


class Ground:
    def __init__(self, terrain):
        width = max(x for x, _ in terrain) + 1
        height = max(y for _, y in terrain) + 1
        self.level = np.full((height, width), np.nan, dtype=np.float32)
        self.tile = np.zeros((height, width), dtype=np.int32)
        for (x, y), tile in terrain.items():
            self.level[y, x] = tile.level * 0.5
            self.tile[y, x] = tile.index

    def elevation(self, x, y):
        col, row = math.floor(x), math.floor(y)
        if 0 <= row < self.level.shape[0] and 0 <= col < self.level.shape[1]:
            return float(self.level[row, col])
        return math.nan

    def view(self, x, y, yaw, pitch, width, height, fov=78):
        """March columns front-to-back, keeping per-pixel forward depth for actors."""
        focal = width * 0.5 / math.tan(math.radians(fov * 0.5))
        horizon = height * 0.5 + math.tan(pitch) * focal
        eye = self.elevation(x, y) + 0.7
        if not math.isfinite(eye):
            raise ValueError("Camera outside the map")
        lateral = (np.arange(width) + 0.5 - width * 0.5) / focal
        dx = math.cos(yaw) - lateral * math.sin(yaw)
        dy = math.sin(yaw) + lateral * math.cos(yaw)
        sky = np.clip((np.arange(height) - horizon) / height + 1, 0, 1)
        frame = np.empty((height, width, 3), dtype=np.uint8)
        frame[:] = (np.array([37, 61, 83]) + sky[:, None] * [115, 122, 118])[:, None, :]
        depth = np.full((height, width), np.inf, dtype=np.float32)
        top = np.full(width, height)
        distance = 0.06
        while distance < 100:
            px, py = x + dx * distance, y + dy * distance
            col, row = np.floor(px).astype(int), np.floor(py).astype(int)
            inside = (col >= 0) & (row >= 0) & (col < self.level.shape[1]) & (row < self.level.shape[0])
            col = col.clip(0, self.level.shape[1]-1)
            row = row.clip(0, self.level.shape[0]-1)
            level = self.level[row, col]
            projected = horizon + (eye - np.nan_to_num(level)) * focal / distance
            start = np.ceil(projected).clip(0, height).astype(int)
            visible = np.flatnonzero(inside & np.isfinite(level) & (start < top))
            if visible.size:
                # Paint only newly visible spans, including vertical cliff faces.
                lengths = top[visible] - start[visible]
                cols = np.repeat(visible, lengths)
                rows = np.arange(lengths.sum()) + np.repeat(start[visible] - lengths.cumsum() + lengths, lengths)
                shade = ((self.tile[row, col] % 13) * 0.016 + 0.82)
                shade += ((px % 1 < 0.05) | (py % 1 < 0.05)) * -0.08
                fog = min(0.78, distance / 128)
                colors = shade[:, None] * [110, 117, 84] * (1-fog) + fog * np.array([152, 183, 201])
                frame[rows, cols] = colors[cols]
                depth[rows, cols] = distance
                top[visible] = start[visible]
            distance += max(0.08, distance * 0.028)
        return frame, depth
