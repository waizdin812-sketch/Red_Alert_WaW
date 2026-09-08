#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Standalone rulesmd.ini technology-tree viewer.

Usage:
  python tools/tech_tree_viewer.py --rules path/rulesmd.ini --csf path/lang.csf \
      --icons path/to/png-icons --flags path/to/flags

The viewer deliberately keeps parsing/layout independent from WAWlauncher.py;
the existing pure parsers are reused when the repository is on sys.path.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

from PyQt5.QtCore import Qt, QSize, QByteArray, QBuffer, QIODevice, QTimer, pyqtSignal
try:
    from PyQt5.QtMultimedia import QMediaContent, QMediaPlayer
except (ImportError, OSError):
    QMediaContent = QMediaPlayer = None
from PyQt5.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPixmap, QBrush, QImage
from PyQt5.QtWidgets import (
    QApplication, QBoxLayout, QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel,
    QMainWindow, QPushButton, QScrollArea, QSizePolicy, QStackedWidget,
    QVBoxLayout, QWidget,
)

try:
    from launcher_lib.utils.formats.ini import parse_ini
    from launcher_lib.utils.formats.csf import parse_csf
except ImportError:  # running from another working directory
    ROOT = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(ROOT))
    from launcher_lib.utils.formats.ini import parse_ini
    from launcher_lib.utils.formats.csf import parse_csf


COLS = (('建筑', 'buildingtypes'), ('防御塔', 'defense'),
        ('步兵', 'infantrytypes'), ('载具/战机', 'mobile'), ('海军', 'naval'))
LEVELS = ('T1', 'T2', 'T3', 'T4', 'T5')
TYPE_TO_COLUMN = {'buildingtypes': 0, 'defense': 1, 'infantrytypes': 2,
                  'vehicletypes': 3, 'aircrafttypes': 3, 'naval': 4}


def _tokens(value):
    return [x.strip().lower() for x in re.split(r'[, ]+', value or '') if x.strip()]


def load_csf(path):
    if not path:
        return {}
    try:
        raw = parse_csf(Path(path).read_bytes())
        return {k.lower(): v.get('text', '') for k, v in raw.items()}
    except Exception:
        return {}


def load_game_resources(root):
    """Load the same MIX resources used by the launcher, from game root."""
    from launcher_lib.utils.basereader import MixReader
    root = Path(root)
    mix = MixReader((root / 'expandmd99.mix').read_bytes())
    rules = mix.findini('rulesmd.ini')
    lang = MixReader((root / 'langmd.mix').read_bytes())
    csf = lang.findcsf('ra2md.csf')
    # Keep MixReaders so TechNode can resolve cameo SHPs lazily.
    art = mix.findini('artmd.ini')
    mix95 = MixReader((root / 'expandmd95.mix').read_bytes())
    cameo = None
    if (root / 'language.mix').exists():
        cameo = MixReader((root / 'language.mix').read_bytes()).findmix('cameo.mix')
    cameomd = lang.findmix('cameomd.mix')
    sequence = [mix95, cameo, cameomd]
    unittem_pal = None; voxels_vpl = None
    if (root / 'ra2.mix').exists():
        ra2 = MixReader((root / 'ra2.mix').read_bytes())
        local = ra2.findmix('local.mix'); cache = ra2.findmix('cache.mix')
        sequence.extend([local, cache])
        if cache:
            entry = cache.hash_map.get(cache.filename_to_key('unittem.pal'))
            if entry:
                raw = bytes(cache.data[entry.offset:entry.offset + entry.size])
                unittem_pal = [min(255, value * 4) for value in raw[:768]]
        if local:
            entry = local.hash_map.get(local.filename_to_key('voxels.vpl'))
            if entry:
                from launcher_lib.utils.formats.palette import load_vpl_from_bytes
                voxels_vpl = load_vpl_from_bytes(bytes(local.data[entry.offset:entry.offset + entry.size]))
    if (root / 'ra2md.mix').exists():
        ra2md = MixReader((root / 'ra2md.mix').read_bytes())
        sequence.extend([ra2md.findmix('localmd.mix'), ra2md.findmix('conqmd.mix')])
    return rules, csf, art, mix95, cameo, cameomd, lang, sequence, unittem_pal, voxels_vpl


