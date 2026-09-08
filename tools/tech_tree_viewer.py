#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Standalone rulesmd.ini technology-tree viewer.

Usage:
  python tools/tech_tree_viewer.py --rules path/rulesmd.ini --csf path/lang.csf \
      --icons path/to/png-icons --flags path/to/flags

The country model follows normal construction/deployment prerequisites without
captured enemy technology. Detail cards and model rendering reuse WAW Database.
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path
from types import SimpleNamespace

from PyQt5.QtCore import Qt, QSize, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPixmap, QBrush
from PyQt5.QtWidgets import (
    QApplication, QBoxLayout, QComboBox, QGridLayout, QHBoxLayout, QLabel,
    QMainWindow, QPushButton, QScrollArea, QSizePolicy, QStackedWidget,
    QVBoxLayout, QWidget, QLineEdit, QToolButton,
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


def _tokens(value):
    return [x.strip().lower() for x in re.split(r'[, ]+', value or '') if x.strip()]


def load_csf(path):
    if not path:
        return {}
    return parse_csf(Path(path).read_bytes())


def load_game_resources(root):
    """Load the same MIX resources used by the launcher, from game root."""
    from launcher_lib.utils.basereader import MixReader
    root = Path(root)
    mix = MixReader((root / 'expandmd99.mix').read_bytes())
    rules = mix.findini('rulesmd.ini')
    lang = MixReader((root / 'langmd.mix').read_bytes())
    csf = lang.findcsf('ra2md.csf')
    # Keep readers alive for the database's cached icon and model loaders.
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
            entry = cache.hash_map.get(cache.filename_to_key('cameo.pal'))
            if entry is None or entry.size != 768:
                raise ValueError('cache.mix: cameo.pal missing or invalid')
            from launcher_lib.core.helpers import set_context
            set_context(cameo_pal=[(v & 63) << 2 for v in
                        cache.data[entry.offset:entry.offset + entry.size]])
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
    if unittem_pal is None:
        raise ValueError('ra2.mix/cache.mix palettes are required to render game assets')
    return rules, csf, art, mix95, cameo, cameomd, lang, sequence, unittem_pal, voxels_vpl


def display_name(uid, info, csf):
    key = str(info.get('uiname', '')).split(':')[-1].strip().lower()
    value = csf.get('name:' + key) or csf.get(key)
    if isinstance(value, dict):
        value = value.get('text')
    return (value or uid).splitlines()[0]


def build_tree(rules, country, csf):
    from launcher_lib.ui.tech_tree_model import country_tree
    from launcher_lib.ui.waw_database import WAWDatabaseWindow, UnitAttributeCard
    result = {level: [[] for _ in COLS] for level in LEVELS}
    context = SimpleNamespace(rulesmd_value=dict(rules, general=rules.get('general', {})))
    tiers = WAWDatabaseWindow._build_tech_level_map(context)
    for uid, kind, info in country_tree(rules, country):
        tier = UnitAttributeCard._compute_unit_tech_level(uid, info, rules, tiers) or 'T1'
        if tier not in result:
            continue
        if kind == 'buildingtypes':
            col = 1 if info.get('buildcat') == 'combat' or info.get('isbasedefense') in ('yes', 'true', '1') else 0
        elif info.get('naval') in ('yes', 'true', '1'):
            col = 4
        else:
            col = 2 if kind == 'infantrytypes' else 3
        result[tier][col].append((uid, display_name(uid, info, csf), info))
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
            p.setOpacity(0.16)
            p.drawPixmap(self.rect(), flag)
            p.setOpacity(1.0)
        super().paintEvent(event)


class DatabaseDetailPage(QWidget):
    back_requested = pyqtSignal()
    unit_requested = pyqtSignal(str)

    def __init__(self, rules, csf, icon_loader, database_context=None):
        super().__init__()
        from launcher_lib.ui.waw_database import UnitAttributeCard, STYLESHEET, WAWDatabaseWindow
        self.rules, self.csf, self.icon_loader = rules, csf, icon_loader
        self.context = database_context
        self.setObjectName('WAWDatabase')
        self.setStyleSheet(STYLESHEET)
        self.tiers = WAWDatabaseWindow._build_tech_level_map(
            SimpleNamespace(rulesmd_value=dict(rules, general=rules.get('general', {}))))
        self.country_map = {cid: display_name(cid, rules.get(cid, {}), csf)
                            for cid in rules.get('countries', {}).values()}
        root = QVBoxLayout(self)
        back = QPushButton('返回科技树')
        back.setIcon(self.style().standardIcon(self.style().SP_ArrowBack))
        back.clicked.connect(self.back_requested)
        root.addWidget(back, alignment=Qt.AlignLeft)
        self.prerequisites = QLabel()
        self.prerequisites.setWordWrap(True)
        self.prerequisites.linkActivated.connect(self.unit_requested)
        root.addWidget(self.prerequisites)
        self.body = QBoxLayout(QBoxLayout.LeftToRight)
        root.addLayout(self.body)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.card = UnitAttributeCard()
        from launcher_lib.ui.tech_tree_media import UnitMediaPanel
        self.media = UnitMediaPanel()
        self.card.main_layout.insertWidget(1, self.media)
        self.scroll.setWidget(self.card)
        self.body.addWidget(self.scroll)

    def show_unit(self, uid):
        from launcher_lib.ui.waw_database import WAWDatabaseWindow
        info = self.rules[uid]
        kind = next((kind for kind in ('buildingtypes', 'infantrytypes', 'vehicletypes', 'aircrafttypes')
                     if uid in self.rules.get(kind, {}).values()), '')
        self.media.set_unit(uid, self.context)
        self.card.display_unit(uid, display_name(uid, info, self.csf), kind, info,
            self.rules, self.context.artmd_value if self.context else {}, self.csf,
            icon_pixmap=self.icon_loader(uid) if self.icon_loader else None,
            model_pixmap=None, country_map=self.country_map, tech_level_map=self.tiers)
        names = []
        for prerequisite in _tokens(info.get('prerequisite')):
            options = _tokens(self.rules.get('general', {}).get('prerequisite' + prerequisite))
            options = options or [prerequisite]
            names.append(' / '.join(
                '<a href="%s" style="color:#efba70">%s</a>' %
                (html.escape(p, quote=True), html.escape(display_name(p, self.rules[p], self.csf)))
                if p in self.rules else html.escape(p) for p in options))
        self.prerequisites.setText('建造前置：' + ('、'.join(names) or '无'))
        QTimer.singleShot(0, lambda: self.card.reflow_for_width(self.scroll.viewport().width()))
        self.scroll.verticalScrollBar().setValue(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.card.reflow_for_width(self.scroll.viewport().width())


class TechTreeWindow(QMainWindow):
    def __init__(self, rules, csf, icons=None, flags=None, icon_loader=None,
                 database_context=None):
        super().__init__()
        self.rules, self.csf, self.icons, self.flags = rules, csf, icons, flags
        self.icon_loader = icon_loader
        self.setWindowTitle('国家科技树')
        self.setStyleSheet('''
            QScrollArea, QScrollArea > QWidget > QWidget { background: #202326; border: 0; }
            QLabel { color: #edf0f2; }
            QLineEdit { background: #30353a; color: #edf0f2; padding: 7px; border: 1px solid #626870; }
            QToolButton { background: #30353a; color: #edf0f2; border: 1px solid #535a63; border-radius: 5px; padding: 5px; }
            QToolButton:hover { background: #414951; border-color: #d8b65b; }
            QToolButton:pressed { background: #535a63; }
        ''')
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
        countries = [str(v) for v in rules.get('countries', {}).values()]
        countries = [c for c in countries if c.lower() not in ('neutral', 'special')]
        for cid in countries or ['allied']:
            info = rules.get(cid.lower(), {})
            self.country.addItem(display_name(cid, info, csf), cid)
        self.country.currentTextChanged.connect(self.render)
        top.addWidget(self.country)
        self.search = QLineEdit()
        self.search.setPlaceholderText('搜索单位名称或 ID')
        self.search.textChanged.connect(lambda: self.render(self.country.currentData()))
        top.addWidget(self.search)
        self.unit_count = QLabel()
        top.addWidget(self.unit_count)
        tree_root.addLayout(top)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.canvas = QWidget(); self.grid = QGridLayout(self.canvas); self.grid.setSpacing(8)
        self.scroll.setWidget(self.canvas); tree_root.addWidget(self.scroll)
        self.detail = DatabaseDetailPage(rules, csf, icon_loader, database_context)
        self.detail.back_requested.connect(lambda: self.pages.setCurrentWidget(self.tree_page))
        self.detail.unit_requested.connect(self.open_detail)
        self.pages.addWidget(self.tree_page); self.pages.addWidget(self.detail)
        self.render(self.country.currentText())

    def render(self, country):
        country = self.country.currentData() or country
        if hasattr(self, 'tree_page'):
            self.pages.setCurrentWidget(self.tree_page)
        while self.grid.count():
            item = self.grid.takeAt(0); item.widget() and item.widget().deleteLater()
        flag = Path(self.flags or '') / f'{self.country.currentText()}_large.png'
        self.backdrop.flag_path = str(flag) if flag.exists() else None; self.backdrop.update()
        for col, (label, _) in enumerate(COLS, 1):
            h = QLabel(label); h.setAlignment(Qt.AlignCenter); h.setStyleSheet('color:#ffd45a; font-weight:bold; font-size:14px;')
            self.grid.addWidget(h, 0, col)
        tree = build_tree(self.rules, country, self.csf)
        count = 0
        query = self.search.text().strip().casefold()
        for row, level in enumerate(LEVELS, 1):
            lab = QLabel(level); lab.setAlignment(Qt.AlignCenter); lab.setStyleSheet('color:#9ba8b5; font-weight:bold;')
            self.grid.addWidget(lab, row, 0, Qt.AlignTop)
            for col in range(5):
                panel = QWidget(); layout = QVBoxLayout(panel); layout.setContentsMargins(2, 2, 2, 2); layout.setSpacing(5)
                for uid, name, _ in tree[level][col]:
                    if query and query not in (uid + ' ' + name).casefold():
                        continue
                    node = QToolButton()
                    node.setText(name)
                    node.setToolTip('%s [%s]' % (name, uid))
                    node.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
                    node.setMinimumSize(150, 86)
                    node.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
                    node.setIconSize(QSize(60, 48))
                    pix = self.icon_loader(uid) if self.icon_loader else None
                    if self.icons:
                        for suffix in ('.png', '.jpg', '.webp'):
                            path = Path(self.icons) / (uid + suffix)
                            if path.exists():
                                pix = QPixmap(str(path))
                                break
                    if pix is not None and not pix.isNull():
                        node.setIcon(QIcon(pix))
                    node.clicked.connect(lambda checked=False, unit=uid: self.open_detail(unit))
                    layout.addWidget(node)
                    count += 1
                layout.addStretch(); self.grid.addWidget(panel, row, col + 1, Qt.AlignTop)
        self.unit_count.setText('%d 个单位 / 建筑' % count)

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
        self.detail.card.apply_visual_metrics(metrics)

    def relayout_for_size(self, size):
        """Embedding hook: layout changes, dimensions never get recursively scaled."""
        self.detail.body.setDirection(
            QBoxLayout.TopToBottom if size.width() < 760 else QBoxLayout.LeftToRight)

    def resizeEvent(self, event):
        self.relayout_for_size(event.size())
        super().resizeEvent(event)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=str(Path(__file__).resolve().parents[1]), help='游戏根目录')
    ap.add_argument('--rules'); ap.add_argument('--csf')
    ap.add_argument('--icons'); ap.add_argument('--flags')
    args = ap.parse_args()
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    root = Path(args.root)
    icon_loader = None
    database_context = None
    if args.rules:
        rules, csf = parse_ini(Path(args.rules).read_bytes()), load_csf(args.csf)
    else:
        (rules, csf, art, mix95, cameo, cameomd, lang, sequence,
         unittem_pal, voxels_vpl) = load_game_resources(root)
    if not args.rules:
        from launcher_lib.ui.waw_database import WAWDatabaseWindow
        from launcher_lib.utils.basereader import MixReader
        from launcher_lib.utils.mix_resources import MixAudioLibrary
        sound_rules = MixReader((root / 'expandmd99.mix').read_bytes()).findini('soundmd.ini')
        database_context = SimpleNamespace(rulesmd_value=rules, csf_value=csf,
            artmd_value=art, mix95=mix95, mix_cameo=cameo, mix_cameomd=cameomd,
            mix_sequence_list=[reader for reader in sequence if reader],
            unittem_pal=unittem_pal, voxels_vpl=voxels_vpl,
            _icon_cache={}, _model_cache={}, sound_rules=sound_rules,
            audio_library=MixAudioLibrary(lang))
        icon_loader = lambda uid: WAWDatabaseWindow._get_unit_icon(database_context, uid)
    flags = args.flags or str(root / 'image' / 'flag')
    win = TechTreeWindow(rules, csf, args.icons, flags, icon_loader,
                         database_context=database_context)
    from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale
    screen = app.primaryScreen()
    if screen:
        win.apply_visual_metrics(ThemeMetrics.from_scale(VisualScale.from_screen(screen)))
    win.show(); return app.exec_()


if __name__ == '__main__':
    raise SystemExit(main())
