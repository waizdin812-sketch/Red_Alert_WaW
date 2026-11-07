#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WAW launcher technology-tree database page.

The launcher imports :class:`TechTreeWindow` from this module. The thin tool
entry point can also run it independently for UI debugging:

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

from PyQt5.QtCore import Qt, QSize, QTimer, QPoint, pyqtSignal
from PyQt5.QtGui import QColor, QIcon, QImage, QLinearGradient, QPainter, QPixmap, QBrush
from PyQt5.QtWidgets import (
    QApplication, QBoxLayout, QComboBox, QGridLayout, QHBoxLayout, QLabel,
    QFrame, QMainWindow, QPushButton, QScrollArea, QSizePolicy, QStackedWidget,
    QVBoxLayout, QWidget, QToolButton, QLineEdit,
)

try:
    from launcher_lib.utils.formats.ini import parse_ini
    from launcher_lib.utils.formats.csf import parse_csf
except ImportError:  # running from another working directory
    ROOT = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(ROOT))
    from launcher_lib.utils.formats.ini import parse_ini
    from launcher_lib.utils.formats.csf import parse_csf

SETTINGS_COMBO_STYLE = '''
QComboBox { border: 2px solid #f3f3f3; padding: 1px 2px; background-color: rgb(237,242,255); color: rgb(0,200,0); border-radius: 9px; min-height: 30px; font: 12pt "微软雅黑"; padding-left: 8px; }
QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: top right; width: 34px; border-radius: 10px; border-left: 1px solid darkgray; border-top-right-radius: 3px; border-bottom-right-radius: 3px; }
QComboBox::down-arrow { image: none; width: 0px; height: 0px; }
QComboBox QAbstractItemView { border: 2px solid #f3f3f3; background-color: rgba(237,242,255,1); border-radius: 10px; padding: 1px 2px; }
QComboBox QAbstractItemView::item { border-radius: 10px; height: 26px; background-color: rgb(237,242,255); }
QComboBox QAbstractItemView::item:hover { color: #FFFFF0; background-color: rgb(98,0,255); }
QComboBox QAbstractItemView::item:selected { color: #FFFFF0; background-color: rgb(0,85,200); }
'''

SETTINGS_SEARCH_STYLE = '''
QLineEdit#SearchInput { border: 2px solid #f3f3f3; padding: 1px 8px; background-color: rgb(237,242,255); color: rgb(0,200,0); border-radius: 9px; min-height: 30px; font: 12pt "微软雅黑"; }
QLineEdit#SearchInput:focus { border: 2px solid #f3f3f3; }
'''


COLS = (('建筑', 'buildingtypes'), ('防御塔', 'defense'),
        ('步兵', 'infantrytypes'), ('载具/战机', 'mobile'), ('海军', 'naval'))
LEVELS = ('T1', 'T1.5', 'T2', 'T2.5', 'T3', 'T3.5', 'T4', 'T5', 'T6')
TIER_SEPARATOR_BEFORE = frozenset(LEVELS[1:])
NODE_MIN_W = 150
NODE_SPACING = 5
LABEL_COL_W = 60
NODE_ICON_W = 64
NODE_ICON_H = 48
NODE_TILE_SCALE = 1.05

# 与 WAW 数据库页同主题的补充样式：覆盖 STYLESHEET 未覆盖的
# QToolButton（科技树节点）、QComboBox（国家选择）。
# 搜索框改用数据库的 UnitSearchPanel，样式由 STYLESHEET 的 #SearchInput 提供。
TREE_STYLESHEET = """
""" + SETTINGS_COMBO_STYLE + """
QToolButton {
    font: 11pt "Microsoft YaHei";
    color: #e8e0d8;
    border-radius: 0px;
    padding: 0px;
}
QToolButton[faction="allied"] {
    background-color: #1952A0;
    border: none;
}
QToolButton[faction="allied"]:hover {
    background-color: #2878E1;
    border-color: #2878E1;
}
QToolButton[faction="soviet"] {
    background-color: #961C1C;
    border: none;
}
QToolButton[faction="soviet"]:hover {
    background-color: #DC2A2A;
    border-color: #DC2A2A;
}
QToolButton[faction="yuri"] {
    background-color: #692A91;
    border: none;
}
QToolButton[faction="yuri"]:hover {
    background-color: #9B41CD;
    border-color: #9B41CD;
}
QToolButton:pressed {
    border: none;
}
"""