def display_name(uid, info, csf):
    key = str(info.get('uiname', '')).split(':')[-1].strip().lower()
    value = csf.get('name:' + key) or csf.get(key)
    if isinstance(value, dict):
        value = value.get('text')
    return value or uid


def build_tree(rules, country, csf):
    """Build a conservative, data-driven tree from common YR rules fields."""
    result = {level: [[] for _ in range(5)] for level in LEVELS}
    country_info = rules.get(country.lower(), {})
    country_id = country.lower()
    side = country_info.get('side', '').lower()
    for section, entries in rules.items():
        if section not in ('buildingtypes', 'infantrytypes', 'vehicletypes', 'aircrafttypes'):
            continue
        for uid in entries.values():
            info = rules.get(str(uid).lower(), rules.get(uid, {}))
            if not isinstance(info, dict) or info.get('techlevel') == '-1':
                continue
            uid = str(uid)
            owners = set(_tokens(info.get('owner', '')) + _tokens(info.get('requiredhouses', '')))
            forbidden = set(_tokens(info.get('forbiddenhouses', '')))
            if country_id in forbidden:
                continue
            if owners and country_id not in owners and side not in owners:
                continue
            prereq = _tokens(info.get('prerequisite', ''))
            tech = info.get('techlevel', '')
            try:
                level_num = max(1, min(5, int(tech))) if tech.lstrip('-').isdigit() else 1
            except ValueError:
                level_num = 1
            # Buildings with higher prerequisite chains are placed one tier up.
            if any(x in {'gatech', 'natech', 'nanrct', 'alliedcalab', 'yatech'} for x in prereq):
                level_num = max(level_num, 3)
            level = f'T{level_num}'
            col = TYPE_TO_COLUMN.get(section, 3)
            if section == 'buildingtypes' and any(x in uid.lower() for x in ('patriot', 'prism', 'tesla', 'pillbox', 'wall', 'bunker')):
                col = 1
            result[level][col].append((uid, display_name(uid, info, csf), info))
    for level in result:
        for col in range(5):
            result[level][col].sort(key=lambda x: x[1])
    return result


class Backdrop(QWidget):
    def __init__(self, flag_path=None, parent=None):
        super().__init__(parent)
        self.flag_path = flag_path
        self.setAttribute(Qt.WA_StyledBackground, True)

    def paintEvent(self, event):
        p = QPainter(self)
        grad = QLinearGradient(0, 0, self.width(), self.height())
        grad.setColorAt(0.0, QColor(38, 42, 48, 230))
        grad.setColorAt(1.0, QColor(0, 0, 0, 245))
        p.fillRect(self.rect(), QBrush(grad))
        if self.flag_path and Path(self.flag_path).exists():
            flag = QPixmap(self.flag_path)
            flag = flag.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            flag.setOpacity(0.16) if hasattr(flag, 'setOpacity') else None
            p.setOpacity(0.16)
            p.drawPixmap(self.rect(), flag)
            p.setOpacity(1.0)
        super().paintEvent(event)


