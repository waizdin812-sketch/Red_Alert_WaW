"""Vector land fills and device-resolution borders for the globe's close view."""

import gzip
import json
import math
from pathlib import Path

import numpy as np
from PyQt5.QtCore import QPointF, Qt
from PyQt5.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPolygonF


def _unit_vectors(coords):
    lon, lat = np.radians(np.asarray(coords, dtype=np.float64).T / 10000)
    return np.column_stack(
        (np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat))
    )


def _polygon(x, y):
    return QPolygonF([QPointF(a, b) for a, b in zip(x, y)])


class GlobeDetail:
    def __init__(self):
        with gzip.open(
            Path(__file__).with_name("hologlobe_vectors.json.gz"), "rt"
        ) as source:
            self.tiles = json.load(source)
        self.prepared = {}
        self.borders = ()

    def owner(self, lon, lat):
        x = (math.degrees(lon) + 180) % 360 - 180
        y = math.degrees(lat)
        key = f"{int((x + 180) // 10)},{min(17, int((y + 90) // 10))}"
        point = QPointF(x * 10000, y * 10000)
        for owner, rings in reversed(self.tiles.get(key, ([], []))[0]):
            inside = False
            for ring in rings:
                polygon = QPolygonF([QPointF(a, b) for a, b in ring])
                if polygon.containsPoint(point, Qt.OddEvenFill):
                    inside = not inside
            if inside:
                return owner
        return 0

    def project(self, lon, lat, cx, cy, radius, rect, w, h, selected):
        yaw, pitch = math.radians(lon), math.radians(lat)
        right = np.array([-math.sin(yaw), math.cos(yaw), 0])
        front = np.array(
            [
                math.cos(yaw) * math.cos(pitch),
                math.sin(yaw) * math.cos(pitch),
                math.sin(pitch),
            ]
        )
        up = np.cross(front, right)

        def screen(vectors):
            # Component-wise projection avoids dispatching many tiny BLAS jobs.
            x, y, z = vectors.T
            return _polygon(
                cx + radius * (x * right[0] + y * right[1]),
                cy - radius * (x * up[0] + y * up[1] + z * up[2]),
            )

        mask = QImage(w, h, QImage.Format_RGB32)
        mask.fill(Qt.black)
        painter = QPainter(mask)
        painter.scale(w / rect.width(), h / rect.height())
        painter.translate(-rect.left(), -rect.top())
        painter.setPen(Qt.NoPen)
        borders = [QPainterPath() for _ in range(3)]
        for key, (fills, lines) in self.tiles.items():
            tx, ty = map(int, key.split(","))
            a, b = math.radians(tx * 10 - 175), math.radians(ty * 10 - 85)
            center = (math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))
            # A ten-degree cell lies within 0.18 sphere radii of its centre.
            # This mode only draws viewports well inside the visible hemisphere.
            if np.dot(center, front) < 0.12:
                continue
            x = cx + radius * np.dot(center, right)
            y = cy - radius * np.dot(center, up)
            if not rect.adjusted(
                -radius * 0.18, -radius * 0.18, radius * 0.18, radius * 0.18
            ).contains(QPointF(x, y)):
                continue
            if key not in self.prepared:
                self.prepared[key] = (
                    [
                        (owner, [_unit_vectors(r) for r in rings])
                        for owner, rings in fills
                    ],
                    [(a, b, _unit_vectors(points)) for a, b, points in lines],
                )
            polygons, curves = self.prepared[key]
            for owner, rings in polygons:
                path = QPainterPath()
                for ring in rings:
                    path.addPolygon(screen(ring))
                    path.closeSubpath()
                painter.fillPath(path, QColor(owner, owner, owner))
            for a, b, vectors in curves:
                style = 0 if a == b else (2 if selected and selected in (a, b) else 1)
                borders[style].addPolygon(screen(vectors))
        painter.end()
        self.borders = borders
        pixels = mask.constBits()
        pixels.setsize(mask.byteCount())
        return np.frombuffer(pixels, np.uint8).reshape(h, w, 4)[:, :, 0].copy()

    def draw_borders(self, painter):
        painter.save()
        painter.setBrush(Qt.NoBrush)
        for style, color, width in (
            (1, QColor(55, 219, 255, 44), 2.8),
            (0, QColor(114, 192, 213, 125), 0.65),
            (1, QColor(103, 230, 255), 1.05),
            (2, QColor(255, 155, 35, 27), 13.0),
            (2, QColor(255, 172, 44, 65), 8.0),
            (2, QColor(255, 192, 60, 170), 4.8),
            (2, QColor(255, 246, 192), 2.5),
        ):
            pen = QPen(color, width)
            pen.setJoinStyle(Qt.RoundJoin)
            pen.setCapStyle(Qt.RoundCap)
            painter.strokePath(self.borders[style], pen)
        painter.restore()