class TechTreeComboBox(QComboBox):
    """ComboBox with an arrow that is independent of QSS triangle support."""

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor('#1764a8'))
        center_x = self.width() - 17
        center_y = self.height() // 2
        painter.drawPolygon(
            QPoint(center_x - 6, center_y - 3),
            QPoint(center_x + 6, center_y - 3),
            QPoint(center_x, center_y + 4),
        )


def _tokens(value):
    return [x.strip().lower() for x in re.split(r'[, ]+', value or '') if x.strip()]


def country_faction(rules, country):
    """Return the visual faction for a country from the rules [Sides] map."""
    country = str(country or '').lower()
    if country == 'neutral':
        return 'soviet'
    aliases = {
        'gdi': 'allied', 'allied': 'allied', 'allies': 'allied',
        'nod': 'soviet', 'soviet': 'soviet',
        'thirdside': 'yuri', 'yuri': 'yuri',
    }
    for side, countries in rules.get('sides', {}).items():
        if country in _tokens(countries):
            return aliases.get(str(side).lower(), 'allied')
    return aliases.get(country, 'allied')


def tech_levels_for_country(rules, country):
    """Return the database's shared map for the selected country's tree."""
    from launcher_lib.ui.waw_database import WAWDatabaseWindow
    context = SimpleNamespace(rulesmd_value=dict(rules, general=rules.get('general', {})))
    levels = WAWDatabaseWindow._build_tech_level_map(context)
    return levels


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
    unittem_pal = None; voxels_vpl = None; conquer = None
    if (root / 'ra2.mix').exists():
        ra2 = MixReader((root / 'ra2.mix').read_bytes())
        local = ra2.findmix('local.mix'); cache = ra2.findmix('cache.mix')
        conquer = ra2.findmix('conquer.mix')
        sequence.append(local)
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
        sequence.extend([ra2md.findmix('localmd.mix'), conquer, ra2md.findmix('conqmd.mix')])
    if unittem_pal is None:
        raise ValueError('ra2.mix/cache.mix palettes are required to render game assets')
    return rules, csf, art, mix95, cameo, cameomd, lang, sequence, unittem_pal, voxels_vpl


def display_name(uid, info, csf):
    key = str(info.get('uiname', '')).split(':')[-1].strip().lower()
    value = csf.get('name:' + key) or csf.get(key)
    if isinstance(value, dict):
        value = value.get('text')
    return (value or uid).splitlines()[0]


def flag_directory(game_root=None):
    """External game assets first; bundled assets also work in frozen builds."""
    candidates = []
    if game_root:
        candidates.append(Path(game_root) / 'image' / 'flag')
    if getattr(sys, 'frozen', False):
        candidates.append(Path(sys.executable).resolve().parent / 'image' / 'flag')
    candidates.append(Path(__file__).resolve().parents[2] / 'image' / 'flag')
    return next((path for path in candidates if path.is_dir()), candidates[-1])


def _buildable_prerequisite_options(options, rules, csf):
    """Deduplicate same-label prerequisite buildings, preferring real entries."""
    grouped = {}
    for option in options:
        info = rules.get(option, {})
        label = display_name(option, info, csf).strip().casefold()
        try:
            buildable = int(info.get('techlevel', '-1')) >= 0
        except (TypeError, ValueError):
            buildable = False
        candidate = (buildable, option)
        if label not in grouped or candidate[0] > grouped[label][0]:
            grouped[label] = candidate
    return [candidate[1] for candidate in grouped.values()]