class TechNode(QLabel):
    clicked = pyqtSignal(str)
    def __init__(self, uid, name, icon_dir, parent=None, icon_loader=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.setWordWrap(True)
        self.setToolTip(f'{name}\n[{uid}]')
        self.setFixedSize(104, 92)
        self.setStyleSheet('QLabel { background: rgba(15,18,22,210); border: 1px solid #56616d; color: #e9edf0; padding: 3px; }')
        path = None
        for suffix in ('.png', '.jpg', '.webp'):
            candidate = Path(icon_dir or '') / (uid.lower() + suffix)
            if candidate.exists():
                path = candidate
                break
        text = name if len(name) <= 19 else name[:18] + '…'
        if path:
            pix = QPixmap(str(path)).scaled(52, 52, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.setPixmap(pix)
            self.setToolTip(f'{name}\n[{uid}]')
        elif icon_loader:
            pix = icon_loader(uid)
            if pix and not pix.isNull():
                self.setPixmap(pix.scaled(52, 52, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                self.setText(f'◆\n{text}')
        else:
            self.setText(f'◆\n{text}')
        self.setFont(QFont('Microsoft YaHei', 8))
        self.setCursor(Qt.PointingHandCursor)
        self._base_size = QSize(104, 92)

    def enterEvent(self, event):
        # The layout footprint stays unchanged; only the rendered icon/style grows.
        if not self.pixmap() or self.pixmap().isNull():
            pass
        else:
            self._normal_pixmap = self.pixmap()
            self.setPixmap(self._normal_pixmap.scaled(62, 62, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.setStyleSheet(self.styleSheet() + ' QLabel { border: 2px solid #ffd45a; }')
        super().enterEvent(event)

    def leaveEvent(self, event):
        if hasattr(self, '_normal_pixmap'):
            self.setPixmap(self._normal_pixmap)
        self.setStyleSheet('QLabel { background: rgba(15,18,22,210); border: 1px solid #56616d; color: #e9edf0; padding: 3px; }')
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.toolTip().split('[')[-1].rstrip(']'))
        super().mouseReleaseEvent(event)


class SequenceViewer(QLabel):
    """Stable preview for database 3x3 direction sheets."""
    def __init__(self, parent=None):
        super().__init__(parent); self.sheet = None; self.frame = 0; self.zoom = 1.0
        self.drag_origin = None; self.animated = False; self.renderer = None
        self.yaw = 0.0; self.pitch = 0.0
        self.timer = QTimer(self); self.timer.setInterval(140); self.timer.timeout.connect(self.advance)
        self.setAlignment(Qt.AlignCenter); self.setMinimumSize(240, 240)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_sheet(self, pixmap, animated=False):
        self.renderer = None; self.sheet, self.frame, self.animated = pixmap, 0, animated
        self.timer.start() if animated and pixmap else self.timer.stop(); self.redraw()

    def set_renderer(self, renderer):
        self.timer.stop(); self.sheet = None; self.renderer = renderer
        self.yaw, self.pitch = 0.0, 0.0; self.redraw()

    def advance(self):
        self.frame = (self.frame + 1) % 8; self.redraw()

    def redraw(self):
        if self.renderer:
            pixmap = self.renderer(self.yaw, self.pitch)
            if not pixmap or pixmap.isNull(): self.setText('VXL 模型渲染失败'); return
            target = max(48, int(min(self.width(), self.height()) * .9 * self.zoom))
            self.setPixmap(pixmap.scaled(target, target, Qt.KeepAspectRatio, Qt.SmoothTransformation)); return
        if not self.sheet or self.sheet.isNull(): self.setText('暂无模型预览'); return
        w, h = self.sheet.width() // 3, self.sheet.height() // 3
        positions = ((1, 0), (0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0))
        row, col = positions[self.frame]
        frame = self.sheet.copy(col * w, row * h, w, h)
        target = max(48, int(min(self.width(), self.height()) * .72 * self.zoom))
        self.setPixmap(frame.scaled(target, target, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def mousePressEvent(self, event): self.drag_origin = event.pos()
    def mouseMoveEvent(self, event):
        if self.drag_origin is not None:
            delta = event.pos() - self.drag_origin
            if self.renderer and (abs(delta.x()) >= 3 or abs(delta.y()) >= 3):
                self.yaw = (self.yaw + delta.x() * .7) % 360
                self.pitch = max(-70, min(70, self.pitch + delta.y() * .5))
                self.drag_origin = event.pos(); self.redraw()
            elif not self.renderer and abs(delta.x()) >= 18:
                self.frame = (self.frame + (1 if delta.x() > 0 else -1)) % 8
                self.drag_origin = event.pos(); self.redraw()
    def mouseReleaseEvent(self, event): self.drag_origin = None
    def wheelEvent(self, event):
        self.zoom = max(.5, min(2.5, self.zoom + (.12 if event.angleDelta().y() > 0 else -.12))); self.redraw()
    def resizeEvent(self, event): super().resizeEvent(event); self.redraw()


class DetailPage(QWidget):
    back_requested = pyqtSignal()

    def __init__(self, rules, csf, icon_loader, model_loader=None, audio_library=None, parent=None):
        super().__init__(parent)
        self.rules, self.csf = rules, csf
        self.icon_loader, self.model_loader, self.audio_library = icon_loader, model_loader, audio_library
        self.player = QMediaPlayer(self) if QMediaPlayer else None
        self.audio_buffer = None
        root = QVBoxLayout(self)
        top = QHBoxLayout(); back = QPushButton('← 返回科技树'); back.clicked.connect(self.back_requested)
        top.addWidget(back); top.addStretch(); root.addLayout(top)
        self.title = QLabel(); self.title.setStyleSheet('color:#ffd45a;font-size:22px;font-weight:bold;')
        root.addWidget(self.title)
        self.body = QBoxLayout(QBoxLayout.LeftToRight); self.preview = SequenceViewer()
        self.preview.setMinimumSize(300, 300); self.preview.setStyleSheet('background:rgba(0,0,0,150);border:1px solid #56616d;')
        self.body.addWidget(self.preview, 2)
        self.attributes = QLabel(); self.attributes.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.attributes.setAlignment(Qt.AlignTop); self.attributes.setWordWrap(True)
        self.attributes.setStyleSheet('color:#e9edf0;font-size:13px;padding:10px;')
        self.body.addWidget(self.attributes, 3); root.addLayout(self.body, 1)
        self.voice_row = QGridLayout(); root.addLayout(self.voice_row)

    def show_unit(self, uid):
        info = self.rules.get(uid.lower(), self.rules.get(uid, {})); name = display_name(uid, info, self.csf)
        self.title.setText(f'{name}  [{uid}]')
        model, animated = self.model_loader(uid) if self.model_loader else (None, False)
        if callable(model):
            self.preview.set_renderer(model)
        elif model:
            self.preview.set_sheet(model, animated)
        else:
            pix = self.icon_loader(uid) if self.icon_loader else None
            self.preview.timer.stop(); self.preview.sheet = None
            self.preview.setPixmap(pix.scaled(220, 220, Qt.KeepAspectRatio, Qt.SmoothTransformation)) if pix else self.preview.setText('暂无模型预览')
        labels = [('生命值', 'strength'), ('价格', 'cost'), ('装甲', 'armor'), ('速度', 'speed'),
                  ('主武器', 'primary'), ('副武器', 'secondary'), ('前置科技', 'prerequisite'),
                  ('科技等级', 'techlevel'), ('建造时间倍率', 'buildtimemultiplier')]
        self.attributes.setText('\n\n'.join(f'<b>{label}</b>　{info.get(key, "-")}' for label, key in labels))
        while self.voice_row.count():
            item = self.voice_row.takeAt(0); item.widget() and item.widget().deleteLater()
        voices = []
        for field in ('voiceselect', 'voicemove', 'voiceattack', 'voicefeedback', 'diesound', 'createsound'):
            for value in _tokens(info.get(field, '')):
                sound_set = self.rules.get(value, {})
                samples = list(sound_set.values()) if isinstance(sound_set, dict) else [value]
                for sample in samples:
                    voices.extend(_tokens(sample))
        for index, sound in enumerate(list(dict.fromkeys(voices))[:16]):
            button = QPushButton(sound); button.clicked.connect(lambda _, s=sound: self.play_sound(s))
            self.voice_row.addWidget(button, index // 4, index % 4)

    def play_sound(self, name):
        if not self.audio_library or not self.player:
            return
        try:
            data = self.audio_library.wav_bytes(name)
            self.audio_buffer = QBuffer(self); self.audio_buffer.setData(QByteArray(data)); self.audio_buffer.open(QIODevice.ReadOnly)
            self.player.setMedia(QMediaContent(), self.audio_buffer); self.player.play()
        except Exception:
            pass

    def resizeEvent(self, event):
        self.body.setDirection(QBoxLayout.TopToBottom if event.size().width() < 760 else QBoxLayout.LeftToRight)
        super().resizeEvent(event)


class TechTreeWindow(QMainWindow):
    def __init__(self, rules, csf, icons=None, flags=None, icon_loader=None,
                 model_loader=None, audio_library=None):
        super().__init__()
        self.rules, self.csf, self.icons, self.flags = rules, csf, icons, flags
        self.icon_loader = icon_loader
        self.setWindowTitle('国家科技树')
        self.resize(1180, 760)
        self.backdrop = Backdrop(parent=self)
        self.setCentralWidget(self.backdrop)
        root = QVBoxLayout(self.backdrop)
        root.setContentsMargins(18, 14, 18, 18)
        self.pages = QStackedWidget(); root.addWidget(self.pages)
        self.tree_page = QWidget(); tree_root = QVBoxLayout(self.tree_page)
        top = QHBoxLayout()
        title = QLabel('国家科技树')
        title.setStyleSheet('color:#f4f6f8; font-size:20px; font-weight:bold;')
        top.addWidget(title)
        top.addStretch()
        self.country = QComboBox()
        self.country.setMinimumWidth(190)
        self.country.setStyleSheet('QComboBox { color:#fff; background:#252b32; padding:6px; }')
        countries = [str(v) for _, v in sorted(rules.get('countries', {}).items())]
        countries = [c for c in countries if c.lower() not in ('neutral', 'special')]
        for cid in countries or ['allied']:
            info = rules.get(cid.lower(), {})
            self.country.addItem(display_name(cid, info, csf), cid)
        self.country.currentTextChanged.connect(self.render)
        top.addWidget(self.country)
        tree_root.addLayout(top)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.canvas = QWidget(); self.grid = QGridLayout(self.canvas); self.grid.setSpacing(8)
        self.scroll.setWidget(self.canvas); tree_root.addWidget(self.scroll)
        self.detail = DetailPage(rules, csf, icon_loader, model_loader, audio_library)
        self.detail.back_requested.connect(lambda: self.pages.setCurrentWidget(self.tree_page))
        self.pages.addWidget(self.tree_page); self.pages.addWidget(self.detail)
        self.render(self.country.currentText())

    def render(self, country):
        country = self.country.currentData() or country
        while self.grid.count():
            item = self.grid.takeAt(0); item.widget() and item.widget().deleteLater()
        flag = Path(self.flags or '') / f'{self.country.currentText()}_large.png'
        self.backdrop.flag_path = str(flag) if flag.exists() else None; self.backdrop.update()
        for col, (label, _) in enumerate(COLS, 1):
            h = QLabel(label); h.setAlignment(Qt.AlignCenter); h.setStyleSheet('color:#ffd45a; font-weight:bold; font-size:14px;')
            self.grid.addWidget(h, 0, col)
        tree = build_tree(self.rules, country, self.csf)
        for row, level in enumerate(LEVELS, 1):
            lab = QLabel(level); lab.setAlignment(Qt.AlignCenter); lab.setStyleSheet('color:#9ba8b5; font-weight:bold;')
            self.grid.addWidget(lab, row, 0, Qt.AlignTop)
            for col in range(5):
                panel = QWidget(); layout = QVBoxLayout(panel); layout.setContentsMargins(2, 2, 2, 2); layout.setSpacing(5)
                for uid, name, _ in tree[level][col]:
                    node = TechNode(uid, name, self.icons, icon_loader=self.icon_loader)
                    node.clicked.connect(self.open_detail); layout.addWidget(node)
                layout.addStretch(); self.grid.addWidget(panel, row, col + 1, Qt.AlignTop)

    def open_detail(self, uid):
        self.detail.show_unit(uid)
        self.pages.setCurrentWidget(self.detail)
        self.detail.body.setDirection(
            QBoxLayout.TopToBottom if self.pages.width() < 760 else QBoxLayout.LeftToRight)

    def apply_visual_metrics(self, metrics):
        """Embedding hook used by the launcher's shared visual metrics."""
        self._theme_metrics = metrics
        font = self.font(); font.setPointSizeF(metrics.scaled_font(10)); self.setFont(font)
        self.country.setMinimumWidth(metrics.scaled_size(190))
        self.country.setMinimumHeight(metrics.scaled_size(34))
        self.grid.setHorizontalSpacing(metrics.scaled_spacing(8))
        self.grid.setVerticalSpacing(metrics.scaled_spacing(8))

    def relayout_for_size(self, size):
        """Embedding hook: layout changes, dimensions never get recursively scaled."""
        self.detail.body.setDirection(
            QBoxLayout.TopToBottom if size.width() < 760 else QBoxLayout.LeftToRight)

    def resizeEvent(self, event):
        self.relayout_for_size(event.size())
        super().resizeEvent(event)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.', help='游戏根目录，默认当前目录')
    ap.add_argument('--rules'); ap.add_argument('--csf')
    ap.add_argument('--icons'); ap.add_argument('--flags')
    args = ap.parse_args()
    app = QApplication(sys.argv)
    root = Path(args.root)
    icon_loader = None
    model_loader = None
    if args.rules:
        rules, csf = parse_ini(Path(args.rules).read_bytes()), load_csf(args.csf)
    else:
        (rules, csf, art, mix95, cameo, cameomd, lang, sequence,
         unittem_pal, voxels_vpl) = load_game_resources(root)
        from launcher_lib.core.helpers import get_shp_image, get_shp_sequence_image, get_vxl_sequence_image
        def icon_loader(uid):
            info = rules.get(uid, rules.get(uid.lower(), {})); key = info.get('image', uid)
            cameo = art.get(key, {}).get('cameo') or art.get(uid, {}).get('cameo')
            if not cameo: return None
            arr = get_shp_image(mix95, cameo, globals().get('_cameo_mix'), globals().get('_cameomd_mix'))
            if arr is None: return None
            h, w = arr.shape[:2]
            return QPixmap.fromImage(QImage(arr.data, w, h, arr.strides[0], QImage.Format_RGB888).copy())
        globals()['_cameo_mix'], globals()['_cameomd_mix'] = cameo, cameomd
        def model_loader(uid):
            uid_key = uid.lower(); kind = next((kind for kind in ('infantrytypes', 'vehicletypes')
                                                if uid_key in {str(v).lower() for v in rules.get(kind, {}).values()}), '')
            if kind == 'infantrytypes':
                arr = get_shp_sequence_image(uid_key, sequence, art, rules, pal_data=unittem_pal)
            elif kind == 'vehicletypes':
                image_name = rules.get(uid_key, {}).get('image', uid_key)
                def find(method, filename):
                    for reader in sequence:
                        if reader:
                            value = getattr(reader, method)(filename)
                            if value is not None: return value
                    return None
                body = find('findvxl', image_name + '.vxl')
                body_hva = find('findhva', image_name + '.hva')
                if body is None: return None, False
                extras = []
                for suffix in ('tur', 'barl'):
                    part = find('findvxl', image_name + suffix + '.vxl')
                    if part is not None:
                        extras.append((part, find('findhva', image_name + suffix + '.hva')))
                from launcher_lib.utils.basereader import MixReader
                def render_model(yaw, pitch):
                    image = MixReader.render_vxl(
                        body, canvas_size=320, rotation_deg=yaw, elevation=pitch,
                        hva_result=body_hva, extra_vxls=extras,
                        external_palette=unittem_pal, external_vpl=voxels_vpl)
                    if image is None: return None
                    rgba = image.convert('RGBA'); raw = rgba.tobytes()
                    return QPixmap.fromImage(QImage(raw, rgba.width, rgba.height,
                                                   rgba.width * 4, QImage.Format_RGBA8888).copy())
                return render_model, False
            else:
                return None, False
            if arr is None: return None, kind == 'infantrytypes'
            h, w = arr.shape[:2]
            fmt = QImage.Format_RGBA8888 if arr.ndim == 3 and arr.shape[2] == 4 else QImage.Format_RGB888
            return QPixmap.fromImage(QImage(arr.data, w, h, arr.strides[0], fmt).copy()), kind == 'infantrytypes'
        try:
            from launcher_lib.utils.mix_resources import MixAudioLibrary
            audio_library = MixAudioLibrary(lang)
        except Exception:
            audio_library = None
    if args.rules:
        audio_library = None
    flags = args.flags or str(root / 'image' / 'flag')
    win = TechTreeWindow(rules, csf, args.icons, flags, icon_loader, model_loader, audio_library)
    from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale
    screen = app.primaryScreen()
    if screen:
        win.apply_visual_metrics(ThemeMetrics.from_scale(VisualScale.from_screen(screen)))
    win.show(); return app.exec_()


if __name__ == '__main__':
    raise SystemExit(main())
