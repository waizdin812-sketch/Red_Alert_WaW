"""Offline orthographic projection of the WaW campaign territories."""

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from PyQt5.QtCore import QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PyQt5.QtWidgets import QApplication, QWidget, QFrame, QLabel, QPushButton, QTextEdit, QVBoxLayout


# One phosphor colour per territory, indexed by the game's country ID + 1.
COLORS = np.array(
    [[4, 20, 41]]
    + [
        list(bytes.fromhex(h))
        for h in (
            "176eaa 167c83 275aad 334faa 297da2 315fa7 12737f 384baa "
            "32458b 4b4291 384e9d 465397 157892 1d647c 245b91 206582 "
            "305696 167f89 255a89 197c90 314fa0 3a4789 265f94 244c9a "
            "1c677e 3c5194 1b748e 3e558e 186983 267c8a 354e92"
        ).split()
    ],
    dtype=np.float32,
)
RAD = math.pi / 180
MAX_ZOOM = 20.0


# Interior reference points in game country ID order (longitude, latitude).
LABEL_ANCHORS = (
    (-100, 39),
    (138, 36),
    (-4, 17),
    (10, 51),
    (-2, 53),
    (30, 16),
    (46, 25),
    (-102, 24),
    (91, 61),
    (3, 27),
    (68, 32),
    (30, -82),
    (134, -25),
    (24, -7),
    (-102, 58),
    (19, 47),
    (15, 63),
    (-52, -10),
    (78, 23),
    (12.5, 43),
    (19, 52),
    (28, 53),
    (24, 46),
    (32, 49),
    (66, 48),
    (45, 40.3),
    (103, 35),
    (-4, 40),
    (-65, -37),
    (101, 16),
    (35, 39),
)


# Angular width available for each territory name.
LABEL_SPANS = (
    22,
    9,
    16,
    5,
    5,
    12,
    15,
    13,
    39,
    17,
    9,
    23,
    24,
    22,
    25,
    5,
    11,
    22,
    14,
    7,
    6,
    5,
    6,
    7,
    15,
    4,
    23,
    7,
    15,
    10,
    8,
)


