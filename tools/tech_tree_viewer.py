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

from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPixmap, QBrush, QImage
from PyQt5.QtWidgets import (
    QApplication, QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel,
    QMainWindow, QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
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
    return rules, csf, art, mix, lang
    try:
        raw = parse_csf(Path(path).read_bytes())
        return {k.lower(): v.get('text', '') for k, v in raw.items()}
    except Exception:
        return {}


def display_name(uid, info, csf):
    key = str(info.get('uiname', '')).split(':')[-1].strip().lower()
    return csf.get('name:' + key) or csf.get(key) or uid


def build_tree(rules, country, csf):
    """Build a conservative, data-driven tree from common YR rules fields."""
    result = {level: [[] for _ in range(5)] for level in LEVELS}
    country_info = rules.get(country.lower(), {})
    owned = set(_tokens(country_info.get('units', '')) + _tokens(country_info.get('buildings', '')))
    sides = rules.get('countries', {})
    if not owned and country.lower() in sides:
        owned = set(_tokens(sides[country.lower()].get('units', '')) +
                    _tokens(sides[country.lower()].get('buildings', '')))
    for section, entries in rules.items():
        if section not in ('buildingtypes', 'infantrytypes', 'vehicletypes', 'aircrafttypes'):
            continue
        for uid in entries.values():
            info = rules.get(str(uid).lower(), rules.get(uid, {}))
            if not isinstance(info, dict) or info.get('techlevel') == '-1':
                continue
            uid = str(uid)
            if owned and uid.lower() not in owned and section != 'buildingtypes':
                # Countries often inherit unit lists through side definitions;
                # prerequisite ownership remains a useful fallback.
                if not any(x in owned for x in _tokens(info.get('prerequisite', ''))):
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


class TechTreeWindow(QMainWindow):
    def __init__(self, rules, csf, icons=None, flags=None, icon_loader=None):
        super().__init__()
        self.rules, self.csf, self.icons, self.flags = rules, csf, icons, flags
        self.icon_loader = icon_loader
        self.setWindowTitle('国家科技树')
        self.resize(1180, 760)
        self.backdrop = Backdrop(parent=self)
        self.setCentralWidget(self.backdrop)
        root = QVBoxLayout(self.backdrop)
        root.setContentsMargins(18, 14, 18, 18)
        top = QHBoxLayout()
        title = QLabel('国家科技树')
        title.setStyleSheet('color:#f4f6f8; font-size:20px; font-weight:bold;')
        top.addWidget(title)
        top.addStretch()
        self.country = QComboBox()
        self.country.setMinimumWidth(190)
        self.country.setStyleSheet('QComboBox { color:#fff; background:#252b32; padding:6px; }')
        countries = sorted(k for k in rules.get('countries', {}) if k not in ('neutral', 'special'))
        self.country.addItems(countries or ['allied'])
        self.country.currentTextChanged.connect(self.render)
        top.addWidget(self.country)
        root.addLayout(top)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.canvas = QWidget(); self.grid = QGridLayout(self.canvas); self.grid.setSpacing(8)
        self.scroll.setWidget(self.canvas); root.addWidget(self.scroll)
        self.render(self.country.currentText())

    def render(self, country):
        while self.grid.count():
            item = self.grid.takeAt(0); item.widget() and item.widget().deleteLater()
        flag = Path(self.flags or '') / f'{country}.png'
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
                for uid, name, _ in tree[level][col]: layout.addWidget(TechNode(uid, name, self.icons, icon_loader=self.icon_loader))
                layout.addStretch(); self.grid.addWidget(panel, row, col + 1, Qt.AlignTop)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.', help='游戏根目录，默认当前目录')
    ap.add_argument('--rules'); ap.add_argument('--csf')
    ap.add_argument('--icons'); ap.add_argument('--flags')
    args = ap.parse_args()
    app = QApplication(sys.argv)
    root = Path(args.root)
    icon_loader = None
    if args.rules:
        rules, csf = parse_ini(Path(args.rules).read_bytes()), load_csf(args.csf)
    else:
        rules, csf, art, mix, lang = load_game_resources(root)
        from launcher_lib.core.helpers import get_shp_image
        def icon_loader(uid):
            info = rules.get(uid, rules.get(uid.lower(), {})); key = info.get('image', uid)
            cameo = art.get(key, {}).get('cameo') or art.get(uid, {}).get('cameo')
            if not cameo: return None
            arr = get_shp_image(mix, cameo, None, lang)
            if arr is None: return None
            h, w = arr.shape[:2]
            return QPixmap.fromImage(QImage(arr.data, w, h, arr.strides[0], QImage.Format_RGB888).copy())
    flags = args.flags or str(root / 'image' / 'flag')
    win = TechTreeWindow(rules, csf, args.icons, flags, icon_loader)
    win.show(); return app.exec_()


if __name__ == '__main__':
    raise SystemExit(main())