def _prerequisites_for_country(rules, country, options):
    """Keep only prerequisite buildings available to the selected country.

    Generic prerequisites such as ``prerequisiteWEAP`` expand to one war
    factory per sub-faction; showing another faction's building (for example
    the Danube Federation's war factory on an American unit) is misleading.
    This mirrors :func:`launcher_lib.ui.tech_tree_model.country_tree` ownership
    rules so the detail page agrees with the exported country tree.
    """
    if not country or not options:
        return options
    country = str(country).lower()
    sides = {str(side).lower() for side, houses in rules.get('sides', {}).items()
             if country in _tokens(houses)}
    identities = {country} | sides
    kept = []
    for option in options:
        info = rules.get(option, {})
        owners = set(_tokens(info.get('owner')))
        required = set(_tokens(info.get('requiredhouses')))
        forbidden = set(_tokens(info.get('forbiddenhouses')))
        if (bool(owners & identities) and
                (not required or country in required) and
                country not in forbidden):
            kept.append(option)
    return kept or options


def build_tree(rules, country, csf):
    from launcher_lib.ui.tech_tree_model import country_tree
    from launcher_lib.ui.waw_database import UnitAttributeCard
    result = {level: [[] for _ in COLS] for level in LEVELS}
    tiers = tech_levels_for_country(rules, country)
    order = {
        'gapowr': 10, 'napowr': 10, 'yapowr': 10,
        'garefn': 20, 'narefn': 20, 'yarefn': 20,
        'gapile': 30, 'nahand': 30, 'yabrck': 30,
        'gaweap': 40, 'naweap': 40, 'yaweap': 40,
        'gayard': 50, 'nayard': 50, 'yayard': 50,
        'gatech': 10, 'natech': 10, 'yatech': 10,
        'gaspysat': 20, 'gaspysatu': 20, 'naspysat': 20, 'yaspysat': 20,
    }
    def sort_key(entry):
        uid, kind, info = entry
        priority = order.get(uid.lower(), 1000)
        if kind == 'buildingtypes' and priority == 1000:
            if info.get('refinery') in ('yes', 'true', '1'):
                priority = 20
            elif info.get('weaponsfactory') in ('yes', 'true', '1'):
                priority = 40
            elif info.get('factory') == 'infantrytype':
                priority = 30
            elif float(info.get('power', '0')) > 0:
                priority = 10
        return priority, uid.lower()

    entries = country_tree(rules, country)
    for uid, kind, info in sorted(entries, key=sort_key):
        if uid.lower() == 'napu' or not info.get('uiname'):
            continue
        # Use the same resolver as the database detail page for both buildings
        # and units, including direct building tiers and fractional levels.
        tier = UnitAttributeCard._compute_unit_tech_level(uid, info, rules, tiers)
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


def build_unit_index(rules, csf):
    """构建搜索用单位索引 [(uid, 中文名, 类型), ...]，供 UnitSearchPanel 使用。"""
    index = []
    for kind in ('infantrytypes', 'vehicletypes', 'aircrafttypes', 'buildingtypes'):
        for uid in rules.get(kind, {}).values():
            info = rules.get(uid)
            # Disabled definitions remain in release MIX files for assets and
            # scripts; they are not units available in that installed version.
            try:
                enabled = (info is not None and
                           (int(info.get('techlevel', '-1')) >= 0 or
                            uid.lower() in {'yrtrk', 'yc1', 'slav'}))
            except (TypeError, ValueError):
                enabled = False
            if enabled and info.get('uiname'):
                index.append((uid, display_name(uid, info, csf), kind))
    return index