class Hologlobe(QWidget):
    territorySelected = pyqtSignal(int)

    startRequested = pyqtSignal(str)

    def __init__(self, country_mapping, parent=None, *, introductions=None):
        super().__init__(parent)
        self.names = {
            item["id"] + 1: name
            for name, item in country_mapping.items()
            if item["eng"] != "Communist"
        }
        with Image.open(Path(__file__).with_name("hologlobe.png")) as source:
            self.atlas = np.array(source)
        # A texel near a pole covers less land than one at the equator.
        # Integrate row counts on the sphere to get each faction's solid angle.
        height, width = self.atlas.shape
        lat_edges = np.linspace(math.pi / 2, -math.pi / 2, height + 1)
        row_area = -np.diff(np.sin(lat_edges)) * (2 * math.pi / width)
        self.territory_area = np.zeros(32)
        for row, area in zip(self.atlas, row_area):
            self.territory_area += np.bincount(row % 32, minlength=32) * area
        self._surface_type = self.make_surface_type()
        self.lon, self.lat, self.zoom = 33.0, 24.0, 1.0
        self.counts = np.zeros(32, dtype=int)
        self.selected = 0
        self._press = self._last = None
        self._dragging = False
        self._wheel_idle = QTimer(self)
        self._wheel_idle.setSingleShot(True)
        self._wheel_idle.setInterval(150)
        self._wheel_idle.timeout.connect(self.update)
        self._detail = None
        self._vector_view = False
        self._frame_key = None
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.OpenHandCursor)
        rng = random.Random(191)
        self.stars = [
            (rng.random(), rng.random(), rng.randrange(35, 135)) for _ in range(145)
        ]
        self.setAccessibleName("全球全息投影")

        self.introductions = introductions
        self.archive = QFrame(self)
        self.archive.setObjectName("factionArchive")
        self.archive.setStyleSheet("""
            QFrame#factionArchive {background: #091d2a; border: 1px solid #448391;}
            QLabel {color: #ffda90; font-weight: bold;}
            QTextEdit {background: transparent; color: #deeff1; border: 0;}
            QPushButton {background: #113243; color: #a5edea; padding: 4px;}
        """)
        layout = QVBoxLayout(self.archive)
        self.archive_title = QLabel()
        self.archive_body = QTextEdit(readOnly=True)
        start = QPushButton("用该国开始游戏")
        start.clicked.connect(lambda: self.startRequested.emit(self.names[self.selected]))
        for widget in (self.archive_title, self.archive_body, start):
            layout.addWidget(widget)
        self.archive.hide()
        self.typing = QTimer(self)
        self.typing.setInterval(45)
        self.typing.timeout.connect(self._type_character)
        self.click_sound = None
        try:
            from PyQt5.QtMultimedia import QSoundEffect
            from PyQt5.QtCore import QUrl
            self.click_sound = QSoundEffect(self)
            self.click_sound.setSource(QUrl.fromLocalFile(str(Path(__file__).with_name("typewriter.wav").resolve())))
            self.click_sound.setVolume(0.32)
        except ImportError:
            pass

    def set_battle_counts(self, counts):
        updated = np.array([counts.get(self.names.get(i), 0) for i in range(32)])
        if not np.array_equal(updated, self.counts):
            self.counts = updated
            self._frame_key = None
            if self.selected:
                self._update_archive_title()
            self.update()

    def _update_archive_title(self):
        self.archive_title.setText(
            f"势力档案  /  {self.names[self.selected]}    ·    出战 {self.counts[self.selected]} 场"
        )

    def _show_archive(self):
        self.typing.stop()
        if self.click_sound:
            self.click_sound.stop()
        name = self.names.get(self.selected)
        if not name:
            self.archive.hide()
            return
        try:
            entries = self.introductions() if self.introductions else {}
        except OSError:
            entries = {}
        self._update_archive_title()
        self.archive_body.clear()
        self.archive_text = entries.get(name, (0, ""))[1]
        self.archive_index = 0
        self.archive.show()
        if self.archive_text:
            self.typing.start()
        else:
            self.archive_body.setPlainText("暂无国家介绍")

    def _type_character(self):
        char = self.archive_text[self.archive_index]
        self.archive_index += 1
        cursor = self.archive_body.textCursor()
        cursor.movePosition(cursor.End)
        cursor.insertText(char)
        self.archive_body.setTextCursor(cursor)
        if char.strip() and self.click_sound:
            self.click_sound.play()
        if self.archive_index == len(self.archive_text):
            self.typing.stop()

    def hideEvent(self, event):
        if self.typing.isActive():
            self.typing.stop()
            self.archive_body.setPlainText(self.archive_text)
        if self.click_sound:
            self.click_sound.stop()
        super().hideEvent(event)

    def resizeEvent(self, event):
        width = min(410, max(180, int(self.width() * 0.43)), self.width() - 24)
        height = min(205, max(115, self.height() // 3))
        self.archive.setGeometry(12, self.height() - height - 12, width, height)
        super().resizeEvent(event)

    def geometry_params(self):
        return (
            self.width() * 0.5,
            self.height() * 0.50,
            min(self.width() * 0.43, self.height() * 0.393) * 1.125 * self.zoom,
        )

    def coordinates(self, x, y, z):
        pitch = self.lat * RAD
        lat = np.arcsin(np.clip(y * math.cos(pitch) + z * math.sin(pitch), -1, 1))
        lon = self.lon * RAD + np.arctan2(x, z * math.cos(pitch) - y * math.sin(pitch))
        return lon, lat

    def sample(self, lon, lat):
        h, w = self.atlas.shape
        u = ((lon / (2 * math.pi) + 0.5) * w).astype(np.int32) % w
        v = np.clip(((0.5 - lat / math.pi) * h).astype(np.int32), 0, h - 1)
        return self.atlas[v, u]

    def point_at(self, pos):
        cx, cy, radius = self.geometry_params()
        x, y = (pos.x() - cx) / radius, (cy - pos.y()) / radius
        rr = x * x + y * y
        if rr > 1:
            return None
        return self.coordinates(x, y, math.sqrt(max(0, 1 - rr)))

    def close_view(self):
        cx, cy, radius = self.geometry_params()
        return math.hypot(cx, cy) < radius * 0.90

    def detail(self):
        if self._detail is None:
            from launcher_lib.ui.hologlobe_detail import GlobeDetail

            self._detail = GlobeDetail()
        return self._detail

    def render_sphere(self, rect):
        # Bound the working raster independently of window size / local zoom.
        preview = self._dragging or self._wheel_idle.isActive()
        limit = 320 if preview else 840
        scale = min(1.0, limit / max(rect.width(), rect.height(), 1))
        w, h = max(1, round(rect.width() * scale)), max(1, round(rect.height() * scale))
        cx, cy, radius = self.geometry_params()
        x = ((np.arange(w, dtype="f") + 0.5) * rect.width() / w + rect.left() - cx)[
            None, :
        ] / radius
        y = (cy - rect.top() - (np.arange(h, dtype="f") + 0.5) * rect.height() / h)[
            :, None
        ] / radius
        rr = x * x + y * y
        z = np.sqrt(np.maximum(0, 1 - rr))
        lon, lat = self.coordinates(x, y, z)
        # Once the viewport fits inside the front hemisphere, use source polygons
        # for land ownership and paint the projected outlines separately in Qt.
        self._vector_view = not preview and self.close_view()
        if self._vector_view:
            value = self.detail().project(
                self.lon, self.lat, cx, cy, radius, rect, w, h, self.selected
            )
        else:
            value = self.sample(lon, lat)
        ids = value % 32
        land = ids != 0
        lam, phi = lon / RAD, lat / RAD
        # Geographic graticule and a fine phosphor dot mesh follow the surface.
        grid = np.minimum(
            abs((lam + 7.5) % 15 - 7.5) * np.cos(lat), abs((phi + 7.5) % 15 - 7.5)
        )
        lines = np.maximum(0, 1 - grid / max(0.10, 43 / radius))
        # Broad illuminated panels give the fine boundary filaments a dark ground.
        light = 0.35 + 0.55 * z - 0.17 * x + 0.16 * y
        # Early matches are easy to see; veteran countries approach full glow gradually.
        progress = np.sqrt(self.counts / (self.counts + 16.0))
        brightness = 0.49 + 1.15 * progress
        brightness[0] = 0.76
        rgb = COLORS[ids] * (light * brightness[ids])[:, :, None]
        selected = (ids == self.selected) & land
        if self.selected:
            rgb[selected] = rgb[selected] * 0.42 + [83, 38, 10]

        # This mesh is fixed to the surface, so it follows rotation and zoom.
        dots = np.maximum(0, np.cos(lam * 2.2) * np.cos(phi * 2.2) - 0.78) * 65
        rgb += (lines * (12 + 12 * (~land)) + dots * land)[:, :, None] * [0.2, 0.8, 1]
        rgb[value >= 32] += [1, 12, 19]

        # Extract visible ownership transitions after projection. The filament
        # and its diffused light keep a readable width at every zoom level.
        if not self._vector_view:
            visible = rr <= 1
            edge = np.zeros_like(land)
            edge[:, 1:] |= (ids[:, 1:] != ids[:, :-1]) & visible[:, :-1]
            edge[1:, :] |= (ids[1:, :] != ids[:-1, :]) & visible[:-1, :]
            edge &= visible
            mask = Image.fromarray(edge.astype(np.uint8) * 255)
            bloom = (
                np.asarray(mask.filter(ImageFilter.GaussianBlur(2.4)), dtype=np.float32)
                / 255
            )
            rgb += bloom[:, :, None] * [18, 130, 175]
            rgb[edge] += [34, 130, 156]
            if self.selected:
                outline = np.zeros_like(selected)
                outline[:, 1:] = (selected[:, 1:] != selected[:, :-1]) & visible[:, :-1]
                outline[1:, :] |= (selected[1:, :] != selected[:-1, :]) & visible[:-1, :]
                rim = Image.fromarray((outline & visible).astype(np.uint8) * 255)
                core = rim.filter(ImageFilter.MaxFilter(2 * max(1, round(scale)) + 1))
                glow = np.asarray(core.filter(ImageFilter.GaussianBlur(max(1, 3 * scale))),
                                  dtype=np.float32) / 255
                rgb += glow[:, :, None] * [310, 150, 25]
                rgb[np.asarray(core) != 0] = [255, 200, 74]
                rgb[outline & visible] = [255, 249, 199]
        rgb += ((1 - z) ** 4)[:, :, None] * [24, 134, 173]
        rgba = np.empty((h, w, 4), dtype=np.uint8)
        rgba[:, :, :3] = np.clip(rgb, 0, 255)
        rgba[:, :, 3] = np.clip((1 - np.sqrt(rr)) * radius * scale + 0.5, 0, 1) * 255
        self._labels = self.place_territory_names(rect, np.where(rr <= 1, ids, 0))
        return QImage(rgba.data, w, h, w * 4, QImage.Format_RGBA8888).copy()

    def make_surface_type(self):
        """Cache geographic anchors and text measurements at a common reference size."""
        font_id = QFontDatabase.addApplicationFont(
            str(Path(__file__).with_name("globe_font") / "territories.ttf")
        )
        families = QFontDatabase.applicationFontFamilies(font_id)
        font = QFont(families[0] if families else "Microsoft YaHei")
        font.setWeight(QFont.Bold)
        font.setPixelSize(64)
        self._label_font = font
        labels = []
        for region, ((lon, lat), span) in enumerate(zip(LABEL_ANCHORS, LABEL_SPANS), 1):
            name = self.names[region]
            glyphs = QPainterPath()
            glyphs.addText(QPointF(), font, name)
            lon, lat = lon * RAD, lat * RAD
            anchor = np.array(
                [
                    math.cos(lat) * math.cos(lon),
                    math.cos(lat) * math.sin(lon),
                    math.sin(lat),
                ]
            )
            labels.append((region, anchor, span * RAD, glyphs))
        return labels

    def place_territory_names(self, rect, owners):
        cx, cy, radius = self.geometry_params()
        lon, lat = self.lon * RAD, self.lat * RAD
        right = np.array([-math.sin(lon), math.cos(lon), 0])
        forward = np.array(
            [
                math.cos(lat) * math.cos(lon),
                math.cos(lat) * math.sin(lon),
                math.sin(lat),
            ]
        )
        up = np.cross(forward, right)
        h, w = owners.shape
        sx, sy = rect.width() / w, rect.height() / h
        margin = max(12, min(32, self.width() // 32))
        hud = [QRectF(margin - 4, margin - 8, 196, 55),
               QRectF(margin - 4, self.height() - margin - 48, 238, 56)]
        if self.width() > 550:
            hud.append(QRectF(self.width() - margin - 150, self.height() - margin - 42, 150, 50))
        for overlay in hud:
            covered = overlay.intersected(rect)
            if not covered.isEmpty():
                left = math.floor((covered.left() - rect.left()) / sx)
                top = math.floor((covered.top() - rect.top()) / sy)
                right_edge = math.ceil((covered.right() - rect.left()) / sx)
                bottom = math.ceil((covered.bottom() - rect.top()) / sy)
                owners[top:bottom, left:right_edge] = 0
        labels = []
        for region, anchor, span, glyphs in self._surface_type:
            depth = anchor @ forward
            if depth <= 0.04:
                continue
            ax = (cx + radius * (anchor @ right) - rect.left()) / sx
            ay = (cy - radius * (anchor @ up) - rect.top()) / sy
            bounds = glyphs.boundingRect()
            if bounds.isEmpty():
                continue
            aspect = bounds.width() / bounds.height()
            ideal = min(34.0, max(8.0, radius * span / aspect))
            # Search the visible territory near its geographic anchor. One summed-area
            # table tests complete text rectangles, including holes and neighbouring land.
            reach = max(24, ideal * aspect)
            x0 = max(0, math.floor(ax - reach / sx))
            x1 = min(w, math.ceil(ax + reach / sx))
            y0 = max(0, math.floor(ay - reach / sy))
            y1 = min(h, math.ceil(ay + reach / sy))
            if x0 >= x1 or y0 >= y1:
                continue
            mask = owners[y0:y1, x0:x1] == region
            if not mask.any():
                continue
            sums = np.pad(mask, ((1, 0), (1, 0))).cumsum(0, dtype=np.int32).cumsum(1, dtype=np.int32)
            for height in range(round(ideal), 5, -1):
                # A buffer protects the ink from antialiasing and the highlighted rim.
                pad = 4 if region == self.selected else 2
                bw = math.ceil((height * aspect + 2 * pad) / sx)
                bh = math.ceil((height + 2 * pad) / sy)
                if bw > x1 - x0 or bh > y1 - y0:
                    continue
                area = sums[bh:, bw:] - sums[:-bh, bw:] - sums[bh:, :-bw] + sums[:-bh, :-bw]
                ys, xs = np.nonzero(area == bw * bh)
                if not xs.size:
                    continue
                xs = xs + (x0 + bw / 2)
                ys = ys + (y0 + bh / 2)
                nearest = np.argmin(((xs - ax) * sx) ** 2 + ((ys - ay) * sy) ** 2)
                center = QPointF(rect.left() + xs[nearest] * sx, rect.top() + ys[nearest] * sy)
                labels.append((glyphs, center, height / bounds.height(), min(1.0, depth * 5)))
                break
        return labels

    def draw_territory_names(self, painter):
        for glyphs, center, scale, opacity in self._labels:
            painter.save()
            painter.setOpacity(opacity)
            painter.translate(center)
            painter.scale(scale, scale)
            painter.translate(-glyphs.boundingRect().center())
            painter.fillPath(glyphs, Qt.white)
            painter.restore()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        w, h = self.width(), self.height()
        cx, cy, r = self.geometry_params()
        bg = QRadialGradient(cx, cy, max(w * 0.62, h * 0.66, 1))
        bg.setColorAt(0, QColor("#133b47"))
        bg.setColorAt(0.65, QColor("#081823"))
        bg.setColorAt(1, QColor("#040a12"))
        p.fillRect(self.rect(), bg)
        for x, y, a in self.stars:
            p.setPen(QColor(165, 211, 223, a))
            p.drawPoint(QPointF(x * w, y * h))
        center = QPointF(cx, cy)
        p.setBrush(Qt.NoBrush)
        for angle, stretch in [(-17, 0.29), (28, 0.54)]:
            p.save()
            p.translate(center)
            p.rotate(angle)
            p.setPen(QPen(QColor(83, 175, 183, 87), 1))
            p.drawEllipse(QPointF(0, 0), r * 1.26, r * stretch)
            p.restore()
        for offset, alpha in [(1.016, 95), (1.032, 50), (1.07, 25)]:
            p.setPen(QPen(QColor(76, 207, 230, alpha), 1))
            p.drawEllipse(center, r * offset, r * offset)
        rect = QRectF(cx - r - 1, cy - r - 1, 2 * r + 2, 2 * r + 2).intersected(
            QRectF(self.rect())
        )
        key = (w, h, self.lon, self.lat, self.zoom, self.selected,
               self._dragging or self._wheel_idle.isActive())
        if key != self._frame_key:
            self._frame = self.render_sphere(rect)
            self._frame_key = key
        p.drawImage(rect, self._frame)
        if self._vector_view:
            self._detail.draw_borders(p)
        for deg in range(0, 360, 3):
            a = deg * RAD
            outer = 1.059 if deg % 15 == 0 else 1.045
            p.setPen(QColor(111, 205, 215, 115 if deg % 15 == 0 else 55))
            p.drawLine(
                QPointF(cx + r * 1.035 * math.cos(a), cy + r * 1.035 * math.sin(a)),
                QPointF(cx + r * outer * math.cos(a), cy + r * outer * math.sin(a)),
            )
        self.draw_territory_names(p)
        margin = max(12, min(32, w // 32))

        def label(x, y, s, size, color, bold=False):
            font = QFont(
                "Microsoft YaHei" if any(ord(c) > 127 for c in s) else "Consolas"
            )
            font.setPixelSize(size)
            font.setBold(bold)
            p.setFont(font)
            p.setPen(QColor(color))
            p.drawText(QPointF(x, y), s)

        label(margin, margin + 9, "WaW   /   ORBITAL ATLAS", 12, "#78dbdb", True)
        label(margin, margin + 40, "全球全息投影", 25, "#e0f6f4", True)
        label(
            margin,
            h - margin - 24,
            self.names.get(self.selected, "31 个势力区块"),
            19,
            "#ffda90" if self.selected else "#c5e8e6",
            True,
        )
        label(
            margin, h - margin, "拖动旋转   ·   滚轮缩放   ·   点击区块", 13, "#a0c6cf"
        )
        if w > 550:
            label(
                w - margin - 144,
                h - margin - 23,
                f"{abs(self.lat):05.1f}°{'N' if self.lat >= 0 else 'S'}   {abs(self.lon):05.1f}°{'E' if self.lon >= 0 else 'W'}",
                13,
                "#b9e6e5",
            )
            label(
                w - margin - 144,
                h - margin,
                f"OPTICAL     ×{self.zoom:.2f}",
                12,
                "#71acbb",
            )
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._press = self._last = event.pos()
            self._dragging = False
            self.setCursor(Qt.ClosedHandCursor)

    def rotate(self, dx, dy):
        self.lon = (self.lon + dx + 180) % 360 - 180
        self.lat = max(-90, min(90, self.lat + dy))
        self.update()

    def mouseMoveEvent(self, event):
        if self._press is None:
            return
        if (
            not self._dragging
            and (event.pos() - self._press).manhattanLength()
            < QApplication.startDragDistance()
        ):
            return
        self._dragging = True
        delta = event.pos() - self._last
        self._last = event.pos()
        step = 65 / max(1, self.geometry_params()[2])
        self.rotate(-delta.x() * step, delta.y() * step)

    def focus_territory(self, coords):
        area = self.territory_area[self.selected]
        # Fit an equal-area spherical cap to roughly 60% of the shorter viewport axis.
        cap = math.acos(max(-1.0, 1.0 - area / (2 * math.pi)))
        base_radius = self.geometry_params()[2] / self.zoom
        target_radius = 0.30 * min(self.width(), self.height())
        self.zoom = max(
            1.0, min(MAX_ZOOM, target_radius / (base_radius * math.sin(cap)))
        )
        lon, lat = coords
        anchor_lon, anchor_lat = LABEL_ANCHORS[self.selected - 1]
        distance_cos = math.sin(lat) * math.sin(anchor_lat * RAD) + math.cos(
            lat
        ) * math.cos(anchor_lat * RAD) * math.cos(lon - anchor_lon * RAD)
        if distance_cos >= math.cos(cap):
            self.lon, self.lat = anchor_lon, anchor_lat
        else:
            # Keep a clicked overseas holding or distant province in view.
            self.lon, self.lat = (lon / RAD + 180) % 360 - 180, lat / RAD

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton or self._press is None:
            return
        if (
            not self._dragging
            and (event.pos() - self._press).manhattanLength()
            < QApplication.startDragDistance()
        ):
            coords = self.point_at(event.pos())
            if coords and self.close_view():
                self.selected = self.detail().owner(*coords)
            else:
                self.selected = int(self.sample(*coords) % 32) if coords else 0
            if self.selected:
                self.focus_territory(coords)
                self.territorySelected.emit(self.selected - 1)
            self._show_archive()
            self.update()
        self._press = self._last = None
        self._dragging = False
        self.update()
        self.setCursor(Qt.OpenHandCursor)

    def wheelEvent(self, event):
        delta = event.angleDelta().y() or event.pixelDelta().y()
        if not delta:
            return
        self._wheel_idle.start()
        anchor = self.point_at(event.pos())
        self.zoom = max(
            0.75, min(MAX_ZOOM, self.zoom * 1.2 ** max(-8, min(8, delta / 120)))
        )
        after = self.point_at(event.pos())
        if anchor and after:
            self.rotate((anchor[0] - after[0]) / RAD, (anchor[1] - after[1]) / RAD)
        self.update()
        event.accept()