class Backdrop(QWidget):
    def __init__(self, flag_path=None, background_path=None, parent=None):
        super().__init__(parent)
        self.flag_path = flag_path
        self.background_path = background_path
        self._bg = None
        self._bg_loaded = False
        self._loaded_flag_path = None
        self.setAttribute(Qt.WA_StyledBackground, True)

    def _background(self):
        if not self._bg_loaded or self._loaded_flag_path != self.flag_path:
            self._bg_loaded = True
            self._loaded_flag_path = self.flag_path
            path = self.flag_path
            self._bg = QPixmap(str(path)) if path and Path(path).exists() else QPixmap()
            if not self._bg.isNull():
                from PIL import Image, ImageFilter
                # Blur only the cached flag, never the foreground widgets.
                with Image.open(path) as source:
                    flag = source.convert('RGBA')
                    flag = flag.filter(ImageFilter.GaussianBlur(
                        radius=max(flag.size) * 0.008))
                    pixels = flag.tobytes()
                    blurred = QImage(pixels, flag.width, flag.height,
                                     flag.width * 4, QImage.Format_RGBA8888)
                    self._bg = QPixmap.fromImage(blurred)
        return self._bg

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), Qt.black)
        bg = self._background()
        if not bg.isNull():
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            flag = bg.scaled(self.size(), Qt.KeepAspectRatioByExpanding,
                             Qt.SmoothTransformation)
            p.drawPixmap((self.width() - flag.width()) // 2,
                         (self.height() - flag.height()) // 2, flag)
        grad = QLinearGradient(0, 0, self.width(), self.height())
        grad.setColorAt(0.0, QColor(0, 0, 0, 138))
        grad.setColorAt(1.0, QColor(0, 0, 0, 255))
        p.fillRect(self.rect(), QBrush(grad))
        p.end()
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
        self.tiers = tech_levels_for_country(rules, '')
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
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.card = UnitAttributeCard()
        from launcher_lib.ui.tech_tree_media import UnitMediaPanel
        self.media = UnitMediaPanel()
        self.card.main_layout.insertWidget(1, self.media)
        self.scroll.setWidget(self.card)
        self.body.addWidget(self.scroll)

    def show_unit(self, uid, country=None):
        info = self.rules[uid]
        kind = next((kind for kind in ('buildingtypes', 'infantrytypes', 'vehicletypes', 'aircrafttypes')
                     if uid in self.rules.get(kind, {}).values()), '')
        self.media.set_unit(uid, self.context)
        # Both infantry and vehicle direction sheets appear in the media panel.
        if country is not None:
            self.tiers = tech_levels_for_country(self.rules, country)
        self.card.display_unit(uid, display_name(uid, info, self.csf), kind, info,
            self.rules, self.context.artmd_value if self.context else {}, self.csf,
            icon_pixmap=self.icon_loader(uid) if self.icon_loader else None,
            model_pixmap=None, country_map=self.country_map, tech_level_map=self.tiers)
        names = []
        for prerequisite in _tokens(info.get('prerequisite')):
            options = _tokens(self.rules.get('general', {}).get('prerequisite' + prerequisite))
            options = options or [prerequisite]
            options = _prerequisites_for_country(self.rules, country, options)
            options = _buildable_prerequisite_options(options, self.rules, self.csf)
            if not options:
                continue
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
                 database_context=None, background_path=None, ai_rules=None, game_root=None):
        super().__init__()
        from launcher_lib.ui.waw_database import STYLESHEET, UnitSearchPanel
        self.rules, self.csf, self.icons, self.flags = rules, csf, icons, flags
        self.flags = Path(flags) if flags else flag_directory(game_root)
        self.unit_index = build_unit_index(rules, csf)
        self.icon_loader = icon_loader
        self.setWindowTitle('WAW数据库')
        self.setStyleSheet(STYLESHEET + TREE_STYLESHEET)
        self.backdrop = Backdrop(background_path=background_path, parent=self)
        self.setCentralWidget(self.backdrop)
        root = QVBoxLayout(self.backdrop)
        root.setContentsMargins(18, 14, 18, 18)
        self.pages = QStackedWidget()
        self.pages.setObjectName('TechTreePages')
        self.pages.setAutoFillBackground(False)
        self.pages.setStyleSheet('QStackedWidget#TechTreePages { background: transparent; border: none; }')
        root.addWidget(self.pages)
        self.tree_page = QWidget()
        self.tree_page.setAutoFillBackground(False)
        self.tree_page.setAttribute(Qt.WA_StyledBackground, True)
        self.tree_page.setStyleSheet('background: transparent;')
        tree_root = QVBoxLayout(self.tree_page)
        top = QHBoxLayout()
        title = QLabel('WAW数据库')
        title.setObjectName('PageTitle')
        top.addWidget(title)
        top.addStretch()
        self.mode = TechTreeComboBox()
        self.mode.addItems(['国家科技树', 'AI国家触发'])
        self.mode.setStyleSheet(SETTINGS_COMBO_STYLE)
        self.mode.setFixedHeight(34)
        self.mode.setMinimumWidth(0)
        self.mode.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        top.addWidget(self.mode)
        self.country = TechTreeComboBox()
        self.country.setStyleSheet(SETTINGS_COMBO_STYLE)
        self.country.setFixedHeight(34)
        self.country.setMinimumWidth(0)
        self.country.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        countries = [str(v) for v in rules.get('countries', {}).values()]
        countries = [c for c in countries if c.lower() not in ('neutral', 'special')]
        countries.append('Neutral')
        from launcher_lib.core.config import PathConfig
        country_names = {entry['eng'].lower(): name
                         for name, entry in PathConfig().country_mapping.items()}
        for cid in countries or ['allied']:
            info = rules.get(cid.lower(), {})
            label = ('中东地方武装' if cid.lower() == 'neutral' else
                     country_names.get(cid.lower(), display_name(cid, info, csf)))
            self.country.addItem(label, cid)
        self.country.currentTextChanged.connect(self.render)
        top.addWidget(self.country)
        self.search = UnitSearchPanel(self.unit_index, '搜索单位名称或 ID')
        self.search.search_input.setStyleSheet(SETTINGS_SEARCH_STYLE)
        self.search.search_input.setFixedHeight(34)
        self.search.setMinimumWidth(0)
        self.search.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.search.unitSelected.connect(self.open_detail)
        top.addWidget(self.search)
        self.ai_search = QLineEdit()
        self.ai_search.setObjectName('SearchInput')
        self.ai_search.setPlaceholderText('搜索触发、单位、条件或脚本')
        self.ai_search.setClearButtonEnabled(True)
        self.ai_search.setStyleSheet(SETTINGS_SEARCH_STYLE)
        self.ai_search.setFixedHeight(34)
        self.ai_search.hide()
        top.addWidget(self.ai_search)
        self.unit_count = QLabel()
        top.addWidget(self.unit_count)
        tree_root.addLayout(top)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setStyleSheet('QScrollArea { background: transparent; border: 0; }'
                                  'QScrollArea > QWidget > QWidget { background: transparent; }')
        self.scroll.viewport().setAttribute(Qt.WA_StyledBackground, True)
        self.scroll.viewport().setStyleSheet('background: transparent;')
        self.scroll.viewport().setAutoFillBackground(False)
        self.canvas = QWidget()
        self.canvas.setAttribute(Qt.WA_StyledBackground, True)
        self.canvas.setStyleSheet('background: transparent;')
        self.grid = QGridLayout(self.canvas); self.grid.setSpacing(8)
        self.scroll.setWidget(self.canvas)
        # setWidget enables autoFillBackground on the content widget. Disable
        # it afterwards so the country flag remains visible between nodes.
        self.canvas.setAutoFillBackground(False)
        tree_root.addWidget(self.scroll)
        from launcher_lib.ui.ai_trigger_model import parse_ai_ini
        from launcher_lib.ui.ai_trigger_page import AITriggerPage
        ai_source, ai_error = '传入的 AI 配置', ''
        if ai_rules is None:
            ai_root = Path(game_root) if game_root else Path.cwd()
            ai_source = str(ai_root / 'expandmd99.mix') + ' → aimd.ini'
            try:
                from launcher_lib.utils.basereader import MixReader
                ai_mix = MixReader((ai_root / 'expandmd99.mix').read_bytes())
                entry = ai_mix.hash_map[ai_mix.filename_to_key('aimd.ini')]
                ai_rules = parse_ai_ini(bytes(ai_mix.read(entry)))
            except (OSError, KeyError, ValueError) as error:
                ai_rules = {}
                ai_error = '无法读取 AI 配置：' + str(error)
        self.ai_page = AITriggerPage(ai_rules, rules, csf, ai_source, ai_error,
                                    combo_class=TechTreeComboBox, combo_style=SETTINGS_COMBO_STYLE)
        self.ai_page.hide()
        tree_root.addWidget(self.ai_page, 1)
        self.ai_page.unit_requested.connect(self.open_detail)
        self.ai_search.textChanged.connect(self.ai_page.set_query)
        self.mode.currentIndexChanged.connect(self._switch_mode)
        self._tree = None
        self._per_row = 0
        self.detail = DatabaseDetailPage(rules, csf, icon_loader, database_context)
        self.detail.back_requested.connect(lambda: self.pages.setCurrentWidget(self.tree_page))
        self.detail.unit_requested.connect(self.open_detail)
        self.pages.addWidget(self.tree_page); self.pages.addWidget(self.detail)
        self.render(self.country.currentText())

    def render(self, country):
        country = self.country.currentData() or country
        self._current_faction = country_faction(self.rules, country)
        if hasattr(self, 'tree_page'):
            self.pages.setCurrentWidget(self.tree_page)
        flag = Path(self.flags or '') / f'{self.country.currentText()}_large.png'
        if not flag.exists():
            from launcher_lib.core.config import PathConfig
            for name, info in PathConfig().country_mapping.items():
                if info['eng'].lower() == str(country).lower():
                    flag = self.flags / f'{name}_large.png'
                    break
        self.backdrop.flag_path = str(flag) if flag.exists() else None; self.backdrop.update()
        if self.mode.currentIndex() == 1:
            self.ai_page.set_country(country)
            return
        self._tree = build_tree(self.rules, country, self.csf)
        self._per_row = self._compute_per_row()
        self._build_grid()

    def _switch_mode(self, index):
        is_ai = index == 1
        self.scroll.setVisible(not is_ai)
        self.search.setVisible(not is_ai)
        self.unit_count.setVisible(not is_ai)
        self.ai_search.setVisible(is_ai)
        self.ai_page.setVisible(is_ai)
        self.render(self.country.currentText())

    def _viewport_width(self):
        width = self.scroll.viewport().width()
        if width <= 0:
            width = max(0, self.width() - 40)
        return width

    def _compute_per_row(self):
        spacing = self.grid.horizontalSpacing()
        col_w = (self._viewport_width() - LABEL_COL_W - 5 * spacing) / 5.0
        tile_w = self._node_width()
        return max(1, int((col_w + NODE_SPACING) / (tile_w + NODE_SPACING)))

    @staticmethod
    def _node_width():
        return max(1, round(NODE_ICON_W * NODE_TILE_SCALE))

    @staticmethod
    def _node_height():
        return max(1, round(NODE_ICON_H * (NODE_TILE_SCALE + 0.15)))

    @staticmethod
    def _node_radius():
        return max(1, round(NODE_ICON_W * 0.05))

    def _make_node(self, uid, name):
        node = QToolButton()
        faction = getattr(self, '_current_faction', 'allied')
        node.setProperty('faction', faction)
        # Keep the fill on the button itself.  An inline rule also wins over
        # the database page's generic QToolButton rules when embedded.
        colors = {
            'allied': ('#1952A0', '#2878E1'),
            'soviet': ('#961C1C', '#DC2A2A'),
            'yuri': ('#692A91', '#9B41CD'),
        }
        normal, hover = colors.get(faction, colors['allied'])
        radius = self._node_radius()
        node.setStyleSheet(
            'QToolButton { background-color: %s; border: none; '
            'border-radius: %dpx; padding: 1px; } '
            'QToolButton:hover { background-color: %s; border: none; '
            'border-radius: %dpx; } '
            'QToolButton:pressed { border: none; border-radius: %dpx; }'
            % (normal, radius, hover, radius, radius)
        )
        # The tree is an icon-only overview; keep the name available via the
        # tooltip without letting button text change the tile geometry.
        node.setText('')
        node.setToolTip('%s [%s]' % (name, uid))
        node.setToolButtonStyle(Qt.ToolButtonIconOnly)
        node.setFixedWidth(self._node_width())
        node.setFixedHeight(self._node_height())
        node.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        node.setIconSize(QSize(NODE_ICON_W, NODE_ICON_H))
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
        return node

    def _build_panel(self, units):
        per_row = self._per_row
        panel = QWidget()
        panel.setAutoFillBackground(False)
        panel.setAttribute(Qt.WA_StyledBackground, True)
        panel.setStyleSheet('background: transparent;')
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(2, 2, 2, 2)
        outer.setSpacing(5)
        for start in range(0, len(units), per_row):
            row_items = units[start:start + per_row]
            row_layout = QHBoxLayout()
            row_layout.setSpacing(NODE_SPACING)
            for uid, name, _ in row_items:
                row_layout.addWidget(self._make_node(uid, name), 0, Qt.AlignLeft)
            if len(row_items) < per_row:
                row_layout.addStretch()
            outer.addLayout(row_layout)
        outer.addStretch()
        return panel

    @staticmethod
    def _make_tier_separator(level):
        separator = QFrame()
        separator.setObjectName('TechTierSeparator')
        separator.setProperty('beforeTier', level)
        separator.setFixedHeight(2)
        separator.setStyleSheet(
            'QFrame#TechTierSeparator {'
            ' border: none;'
            ' background: qlineargradient(x1:0, y1:0, x2:1, y2:0,'
            ' stop:0 rgba(255,179,71,0), stop:0.08 rgba(255,179,71,90),'
            ' stop:0.5 rgba(255,210,145,150), stop:0.92 rgba(255,179,71,90),'
            ' stop:1 rgba(255,179,71,0));'
            '}'
        )
        return separator

    def _build_grid(self):
        while self.grid.count():
            item = self.grid.takeAt(0); item.widget() and item.widget().deleteLater()
        for col, (label, _) in enumerate(COLS, 1):
            h = QLabel(label); h.setAlignment(Qt.AlignCenter); h.setStyleSheet('color:#FFB347; font-weight:bold; font-size:14px;')
            self.grid.addWidget(h, 0, col)
        self.grid.setColumnStretch(0, 0)
        for col in range(1, 6):
            self.grid.setColumnStretch(col, 1)
        count = 0
        row = 1
        for level in LEVELS:
            if level in TIER_SEPARATOR_BEFORE:
                separator = self._make_tier_separator(level)
                self.grid.addWidget(separator, row, 0, 1, len(COLS) + 1)
                row += 1
            lab = QLabel(level); lab.setAlignment(Qt.AlignCenter); lab.setStyleSheet('color:#a09080; font-weight:bold;')
            self.grid.addWidget(lab, row, 0, Qt.AlignTop)
            for col in range(5):
                units = self._tree[level][col]
                panel = self._build_panel(units)
                self.grid.addWidget(panel, row, col + 1, Qt.AlignTop)
                count += len(units)
            row += 1
        self.unit_count.setText('%d 个单位 / 建筑' % count)

    def open_detail(self, uid):
        self.detail.show_unit(uid, self.country.currentData())
        self.pages.setCurrentWidget(self.detail)
        self.detail.body.setDirection(
            QBoxLayout.TopToBottom if self.pages.width() < 760 else QBoxLayout.LeftToRight)

    def apply_visual_metrics(self, metrics):
        """Embedding hook used by the launcher's shared visual metrics."""
        self._theme_metrics = metrics
        font = self.font(); font.setPointSizeF(metrics.scaled_font(10)); self.setFont(font)
        self._country_preferred_width = metrics.scaled_size(190)
        # SettingsPageController uses base_height=40 for the resolution combo.
        control_height = metrics.scaled_size(40)
        self.country.setFixedHeight(control_height)
        self.country.setStyleSheet(SETTINGS_COMBO_STYLE)
        self.mode.setFixedHeight(control_height)
        self.mode.setStyleSheet(SETTINGS_COMBO_STYLE)
        self.ai_search.setFixedHeight(control_height)
        self.ai_search.setStyleSheet(SETTINGS_SEARCH_STYLE)
        self.ai_page.apply_control_metrics(control_height, SETTINGS_COMBO_STYLE)
        self.grid.setHorizontalSpacing(metrics.scaled_spacing(8))
        self.grid.setVerticalSpacing(metrics.scaled_spacing(8))
        self.search.apply_visual_metrics(metrics)
        # UnitSearchPanel reapplies the database stylesheet during metric
        # updates; restore the same run-settings control style afterwards.
        self.search.search_input.setFixedHeight(control_height)
        self.search.search_input.setStyleSheet(SETTINGS_SEARCH_STYLE)
        self.detail.card.apply_visual_metrics(metrics)

    def relayout_for_size(self, size):
        """Embedding hook: layout changes, dimensions never get recursively scaled."""
        self.detail.body.setDirection(
            QBoxLayout.TopToBottom if size.width() < 760 else QBoxLayout.LeftToRight)
        self._relayout_toolbar(size.width())
        QTimer.singleShot(0, self._maybe_relayout_tree)

    def _relayout_toolbar(self, width):
        """Stack toolbar controls before they force horizontal overflow."""
        layout = self.tree_page.layout()
        top = layout.itemAt(0).layout() if layout and layout.count() else None
        if top is None:
            return
        direction = QBoxLayout.TopToBottom if width < 1000 else QBoxLayout.LeftToRight
        if top.direction() != direction:
            top.setDirection(direction)
        if direction == QBoxLayout.TopToBottom:
            self.country.setMinimumWidth(0)
            self.search.setMinimumWidth(0)
        else:
            self.country.setMinimumWidth(getattr(self, '_country_preferred_width', 190))
            self.search.setMinimumWidth(0)

    def _maybe_relayout_tree(self):
        if self._tree is None:
            return
        per_row = self._compute_per_row()
        if per_row != self._per_row:
            self._per_row = per_row
            self._build_grid()

    def resizeEvent(self, event):
        self.relayout_for_size(event.size())
        super().resizeEvent(event)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=str(Path(__file__).resolve().parents[2]), help='游戏根目录')
    ap.add_argument('--rules'); ap.add_argument('--csf')
    ap.add_argument('--icons'); ap.add_argument('--flags')
    ap.add_argument('--ai', help='可选的 aimd.ini 路径；默认读取 expandmd99.mix')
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
        from launcher_lib.utils.tech_tree_audio import GameAudioLibrary
        audio_library = GameAudioLibrary(root)
        sound_rules = audio_library.sound_rules
        database_context = SimpleNamespace(rulesmd_value=rules, csf_value=csf,
            artmd_value=art, mix95=mix95, mix_cameo=cameo, mix_cameomd=cameomd,
            mix_sequence_list=[reader for reader in sequence if reader],
            unittem_pal=unittem_pal, voxels_vpl=voxels_vpl,
            _icon_cache={}, _model_cache={}, sound_rules=sound_rules,
            audio_library=audio_library)
        icon_loader = lambda uid: WAWDatabaseWindow._get_unit_icon(database_context, uid)
    flags = args.flags or str(root / 'image' / 'flag')
    from launcher_lib.ui.ai_trigger_model import parse_ai_ini
    ai_rules = parse_ai_ini(Path(args.ai).read_bytes()) if args.ai else None
    win = TechTreeWindow(rules, csf, args.icons, flags, icon_loader,
                         database_context=database_context, ai_rules=ai_rules, game_root=root)
    from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale
    screen = app.primaryScreen()
    if screen:
        win.apply_visual_metrics(ThemeMetrics.from_scale(VisualScale.from_screen(screen)))
        # 依据当前屏幕可用区域确定启动尺寸并居中，避免写死分辨率。
        available = screen.availableGeometry()
        width = max(960, min(int(available.width() * 0.82), 1600))
        height = max(640, min(int(available.height() * 0.82), 1000))
        width = min(width, available.width())
        height = min(height, available.height())
        win.resize(width, height)
        win.setMinimumSize(min(900, available.width()), min(600, available.height()))
        win.move(available.x() + (available.width() - width) // 2,
                 available.y() + (available.height() - height) // 2)
    win.show(); return app.exec_()


if __name__ == '__main__':
    raise SystemExit(main())
