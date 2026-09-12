# -*- coding: utf-8 -*-
"""WAW 数据库 — 单位数据可视化与对比工具

从 rulesmd.ini 中解析步兵、坦克、飞机、建筑的属性，
支持模糊搜索（含繁简自动转换）、属性展示、双单位对比。
"""
import os
import sys
import math
import logging
import numpy as np

try:
    import opencc
    _s2t_converter = opencc.OpenCC('s2t')  # 简体 -> 繁体
except Exception as e:
    _s2t_converter = None
    logging.warning(f'opencc 初始化失败（繁简转换功能不可用）: {e}')

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QLabel,
    QPushButton, QListWidget, QListWidgetItem, QScrollArea,
    QFrame, QGridLayout, QSizePolicy, QSpacerItem, QApplication,
    QGraphicsDropShadowEffect, QCompleter, QProgressBar, QTableWidget,
    QTableWidgetItem, QHeaderView, QBoxLayout
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QStringListModel, QSize, QRect, QEvent
from PyQt5.QtGui import (
    QPixmap, QImage, QFont, QColor, QPainter, QIcon,
    QLinearGradient, QPalette, QBrush
)


try:
    from launcher_lib.core.helpers import get_shp_image, get_shp_sequence_image, get_vxl_sequence_image
except ImportError:
    sys.path.append('.')
    from launcher_lib.core.helpers import get_shp_image, get_shp_sequence_image, get_vxl_sequence_image

try:
    from launcher_lib.core.logger import log_info, log_error, log_warning
except ImportError:
    def log_info(msg, force=False): logging.info(msg)
    def log_error(msg): logging.error(msg)
    def log_warning(msg): logging.warning(msg)

from launcher_lib.utils.mix_resources import get_database_background_path
from launcher_lib.ui.metrics_widgets import apply_control_metrics, apply_page_layout_metrics


# ============================================================
# 常量 & 样式
# ============================================================

# 需要展示的单位属性及其中文标签
UNIT_ATTRS = [
    ('Strength',   '生命值'),
    ('Armor',      '护甲类型'),
    ('Sight',      '视野'),
    ('Speed',      '移动速度'),
    ('Cost',       '造价'),
    ('Soylent',    '回收价'),
    ('TechLevel',  '科技等级'),
    ('Owner',      '所属阵营'),
    ('Turret',     '有炮塔'),
    ('Crusher',    '可碾压'),
    ('Passengers', '载员数'),
    ('Size',       '体积'),
    ('ROT',        '转向速度'),
    ('Locomotor',  '移动方式'),
]

# 武器属性
WEAPON_ATTRS = [
    ('Damage',     '单次伤害'),
    ('ROF',        '射速(帧)'),
    ('Range',      '射程'),
    ('Speed',      '弹速'),
    ('Burst',      '连射数'),
]

# 单位类型分类
UNIT_TYPE_LABELS = {
    'infantrytypes': '步兵',
    'vehicletypes':  '载具',
    'aircrafttypes': '飞机',
    'buildingtypes': '建筑',
}

LOCOMOTOR_NAMES = {
    '{4A582741-9839-11D1-B709-00A024DDAFD1}': '履带/轮式',
    '{4A582742-9839-11D1-B709-00A024DDAFD1}': '两栖悬浮',
    '{4A582743-9839-11D1-B709-00A024DDAFD1}': '潜地移动',
    '{4A582744-9839-11D1-B709-00A024DDAFD1}': '行走',
    '{4A582745-9839-11D1-B709-00A024DDAFD1}': '落下动画效果',
    '{4A582746-9839-11D1-B709-00A024DDAFD1}': '机场飞机',
    '{4A582747-9839-11D1-B709-00A024DDAFD1}': '超时空移动',
    '{55D141B8-DB94-11D1-AC98-006008055BB5}': '机甲行走',
    '{92612C46-F71F-11D1-AC9F-006008055BB5}': '悬停',
    '{B7B49766-E576-11D3-9BD9-00104B972FE8}': '弹道导弹',
    '{2BEA74E1-7CCA-11D3-BE14-00104B62A16C}': '船只'
}

# ============================================================
# 护甲类型索引映射
# ============================================================
# 红警2 标准 11 种基础护甲（Verses 的 11 个值对应的索引）
BASE_ARMOR_NAMES = [
    'none', 'flak', 'plate', 'light', 'medium', 'heavy',
    'wood', 'steel', 'concrete', 'special_1', 'special_2',
]

# 自定义护甲类型（EVerses 额外的 6 个值，索引 11-16）
# 对应 [ArmorTypes] 节中的 1-6 号自定义护甲
EXTRA_ARMOR_NAMES = [
    'TechBuilding', 'FlameTruck', 'CivInf', 'CivBuilding', 'Tower', 'FlakAntiMind',
    'LowTech', 'AntiRange', 'HeroInf', 'SuperLight', 'LightAntiMind', 'HeavyAntiMind',
    'YuriTank', 'SuperHeavy', 'HighTech', 'HeroTank',
]

# 护甲名称到 Verses 索引的映射
ARMOR_INDEX_MAP = {name: i for i, name in enumerate(BASE_ARMOR_NAMES)}
# 自定义护甲映射到 EVerses 索引（从 11 开始）
for _i, _name in enumerate(EXTRA_ARMOR_NAMES):
    ARMOR_INDEX_MAP[_name.lower()] = 11 + _i

# 护甲中文名称
ARMOR_CN_NAMES = {
    'none': '步兵轻甲', 'flak': '步兵重甲', 'plate': '步兵重甲II',
    'light': '轻甲',  'heavy': '坦克重甲',
    'wood': '木质建筑', 'steel': '钢铁建筑', 'concrete': '混凝土建筑',
    'special_1': '机器人', 'special_2': '导弹子机',
    'techbuilding': '科技建筑', 'flametruck': '火焰载具',
    'civinf': '平民步兵', 'civbuilding': '平民建筑',
    'tower': '防御塔甲', 'flakantimind': '反心控步兵重甲',
    'lowtech': '反低科护甲', 'antirange': '反远程护甲',
    'heroinf': '英雄步兵甲', 'superlight': '超轻甲',
    'lightantimind': '反心控坦克轻甲', 'heavyantimind': '反心控坦克重甲',
    'yuritank': '尤里坦克重甲', 'superheavy': '超重甲',
    'aircraft': '轻甲', 'medium': '空军重甲',
    'hightech': '反高科护甲', 'herotank': '英雄坦克甲',
    'techbomb': '科技炸弹',
}

# WAW 中仅为特殊机制保留、但相克关系等价的护甲统一到最终显示类别。
# medium 由单位类别判定：载具为坦克重甲，飞行器为飞行器重甲。
ARMOR_CANONICAL = {
    'flak': 'flak', 'plate': 'flak', 'flakantimind': 'flak',
    'light': 'light', 'lightantimind': 'light',
    'heavy': 'heavy', 'medium': 'heavy', 'heavyantimind': 'heavy',
    'flametruck': 'heavy', 'yuritank': 'heavy',
    'concrete': 'concrete', 'techbuilding': 'concrete',
    'herotank': 'superheavy', 'superheavy': 'superheavy',
    'aircraft': 'aircraft',
}

def canonical_armor_name(armor, unit_type=None):
    """Return the de-duplicated armor key used by the database UI."""
    key = str(armor or 'none').strip().lower()
    if key == 'medium':
        return 'medium'
    return ARMOR_CANONICAL.get(key, key)

ARMOR_DISPLAY_KEYS = [
    'none', 'flak', 'light', 'medium', 'heavy', 'wood', 'steel', 'concrete',
    'special_1', 'special_2', 'tower', 'superheavy',
    'lowtech', 'antirange', 'heroinf', 'superlight', 'hightech',
]

STYLESHEET = """
/* ============================================================
   全局背景：深邃宇宙黑 + 微红渐变，科技感底色
============================================================ */
QWidget#WAWDatabase {
    background: transparent;
}

QLabel {
    color: #e8e0d8;
    font: 12pt "Microsoft YaHei";
    background: transparent;
}

QTableWidget#DatabaseTable {
    background: rgba(20, 8, 8, 0.45);
    alternate-background-color: rgba(70, 20, 20, 0.28);
    color: #e8e0d8;
    border: 1px solid rgba(255, 150, 80, 0.28);
    gridline-color: rgba(255, 150, 80, 0.18);
}
QTableWidget#DatabaseTable::item {
    padding: 3px 6px;
}
QHeaderView::section {
    background: rgba(90, 25, 20, 0.75);
    color: #ffd2a6;
    border: 0;
    padding: 4px 6px;
}

/* ============================================================
   搜索框：玻璃拟态 + 发光边框
============================================================ */
QLineEdit#SearchInput {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(50,15,15,0.92), stop:1 rgba(30,8,8,0.92));
    border: 1.5px solid rgba(180,50,50,0.55);
    border-radius: 12px;
    padding: 10px 18px;
    color: #f0e8e0;
    font: 13pt "Microsoft YaHei";
    selection-background-color: rgba(180,30,30,0.70);
}
QLineEdit#SearchInput:focus {
    border: 1.5px solid rgba(255,100,100,0.80);
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(60,18,18,0.96), stop:1 rgba(35,10,10,0.96));
}

/* ============================================================
   搜索建议列表
============================================================ */
QListWidget#SuggestionList {
    background: rgba(20,8,8,0.97);
    border: 1px solid rgba(200,60,60,0.35);
    border-radius: 10px;
    color: #e8e0d8;
    font: 12pt "Microsoft YaHei";
    padding: 6px;
    outline: none;
}
QListWidget#SuggestionList::item {
    padding: 9px 14px;
    border-radius: 6px;
}
QListWidget#SuggestionList::item:hover {
    background: rgba(180,30,30,0.40);
    color: #FFFFFF;
}
QListWidget#SuggestionList::item:selected {
    background: rgba(200,40,40,0.70);
    color: #FFFFFF;
}

/* ============================================================
   通用按钮：玻璃拟态 + 悬停红色光晕
============================================================ */
QPushButton {
    font: 12pt "Microsoft YaHei";
    color: #e8e0d8;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(255,255,255,0.10), stop:1 rgba(255,255,255,0.04));
    border: 1px solid rgba(255,255,255,0.18);
    border-radius: 9px;
    padding: 7px 18px;
}
QPushButton:hover {
    color: #FFFFFF;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(220,50,50,0.75), stop:1 rgba(160,20,20,0.75));
    border: 1px solid rgba(255,100,100,0.55);
}
QPushButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(180,20,20,0.9), stop:1 rgba(120,10,10,0.9));
    border: 1px solid rgba(255,80,80,0.7);
    padding-top: 9px;
    padding-bottom: 5px;
}
QPushButton:disabled {
    color: #555566;
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.06);
}

/* ===== 对比/关闭对比/模拟对战 三个主操作按钮 ===== */
QPushButton#CompareBtn, QPushButton#CloseCompareBtn, QPushButton#BattleBtn {
    font: bold 13pt "Microsoft YaHei";
    color: #FFD700;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 rgba(140,40,0,0.82), stop:0.5 rgba(100,20,0,0.82),
        stop:1 rgba(80,10,0,0.82));
    border: 1px solid rgba(255,180,0,0.45);
    border-radius: 12px;
    padding: 8px 22px;
    min-width: 130px;
}
QPushButton#CompareBtn:hover, QPushButton#CloseCompareBtn:hover, QPushButton#BattleBtn:hover {
    color: #FFFACD;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 rgba(220,80,0,0.90), stop:1 rgba(170,40,0,0.90));
    border: 1px solid rgba(255,220,0,0.75);
}
QPushButton#CompareBtn:pressed, QPushButton#CloseCompareBtn:pressed, QPushButton#BattleBtn:pressed {
    background: rgba(120,25,0,0.95);
    padding-top: 10px;
    padding-bottom: 6px;
}
QPushButton#CompareBtn:disabled, QPushButton#CloseCompareBtn:disabled, QPushButton#BattleBtn:disabled {
    color: #666655;
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.07);
}

/* ============================================================
   下拉框：深色玻璃 + 细边框
============================================================ */
QComboBox#BattleModeCombo, QComboBox#MultiplierCombo {
    border: 1px solid rgba(255,255,255,0.20);
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(45,18,18,0.92), stop:1 rgba(28,10,10,0.92));
    font: 12pt "Microsoft YaHei";
    color: #e0d8d0;
    border-radius: 10px;
    padding: 5px 14px;
    min-width: 5em;
    min-height: 36px;
}
QComboBox#BattleModeCombo:hover, QComboBox#MultiplierCombo:hover {
    border: 1px solid rgba(255,150,100,0.50);
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(65,22,22,0.96), stop:1 rgba(42,14,14,0.96));
}
QComboBox#BattleModeCombo::drop-down, QComboBox#MultiplierCombo::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 36px;
    border-left: 1px solid rgba(255,255,255,0.10);
    border-top-right-radius: 10px;
    border-bottom-right-radius: 10px;
}
QComboBox#BattleModeCombo::down-arrow, QComboBox#MultiplierCombo::down-arrow {
    border: none;
    background: transparent;
    width: 18px;
    height: 18px;
}
QComboBox#BattleModeCombo QAbstractItemView, QComboBox#MultiplierCombo QAbstractItemView {
    border: 1px solid rgba(255,100,100,0.28);
    background: rgba(20,8,8,0.97);
    border-radius: 8px;
    padding: 4px;
    outline: none;
    selection-background-color: rgba(180,30,30,0.70);
    selection-color: #FFFFFF;
}
QComboBox#BattleModeCombo QAbstractItemView::item, QComboBox#MultiplierCombo QAbstractItemView::item {
    height: 34px;
    border-radius: 5px;
    padding-left: 10px;
    color: #e0d8d0;
    font: 11pt "Microsoft YaHei";
}
QComboBox#BattleModeCombo QAbstractItemView::item:hover, QComboBox#MultiplierCombo QAbstractItemView::item:hover {
    background: rgba(180,30,30,0.45);
    color: #FFFFFF;
}
QComboBox#BattleModeCombo QAbstractItemView::item:selected, QComboBox#MultiplierCombo QAbstractItemView::item:selected {
    background: rgba(200,40,40,0.70);
    color: #FFFFFF;
}

/* ============================================================
   数量输入框
============================================================ */
QSpinBox#CountSpin {
    border: 1px solid rgba(255,255,255,0.20);
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(45,18,18,0.92), stop:1 rgba(28,10,10,0.92));
    font: 12pt "Microsoft YaHei";
    color: #e0d8d0;
    border-radius: 10px;
    min-width: 3em;
    min-height: 36px;
    padding: 4px 12px;
}
QSpinBox#CountSpin:hover {
    border: 1px solid rgba(255,150,100,0.50);
}
QSpinBox#CountSpin:focus {
    border: 1px solid rgba(255,200,0,0.50);
}

/* ============================================================
   标签文字
============================================================ */
QLabel#FormationLabel {
    color: #ffbb77;
    font: italic 12pt "Microsoft YaHei";
    background: transparent;
}
QLabel#BattleLogLabel {
    color: #b8a898;
    font: 11pt "Consolas", "Microsoft YaHei";
    background: transparent;
}

/* ============================================================
   战斗结果卡片：深红玻璃
============================================================ */
QFrame#BattleResultCard {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(60,12,12,0.90), stop:1 rgba(30,6,6,0.90));
    border: 1px solid rgba(255,180,0,0.22);
    border-top: 2px solid rgba(255,100,50,0.55);
    border-radius: 14px;
}
QLabel#BattleTitle {
    color: #FF8C42;
    font: bold 17pt "Microsoft YaHei";
    background: transparent;
}
QLabel#WinnerLabel {
    color: #FFD700;
    font: bold 16pt "Microsoft YaHei";
    background: transparent;
}
QLabel#LoserLabel {
    color: #FF5555;
    font: bold 16pt "Microsoft YaHei";
    background: transparent;
}
QLabel#BattleDetail {
    color: #b8a898;
    font: 12pt "Microsoft YaHei";
    background: transparent;
}
QLabel#BattleHighlight {
    color: #f0e8e0;
    font: bold 13pt "Microsoft YaHei";
    background: transparent;
}

/* ============================================================
   血量条：流光渐变
============================================================ */
QProgressBar#HpBar {
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 7px;
    background: rgba(255,255,255,0.05);
    text-align: center;
    color: #f0e8e0;
    font: bold 11pt "Microsoft YaHei";
    min-height: 22px;
}
QProgressBar#HpBar::chunk {
    border-radius: 6px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #8B0000, stop:0.4 #CC2200, stop:0.7 #FF4400, stop:1 #FF6633);
}

/* ============================================================
   滚动区域
============================================================ */
QScrollArea {
    border: none;
    background: transparent;
}
QScrollArea::viewport,
QSplitter {
    background: transparent;
}

/* ============================================================
   单位卡片：带顶部高亮线的玻璃卡片
============================================================ */
QFrame#UnitCard {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(55,12,12,0.88), stop:1 rgba(28,6,6,0.88));
    border: 1px solid rgba(255,180,0,0.18);
    border-top: 2px solid rgba(255,100,50,0.50);
    border-radius: 14px;
}
QFrame#UnitCard:hover {
    border: 1px solid rgba(255,150,80,0.45);
    border-top: 2px solid rgba(255,150,80,0.75);
}

/* ============================================================
   属性标签
============================================================ */
QLabel#AttrLabel {
    color: #a09080;
    font: 11pt "Microsoft YaHei";
    background: transparent;
}
QLabel#AttrValue {
    color: #f0e8e0;
    font: bold 12pt "Microsoft YaHei";
    background: transparent;
}
QLabel#AttrValueBetter {
    color: #FFD700;
    font: bold 12pt "Microsoft YaHei";
    background: transparent;
}
QLabel#AttrValueWorse {
    color: #FF5555;
    font: bold 12pt "Microsoft YaHei";
    background: transparent;
}

/* ============================================================
   单位名称 / ID / 类型
============================================================ */
QLabel#UnitName {
    color: #FF8C42;
    font: bold 20pt "Microsoft YaHei";
    background: transparent;
}
QLabel#UnitId {
    color: #a09080;
    font: 11pt "Microsoft YaHei";
    background: transparent;
}
QLabel#UnitType {
    color: #FFB347;
    font: bold 12pt "Microsoft YaHei";
    background: transparent;
}

/* ============================================================
   分区标题 / 武器名称
============================================================ */
QLabel#SectionTitle {
    color: #FF8C42;
    font: bold 13pt "Microsoft YaHei";
    padding: 4px 0px;
    background: transparent;
}
QLabel#WeaponName {
    color: #FFB347;
    font: bold 12pt "Microsoft YaHei";
    background: transparent;
}

/* ============================================================
   页面大标题 / 副标题
============================================================ */
QLabel#PageTitle {
    color: #f0e8e0;
    font: bold 22pt "Microsoft YaHei";
    background: transparent;
}
QLabel#PageSubtitle {
    color: #a09080;
    font: 12pt "Microsoft YaHei";
    background: transparent;
}

/* ============================================================
   滚动条：细腻磨砂风格
============================================================ */
QScrollBar:vertical {
    background: rgba(255,255,255,0.03);
    width: 6px;
    border-radius: 3px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 rgba(200,50,50,0.45), stop:1 rgba(255,100,100,0.45));
    border-radius: 3px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 rgba(220,80,80,0.70), stop:1 rgba(255,130,130,0.70));
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: rgba(255,255,255,0.03);
    height: 6px;
    border-radius: 3px;
}
QScrollBar::handle:horizontal {
    background: rgba(200,50,50,0.45);
    border-radius: 3px;
    min-width: 30px;
}
QScrollBar::handle:horizontal:hover {
    background: rgba(220,80,80,0.70);
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
"""


# ============================================================
# 辅助函数
# ============================================================

def _to_traditional(text):
    """将简体中文转为繁体中文，用于搜索匹配"""
    if _s2t_converter is None:
        return text
    try:
        return _s2t_converter.convert(text)
    except Exception:
        return text


def _fuzzy_match(query, target):
    """模糊匹配：query 是否是 target 的子串（忽略大小写）"""
    return query.lower() in target.lower()


def _normalize_unit_name(value):
    """Collapse CSF line breaks and whitespace for searchable unit names."""
    return ' '.join(str(value or '').split())


def _has_chinese_character(value):
    """Return whether a name contains a CJK unified ideograph."""
    return any('\u4e00' <= character <= '\u9fff' for character in str(value))


def _try_float(val):
    """尝试将值转为浮点数，失败返回 None"""
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


def _format_locomotor(val):
    """将 Locomotor GUID 转为可读名称"""
    val = val.upper()
    if val in LOCOMOTOR_NAMES:
        return LOCOMOTOR_NAMES[val]
    else:
        return val.upper()
    # a = LOCOMOTOR_NAMES.get(val.upper(), val.upper())
    return a


# ============================================================
# 战斗模拟器
# ============================================================

class BattleSimulator:
    """红警2 战斗模拟器
    
    根据两个单位的属性（血量、护甲、武器伤害、射速、射程等），
    通过纯数学公式推算 1v1 对战结果。
    
    核心公式:
        实际伤害 = 武器伤害(Damage) × 护甲修正(Verses%) × 连射数(Burst)
        单次攻击间隔 = ROF 帧 / 60帧每秒
        DPS = 实际伤害 / 单次攻击间隔
        击杀时间 = 对方血量(Strength) / DPS
    """
    
    # 游戏帧率（红警2 5速 60 帧/秒，符合玩家实际游戏体验）
    GAME_FPS = 60.0
    
    def __init__(self, rulesmd_value):
        self.rulesmd = rulesmd_value
        # 构建护甲名称到索引的完整映射
        self._armor_map = self._build_armor_map()
    
    def _build_armor_map(self):
        """构建护甲名称到 Verses 索引的映射"""
        armor_map = {}
        # 基础 11 种护甲
        for i, name in enumerate(BASE_ARMOR_NAMES):
            armor_map[name] = i
        # 自定义护甲（从 [ArmorTypes] 节读取）
        armor_types = self.rulesmd.get('armortypes', {})
        for key, name in armor_types.items():
            try:
                idx = int(key)
                armor_map[name.lower()] = 11 + idx - 1  # ArmorTypes 从 1 开始
            except (ValueError, TypeError):
                pass
        return armor_map
    
    def _get_armor_index(self, armor_name):
        """获取护甲类型对应的 Verses 索引"""
        if not armor_name:
            return 0  # 默认 none
        return self._armor_map.get(armor_name.lower(), 0)
    
    def _parse_verses(self, warhead_name):
        """解析弹头的 Verses 和 EVerses，返回完整的护甲修正列表"""
        wh_info_raw = self.rulesmd.get(warhead_name, {})
        if not wh_info_raw:
            return [1.0] * 28  # 默认 100%
        # ini key 保留原始大小写，统一转小写后查找
        wh_info = {k.lower(): v for k, v in wh_info_raw.items()}
        
        verses = []
        # 先解析 Verses（基础 11 个值）
        verses_str = wh_info.get('verses', '')
        if verses_str:
            for v in verses_str.split(','):
                v = v.strip().replace('%', '')
                try:
                    verses.append(float(v) / 100.0)
                except ValueError:
                    verses.append(1.0)
        
        # 再解析 EVerses（扩展值）
        everses_str = wh_info.get('everses', '')
        if everses_str:
            everses = []
            for v in everses_str.split(','):
                v = v.strip().replace('%', '')
                try:
                    everses.append(float(v) / 100.0)
                except ValueError:
                    everses.append(1.0)
            # EVerses 的值从索引 11 开始追加
            # 但 EVerses 的第一个值对应 special_2 之后的第一个自定义护甲
            # 实际上 EVerses 格式是完整的 17 个值，覆盖所有护甲
            # 这里我们用 EVerses 来补充自定义护甲的修正
            # if len(everses) > 11:
            #     # EVerses 包含了自定义护甲的修正值
            #     while len(verses) < 11:
            #         verses.append(1.0)
            #     verses.extend(everses[11:])
            verses.extend(everses)
        
        # 确保至少有 28 个值
        while len(verses) < 28:
            verses.append(1.0)
        
        return verses
    
    def _get_weapon_info(self, weapon_name):
        """获取武器的关键属性"""
        if not weapon_name:
            return None
        w_info_raw = self.rulesmd.get(weapon_name, {})
        if not w_info_raw:
            return None
        # ini 解析时 key 保留原始大小写（如 Damage/ROF/AA），统一转小写后查找
        w_info = {k.lower(): v for k, v in w_info_raw.items()}
        
        damage = _try_float(w_info.get('damage', '0')) or 0
        rof = _try_float(w_info.get('rof', '60')) or 60  # 默认 60 帧
        burst = _try_float(w_info.get('burst', '1')) or 1
        range_val = _try_float(w_info.get('range', '0')) or 0
        warhead_name = w_info.get('warhead', '')
        
        # 读取对空/对地标志
        # 优先读武器自身的 AA/AG，若未设置则从 Projectile 节读取
        def _parse_bool(val, default=False):
            if val is None:
                return default
            return str(val).strip().lower() in ('yes', 'true', '1')
        
        projectile_name = w_info.get('projectile', '')
        proj_info_raw = self.rulesmd.get(projectile_name, {}) if projectile_name else {}
        proj_info = {k.lower(): v for k, v in proj_info_raw.items()}
        
        # 武器自身有 AA/AG 则优先使用，否则从弹头继承
        if 'aa' in w_info:
            aa = _parse_bool(w_info.get('aa'))
        else:
            aa = _parse_bool(proj_info.get('aa'), default=False)
        
        if 'ag' in w_info:
            ag = _parse_bool(w_info.get('ag'))
        else:
            ag = _parse_bool(proj_info.get('ag'), default=True)  # 默认对地
        
        # 若 AA 和 AG 均未设置（两者都是默认值），则视为通用武器（既对空又对地）
        # 只有明确设置了 AA=yes 且 AG=no 才是纯对空武器，反之亦然
        
        return {
            'name': weapon_name,
            'damage': damage,
            'rof': rof,
            'burst': burst,
            'range': range_val,
            'warhead': warhead_name,
            'aa': aa,   # 能否攻击空中单位
            'ag': ag,   # 能否攻击地面单位
        }
    
    def _calc_dps(self, weapon_info, target_armor_index):
        """计算武器对特定护甲类型的 DPS"""
        if weapon_info is None:
            return 0.0
        
        verses = self._parse_verses(weapon_info['warhead'])
        armor_modifier = verses[target_armor_index] if target_armor_index < len(verses) else 1.0
        
        # 实际伤害 = 基础伤害 × 护甲修正 × 连射数
        actual_damage_per_burst = weapon_info['damage'] * armor_modifier * weapon_info['burst']
        
        # 攻击间隔（秒）
        attack_interval = weapon_info['rof'] / self.GAME_FPS
        
        if attack_interval <= 0:
            return 0.0
        
        return actual_damage_per_burst / attack_interval
    
    def _get_unit_stats(self, unit_id):
        """获取单位的完整战斗属性"""
        info_raw = self.rulesmd.get(unit_id, {})
        if not info_raw:
            return None
        # ini 解析时 key 保留原始大小写（如 Strength/Armor/Locomotor），统一转小写后查找
        info = {k.lower(): v for k, v in info_raw.items()}
        hp = _try_float(info.get('strength', '0')) or 0
        armor = info.get('armor', 'none')
        armor_idx = self._get_armor_index(armor)
        weapon_primary = self._get_weapon_info(info.get('primary', ''))
        weapon_secondary = self._get_weapon_info(info.get('secondary', ''))
        speed = _try_float(info.get('speed', '0')) or 0
        cost = _try_float(info.get('cost', '0')) or 0
        # 射程取主武器，若无主武器则取副武器
        range_val = weapon_primary['range'] if weapon_primary else (weapon_secondary['range'] if weapon_secondary else 0)
        # 判断单位体积（用于队形计算）
        # 步兵占 0.5 格，载具/建筑占 1 格，飞机不受队形限制
        size = _try_float(info.get('size', '1')) or 1
        is_aircraft = False
        locomotor = info.get('locomotor', '').upper()
        # 飞机 locomotor GUID（大小写不敏感比较）
        # {4A582744-...} = Aircraft locomotor（战机/直升机等飞行单位）
        AIRCRAFT_LOCOMOTORS = {
            '{4A582746-9839-11D1-B709-00A024DDAFD1}',  # 飞行2
            '{92612C46-F71F-11D1-AC9F-006008055BB5}',  # Jumpjet（跳喷气）
        }
        if locomotor in AIRCRAFT_LOCOMOTORS:
            is_aircraft = True
        else:
            is_aircraft = False
        return {
            'id': unit_id,
            'hp': hp,
            'max_hp': hp,
            'armor': armor,
            'armor_idx': armor_idx,
            'armor_cn': ARMOR_CN_NAMES.get(armor.lower(), armor),
            'weapon': weapon_primary,           # 主武器（兼容旧字段）
            'weapon_secondary': weapon_secondary,  # 副武器
            'speed': speed,
            'cost': cost,
            'range': range_val,
            'size': size,
            'is_aircraft': is_aircraft,
            'alive': True,
        }

    def simulate(self, unit_a_id, unit_b_id):
        """模拟两个单位 1v1 对战（保留原有接口）"""
        log_info(f'[waw_database.py] BattleSimulator.simulate: 1v1 对战 {unit_a_id} vs {unit_b_id}')
        result = self.simulate_battle(unit_a_id, unit_b_id, 1, 1)
        if result is None:
            return None
        # 转换为旧格式以兼容
        return result

    def simulate_battle(self, unit_a_id, unit_b_id, count_a, count_b):
        """模拟多v多对战
        
        核心逻辑：
        1. 队形系统：单位按行排列，每行最多 row_width 个单位
        2. 开战前两军对垒：初始间距 = 双方最大射程之和 + 安全距离，
           双方均在对方打不到的位置，开始后各自向对方靠近
        3. 移动逻辑：每帧，射程不够的单位以 speed/GAME_FPS 格/帧向敌方前进
           飞机不受距离限制，直接攻击
        4. 就近攻击：每个单位攻击距离自己最近的敌方存活单位
        5. 逐帧模拟：每帧先移动后攻击，直到一方全灭
        
        参数:
            unit_a_id: A方单位ID
            unit_b_id: B方单位ID  
            count_a: A方数量
            count_b: B方数量
        
        返回:
            dict: 包含双方详细战斗数据和过程日志
        """
        stats_a = self._get_unit_stats(unit_a_id)
        stats_b = self._get_unit_stats(unit_b_id)
        if not stats_a or not stats_b:
            log_warning(f'[waw_database.py] BattleSimulator.simulate_battle: 无法获取单位属性 stats_a={bool(stats_a)} stats_b={bool(stats_b)}')
            return None
        
        # ---- 队形布局 ----
        # 每行最多放 row_width 个单位，行间距 1 格
        ROW_WIDTH = 6
        CELL_SIZE = 1.0  # 每格大小
        # 初始间距：双方最大射程之和 + 安全距离，确保开战时互相打不到
        SAFE_MARGIN = 3.0  # 安全距离（格），保证开战时双方均在射程外
        range_a = stats_a['range'] if stats_a['range'] > 0 else 1.0
        range_b = stats_b['range'] if stats_b['range'] > 0 else 1.0
        # 飞机射程无限，初始间距用固定值
        if stats_a['is_aircraft'] or stats_b['is_aircraft']:
            INITIAL_GAP = 2.0
        else:
            INITIAL_GAP = range_a + range_b + SAFE_MARGIN
        
        def build_formation(count, stats, side):
            """构建队形，返回单位列表（含位置信息）
            side: 'left'(A方) 或 'right'(B方)
            """
            units = []
            rows = math.ceil(count / ROW_WIDTH)
            for i in range(count):
                row = i // ROW_WIDTH
                col = i % ROW_WIDTH
                unit = {
                    'id': stats['id'],
                    'hp': stats['max_hp'],
                    'max_hp': stats['max_hp'],
                    'armor_idx': stats['armor_idx'],
                    'weapon': stats['weapon'],                          # 主武器
                    'weapon_secondary': stats.get('weapon_secondary'),  # 副武器
                    'range': stats['range'],
                    'speed': stats['speed'],
                    'is_aircraft': stats['is_aircraft'],
                    'alive': True,
                    'row': row,
                    'col': col,
                    'index': i,
                    'entered_range': False,  # 是否已进入射程（用于日志）
                }
                # 计算 x 坐标（距离战场中心的距离）
                # A方在左侧，第0行最靠近中心；B方在右侧，第0行最靠近中心
                if side == 'left':
                    unit['x'] = -(INITIAL_GAP / 2 + row * CELL_SIZE)
                else:
                    unit['x'] = INITIAL_GAP / 2 + row * CELL_SIZE
                units.append(unit)
            return units
        
        team_a = build_formation(count_a, stats_a, 'left')
        team_b = build_formation(count_b, stats_b, 'right')
        
        # ---- 计算单位间距离 ----
        def distance(u1, u2):
            """两个单位之间的距离（格）"""
            return abs(u1['x'] - u2['x'])
        
        def find_nearest_target(unit, enemies):
            """找到最近的存活敌方单位"""
            alive_enemies = [e for e in enemies if e['alive']]
            if not alive_enemies:
                return None
            return min(alive_enemies, key=lambda e: distance(unit, e))
        
        def select_weapon(unit, target):
            """根据目标类型选择合适的武器（主武器优先，不能打则换副武器）
            返回可用的武器 info dict，若均不可用则返回 None"""
            target_is_aircraft = target.get('is_aircraft', False)
            primary = unit.get('weapon')
            secondary = unit.get('weapon_secondary')
            for w in (primary, secondary):
                if w is None:
                    continue
                if target_is_aircraft and not w.get('aa', False):
                    continue  # 此武器不能对空
                if not target_is_aircraft and not w.get('ag', True):
                    continue  # 此武器不能对地
                return w
            return None  # 主副武器均无法攻击目标

        def can_attack(unit, target):
            """判断单位是否能攻击目标（射程 + 对空/对地检查）"""
            w = select_weapon(unit, target)
            if w is None:
                return False
            # 飞机不受距离限制
            if unit['is_aircraft']:
                return True
            dist = distance(unit, target)
            return dist <= w['range']
        
        def move_towards_enemy(unit, enemies, side, frame):
            """若射程不够，向最近的敌方单位靠近一帧的距离
            side: 'left' 表示A方（向右移动），'right' 表示B方（向左移动）
            """
            if unit['is_aircraft']:
                return  # 飞机不需要移动
            target = find_nearest_target(unit, enemies)
            if target is None:
                return
            w = select_weapon(unit, target)
            if w is None:
                return  # 没有可用武器，不移动
            if can_attack(unit, target):
                return  # 已在射程内，无需移动
            # 每帧移动距离 = speed / GAME_FPS（格/帧）
            move_speed = unit['speed'] / self.GAME_FPS if unit['speed'] > 0 else 0.1
            if side == 'left':
                unit['x'] += move_speed   # A方向右（正方向）靠近
            else:
                unit['x'] -= move_speed   # B方向左（负方向）靠近
        
        # ---- 计算DPS（根据对方类型选择实际使用的武器）----
        armor_idx_a = stats_a['armor_idx']
        armor_idx_b = stats_b['armor_idx']

        # 用一个临时 dummy 单位来调用 select_weapon，判断对战时实际使用哪把武器
        _dummy_b = {'is_aircraft': stats_b['is_aircraft']}
        _dummy_a = {'is_aircraft': stats_a['is_aircraft']}
        _dummy_unit_a = {'weapon': stats_a['weapon'], 'weapon_secondary': stats_a.get('weapon_secondary')}
        _dummy_unit_b = {'weapon': stats_b['weapon'], 'weapon_secondary': stats_b.get('weapon_secondary')}
        weapon_a = select_weapon(_dummy_unit_a, _dummy_b)  # A实际对B使用的武器
        weapon_b = select_weapon(_dummy_unit_b, _dummy_a)  # B实际对A使用的武器

        dps_a_to_b = self._calc_dps(weapon_a, armor_idx_b)  # A 对 B 的 DPS
        dps_b_to_a = self._calc_dps(weapon_b, armor_idx_a)  # B 对 A 的 DPS

        # 护甲修正值（提前计算，战斗日志需要用）
        verses_a_to_b = 1.0
        verses_b_to_a = 1.0
        if weapon_a:
            v = self._parse_verses(weapon_a['warhead'])
            verses_a_to_b = v[armor_idx_b] if armor_idx_b < len(v) else 1.0
        if weapon_b:
            v = self._parse_verses(weapon_b['warhead'])
            verses_b_to_a = v[armor_idx_a] if armor_idx_a < len(v) else 1.0

        # 护甲中文名（提前计算，战斗日志需要用）
        armor_cn_a = stats_a['armor_cn']
        armor_cn_b = stats_b['armor_cn']
        
        # ---- 逐帧模拟 ----
        MAX_FRAMES = 15 * 300  # 最多模拟 300 秒
        battle_log = []  # 战斗日志
        frame = 0
        kills_a = 0  # A方击杀数
        kills_b = 0  # B方击杀数
        
        # 记录初始状态
        battle_log.append(f'=== 战斗开始 ===')
        if not (stats_a['is_aircraft'] or stats_b['is_aircraft']):
            battle_log.append(f'初始间距: {INITIAL_GAP:.1f} 格（A射程:{range_a} + B射程:{range_b} + 安全距离:{SAFE_MARGIN}）')
            battle_log.append(f'双方开始向对方靠近...')
        battle_log.append(f'A方: {count_a}×{unit_a_id} (血量{stats_a["max_hp"]}, 护甲:{stats_a["armor_cn"]}, DPS:{dps_a_to_b:.1f})')
        battle_log.append(f'B方: {count_b}×{unit_b_id} (血量{stats_b["max_hp"]}, 护甲:{stats_b["armor_cn"]}, DPS:{dps_b_to_a:.1f})')
        if weapon_a:
            battle_log.append(f'A→B 单次伤害:{weapon_a["damage"]:.0f}×{int(weapon_a["burst"])} 护甲修正:{verses_a_to_b*100:.0f}% 实际每次:{weapon_a["damage"]*verses_a_to_b*weapon_a["burst"]:.1f}')
        if weapon_b:
            battle_log.append(f'B→A 单次伤害:{weapon_b["damage"]:.0f}×{int(weapon_b["burst"])} 护甲修正:{verses_b_to_a*100:.0f}% 实际每次:{weapon_b["damage"]*verses_b_to_a*weapon_b["burst"]:.1f}')
        battle_log.append(f'---')
        
        # 每隔 LOG_INTERVAL 秒记录一次战况快照
        LOG_INTERVAL_FRAMES = int(self.GAME_FPS * 3)  # 每3秒记录一次
        next_log_frame = LOG_INTERVAL_FRAMES
        
        # 记录是否已有任意单位进入射程（用于日志只打印一次）
        first_contact_logged = False
        
        while frame < MAX_FRAMES:
            alive_a = [u for u in team_a if u['alive']]
            alive_b = [u for u in team_b if u['alive']]
            
            if not alive_a or not alive_b:
                break
            
            # ---- 移动阶段：射程不够的单位向敌方靠近 ----
            for unit in alive_a:
                if unit['alive']:
                    move_towards_enemy(unit, team_b, 'left', frame)
            for unit in alive_b:
                if unit['alive']:
                    move_towards_enemy(unit, team_a, 'right', frame)
            
            # ---- 首次接触日志 ----
            if not first_contact_logged:
                any_in_range = any(
                    can_attack(u, find_nearest_target(u, team_b))
                    for u in alive_a
                    if u['weapon'] is not None and find_nearest_target(u, team_b) is not None
                ) or any(
                    can_attack(u, find_nearest_target(u, team_a))
                    for u in alive_b
                    if u['weapon'] is not None and find_nearest_target(u, team_a) is not None
                )
                if any_in_range:
                    time_sec = frame / self.GAME_FPS
                    battle_log.append(f'[{time_sec:.1f}s] 双方进入射程，战斗开始！')
                    first_contact_logged = True
            
            # ---- 攻击阶段 ----
            # A方每个存活单位攻击最近的B方单位
            for unit in alive_a:
                if not unit['alive']:
                    continue
                target = find_nearest_target(unit, team_b)
                if target is None:
                    continue
                if not can_attack(unit, target):
                    continue
                # 动态选择实际使用的武器，计算本帧伤害
                w = select_weapon(unit, target)
                if w is None:
                    continue
                unit_dps = self._calc_dps(w, target['armor_idx'])
                dmg = unit_dps / self.GAME_FPS if unit_dps > 0 else 0
                target['hp'] -= dmg
                if target['hp'] <= 0 and target['alive']:
                    target['alive'] = False
                    target['hp'] = 0
                    kills_a += 1
                    time_sec = frame / self.GAME_FPS
                    battle_log.append(f'[{time_sec:.1f}s] A方#{unit["index"]+1} 击杀 B方#{target["index"]+1}')

            # B方每个存活单位攻击最近的A方单位
            for unit in alive_b:
                if not unit['alive']:
                    continue
                target = find_nearest_target(unit, team_a)
                if target is None:
                    continue
                if not can_attack(unit, target):
                    continue
                # 动态选择实际使用的武器，计算本帧伤害
                w = select_weapon(unit, target)
                if w is None:
                    continue
                unit_dps = self._calc_dps(w, target['armor_idx'])
                dmg = unit_dps / self.GAME_FPS if unit_dps > 0 else 0
                target['hp'] -= dmg
                if target['hp'] <= 0 and target['alive']:
                    target['alive'] = False
                    target['hp'] = 0
                    kills_b += 1
                    time_sec = frame / self.GAME_FPS
                    battle_log.append(f'[{time_sec:.1f}s] B方#{unit["index"]+1} 击杀 A方#{target["index"]+1}')
            
            # 定期记录战况快照
            if frame == next_log_frame:
                time_sec = frame / self.GAME_FPS
                alive_cnt_a = sum(1 for u in team_a if u['alive'])
                alive_cnt_b = sum(1 for u in team_b if u['alive'])
                total_hp_a = sum(u['hp'] for u in team_a if u['alive'])
                total_hp_b = sum(u['hp'] for u in team_b if u['alive'])
                battle_log.append(f'[{time_sec:.0f}s] 战况: A方存活{alive_cnt_a}个(总血量{total_hp_a:.0f}) vs B方存活{alive_cnt_b}个(总血量{total_hp_b:.0f})')
                next_log_frame += LOG_INTERVAL_FRAMES
            
            frame += 1
        
        # ---- 统计结果 ----
        surviving_a = [u for u in team_a if u['alive']]
        surviving_b = [u for u in team_b if u['alive']]
        total_remaining_hp_a = sum(u['hp'] for u in surviving_a)
        total_remaining_hp_b = sum(u['hp'] for u in surviving_b)
        total_max_hp_a = stats_a['max_hp'] * count_a
        total_max_hp_b = stats_b['max_hp'] * count_b
        
        battle_time = frame / self.GAME_FPS
        
        if len(surviving_a) > 0 and len(surviving_b) == 0:
            winner = 'a'
        elif len(surviving_b) > 0 and len(surviving_a) == 0:
            winner = 'b'
        elif len(surviving_a) == 0 and len(surviving_b) == 0:
            winner = 'draw'
        else:
            # 超时，按剩余血量百分比判定
            pct_a = total_remaining_hp_a / total_max_hp_a if total_max_hp_a > 0 else 0
            pct_b = total_remaining_hp_b / total_max_hp_b if total_max_hp_b > 0 else 0
            if pct_a > pct_b:
                winner = 'a'
            elif pct_b > pct_a:
                winner = 'b'
            else:
                winner = 'draw'
        
        # 护甲修正值已在上方提前计算
        
        # 分析要点
        analysis = []
        analysis.append(f'护甲修正：A→B {verses_a_to_b*100:.0f}%（{armor_cn_b}），B→A {verses_b_to_a*100:.0f}%（{armor_cn_a}）')
        
        range_a = weapon_a['range'] if weapon_a else stats_a['range']
        range_b = weapon_b['range'] if weapon_b else stats_b['range']
        if range_a != range_b:
            if range_a > range_b:
                analysis.append(f'射程优势：A 射程更远（{range_a} vs {range_b}）')
            else:
                analysis.append(f'射程优势：B 射程更远（{range_b} vs {range_a}）')
        else:
            analysis.append(f'射程相同（{range_a}），同时开火')
        
        # 队形分析
        rows_a = math.ceil(count_a / ROW_WIDTH)
        rows_b = math.ceil(count_b / ROW_WIDTH)
        if rows_a > 1 or rows_b > 1:
            blocked_a = sum(1 for u in team_a if u['alive'] and u['weapon'] is not None
                          and not any(can_attack(u, e) for e in team_b if e['alive']))
            blocked_b = sum(1 for u in team_b if u['alive'] and u['weapon'] is not None
                          and not any(can_attack(u, e) for e in team_a if e['alive']))
            if rows_a > 1:
                analysis.append(f'A方排成{rows_a}行（每行{ROW_WIDTH}个），后排可能因射程不足无法攻击')
            if rows_b > 1:
                analysis.append(f'B方排成{rows_b}行（每行{ROW_WIDTH}个），后排可能因射程不足无法攻击')
        
        # 性价比分析
        cost_a = stats_a['cost']
        cost_b = stats_b['cost']
        total_cost_a = cost_a * count_a
        total_cost_b = cost_b * count_b
        if total_cost_a > 0 and total_cost_b > 0:
            analysis.append(f'总投入：A方 {int(total_cost_a)} vs B方 {int(total_cost_b)}')
            if winner == 'a' and total_cost_a <= total_cost_b:
                analysis.append('A方以更少或相同的投入获胜，性价比更高！')
            elif winner == 'b' and total_cost_b <= total_cost_a:
                analysis.append('B方以更少或相同的投入获胜，性价比更高！')
            elif winner == 'a' and total_cost_a > total_cost_b:
                analysis.append('A方虽然获胜，但投入更多')
            elif winner == 'b' and total_cost_b > total_cost_a:
                analysis.append('B方虽然获胜，但投入更多')
        
        # 计算单个单位的击杀时间（用于1v1兼容显示）
        kill_time_a = (stats_b['max_hp'] / dps_a_to_b) if dps_a_to_b > 0 else float('inf')
        kill_time_b = (stats_a['max_hp'] / dps_b_to_a) if dps_b_to_a > 0 else float('inf')
        
        # 胜方剩余血量百分比
        if winner == 'a':
            winner_remaining_hp = total_remaining_hp_a
            winner_remaining_pct = total_remaining_hp_a / total_max_hp_a * 100 if total_max_hp_a > 0 else 0
        elif winner == 'b':
            winner_remaining_hp = total_remaining_hp_b
            winner_remaining_pct = total_remaining_hp_b / total_max_hp_b * 100 if total_max_hp_b > 0 else 0
        else:
            winner_remaining_hp = 0
            winner_remaining_pct = 0
        
        return {
            'mode': '1v1' if (count_a == 1 and count_b == 1) else f'{count_a}v{count_b}',
            'count_a': count_a,
            'count_b': count_b,
            'unit_a': {
                'id': unit_a_id,
                'hp': stats_a['max_hp'],
                'armor': stats_a['armor'],
                'armor_cn': armor_cn_a,
                'dps': dps_a_to_b,
                'single_damage': f"{weapon_a['damage']:.0f}×{int(weapon_a['burst'])}" if weapon_a else '—',
                'weapon': (weapon_a['name'] + ('(副)' if weapon_a and weapon_a != stats_a['weapon'] else '')) if weapon_a else '无',
                'range': range_a,
                'kill_time': kill_time_a,
                'effective_kill_time': kill_time_a,
                'cost': cost_a,
                'verses_modifier': verses_a_to_b,
            },
            'unit_b': {
                'id': unit_b_id,
                'hp': stats_b['max_hp'],
                'armor': stats_b['armor'],
                'armor_cn': armor_cn_b,
                'dps': dps_b_to_a,
                'single_damage': f"{weapon_b['damage']:.0f}×{int(weapon_b['burst'])}" if weapon_b else '—',
                'weapon': (weapon_b['name'] + ('(副)' if weapon_b and weapon_b != stats_b['weapon'] else '')) if weapon_b else '无',
                'range': range_b,
                'kill_time': kill_time_b,
                'effective_kill_time': kill_time_b,
                'cost': cost_b,
                'verses_modifier': verses_b_to_a,
            },
            'winner': winner,
            'winner_remaining_hp': winner_remaining_hp,
            'winner_remaining_pct': winner_remaining_pct,
            'range_advantage_unit': None,
            'range_advantage_time': 0,
            'analysis': analysis,
            # 多v多专属数据
            'surviving_a': len(surviving_a),
            'surviving_b': len(surviving_b),
            'total_remaining_hp_a': total_remaining_hp_a,
            'total_remaining_hp_b': total_remaining_hp_b,
            'total_max_hp_a': total_max_hp_a,
            'total_max_hp_b': total_max_hp_b,
            'battle_time': battle_time,
            'kills_a': kills_a,
            'kills_b': kills_b,
            'battle_log': battle_log,
        }


# ============================================================
# 战斗结果展示面板
# ============================================================

class BattleResultPanel(QFrame):
    """模拟对战结果展示面板"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('BattleResultCard')
        self._setup_ui()

    def apply_visual_metrics(self, metrics):
        apply_page_layout_metrics(self.main_layout, metrics, margin=16, spacing=10)
        apply_control_metrics(self.log_toggle_btn, metrics, base_height=36,
                              base_font=10, min_width=140)
        for label in self.findChildren(QLabel):
            base_font = label.property('databaseBaseFont')
            if base_font is None:
                base_font = label.font().pointSizeF()
                if base_font <= 0:
                    base_font = 10.0
                label.setProperty('databaseBaseFont', float(base_font))
            font = label.font()
            font.setPointSizeF(metrics.scaled_font(float(base_font)))
            label.setFont(font)
        for progress in self.findChildren(QProgressBar):
            progress.setMinimumHeight(metrics.scaled_size(16))
        self.updateGeometry()
    
    def _setup_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(16, 12, 16, 12)
        self.main_layout.setSpacing(10)
        
        # 标题
        self.title_label = QLabel('模拟对战结果')
        self.title_label.setObjectName('BattleTitle')
        self.title_label.setAlignment(Qt.AlignCenter)
        self.main_layout.addWidget(self.title_label)
        
        # 模式信息标签
        self.mode_info_label = QLabel()
        self.mode_info_label.setObjectName('FormationLabel')
        self.mode_info_label.setAlignment(Qt.AlignCenter)
        self.main_layout.addWidget(self.mode_info_label)
        
        # 结论区域
        self.conclusion_label = QLabel()
        self.conclusion_label.setAlignment(Qt.AlignCenter)
        self.conclusion_label.setWordWrap(True)
        self.main_layout.addWidget(self.conclusion_label)
        
        # 双方数据对比区域
        self.data_layout = QHBoxLayout()
        self.data_layout.setSpacing(16)
        
        # 左侧（单位A）
        self.left_data = QVBoxLayout()
        self.left_data.setSpacing(4)
        self.data_layout.addLayout(self.left_data)
        
        # VS 分隔
        vs_label = QLabel('')
        vs_label.setAlignment(Qt.AlignCenter)
        vs_label.setStyleSheet('font: bold 22pt "Microsoft YaHei"; color: #FF8C42;')
        vs_label.setFixedWidth(40)
        self.data_layout.addWidget(vs_label)
        
        # 右侧（单位B）
        self.right_data = QVBoxLayout()
        self.right_data.setSpacing(4)
        self.data_layout.addLayout(self.right_data)
        
        self.main_layout.addLayout(self.data_layout)
        
        # 血量条区域
        self.hp_bar_layout = QHBoxLayout()
        self.hp_bar_layout.setSpacing(16)
        self.main_layout.addLayout(self.hp_bar_layout)
        
        # 分析要点
        self.analysis_layout = QVBoxLayout()
        self.analysis_layout.setSpacing(2)
        self.main_layout.addLayout(self.analysis_layout)
        
        # 战斗日志区域（可折叠）
        self.log_toggle_btn = QPushButton('展开战斗日志')
        self.log_toggle_btn.setObjectName('CompareBtn')
        self.log_toggle_btn.setFixedWidth(160)
        self.log_toggle_btn.setCursor(Qt.PointingHandCursor)
        self.log_toggle_btn.clicked.connect(self._toggle_log)
        self.log_toggle_btn.hide()
        self.main_layout.addWidget(self.log_toggle_btn, alignment=Qt.AlignCenter)
        
        self.log_container = QWidget()
        self.log_layout = QVBoxLayout(self.log_container)
        self.log_layout.setContentsMargins(8, 4, 8, 4)
        self.log_layout.setSpacing(1)
        self.log_container.hide()
        self.main_layout.addWidget(self.log_container)
        self._log_expanded = False
    
    def _clear_layout(self, layout):
        """清空布局中的所有控件"""
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())
    
    def _toggle_log(self):
        """切换战斗日志显示/隐藏"""
        self._log_expanded = not self._log_expanded
        if self._log_expanded:
            self.log_container.show()
            self.log_toggle_btn.setText('收起战斗日志')
        else:
            self.log_container.hide()
            self.log_toggle_btn.setText('展开战斗日志')

    def display_result(self, result, name_a, name_b):
        """展示模拟对战结果"""
        if result is None:
            self.conclusion_label.setText('无法模拟：缺少单位数据')
            self.conclusion_label.setObjectName('LoserLabel')
            self.conclusion_label.style().unpolish(self.conclusion_label)
            self.conclusion_label.style().polish(self.conclusion_label)
            return
        
        ua = result['unit_a']
        ub = result['unit_b']
        winner = result['winner']
        mode = result.get('mode', '1v1')
        count_a = result.get('count_a', 1)
        count_b = result.get('count_b', 1)
        is_multi = count_a > 1 or count_b > 1
        
        # 模式信息
        if is_multi:
            self.mode_info_label.setText(
                f'模式：{count_a} × {name_a}  vs  {count_b} × {name_b}  |  '
                f'战斗时长：{result.get("battle_time", 0):.1f}s'
            )
            self.mode_info_label.show()
        else:
            self.mode_info_label.hide()
        
        # 结论
        if winner == 'a':
            winner_name = name_a
            pct = result['winner_remaining_pct']
            if is_multi:
                surviving = result.get('surviving_a', 0)
                self.conclusion_label.setText(
                    f'{winner_name} 方获胜！存活 {surviving}/{count_a} 个，'
                    f'剩余总血量 {pct:.1f}%'
                )
            else:
                self.conclusion_label.setText(
                    f'{winner_name} 获胜！剩余 {pct:.1f}% 血量'
                )
            self.conclusion_label.setObjectName('WinnerLabel')
        elif winner == 'b':
            winner_name = name_b
            pct = result['winner_remaining_pct']
            if is_multi:
                surviving = result.get('surviving_b', 0)
                self.conclusion_label.setText(
                    f'{winner_name} 方获胜！存活 {surviving}/{count_b} 个，'
                    f'剩余总血量 {pct:.1f}%'
                )
            else:
                self.conclusion_label.setText(
                    f'{winner_name} 获胜！剩余 {pct:.1f}% 血量'
                )
            self.conclusion_label.setObjectName('WinnerLabel')
        else:
            self.conclusion_label.setText('势均力敌，同归于尽！')
            self.conclusion_label.setObjectName('BattleHighlight')
        
        self.conclusion_label.style().unpolish(self.conclusion_label)
        self.conclusion_label.style().polish(self.conclusion_label)
        
        # 清空旧数据
        self._clear_layout(self.left_data)
        self._clear_layout(self.right_data)
        self._clear_layout(self.hp_bar_layout)
        self._clear_layout(self.analysis_layout)
        self._clear_layout(self.log_layout)
        self.log_container.hide()
        self._log_expanded = False
        self.log_toggle_btn.setText('展开战斗日志')
        
        # 左侧数据（单位A）
        self._add_unit_data(self.left_data, name_a, ua, winner == 'a',
                           count=count_a if is_multi else None,
                           surviving=result.get('surviving_a') if is_multi else None)
        
        # 右侧数据（单位B）
        self._add_unit_data(self.right_data, name_b, ub, winner == 'b',
                           count=count_b if is_multi else None,
                           surviving=result.get('surviving_b') if is_multi else None)
        
        # 血量条
        self._add_hp_bars(result, name_a, name_b)
        
        # 分析要点
        for text in result['analysis']:
            lbl = QLabel(f'  💡 {text}')
            lbl.setObjectName('BattleDetail')
            lbl.setWordWrap(True)
            self.analysis_layout.addWidget(lbl)
        
        # 战斗日志（始终显示，公开对战过程）
        battle_log = result.get('battle_log', [])
        if battle_log:
            self.log_toggle_btn.show()
            # 默认展开战斗日志
            self._log_expanded = True
            self.log_container.show()
            self.log_toggle_btn.setText('收起战斗日志')
            # 最多显示前 100 条日志
            display_log = battle_log[:100]
            for log_text in display_log:
                log_lbl = QLabel(log_text)
                log_lbl.setObjectName('BattleLogLabel')
                log_lbl.setWordWrap(True)
                log_lbl.setMinimumWidth(200)
                self.log_layout.addWidget(log_lbl)
            if len(battle_log) > 100:
                more_lbl = QLabel(f'  ... 还有 {len(battle_log) - 100} 条日志未显示')
                more_lbl.setObjectName('BattleDetail')
                self.log_layout.addWidget(more_lbl)
        else:
            self.log_toggle_btn.hide()
    
    def _add_unit_data(self, layout, name, unit_data, is_winner, count=None, surviving=None):
        """添加单位的战斗数据"""
        # 名称
        icon = '🏆 ' if is_winner else '💀 '
        if count is not None:
            name_text = f'{icon}{name} ×{count}'
        else:
            name_text = f'{icon}{name}'
        name_lbl = QLabel(name_text)
        name_lbl.setObjectName('WinnerLabel' if is_winner else 'LoserLabel')
        name_lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(name_lbl)
        
        # 存活数量（多v多时显示）
        if count is not None and surviving is not None:
            surv_lbl = QLabel(f'存活：{surviving}/{count}')
            surv_lbl.setObjectName('BattleHighlight')
            surv_lbl.setAlignment(Qt.AlignCenter)
            layout.addWidget(surv_lbl)
        
        # 数据项
        data_items = [
            ('单血量', f"{int(unit_data['hp'])}"),
            ('护甲', f"{unit_data['armor_cn']}"),
            ('武器', f"{unit_data['weapon']}"),
            ('单次伤害', f"{unit_data.get('single_damage', '—')}"),
            ('DPS(每秒伤害)', f"{unit_data['dps']:.1f}"),
            ('射程', f"{unit_data['range']}"),
            ('1v1击杀时间', f"{unit_data['kill_time']:.1f}s" if unit_data['kill_time'] != float('inf') else '无法击杀'),
            ('护甲修正', f"{unit_data['verses_modifier']*100:.0f}%"),
            ('单价', f"{int(unit_data['cost'])}"),
        ]
        
        # 多v多时增加总DPS和总造价
        if count is not None:
            data_items.append(('DPS(满编)', f"{unit_data['dps'] * count:.1f}"))
            data_items.append(('总造价', f"{int(unit_data['cost'] * count)}"))
        
        for label, value in data_items:
            row = QHBoxLayout()
            lbl = QLabel(label)
            lbl.setObjectName('AttrLabel')
            lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            lbl.setWordWrap(True)
            lbl.setMinimumWidth(80)
            val = QLabel(value)
            val.setObjectName('AttrValue')
            val.setWordWrap(True)
            val.setMinimumWidth(60)
            row.addWidget(lbl)
            row.addWidget(val)
            
            container = QWidget()
            container.setLayout(row)
            layout.addWidget(container)
    
    def _add_hp_bars(self, result, name_a, name_b):
        """添加战后血量条（支持多v多总血量）"""
        ua = result['unit_a']
        ub = result['unit_b']
        winner = result['winner']
        count_a = result.get('count_a', 1)
        count_b = result.get('count_b', 1)
        is_multi = count_a > 1 or count_b > 1
        
        # 使用总血量
        if is_multi:
            max_hp_a = result.get('total_max_hp_a', ua['hp'])
            max_hp_b = result.get('total_max_hp_b', ub['hp'])
            remaining_hp_a = result.get('total_remaining_hp_a', 0)
            remaining_hp_b = result.get('total_remaining_hp_b', 0)
        else:
            max_hp_a = ua['hp']
            max_hp_b = ub['hp']
            remaining_hp_a = result['winner_remaining_hp'] if winner == 'a' else 0
            remaining_hp_b = result['winner_remaining_hp'] if winner == 'b' else 0
        
        # A 的血量条
        bar_a = QProgressBar()
        bar_a.setObjectName('HpBar')
        bar_a.setMaximum(int(max_hp_a) if max_hp_a > 0 else 1)
        bar_a.setValue(int(remaining_hp_a))
        label_a = f"{name_a}"
        if is_multi:
            label_a += f" ×{count_a}"
        bar_a.setFormat(f"{label_a}: {int(remaining_hp_a)}/{int(max_hp_a)}")
        if remaining_hp_a > 0:
            bar_a.setStyleSheet(bar_a.styleSheet() + """
                QProgressBar#HpBar::chunk { background-color: #3fb950; }
            """)
        else:
            bar_a.setStyleSheet(bar_a.styleSheet() + """
                QProgressBar#HpBar::chunk { background-color: #f85149; }
            """)
        self.hp_bar_layout.addWidget(bar_a)
        
        # B 的血量条
        bar_b = QProgressBar()
        bar_b.setObjectName('HpBar')
        bar_b.setMaximum(int(max_hp_b) if max_hp_b > 0 else 1)
        bar_b.setValue(int(remaining_hp_b))
        label_b = f"{name_b}"
        if is_multi:
            label_b += f" ×{count_b}"
        bar_b.setFormat(f"{label_b}: {int(remaining_hp_b)}/{int(max_hp_b)}")
        if remaining_hp_b > 0:
            bar_b.setStyleSheet(bar_b.styleSheet() + """
                QProgressBar#HpBar::chunk { background-color: #3fb950; }
            """)
        else:
            bar_b.setStyleSheet(bar_b.styleSheet() + """
                QProgressBar#HpBar::chunk { background-color: #f85149; }
            """)
        self.hp_bar_layout.addWidget(bar_b)
    
    def clear(self):
        """清空结果"""
        self.conclusion_label.clear()
        self.mode_info_label.clear()
        self._clear_layout(self.left_data)
        self._clear_layout(self.right_data)
        self._clear_layout(self.hp_bar_layout)
        self._clear_layout(self.analysis_layout)
        self._clear_layout(self.log_layout)
        self.log_container.hide()
        self.log_toggle_btn.hide()
        self._log_expanded = False


# ============================================================
# 搜索面板组件
# ============================================================

class UnitSearchPanel(QWidget):
    """单位搜索面板：搜索栏 + 下拉建议列表"""
    unitSelected = pyqtSignal(str)  # 发射选中的单位 ID

    def __init__(self, unit_index, placeholder='搜索单位名称或ID...', parent=None):
        super().__init__(parent)
        self.unit_index = unit_index  # [(unit_id, cn_name, type_key), ...]
        self._suggestion_host = None
        self._setup_ui(placeholder)
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(150)
        self._debounce_timer.timeout.connect(self._do_search)
        self._install_suggestion_host_filter()

    def _install_suggestion_host_filter(self):
        """Hide the top-level suggestion popup when its host window moves."""
        host = self.window()
        if host is self or host is self._suggestion_host:
            return
        if self._suggestion_host is not None:
            self._suggestion_host.removeEventFilter(self)
        self._suggestion_host = host
        host.installEventFilter(self)

    def apply_visual_metrics(self, metrics):
        self._theme_metrics = metrics
        apply_control_metrics(
            self.search_input, metrics, base_height=38, base_font=12,
            style_factory=lambda current: (
                'QLineEdit { font-size: %.6fpt; }'
                % current.scaled_font(12)))
        suggestion_font = self.suggestion_list.font()
        suggestion_font.setPointSizeF(metrics.scaled_font(12))
        self.suggestion_list.setFont(suggestion_font)
        self.suggestion_list.setMaximumHeight(metrics.scaled_size(520))
        self.suggestion_list.setSpacing(metrics.scaled_spacing(2))
        self.updateGeometry()

    def _hide_suggestions(self):
        self._debounce_timer.stop()
        self.suggestion_list.hide()

    def _setup_ui(self, placeholder):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.search_input = QLineEdit()
        self.search_input.setObjectName('SearchInput')
        self.search_input.setPlaceholderText(placeholder)
        self.search_input.setMinimumHeight(38)
        self.search_input.textChanged.connect(self._on_text_changed)
        self.search_input.returnPressed.connect(self._on_return)
        self.search_input.installEventFilter(self)
        layout.addWidget(self.search_input)

        # 下拉建议列表：作为顶层浮动窗口，不占用布局空间
        self.suggestion_list = QListWidget()
        self.suggestion_list.setObjectName('SuggestionList')
        self.suggestion_list.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint)
        self.suggestion_list.setMaximumHeight(520)
        self.suggestion_list.hide()
        self.suggestion_list.itemClicked.connect(self._on_item_clicked)
        # 浮动窗口不继承父组件QSS，需单独设置样式
        self.suggestion_list.setStyleSheet("""
            QListWidget {
                background: rgba(20,8,8,0.97);
                border: 1px solid rgba(200,60,60,0.35);
                border-radius: 10px;
                color: #e8e0d8;
                font: 12pt "Microsoft YaHei";
                padding: 6px;
                outline: none;
            }
            QListWidget::item {
                padding: 9px 14px;
                border-radius: 6px;
            }
            QListWidget::item:hover {
                background: rgba(180,30,30,0.40);
                color: #FFFFFF;
            }
            QListWidget::item:selected {
                background: rgba(200,40,40,0.70);
                color: #FFFFFF;
            }
        """)

    def _on_text_changed(self, text):
        self._debounce_timer.start()

    def _do_search(self):
        text = self.search_input.text().strip()
        self.suggestion_list.clear()
        if not text:
            self.suggestion_list.hide()
            return

        # OpenCC is optional and its conversion table can vary by version.
        # Keep the Apocalypse Tank's commonly entered name searchable even
        # when the installed converter does not map 启 <-> 啟.
        text_variants = {
            text,
            _to_traditional(text),
            text.replace('启', '啟'),
            text.replace('啟', '启'),
        }
        matches = []
        for unit_id, cn_name, type_key in self.unit_index:
            # 匹配 ID 或中文名（简体/繁体）
            if (_fuzzy_match(text, unit_id) or
                _fuzzy_match(text, cn_name) or
                any(_fuzzy_match(variant, cn_name) for variant in text_variants)):
                matches.append((unit_id, cn_name, type_key))
            if len(matches) >= 50:  # 限制建议数量
                break

        if matches:
            for index, (uid, name, tkey) in enumerate(matches, start=1):
                # IDs and internal type categories are useful for lookup but
                # should not clutter the search result shown to players.
                item = QListWidgetItem(f'{index}. {name}')
                item.setData(Qt.UserRole, uid)
                item.setData(Qt.UserRole + 1, name)
                self.suggestion_list.addItem(item)
            # 将浮动下拉列表定位到输入框正下方
            input_rect = self.search_input.rect()
            global_pos = self.search_input.mapToGlobal(input_rect.bottomLeft())
            self.suggestion_list.setGeometry(
                global_pos.x(), global_pos.y(),
                self.search_input.width(),
                min(520, self.suggestion_list.sizeHintForRow(0) * min(10, len(matches)) + 12)
            )
            self.suggestion_list.show()
            self.suggestion_list.raise_()
        else:
            self.suggestion_list.hide()

    def _on_item_clicked(self, item):
        unit_id = item.data(Qt.UserRole)
        self.search_input.setText(item.data(Qt.UserRole + 1))
        self._hide_suggestions()
        self.unitSelected.emit(unit_id)

    def _on_return(self):
        # 如果建议列表有内容，选第一个
        if self.suggestion_list.count() > 0:
            item = self.suggestion_list.item(0)
            unit_id = item.data(Qt.UserRole)
            self.search_input.setText(item.data(Qt.UserRole + 1))
            self._hide_suggestions()
            self.unitSelected.emit(unit_id)

    def eventFilter(self, obj, event):
        """输入框失焦时隐藏浮动下拉列表"""
        from PyQt5.QtCore import QEvent
        if obj is self._suggestion_host and event.type() in (QEvent.Move, QEvent.Hide):
            self._hide_suggestions()
        if obj is self.search_input and event.type() == QEvent.FocusOut:
            # 延迟隐藏，避免点击列表项时列表先消失导致点击失效
            QTimer.singleShot(150, self.suggestion_list.hide)
        return super().eventFilter(obj, event)

    def showEvent(self, event):
        # The panel may be reparented while an embedded page is recreated.
        self._install_suggestion_host_filter()
        super().showEvent(event)


class _SaveableRenderLabel(QLabel):
    """A rendered unit image that can be exported with a right click."""

    def mousePressEvent(self, event):
        if event.button() != Qt.RightButton:
            return super().mousePressEvent(event)
        pixmap = self.pixmap()
        if pixmap is None or pixmap.isNull():
            event.accept()
            return
        from PyQt5.QtWidgets import QMenu
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #1a1a2e;
                color: #FFD400;
                border: 1px solid #555555;
                font-size: 11pt;
            }
            QMenu::item:selected {
                background-color: #2a2a4e;
            }
        """)
        save_action = menu.addAction('保存图片')
        if menu.exec_(event.globalPos()) == save_action:
            self._save_pixmap(pixmap)
        event.accept()

    def _save_pixmap(self, pixmap):
        from PyQt5.QtWidgets import QFileDialog
        filename, _ = QFileDialog.getSaveFileName(
            self, '保存渲染图', 'unit_render.png', 'PNG 图片 (*.png)')
        if filename:
            if not filename.lower().endswith('.png'):
                filename += '.png'
            export_pixmap = QPixmap(pixmap.size())
            export_pixmap.fill(QColor('#0000FF'))
            painter = QPainter(export_pixmap)
            painter.drawPixmap(0, 0, pixmap)
            painter.end()
            export_pixmap.save(filename, 'PNG')


# ============================================================
# 单位属性卡片
# ============================================================

class UnitAttributeCard(QFrame):
    @staticmethod
    def _parse_weapon_verses(warhead_name, rulesmd_value):
        """Parse a warhead's Verses/EVerses into normalized armor multipliers."""
        if not warhead_name or not isinstance(rulesmd_value, dict):
            return [1.0] * 28
        warhead_info = rulesmd_value.get(warhead_name, {})
        if not warhead_info:
            target = str(warhead_name).lower()
            for key, value in rulesmd_value.items():
                if str(key).lower() == target:
                    warhead_info = value
                    break
        if not isinstance(warhead_info, dict):
            return [1.0] * 28
        normalized = {str(key).lower(): value for key, value in warhead_info.items()}
        verses = []
        for field in ('verses', 'everses'):
            raw = normalized.get(field, '')
            if not raw:
                continue
            for value in str(raw).split(','):
                try:
                    verses.append(float(value.strip().replace('%', '')) / 100.0)
                except (TypeError, ValueError):
                    verses.append(1.0)
        while len(verses) < 28:
            verses.append(1.0)
        return verses[:28]
    """单个单位的属性展示卡片"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('UnitCard')
        self._column_min_widths = (220, 440, 0)
        self._setup_ui()

    def apply_visual_metrics(self, metrics):
        gap = metrics.scaled_spacing
        self.main_layout.setContentsMargins(gap(16), gap(16), gap(16), gap(16))
        self.main_layout.setSpacing(gap(8))
        compact = self.name_label.styleSheet() == ''
        icon_side = metrics.scaled_size(60 if compact else 80)
        self.icon_label.setFixedSize(icon_side, icon_side)
        self.model_label.setMaximumWidth(metrics.scaled_size(240 if compact else 400))
        self._attrs_container.setMinimumWidth(metrics.scaled_size(220))
        self._weapons_container.setMinimumWidth(metrics.scaled_size(440))
        for table in self.findChildren(QTableWidget):
            font = table.font()
            font.setPointSizeF(metrics.scaled_font(10))
            table.setFont(font)
            table.verticalHeader().setDefaultSectionSize(
                max(metrics.scaled_size(28), table.fontMetrics().height() + gap(8)))
        self.updateGeometry()

    def _setup_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(16, 16, 16, 16)
        self.main_layout.setSpacing(8)

        # 头部：图标 + 名称
        header = QHBoxLayout()
        header.setSpacing(12)

        self.icon_label = QLabel()
        self.icon_label.setFixedSize(60, 60)
        self.icon_label.setAlignment(Qt.AlignCenter)
        self.icon_label.setStyleSheet(
            'background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 rgba(60,15,15,0.90),stop:1 rgba(30,8,8,0.90));'
            'border-radius: 10px; border: 1px solid rgba(255,150,80,0.30);'
        )
        header.addWidget(self.icon_label)

        name_layout = QVBoxLayout()
        name_layout.setSpacing(2)
        self.name_label = QLabel()
        self.name_label.setObjectName('UnitName')
        name_layout.addWidget(self.name_label)

        header.addLayout(name_layout)
        header.addStretch()
        self.main_layout.addLayout(header)

        # 模型展示区域（图标下方）
        # 用QWidget包装model_label并居中对齐，使其能够自适应容器宽度
        model_container = QWidget()
        model_container.setStyleSheet('background: transparent;')
        model_container.setAutoFillBackground(False)
        model_container_layout = QHBoxLayout(model_container)
        model_container_layout.setContentsMargins(0, 0, 0, 0)
        
        self.model_label = _SaveableRenderLabel()
        self.model_label.setAlignment(Qt.AlignCenter)
        self.model_label.setStyleSheet(
            'background: #0000FF; border-radius: 10px; border: 1px solid rgba(255,150,80,0.22); padding: 6px;'
        )
        self.model_label.setToolTip('右键保存渲染图')
        self.model_label.hide()  # 默认隐藏，有模型数据时才显示
        # 设置model_label的最大宽度为240，避免过度扩展
        self.model_label.setMaximumWidth(240)
        model_container_layout.addStretch()
        model_container_layout.addWidget(self.model_label)
        model_container_layout.addStretch()
        model_container.hide()
        self.main_layout.addWidget(model_container)
        self._model_container = model_container

        # 分割线
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet('background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 transparent,stop:0.3 rgba(255,150,80,0.35),stop:0.7 rgba(255,150,80,0.35),stop:1 transparent); max-height: 1px;')
        self.main_layout.addWidget(line)

        # 属性区 + 武器区 水平并排
        self._body_layout = QHBoxLayout()
        self._body_layout.setSpacing(16)
        self.main_layout.addLayout(self._body_layout)

        # 左列：基础属性网格
        self._attrs_container = QWidget()
        self._attrs_container.setStyleSheet('background: transparent;')
        self._attrs_container.setAutoFillBackground(False)
        self._attrs_container.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self._attrs_container.setMinimumWidth(220)
        attrs_col_layout = QVBoxLayout(self._attrs_container)
        attrs_col_layout.setContentsMargins(0, 0, 0, 0)
        attrs_col_layout.setSpacing(3)
        self.attrs_table = QTableWidget(0, 2)
        self.attrs_table.setHorizontalHeaderLabels(['属性', '数值'])
        self.attrs_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.attrs_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.attrs_table.verticalHeader().setVisible(False)
        self.attrs_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.attrs_table.setSelectionMode(QTableWidget.NoSelection)
        self.attrs_table.setObjectName('DatabaseTable')
        self.attrs_table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        attrs_col_layout.addWidget(QLabel('单位属性'))
        attrs_col_layout.addWidget(self.attrs_table)
        attrs_col_layout.addStretch()
        self._body_layout.addWidget(self._attrs_container, stretch=1)

        # 右列：武器区域
        self._weapons_container = QWidget()
        self._weapons_container.setStyleSheet('background: transparent;')
        self._weapons_container.setAutoFillBackground(False)
        self._weapons_container.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self._weapons_container.setMinimumWidth(440)
        weapons_col_layout = QVBoxLayout(self._weapons_container)
        weapons_col_layout.setContentsMargins(0, 0, 0, 0)
        weapons_col_layout.setSpacing(0)
        self.weapons_layout = QVBoxLayout()
        self.weapons_layout.setSpacing(3)
        weapons_col_layout.addLayout(self.weapons_layout)
        weapons_col_layout.addStretch()
        self._weapons_container.hide()  # 无武器时隐藏，避免空白
        self._body_layout.addWidget(self._weapons_container, stretch=1)
        self._armor_container = QWidget()
        self._armor_container.setStyleSheet('background: transparent;')
        armor_col_layout = QVBoxLayout(self._armor_container)
        armor_col_layout.setContentsMargins(0, 0, 0, 0)
        armor_col_layout.setSpacing(0)
        self.armor_layout = QVBoxLayout()
        self.armor_layout.setSpacing(3)
        armor_col_layout.addLayout(self.armor_layout)
        armor_col_layout.addStretch()
        self._armor_container.hide()
        self._body_layout.addWidget(self._armor_container, stretch=1)
        self._body_layout.setStretch(0, 1)
        self._body_layout.setStretch(1, 1)
        self._body_layout.setStretch(2, 1)
        self._body_layout.setAlignment(Qt.AlignTop)

        self.main_layout.addStretch()

    def set_compact(self, compact: bool):
        """切换紧凑/宽松模式（对比模式=紧凑，单独查看=宽松大字体）"""
        if compact:
            # 对比模式：恢复默认字体大小和渲染图尺寸
            self.name_label.setStyleSheet('')
            self.model_label.setMaximumWidth(240)
            self.model_label.setMaximumHeight(16777215)
            self.icon_label.setFixedSize(60, 60)
        else:
            # 宽松模式：放大字体和渲染图
            self.name_label.setStyleSheet('font: bold 20pt "Microsoft YaHei"; color: #FF8C42;')
            self.model_label.setMaximumWidth(400)
            self.model_label.setMaximumHeight(400)
            self.icon_label.setFixedSize(80, 80)

    def reflow_for_width(self, width):
        columns = [self._attrs_container, self._weapons_container,
                   self._armor_container]
        visible = [column for column in columns if not column.isHidden()]
        margins = self.main_layout.contentsMargins()
        required = sum(max(column.minimumWidth(), column.minimumSizeHint().width())
                       for column in visible)
        required += max(0, len(visible) - 1) * self._body_layout.spacing()
        required += margins.left() + margins.right() + 2 * self.frameWidth()
        direction = (QBoxLayout.TopToBottom if width < required
                     else QBoxLayout.LeftToRight)
        if self._body_layout.direction() != direction:
            self._body_layout.setDirection(direction)
            self.updateGeometry()
        # In stacked mode each section must be allowed to fit the card;
        # retaining desktop minima would make the scroll area wider than its
        # viewport.  Apply this every pass because theme metrics can restore
        # minima while the direction remains unchanged.
        for column, minimum in zip(columns, self._column_min_widths):
            column.setMinimumWidth(0 if direction == QBoxLayout.TopToBottom else minimum)

    def clear(self):
        """清空所有属性显示"""
        self.icon_label.clear()
        self.model_label.clear()
        self._model_container.hide()
        self.name_label.clear()
        self._weapons_container.hide()
        self._armor_container.hide()
        # 清空属性网格
        self.attrs_table.setRowCount(0)
        # 清空武器区域
        while self.weapons_layout.count():
            item = self.weapons_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                sub = item.layout()
                while sub.count():
                    si = sub.takeAt(0)
                    if si.widget():
                        si.widget().deleteLater()

        # 清理动态创建的护甲修正标题和表格，避免切换单位后累积旧控件。
        while self.armor_layout.count():
            item = self.armor_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                sub = item.layout()
                while sub.count():
                    si = sub.takeAt(0)
                    if si.widget():
                        si.widget().deleteLater()

    @staticmethod
    def _compute_unit_owners(unit_id, unit_info, rulesmd_value):
        """按照 helpers.py 中的逻辑计算单位的正确所属阵营
        
        账户：
            1. 从 owner 字段初始化 owners 集合
            2. 根据 prerequisite 通过 get_side 调整 owners
            3. 检查 requiredhouses 和 forbiddenhouses 进行交集/差运算
            4. 返回格式化的所属阵营字符串
        """
        if unit_id not in rulesmd_value:
            return ''
        
        # 定义阵营映射（来自 get_rulesmd_remapped_info）
        def get_side(value):
            base_name = {
                'power': 'all',
                'factory': 'thirdside',
                'barracks': 'nod',
                'proc': 'gdi',
                'radar': 'gdi',
                'tech': 'all',
                'nacnst': 'nod',
                'gacnst': 'gdi',
                'yacnst': 'thirdside',
                'cac01': 'middleest'
            }
            if value in base_name:
                return [base_name[value]]
            
            if value not in rulesmd_value:
                return []
            current_info = rulesmd_value[value]
            if 'prerequisite' not in current_info:
                return []
            
            # 递归遍历 prerequisite 中的所有依赖
            prerequisite_list = current_info['prerequisite'].split(',')
            output = []
            for p in prerequisite_list:
                result = get_side(p)
                if result:
                    output.extend(result)
            
            output = list(set(output))
            if 'all' in output and len(output) > 1:
                output.remove('all')
            return output
        
        # 从 rulesmd 中解析阵营对应关系
        sides = rulesmd_value.get('sides', {})
        sides = {key: set(value.split(',')) for key, value in sides.items()}
        all_countries = rulesmd_value.get('countries', {})
        owner_all_countries = set([value for value in all_countries.values()])
        
        # 初始化 owners
        owners = set()
        if 'owner' in unit_info and unit_info['owner']:
            owners = set(unit_info['owner'].split(','))
        
        # 根据 prerequisite 通过 get_side 调整
        side = get_side(unit_id)
        if side:
            if len(side) == 1:
                side_name = side[0]
                if side_name in sides:
                    side_countries = sides[side_name]
                    if owners:
                        owners &= side_countries
                        if len(owners) == 0:
                            owners = side_countries.copy()
                    else:
                        owners = side_countries.copy()
                else:
                    owners = set(side)
            else:
                # 多个 side 则归属为所有国家
                owners = owner_all_countries.copy()
        
        # 检查 requiredhouses - 只有指定房子可以建造
        if 'requiredhouses' in unit_info and unit_info['requiredhouses']:
            required = set(unit_info['requiredhouses'].split(','))
            owners &= required
        
        # 检查 forbiddenhouses - 指定房子不能建造
        if 'forbiddenhouses' in unit_info and unit_info['forbiddenhouses']:
            forbidden = set(unit_info['forbiddenhouses'].split(','))
            owners -= forbidden
        
        # 格式化返回结果
        if not owners:
            return ''
        
        # 清理空字符串
        owners = {o.strip() for o in owners if o.strip()}
        
        if len(owners) == len(owner_all_countries):
            return '全国家'
        
        return ','.join(sorted(owners))

    @staticmethod
    def _convert_owners_to_cn(owners_str, country_map):
        """将所属阵营从英文ID转换为中文名称
        
        参数:
            owners_str: 英文所属字符串，如 'usa,china' 或 '全国家'
            country_map: 国家ID到中文名的映射表
        
        返回:
            str: 中文所属字符串，如 '美国,中国'
        """
        if not owners_str or not country_map:
            return owners_str
        
        # 处理特殊值
        if owners_str == '全国家':
            return '全国家'
        
        # 逗号分隔的多个国家
        owners = owners_str.split(',')
        cn_names = []
        for owner in owners:
            owner = owner.strip().lower()
            if owner in country_map:
                cn_names.append(country_map[owner])
            else:
                cn_names.append(owner)
        
        return ','.join(cn_names)

    @staticmethod
    def _compute_unit_tech_level(unit_id, unit_info, rulesmd_value, tech_level_map):
        """计算单位的正确科技等级
        
        规则：
            1. 如果 techlevel == '-1'，则无法获取
            2. 否则查看 prerequisite，从 tech_level_map 中查询等级
            3. 如果有多个 prerequisite，取最高等级
        
        参数:
            unit_id: 单位ID
            unit_info: 单位的 rulesmd 信息字典
            rulesmd_value: 完整的 rulesmd 字典
            tech_level_map: {建筑ID_小写: 科技等级} 映射表
        
        返回:
            str: 科技等级字符串，如 'T3'；无法获取时返回空字符串
        """
        if not unit_info:
            return ''
        
        # 检查 techlevel 是否为 -1
        if unit_info.get('techlevel', '') == '-1':
            return ''
        
        # 读取 prerequisite 字段
        prerequisite_str = unit_info.get('prerequisite', '')
        if not prerequisite_str:
            return ''
        
        if not tech_level_map:
            return ''
        
        # 将 prerequisite 按逗号分隔成多个值
        prerequisites = [p.strip().lower() for p in prerequisite_str.split(',') if p.strip()]
        
        # 从映射表中查找每个 prerequisite 对应的等级
        tech_levels = []
        for prereq in prerequisites:
            if prereq in tech_level_map:
                tech_levels.append(tech_level_map[prereq])
        
        # 如果有多个等级，取最高的（按 T1 < T2 < T3 < ... 的顺序）
        if tech_levels:
            # 排序并取最后一个（最高的）
            sorted_levels = sorted(set(tech_levels), key=lambda x: int(x[1]))
            return sorted_levels[-1]
        
        return ''

    def display_unit(self, unit_id, cn_name, type_key, unit_info, rulesmd_value,
                     artmd_value, csf_value, icon_pixmap=None, compare_info=None,
                     model_pixmap=None, country_map=None, tech_level_map=None):
        """展示单位属性
        
        参数:
            compare_info: 对比单位的属性字典（用于高亮差异），可选
            model_pixmap: 步兵模型序列拼接图 QPixmap（可选）
            country_map: 国家ID到中文名的映射表，用于转换所属阵营显示
            tech_level_map: 科技等级映射表，用于计算单位的正确科技等级
        """
        self.clear()

        # 设置图标
        if icon_pixmap:
            icon_size = self.icon_label.width()
            self.icon_label.setPixmap(
                icon_pixmap.scaled(icon_size, icon_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )

        # 设置模型序列图
        if model_pixmap:
            # 根据当前模式（紧凑/宽松）动态决定最大展示尺寸
            max_size = self.model_label.maximumWidth()
            scaled = model_pixmap.scaled(max_size, max_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.model_label.setPixmap(scaled)
            self.model_label.show()
            self._model_container.show()
        else:
            self.model_label.hide()
            self._model_container.hide()

        # 设置名称
        self.name_label.setText(cn_name)

        # 展示基础属性
        row = 0
        tech_level = self._compute_unit_tech_level(unit_id, unit_info, rulesmd_value, tech_level_map)
        # unitlock used to be excluded from the database and was represented
        # by T100 as a sentinel. Eligible unitlock entries now display their
        # full attributes; their build tier is simply unknown.
        if tech_level == 'T100':
            tech_level = ''
        for attr_key, attr_label in UNIT_ATTRS:
            # 特殊处理 Owner 字段：使用正确计算的所属阵营，并转换为中文
            if attr_key == 'Owner':
                val = self._compute_unit_owners(unit_id, unit_info, rulesmd_value)
                if not val:
                    continue
                # 将英文阵营ID转换为中文
                if country_map:
                    display_val = self._convert_owners_to_cn(val, country_map)
                else:
                    display_val = val
            # 特殊处理 TechLevel 字段：根据 prerequisite 计算正确的科技等级
            elif attr_key == 'TechLevel':
                # tech_level = self._compute_unit_tech_level(unit_id, unit_info, rulesmd_value, tech_level_map)
                # 如果查询不到，显示"未知"而不是跳过
                display_val = tech_level if tech_level else '未知'
                val = display_val  # 为了后续比较和处理
            else:
                val = unit_info.get(attr_key.lower(), '')
                if not val:
                    continue
                
                # 格式化特殊值
                display_val = val
                if attr_key == 'Armor':
                    armor_key = canonical_armor_name(val, type_key)
                    display_val = ARMOR_CN_NAMES.get(armor_key, armor_key)
                elif attr_key == 'Locomotor': # 不显示移动方式了
                    display_val = _format_locomotor(val)
                elif attr_key in ('Turret', 'Crusher'):
                    display_val = '是' if val.lower() in ('yes', 'true') else '否'

            label_w = QLabel(attr_label)
            label_w.setObjectName('AttrLabel')
            label_w.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

            value_w = QLabel(str(display_val))
            # 对比高亮
            obj_name = 'AttrValue'
            if compare_info is not None:
                comp_val = compare_info.get(attr_key.lower(), '')
                my_num = _try_float(val)
                comp_num = _try_float(comp_val)
                if my_num is not None and comp_num is not None:
                    # 对于 Cost，越低越好
                    if attr_key in ('Cost', 'Soylent'):
                        if my_num < comp_num:
                            obj_name = 'AttrValueBetter'
                        elif my_num > comp_num:
                            obj_name = 'AttrValueWorse'
                    else:
                        if my_num > comp_num:
                            obj_name = 'AttrValueBetter'
                        elif my_num < comp_num:
                            obj_name = 'AttrValueWorse'

            value_w.setObjectName(obj_name)
            value_w.setWordWrap(True)

            self.attrs_table.insertRow(row)
            self.attrs_table.setItem(row, 0, QTableWidgetItem(attr_label))
            self.attrs_table.setItem(row, 1, QTableWidgetItem(str(display_val)))
            self.attrs_table.item(row, 0).setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.attrs_table.item(row, 1).setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.attrs_table.item(row, 1).setData(Qt.UserRole, obj_name)
            row += 1

        self.attrs_table.resizeRowsToContents()
        self.attrs_table.setFixedHeight(self.attrs_table.horizontalHeader().height() + sum(
            self.attrs_table.rowHeight(i) for i in range(self.attrs_table.rowCount())
        ) + 2)

        # 展示武器信息
        _has_weapon = False
        first_weapon_table = None
        first_modifier_table = None
        for weapon_key_label, weapon_field in [('主武器', 'primary'), ('副武器', 'secondary'),
                                                ('精英主武器', 'eliteprimary'), ('精英副武器', 'elitesecondary')]:
            weapon_name = unit_info.get(weapon_field, '')
            if not weapon_name:
                continue
            weapon_info = rulesmd_value.get(weapon_name, {})
            if not weapon_info:
                weapon_key = str(weapon_name).lower()
                weapon_info = rulesmd_value.get(weapon_key, {})
                if not weapon_info:
                    # Some INI loaders preserve section casing.
                    for section_name, section_data in rulesmd_value.items():
                        if str(section_name).lower() == weapon_key:
                            weapon_info = section_data
                            break
            if not weapon_info:
                continue
            _has_weapon = True

            # 武器基础属性表
            weapon_box = QWidget()
            weapon_box.setObjectName('WeaponGroup')
            weapon_box_layout = QVBoxLayout(weapon_box)
            weapon_box_layout.setContentsMargins(0, 0, 0, 0)
            weapon_box_layout.setSpacing(3)
            weapon_title_label = QLabel(weapon_key_label)
            weapon_box_layout.addWidget(weapon_title_label)
            w_table = QTableWidget(0, 2)
            w_table.setHorizontalHeaderLabels(['武器属性', '数值'])
            w_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
            w_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
            w_table.verticalHeader().setVisible(False)
            w_table.setEditTriggers(QTableWidget.NoEditTriggers)
            w_table.setSelectionMode(QTableWidget.NoSelection)
            w_table.setObjectName('DatabaseTable')
            w_table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            for w_attr_key, w_attr_label in WEAPON_ATTRS:
                w_val = weapon_info.get(w_attr_key.lower(), '')
                if not w_val:
                    continue
                r = w_table.rowCount()
                w_table.insertRow(r)
                w_table.setItem(r, 0, QTableWidgetItem(w_attr_label))
                w_table.setItem(r, 1, QTableWidgetItem(str(w_val)))

            # 计算并展示单次总伤害 = Damage × Burst
            w_damage = _try_float(weapon_info.get('damage', '0')) or 0
            w_burst = _try_float(weapon_info.get('burst', '1')) or 1
            w_rof = _try_float(weapon_info.get('rof', '60')) or 60
            if w_damage > 0:
                total_single_dmg = w_damage * w_burst
                r = w_table.rowCount()
                w_table.insertRow(r)
                w_table.setItem(r, 0, QTableWidgetItem('单次总伤害'))
                w_table.setItem(r, 1, QTableWidgetItem(f'{total_single_dmg:.0f} ({w_damage:.0f}×{int(w_burst)})'))

                # 计算并展示 DPS（不计护甲修正，Verses=100%）
                # 红警2 5速 60帧/秒，ROF 单位为逻辑帧
                _GAME_FPS = 60.0
                attack_interval = w_rof / _GAME_FPS
                if attack_interval > 0:
                    w_dps = total_single_dmg / attack_interval
                    r = w_table.rowCount()
                    w_table.insertRow(r)
                    w_table.setItem(r, 0, QTableWidgetItem('DPS（无护甲修正）'))
                    w_table.setItem(r, 1, QTableWidgetItem(f'{w_dps:.1f}'))

            weapon_box_layout.addWidget(w_table)
            w_table.resizeRowsToContents()
            if first_weapon_table is None:
                first_weapon_table = w_table
            verses = self._parse_weapon_verses(
                weapon_info.get('warhead', ''), rulesmd_value
            )
            armor_index_map = dict(ARMOR_INDEX_MAP)
            armor_types = rulesmd_value.get('armortypes', {}) if isinstance(rulesmd_value, dict) else {}
            if isinstance(armor_types, dict):
                for key, name in armor_types.items():
                    try:
                        armor_index_map[str(name).lower()] = 11 + int(key) - 1
                    except (TypeError, ValueError):
                        continue
            armor_groups = [('步兵重甲', ('flak', 'plate', 'flakantimind')), ('坦克轻甲', ('light', 'lightantimind')), ('坦克重甲', ('heavy', 'medium', 'heavyantimind', 'flametruck', 'yuritank')), ('混凝土建筑', ('concrete', 'techbuilding')), ('超重甲', ('herotank', 'superheavy')), ('空军重甲', ('aircraft',))]
            columns = 5
            armor_table = QTableWidget((len(ARMOR_DISPLAY_KEYS) + columns - 1) // columns, columns)
            armor_keys = [k for k in ARMOR_CN_NAMES if k != 'techbomb']
            armor_keys = ARMOR_DISPLAY_KEYS
            for pos, armor_key in enumerate(armor_keys):
                idx = armor_index_map.get(('medium' if armor_key == 'aircraft' else armor_key).lower(), 0)
                name = '步兵重甲' if armor_key == 'flak_plate' else ARMOR_CN_NAMES.get(armor_key.lower(), armor_key)
                value = f'{verses[idx] * 100:.0f}%'
                r, c = divmod(pos, columns)
                item = QTableWidgetItem(f'{name}\n{value}')
                item.setTextAlignment(Qt.AlignCenter)
                armor_table.setItem(r, c, item)
            armor_table.setHorizontalHeaderLabels(['护甲修正', '', '', '', ''])
            armor_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            armor_table.verticalHeader().setVisible(False)
            armor_table.setEditTriggers(QTableWidget.NoEditTriggers)
            armor_table.setSelectionMode(QTableWidget.NoSelection)
            armor_table.setObjectName('DatabaseTable')
            armor_table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            armor_keys = list(BASE_ARMOR_NAMES) + list(EXTRA_ARMOR_NAMES)
            for armor_key in armor_keys:
                idx = ARMOR_INDEX_MAP.get(armor_key.lower(), 0)
                continue
            # Keep each modifier table aligned with its corresponding weapon
            # table by reserving the same title-label row above it.
            # Use the same label content/font metrics as the weapon column;
            # hide only the text so the corresponding tables share its exact
            # title-row geometry.
            modifier_title_spacer = QLabel(weapon_key_label)
            modifier_title_spacer.setStyleSheet('color: transparent; background: transparent;')
            self.armor_layout.addWidget(modifier_title_spacer)
            self.armor_layout.addWidget(armor_table)
            armor_table.resizeRowsToContents()
            armor_table_height = armor_table.horizontalHeader().height() + sum(
                armor_table.rowHeight(i) for i in range(armor_table.rowCount())
            ) + 2
            armor_table.setFixedHeight(max(1, armor_table_height))
            # Reserve the same vertical row extent in the weapon column so
            # subsequent weapon groups align with their modifier tables.
            weapon_row_height = (modifier_title_spacer.sizeHint().height() +
                                 self.armor_layout.spacing() + armor_table.height())
            weapon_box.setFixedHeight(max(1, weapon_row_height))
            if first_modifier_table is None:
                first_modifier_table = armor_table
            self.weapons_layout.addWidget(weapon_box)

        if _has_weapon:
            self._weapons_container.show()
            self._armor_container.show()
            def _geometry_info(widget):
                if widget is None:
                    return 'None'
                geo = widget.geometry()
                return f'x={geo.x()}, y={geo.y()}, w={geo.width()}, h={geo.height()}'
            QTimer.singleShot(0, lambda: log_info(
                '[waw_database.py] final table geometry: '
                f'unit_attrs({_geometry_info(self.attrs_table)}), '
                f'first_weapon({_geometry_info(first_weapon_table)}), '
                f'first_modifier({_geometry_info(first_modifier_table)})',
                force=True,
            ))


# ============================================================
# WAW 数据库主窗口
# ============================================================

class WAWDatabaseWindow(QWidget):
    """WAW 数据库主窗口"""

    def set_embedded_mode(self, enabled=True):
        self._embedded_mode = bool(enabled)
        if self._embedded_mode:
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def apply_visual_metrics(self, metrics):
        self._theme_metrics = metrics
        if hasattr(self, '_root_layout'):
            apply_page_layout_metrics(self._root_layout, metrics,
                                      margin=16, spacing=10)
        for button in (getattr(self, 'compare_btn', None),
                       getattr(self, 'battle_btn', None)):
            if button is not None:
                apply_control_metrics(button, metrics, base_height=36,
                                      base_font=10, min_width=90)
        for search in (getattr(self, 'left_search', None),
                       getattr(self, 'right_search', None)):
            if search is not None:
                search.apply_visual_metrics(metrics)
        for content in (getattr(self, 'left_card', None),
                        getattr(self, 'right_card', None),
                        getattr(self, 'battle_result_panel', None)):
            hook = getattr(content, 'apply_visual_metrics', None)
            if callable(hook):
                hook(metrics)
        hint = getattr(self, 'empty_hint', None)
        if hint is not None:
            font = hint.font()
            font.setPointSizeF(metrics.scaled_font(13))
            hint.setFont(font)
        self.updateGeometry()

    def relayout_for_size(self, size):
        self.setMinimumSize(0, 0)
        for card in (getattr(self, 'left_card', None),
                     getattr(self, 'right_card', None)):
            if card is not None and not card.isHidden():
                card.reflow_for_width(max(0, size.width() // 2))

    def paint_shared_background(self, painter, top_offset=0, canvas_size=None):
        """Draw the database MIX background in embedded-page coordinates."""
        if not hasattr(self, '_options_bg_pixmap'):
            image_path = get_database_background_path()
            self._options_bg_pixmap = QPixmap(image_path) if image_path else QPixmap()
        if not self._options_bg_pixmap.isNull():
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            if canvas_size is None:
                canvas_size = self.size()
            painter.drawPixmap(
                QRect(0, -int(top_offset), canvas_size.width(), canvas_size.height()),
                self._options_bg_pixmap)
        else:
            painter.fillRect(self.rect(), QColor('#0d0d1a'))

    def paintEvent(self, event):
        painter = QPainter(self)
        embedded_offset = getattr(self, '_embedded_background_top_offset', 0)
        canvas_size = self.parentWidget().size() if embedded_offset and self.parentWidget() else None
        self.paint_shared_background(painter, embedded_offset, canvas_size)
        painter.end()

    def __init__(self, rulesmd_value, csf_value, artmd_value,
                 mix95=None, mix_cameo=None, mix_cameomd=None,
                 mix_sequence_list=None, unittem_pal=None, voxels_vpl=None, parent=None):
        super().__init__(parent)
        self.setProperty('responsivePageManaged', True)
        self.setObjectName('WAWDatabase')
        self.setWindowTitle('WAW 数据库')
        icon = QIcon("logo_trans.png")
        self.setWindowIcon(icon)
        # Page geometry is owned by the embedding host; keep only content
        # layouts/scroll areas responsible for their own minimum sizes.
        self.setMinimumSize(0, 0)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.rulesmd_value = rulesmd_value
        self.csf_value = csf_value
        self.artmd_value = artmd_value
        self.mix95 = mix95
        self.mix_cameo = mix_cameo
        self.mix_cameomd = mix_cameomd
        # 用于查找步兵序列 SHP 的 mix 列表（按优先级排列）
        self.mix_sequence_list = mix_sequence_list or []
        # 步兵 SHP 渲染用调色板（unittem.pal，从 ra2.mix/cache.mix 中提取）
        self.unittem_pal = unittem_pal
        # VXL 渲染用光照调色板（voxels.vpl，从 ra2.mix/local.mix 中提取）
        self.voxels_vpl = voxels_vpl

        self._icon_cache = {}
        self._model_cache = {}
        self._compare_mode = False
        self._current_unit_id = None
        self._compare_unit_id = None
        
        # 构建国家映射表（用于将国家ID转换为中文名）
        self._country_map = self._build_country_map()
        
        # 构建科技等级映射表（用于计算单位的正确科技等级）
        self._tech_level_map = self._build_tech_level_map()

        # 构建单位索引
        self.unit_index = self._build_unit_index()

        self._setup_ui()
        self.setStyleSheet(STYLESHEET)
        self._unit_scroll.viewport().installEventFilter(self)
        self.content_widget.installEventFilter(self)

    def eventFilter(self, watched, event):
        if event.type() in (QEvent.Resize, QEvent.LayoutRequest, QEvent.Show):
            if watched in (self._unit_scroll.viewport(), self.content_widget):
                cards = [card for card in (self.left_card, self.right_card)
                         if not card.isHidden()]
                margins = self.content_layout.contentsMargins()
                width = self._unit_scroll.viewport().width()
                width -= margins.left() + margins.right()
                width -= max(0, len(cards) - 1) * self.content_layout.spacing()
                for card in cards:
                    card.reflow_for_width(max(0, width // len(cards)))
        return super().eventFilter(watched, event)

    def _build_country_map(self):
        """构建国家ID到中文名称的映射表
        
        参照 playerinfo_system.parse_country_map 的逻辑：
        从 rulesmd 中的 countries 和 sides 解析国家信息，
        结合 csf 中的 name: 字段获取中文名称。
        
        返回:
            dict: {国家ID (小写): 中文名称}，如 {'usa': '美国', 'gdi': '全部盟军'}
        """
        country_map = {}
        
        # 添加阵营映射
        country_map['all'] = '全部'
        country_map['gdi'] = '全部盟军'
        country_map['nod'] = '全部苏军'
        country_map['thirdside'] = '全部尤里'
        
        # 从 countries 节解析单个国家
        if 'countries' in self.rulesmd_value:
            countries = self.rulesmd_value['countries']
            for cname in countries:
                # 跳过特殊的占位国家
                if cname in ['35', '36']:
                    continue
                country_id = countries[cname]
                if country_id not in self.rulesmd_value:
                    continue
                
                # 获取国家的 UIName
                ini_info = self.rulesmd_value[country_id]
                if 'uiname' not in ini_info:
                    continue
                    
                ui_name = ini_info['uiname']
                ui_name = ui_name.split(':')[-1]
                csf_key = f'name:{ui_name}'
                
                # 从 CSF 中查找中文名称
                if csf_key in self.csf_value:
                    csf_info = self.csf_value[csf_key]
                    country_map[country_id.lower()] = csf_info['text']
                else:
                    country_map[country_id.lower()] = country_id
        
        return country_map

    def _build_tech_level_map(self):
        """构建科技等级映射表
        
        从 rulesmd 中的 PrerequisitePower/Factory/Barracks/Proc/Radar/Tech 提取
        所有建筑的定义，建立反向映射表：{建筑ID (小写): 科技等级}
        
        科技等级规则：
            - T1: PROC（盟军重工）, BARRACKS（苏联重工）, NAWEAP等重工
            - T2: AMRADR（盟军空指部）, FRAR, GERR 等各国空指部
            - T3: GATECH（盟军科技中心）等技术建筑
            - T4-T6: 其他更高级建筑
            - Unknown: 找不到映射的单位
        
        返回:
            dict: {建筑ID_小写: '科技等级'}，如 {'gatech': 'T3', 'gapowr': 'T1'}
        """
        tech_level_map = {}
        
        # 定义科技等级顺序（从低到高）
        tech_levels = ['T1', 'T2', 'T3', 'T4', 'T5', 'T6']
        
        # Prerequisite* 字段对应的科技等级
        prerequisite_fields = {
            'prerequisitepower': 'T1',      # 电厂
            'prerequisitefactory': 'T1',    # 尤里重工
            'prerequisitesbarracks': 'T1',   # 苏联重工
            'prerequisiteproc': 'T1',       # 盟军重工
            'prerequisiteradar': 'T2',      # 盟军空指部（多种）
            'prerequisitetech': 'T1',       # 科技中心和兵营
        }
        t1list = ['power', 'factory', 'barracks', 'proc']
        t2list = ['radar','NAPSIS']
        t3list = ['tech','NATECH','GATECH']
        t4list = ['nanrct','alliedcalab','YRPPT','YATECH']
        t5list = ['GATNKSCH1', 'GATNKSCH2', 'GATNKSCH3', 'GATNKSCH4', 'GATNKSCH5']
        
        # 从 rulesmd 中扫描所有 Prerequisite* 字段
        for field_name, tech_level in prerequisite_fields.items():
            if field_name not in self.rulesmd_value['general']:
                continue
            
            # 该字段的值是逗号分隔的建筑ID列表
            building_list = self.rulesmd_value['general'][field_name]
            if isinstance(building_list, str):
                building_ids = [b.strip() for b in building_list.split(',') if b.strip()]
            else:
                building_ids = []
            
            # 将这些建筑ID映射到对应等级
            for building_id in building_ids:
                building_id_lower = building_id.lower()
                # 如果该建筑已有映射，则取较高的等级
                existing = tech_level_map.get(building_id_lower, 'Unknown')
                if existing == 'Unknown' or tech_levels.index(tech_level) > tech_levels.index(existing):
                    tech_level_map[building_id_lower] = tech_level
        for building_id in t1list:
            tech_level_map[building_id.lower()] = 'T1'
        for building_id in t2list:
            tech_level_map[building_id.lower()] = 'T2'
        for building_id in t3list:
            tech_level_map[building_id.lower()] = 'T3'
        for building_id in t4list:
            tech_level_map[building_id.lower()] = 'T4'
        for building_id in t5list:
            tech_level_map[building_id.lower()] = 'T5'
        tech_level_map['unitlock'] = 'T100'
        return tech_level_map

    def _build_unit_index(self):
        """构建单位索引列表: [(unit_id, cn_name, type_key), ...]"""
        log_info('[waw_database.py] WAWDatabase._build_unit_index: 开始构建单位索引')
        index = []
        type_keys = ['infantrytypes', 'vehicletypes', 'aircrafttypes', 'buildingtypes']

        def _get_display_name(unit_id, unit_info):
            ui_name = unit_info['uiname'].split(':')[-1]
            csf_key = f'name:{ui_name}'
            if csf_key in self.csf_value:
                return _normalize_unit_name(self.csf_value[csf_key]['text'])
            return unit_id

        # A unitlock entry is only useful to the database when it has its own
        # Chinese display name. Names already used by normal units would only
        # create duplicate search results, so collect them before indexing.
        non_unitlock_names = set()
        for type_key in type_keys:
            for unit_id in self.rulesmd_value.get(type_key, {}).values():
                unit_info = self.rulesmd_value.get(unit_id, {})
                if 'uiname' not in unit_info:
                    continue
                prereq_items = {
                    item.strip().lower()
                    for item in unit_info.get('prerequisite', '').split(',')
                    if item.strip()
                }
                if 'unitlock' not in prereq_items:
                    name = _get_display_name(unit_id, unit_info)
                    if _has_chinese_character(name):
                        non_unitlock_names.add(name)

        for type_key in type_keys:
            if type_key not in self.rulesmd_value:
                continue
            types_dict = self.rulesmd_value[type_key]
            for _, unit_id in types_dict.items():
                if unit_id not in self.rulesmd_value:
                    continue
                unit_info = self.rulesmd_value[unit_id]
                if 'uiname' not in unit_info:
                    continue
                cn_name = _get_display_name(unit_id, unit_info)
                prereq = unit_info.get('prerequisite', '')
                prereq_items = [p.strip().lower() for p in prereq.split(',') if p.strip()]
                if 'unitlock' in prereq_items:
                    uid_lower = unit_id.lower()
                    stripped = uid_lower.rstrip('0123456789')
                    if stripped.endswith('ai'):
                        continue
                    if (not _has_chinese_character(cn_name) or
                            cn_name in non_unitlock_names):
                        continue
                if unit_info.get('techlevel', '') == '-1':
                    continue
                # 注意：此前曾用 _compute_unit_tech_level 返回空字符串来过滤"科技等级未知"的单位，
                # 但该函数只识别常规阵营建筑（T1~T5 白名单），对 CAHERO02 这类特殊地图科技建筑
                # 会误判为未知（返回 ''），导致 YXW 等合法的特殊单位被错误过滤。
                # 现改为仅保留 techlevel == -1 这条游戏内明确禁用的硬性规则；
                # 科技等级无法识别时，display_unit 中会显示为"未知"，不影响搜索。

                index.append((unit_id, cn_name, type_key))

        # ---- 基于 UIName 的去重 ----
        # 很多 AI/战役变体（如 AGTNKITA、SNIPEITA 等）会共用主单位的 UIName 和贴图，
        # 在搜索结果里会出现一堆"灰熊坦克"重复项。这里按 UIName(cn_name) 做分组，
        # 每组选一个最优代表：优先 ID 不以常见变体后缀结尾，然后按 ID 长度/字典序最小。
        # 注意：UIName 全局唯一的单位（如 YXW）在分组中只有一个成员，不会被过滤。
        def _variant_score(uid):
            u = uid.lower()
            # 后缀命中的单位得分高（越不希望被选中）
            suffix_penalties = (
                ('ita', 3),
                ('ai', 2),
            )
            # 剥离末尾数字后判断
            stripped = u.rstrip('0123456789')
            score = 0
            for suf, pen in suffix_penalties:
                if stripped.endswith(suf):
                    score += pen
                    break
            # ID 越短越像"基准单位"
            score = score * 100 + len(u)
            return score

        grouped = {}
        for entry in index:
            uid, cn_name, type_key = entry
            grouped.setdefault(cn_name, []).append(entry)
        deduped = []
        for cn_name, entries in grouped.items():
            if len(entries) == 1:
                deduped.append(entries[0])
            else:
                best = min(entries, key=lambda e: _variant_score(e[0]))
                deduped.append(best)
        index = deduped

        log_info(f'[waw_database.py] WAWDatabase._build_unit_index: 单位索引构建完成，共 {len(index)} 个单位')
        return index

    def _get_unit_icon(self, unit_id):
        """获取单位图标 QPixmap（带缓存）"""
        if unit_id in self._icon_cache:
            return self._icon_cache[unit_id]

        pixmap = None
        try:
            unit_info = self.rulesmd_value.get(unit_id, {})
            art_key = unit_info.get('image', unit_id)
            art_info = self.artmd_value.get(art_key, {})
            cameo_name = art_info.get('cameo', None)
            if not cameo_name:
                art_info = self.artmd_value.get(unit_id, {})
                cameo_name = art_info.get('cameo', None)
            if not cameo_name:
                self._icon_cache[unit_id] = None
                return None

            img_array = get_shp_image(self.mix95, cameo_name, self.mix_cameo, self.mix_cameomd)
            if img_array is None:
                self._icon_cache[unit_id] = None
                return None

            h, w = img_array.shape[:2]
            if img_array.ndim == 3 and img_array.shape[2] == 3:
                bytes_per_line = 3 * w
                qimg = QImage(img_array.data, w, h, bytes_per_line, QImage.Format_RGB888)
                pixmap = QPixmap.fromImage(qimg)
            else:
                self._icon_cache[unit_id] = None
                return None
        except Exception as e:
            logging.warning(f'获取单位 {unit_id} 图标失败: {e}')
            pixmap = None

        self._icon_cache[unit_id] = pixmap
        return pixmap

    def _get_unit_model(self, unit_id, type_key=''):
        """获取单位的模型序列拼接图 QPixmap（带缓存）
        
        支持：
        - 步兵（infantrytypes）：从 SHP 序列提取 8 方向
        - 坦克/载具（vehicletypes）：从 VXL 模型渲染 8 方向
        """
        if unit_id in self._model_cache:
            return self._model_cache[unit_id]

        # 目前支持步兵和坦克/载具
        supported_types = ('infantrytypes', 'vehicletypes')
        if type_key not in supported_types:
            self._model_cache[unit_id] = None
            return None

        if not self.mix_sequence_list:
            self._model_cache[unit_id] = None
            return None

        pixmap = None
        try:
            img_array = None
            if type_key == 'infantrytypes':
                # 步兵：从 SHP 序列提取
                img_array = get_shp_sequence_image(
                    unit_id, self.mix_sequence_list,
                    self.artmd_value, self.rulesmd_value,
                    pal_data=self.unittem_pal
                )
            elif type_key == 'vehicletypes':
                # 坦克/载具：从 VXL 模型渲染
                img_array = get_vxl_sequence_image(
                    unit_id, self.mix_sequence_list,
                    self.artmd_value, self.rulesmd_value,
                    pal_data=self.unittem_pal,
                    vpl_data=self.voxels_vpl
                )

            if img_array is None:
                self._model_cache[unit_id] = None
                return None

            h, w = img_array.shape[:2]
            if img_array.ndim == 3 and img_array.shape[2] == 4:
                # RGBA 格式
                bytes_per_line = 4 * w
                qimg = QImage(img_array.data, w, h, bytes_per_line, QImage.Format_RGBA8888)
                pixmap = QPixmap.fromImage(qimg.copy())  # copy() 确保数据独立
            else:
                self._model_cache[unit_id] = None
                return None
        except Exception as e:
            log_warning(f'[waw_database.py] WAWDatabase._get_unit_model: 获取单位 {unit_id} 模型失败: {e}')
            logging.warning(f'获取单位 {unit_id} 模型失败: {e}')
            pixmap = None

        self._model_cache[unit_id] = pixmap
        return pixmap

    def _setup_ui(self):
        root_layout = QVBoxLayout(self)
        self._root_layout = root_layout
        root_layout.setContentsMargins(20, 16, 20, 16)
        root_layout.setSpacing(12)

        # ---- 标题栏 ----
        title_bar = QHBoxLayout()
        title_label = QLabel('WAW 数据库')
        title_label.setObjectName('PageTitle')
        title_bar.addWidget(title_label)

        subtitle = QLabel('查询并对比各类单位的详细属性')
        subtitle.setObjectName('PageSubtitle')
        title_bar.addWidget(subtitle)
        title_bar.addStretch()

        self.compare_btn = QPushButton('开启对比')
        self.compare_btn.hide()
        self.compare_btn.setCursor(Qt.PointingHandCursor)
        self.compare_btn.clicked.connect(self._toggle_compare)
        title_bar.addWidget(self.compare_btn)

        self.battle_btn = QPushButton('模拟对战')
        self.battle_btn.hide()
        self.battle_btn.setCursor(Qt.PointingHandCursor)
        self.battle_btn.clicked.connect(self._run_battle_simulation)
        self.battle_btn.hide()  # 仅在对比模式下显示
        title_bar.addWidget(self.battle_btn)

        root_layout.addLayout(title_bar)

        # ---- 对战模式选择区域 ----
        from PyQt5.QtWidgets import QComboBox, QSpinBox
        self.battle_mode_bar = QWidget()
        self.battle_mode_bar.setStyleSheet('background: transparent;')
        self.battle_mode_bar.setAutoFillBackground(False)
        battle_mode_layout = QHBoxLayout(self.battle_mode_bar)
        battle_mode_layout.setContentsMargins(0, 0, 0, 0)
        battle_mode_layout.setSpacing(12)

        mode_label = QLabel('对战模式：')
        mode_label.setStyleSheet(
            'background: transparent; color: #a09080; font: bold 12pt "Microsoft YaHei";')
        battle_mode_layout.addWidget(mode_label)

        self.battle_mode_combo = QComboBox()
        self.battle_mode_combo.setObjectName('BattleModeCombo')
        self.battle_mode_combo.addItem('1v1 单挑', '1v1')
        self.battle_mode_combo.addItem('等价对战', 'cost_equal')
        self.battle_mode_combo.addItem('自定义数量', 'custom')
        self.battle_mode_combo.currentIndexChanged.connect(self._on_battle_mode_changed)
        battle_mode_layout.addWidget(self.battle_mode_combo)

        # 等价对战倍率选择
        self.multiplier_label = QLabel('倍率：')
        self.multiplier_label.setStyleSheet(
            'background: transparent; color: #a09080; font: 12pt "Microsoft YaHei";')
        self.multiplier_label.hide()
        battle_mode_layout.addWidget(self.multiplier_label)

        self.multiplier_combo = QComboBox()
        self.multiplier_combo.setObjectName('MultiplierCombo')
        for m in [1, 2, 3, 5, 10, 20, 50]:
            self.multiplier_combo.addItem(f'{m}x', m)
        self.multiplier_combo.setCurrentIndex(1)  # 默认 2x
        self.multiplier_combo.hide()
        self.multiplier_combo.currentIndexChanged.connect(self._on_multiplier_changed)
        battle_mode_layout.addWidget(self.multiplier_combo)

        self.cost_info_label = QLabel()
        self.cost_info_label.setObjectName('FormationLabel')
        self.cost_info_label.hide()
        battle_mode_layout.addWidget(self.cost_info_label)

        # 自定义数量输入
        self.count_a_label = QLabel('A方数量：')
        self.count_a_label.setStyleSheet(
            'background: transparent; color: #a09080; font: 12pt "Microsoft YaHei";')
        self.count_a_label.hide()
        battle_mode_layout.addWidget(self.count_a_label)

        self.count_a_spin = QSpinBox()
        self.count_a_spin.setObjectName('CountSpin')
        self.count_a_spin.setRange(1, 100)
        self.count_a_spin.setValue(1)
        self.count_a_spin.hide()
        battle_mode_layout.addWidget(self.count_a_spin)

        self.count_b_label = QLabel('B方数量：')
        self.count_b_label.setStyleSheet(
            'background: transparent; color: #a09080; font: 12pt "Microsoft YaHei";')
        self.count_b_label.hide()
        battle_mode_layout.addWidget(self.count_b_label)

        self.count_b_spin = QSpinBox()
        self.count_b_spin.setObjectName('CountSpin')
        self.count_b_spin.setRange(1, 100)
        self.count_b_spin.setValue(1)
        self.count_b_spin.hide()
        battle_mode_layout.addWidget(self.count_b_spin)

        battle_mode_layout.addStretch()
        self.battle_mode_bar.hide()
        root_layout.addWidget(self.battle_mode_bar)

        # ---- 搜索区域 ----
        self.search_area = QHBoxLayout()
        self.search_area.setSpacing(16)

        # 左侧搜索面板
        left_search_container = QVBoxLayout()
        left_search_label = QLabel('搜索单位')
        left_search_label.setStyleSheet(
            'background: transparent; color: #FFB347; font: bold 12pt "Microsoft YaHei";')
        left_search_container.addWidget(left_search_label)
        self.left_search = UnitSearchPanel(self.unit_index, '输入单位名称或ID...')
        self.left_search.unitSelected.connect(self._on_left_unit_selected)
        left_search_container.addWidget(self.left_search)
        self.search_area.addLayout(left_search_container)

        # 右侧搜索面板（对比模式）
        self.right_search_container = QWidget()
        self.right_search_container.setStyleSheet('background: transparent;')
        self.right_search_container.setAutoFillBackground(False)
        right_layout = QVBoxLayout(self.right_search_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_search_label = QLabel('对比单位')
        right_search_label.setStyleSheet(
            'background: transparent; color: #FFB347; font: bold 12pt "Microsoft YaHei";')
        right_layout.addWidget(right_search_label)
        self.right_search = UnitSearchPanel(self.unit_index, '输入要对比的单位...')
        self.right_search.unitSelected.connect(self._on_right_unit_selected)
        right_layout.addWidget(self.right_search)
        self.right_search_container.hide()
        self.search_area.addWidget(self.right_search_container)

        root_layout.addLayout(self.search_area)

        # ---- 内容区域（滚动） ----
        self._unit_scroll = QScrollArea()
        self._unit_scroll.setWidgetResizable(True)
        self._unit_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self._unit_scroll.setAutoFillBackground(False)
        self._unit_scroll.viewport().setAutoFillBackground(False)
        self._unit_scroll.viewport().setAttribute(Qt.WA_TranslucentBackground)

        self.content_widget = QWidget()
        self.content_widget.setStyleSheet('background: transparent;')
        self.content_widget.setAutoFillBackground(False)
        self.content_layout = QHBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(16)

        # 左侧属性卡片
        self.left_card = UnitAttributeCard()
        self.left_card.hide()
        self.content_layout.addWidget(self.left_card)

        # 右侧属性卡片（对比模式）
        self.right_card = UnitAttributeCard()
        self.right_card.hide()
        self.content_layout.addWidget(self.right_card)

        # 空状态提示
        self.empty_hint = QLabel('在上方搜索栏输入单位名称或ID开始查询\n\n'
                                  '支持中文名称（自动繁简转换）和英文ID模糊搜索\n\n'
                                  '例如：灰熊坦克、MTNK、大兵、E1')
        self.empty_hint.setAlignment(Qt.AlignCenter)
        self.empty_hint.setStyleSheet(
            'background: transparent; color: rgba(160,144,128,0.55); '
            'font: 13pt "Microsoft YaHei"; padding: 60px;'
        )
        self.content_layout.addWidget(self.empty_hint)

        self._unit_scroll.setWidget(self.content_widget)

        # ---- 模拟对战结果面板（包裹在 QScrollArea 中，防止内容重叠）----
        self.battle_result_panel = BattleResultPanel()

        self._battle_scroll = QScrollArea()
        self._battle_scroll.setWidgetResizable(True)
        self._battle_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._battle_scroll.setAutoFillBackground(False)
        self._battle_scroll.viewport().setAutoFillBackground(False)
        self._battle_scroll.viewport().setAttribute(Qt.WA_TranslucentBackground)
        self._battle_scroll.setWidget(self.battle_result_panel)
        self._battle_scroll.hide()

        # ---- 用 QSplitter 将单位属性区和对战结果区上下分割，互不挤压 ----
        from PyQt5.QtWidgets import QSplitter
        self._main_splitter = QSplitter(Qt.Vertical)
        self._main_splitter.setAutoFillBackground(False)
        self._main_splitter.addWidget(self._unit_scroll)
        self._main_splitter.addWidget(self._battle_scroll)
        # 初始比例：单位属性占 60%，对战结果占 40%
        self._main_splitter.setStretchFactor(0, 6)
        self._main_splitter.setStretchFactor(1, 4)
        # 对战结果面板初始折叠（高度为0），显示时再展开
        self._main_splitter.setSizes([600, 0])
        root_layout.addWidget(self._main_splitter)

        # 初始化战斗模拟器
        self._battle_simulator = BattleSimulator(self.rulesmd_value)

    def _toggle_compare(self):
        """切换对比模式"""
        return
        self._compare_mode = not self._compare_mode
        if self._compare_mode:
            self.compare_btn.setText('关闭对比')
            self.compare_btn.setObjectName('CloseCompareBtn')
            # 切换 objectName 后必须重新 polish 才能让新样式生效
            self.compare_btn.style().unpolish(self.compare_btn)
            self.compare_btn.style().polish(self.compare_btn)
            self.right_search_container.show()
            self.right_card.show()
            self.battle_btn.show()
            self.battle_mode_bar.show()
            
            # 对比模式：两个卡片各占一半宽度
            # 设置 stretch 因子使两个卡片宽度相等
            self.content_layout.setStretchFactor(self.left_card, 1)
            self.content_layout.setStretchFactor(self.right_card, 1)
            # 设置最小宽度以防止过度压缩
            self.left_card.setMinimumWidth(300)
            self.right_card.setMinimumWidth(300)
            # 对比模式下切换为紧凑模式
            self.left_card.set_compact(True)
            self.right_card.set_compact(True)
        else:
            self.compare_btn.setText('开启对比')
            self.compare_btn.setObjectName('CompareBtn')
            # 切换 objectName 后必须重新 polish 才能让新样式生效
            self.compare_btn.style().unpolish(self.compare_btn)
            self.compare_btn.style().polish(self.compare_btn)
            self.right_search_container.hide()
            self.right_card.hide()
            self.right_card.clear()
            self._compare_unit_id = None
            self.battle_btn.hide()
            self.battle_mode_bar.hide()
            self._battle_scroll.hide()
            self._main_splitter.setSizes([600, 0])
            self.battle_result_panel.clear()
            
            # 单位模式：左侧卡片占满宽度
            self.content_layout.setStretchFactor(self.left_card, 1)
            self.content_layout.setStretchFactor(self.right_card, 0)
            self.left_card.setMinimumWidth(0)
            self.right_card.setMinimumWidth(0)
            # 单独模式下切换为宽松模式（大字体+大渲染图）
            self.left_card.set_compact(False)
            self.right_card.set_compact(False)
            
            # 刷新左侧（去掉对比高亮）
            if self._current_unit_id:
                self._display_unit(self._current_unit_id, 'left')
        # 刷新样式
        self.compare_btn.style().unpolish(self.compare_btn)
        self.compare_btn.style().polish(self.compare_btn)

    def _on_battle_mode_changed(self, index):
        return
        """对战模式切换"""
        mode = self.battle_mode_combo.currentData()
        # 隐藏所有模式专属控件
        self.multiplier_label.hide()
        self.multiplier_combo.hide()
        self.cost_info_label.hide()
        self.count_a_label.hide()
        self.count_a_spin.hide()
        self.count_b_label.hide()
        self.count_b_spin.hide()
        
        if mode == 'cost_equal':
            self.multiplier_label.show()
            self.multiplier_combo.show()
            self.cost_info_label.show()
            self._update_cost_info()
        elif mode == 'custom':
            self.count_a_label.show()
            self.count_a_spin.show()
            self.count_b_label.show()
            self.count_b_spin.show()

    def _on_multiplier_changed(self, index):
        """倍率变化时更新信息"""
        self._update_cost_info()

    def _update_cost_info(self):
        """更新等价对战的数量信息"""
        if not self._current_unit_id or not self._compare_unit_id:
            self.cost_info_label.setText('请先选择两个单位')
            return
        
        info_a = self.rulesmd_value.get(self._current_unit_id, {})
        info_b = self.rulesmd_value.get(self._compare_unit_id, {})
        cost_a = _try_float(info_a.get('cost', '0')) or 0
        cost_b = _try_float(info_b.get('cost', '0')) or 0
        
        if cost_a <= 0 or cost_b <= 0:
            self.cost_info_label.setText('单位造价为0，无法计算')
            return
        
        multiplier = self.multiplier_combo.currentData()
        # 使用最小公倍数确保双方总价完全相等
        import math
        lcm_cost = int(cost_a * cost_b / math.gcd(int(cost_a), int(cost_b)))
        budget = lcm_cost * multiplier
        count_a = int(budget / cost_a)
        count_b = int(budget / cost_b)
        total_a = int(count_a * cost_a)
        total_b = int(count_b * cost_b)
        
        # 获取中文名
        name_a = self._current_unit_id
        name_b = self._compare_unit_id
        for uid, name, _ in self.unit_index:
            if uid == self._current_unit_id:
                name_a = name
            if uid == self._compare_unit_id:
                name_b = name
        
        self.cost_info_label.setText(
            f'💰 总价 {total_a} → {count_a}×{name_a}(单价{int(cost_a)}) vs {count_b}×{name_b}(单价{int(cost_b)})'
        )

    def _get_battle_counts(self):
        """根据当前模式获取双方数量"""
        mode = self.battle_mode_combo.currentData()
        
        if mode == '1v1':
            return 1, 1
        elif mode == 'cost_equal':
            if not self._current_unit_id or not self._compare_unit_id:
                return 1, 1
            info_a = self.rulesmd_value.get(self._current_unit_id, {})
            info_b = self.rulesmd_value.get(self._compare_unit_id, {})
            cost_a = _try_float(info_a.get('cost', '0')) or 0
            cost_b = _try_float(info_b.get('cost', '0')) or 0
            if cost_a <= 0 or cost_b <= 0:
                return 1, 1
            import math
            multiplier = self.multiplier_combo.currentData()
            lcm_cost = int(cost_a * cost_b / math.gcd(int(cost_a), int(cost_b)))
            budget = lcm_cost * multiplier
            count_a = max(1, int(budget / cost_a))
            count_b = max(1, int(budget / cost_b))
            return count_a, count_b
        elif mode == 'custom':
            return self.count_a_spin.value(), self.count_b_spin.value()
        return 1, 1

    def _on_left_unit_selected(self, unit_id):
        self._current_unit_id = unit_id
        self.empty_hint.hide()
        self.left_card.show()
        self._display_unit(unit_id, 'left')
        # 更新等价对战信息
        if self.battle_mode_combo.currentData() == 'cost_equal':
            self._update_cost_info()
        # 自动触发模拟对战
        if self._compare_mode and self._current_unit_id and self._compare_unit_id:
            self._run_battle_simulation()

    def _on_right_unit_selected(self, unit_id):
        self._compare_unit_id = unit_id
        self._display_unit(unit_id, 'right')
        # 刷新左侧以显示对比高亮
        if self._current_unit_id:
            self._display_unit(self._current_unit_id, 'left')
        # 更新等价对战信息
        if self.battle_mode_combo.currentData() == 'cost_equal':
            self._update_cost_info()
        # 自动触发模拟对战
        if self._compare_mode and self._current_unit_id and self._compare_unit_id:
            self._run_battle_simulation()

    def _run_battle_simulation(self):
        """执行模拟对战"""
        return
        if not self._current_unit_id or not self._compare_unit_id:
            return
        
        count_a, count_b = self._get_battle_counts()
        log_info(f'[waw_database.py] WAWDatabase._run_battle_simulation: 开始模拟对战 {self._current_unit_id}({count_a}) vs {self._compare_unit_id}({count_b})', force=True)
        result = self._battle_simulator.simulate_battle(
            self._current_unit_id, self._compare_unit_id, count_a, count_b
        )
        
        # 获取中文名
        name_a = self._current_unit_id
        name_b = self._compare_unit_id
        for uid, name, _ in self.unit_index:
            if uid == self._current_unit_id:
                name_a = name
            if uid == self._compare_unit_id:
                name_b = name
        
        log_info(f'[waw_database.py] WAWDatabase._run_battle_simulation: 模拟对战完成 winner={result.get("winner") if result else "None"}')
        self.battle_result_panel.display_result(result, name_a, name_b)
        self._battle_scroll.show()
        # 展开对战结果区域，给予足够空间（上下各占一半）
        total = self._main_splitter.height()
        self._main_splitter.setSizes([max(200, total // 2), max(300, total // 2)])

    def _display_unit(self, unit_id, side='left'):
        """在指定侧展示单位属性"""
        unit_info = self.rulesmd_value.get(unit_id, {})
        if not unit_info:
            return

        # 查找中文名和类型
        cn_name = unit_id
        type_key = ''
        for uid, name, tkey in self.unit_index:
            if uid == unit_id:
                cn_name = name
                type_key = tkey
                break

        icon_pixmap = self._get_unit_icon(unit_id)
        model_pixmap = self._get_unit_model(unit_id, type_key)

        # 获取对比信息
        compare_info = None
        if self._compare_mode:
            if side == 'left' and self._compare_unit_id:
                compare_info = self.rulesmd_value.get(self._compare_unit_id, {})
            elif side == 'right' and self._current_unit_id:
                compare_info = self.rulesmd_value.get(self._current_unit_id, {})

        card = self.left_card if side == 'left' else self.right_card
        # 根据当前是否处于对比模式，应用紧凑/宽松样式
        card.set_compact(self._compare_mode)
        card.display_unit(
            unit_id, cn_name, type_key, unit_info,
            self.rulesmd_value, self.artmd_value, self.csf_value,
            icon_pixmap=icon_pixmap, compare_info=compare_info,
            model_pixmap=model_pixmap, country_map=self._country_map,
            tech_level_map=self._tech_level_map
        )
        # Weapon widgets are appended dynamically. Refresh the scroll
        # content after Qt has completed its layout pass so the final weapon
        # section is always reachable.
        QTimer.singleShot(0, self._refresh_unit_scroll_range)
        dispatcher = getattr(self, 'visual_dispatcher', None)
        if dispatcher is not None:
            QTimer.singleShot(0, dispatcher.request_refresh)
        QTimer.singleShot(100, self._refresh_unit_scroll_range)
        QTimer.singleShot(250, self._refresh_unit_scroll_range)

    def _refresh_unit_scroll_range(self):
        """Propagate dynamically added unit details to the vertical scrollbar."""
        if not hasattr(self, '_unit_scroll'):
            return
        self.content_layout.activate()
        self.left_card.updateGeometry()
        self.right_card.updateGeometry()
        visible_cards = [
            card for card in (self.left_card, self.right_card)
            if card.isVisible()
        ]
        card_heights = [card.sizeHint().height() for card in visible_cards]
        required_height = max(
            [self.content_layout.sizeHint().height()] + card_heights
        )
        # Some dynamically appended weapon grids can extend below the parent
        # card's cached size hint. Measure every non-hidden descendant of the
        # visible card directly so the scrollbar includes the true last row.
        for card in visible_cards:
            for child in card.findChildren(QWidget):
                if child.isHidden():
                    continue
                child_bottom = child.mapTo(
                    self.content_widget, child.rect().bottomLeft()).y() + 1
                required_height = max(required_height, child_bottom)
        # Leave a small trailing area so the last weapon row is not flush
        # against the viewport edge or obscured by a horizontal scrollbar.
        required_height += 200
        self.content_widget.setMinimumHeight(max(0, required_height))
        self.content_widget.updateGeometry()
        self._unit_scroll.widget().updateGeometry()


# ============================================================
# 独立运行入口（调试用）
# ============================================================

if __name__ == '__main__':
    import os
    from launcher_lib.utils.basereader import MixReader

    app = QApplication(sys.argv)

    mix = MixReader(open('expandmd99.mix', "rb").read())
    rulesmd_value = mix.findini('rulesmd.ini')
    artmd_value = mix.findini('artmd.ini')

    mix_lang = MixReader(open('langmd.mix', "rb").read())
    csf_value = mix_lang.findcsf('ra2md.csf')

    mix95 = MixReader(open('expandmd95.mix', "rb").read())
    lang_mix = MixReader(open('language.mix', "rb").read())
    mix_cameo = lang_mix.findmix('cameo.mix') if lang_mix else None
    mix_cameomd = mix_lang.findmix('cameomd.mix') if mix_lang else None

    mix_local = None
    if os.path.exists('ra2.mix'):
        ra2_mix = MixReader(open('ra2.mix', "rb").read())
        mix_local = ra2_mix.findmix('local.mix')

    mix_localmd = None
    if os.path.exists('ra2md.mix'):
        ra2md_mix = MixReader(open('ra2md.mix', "rb").read())
        mix_localmd = ra2md_mix.findmix('localmd.mix')

    mix_conquer = None
    if os.path.exists('ra2.mix'):
        try:
            ra2_mix_conquer = MixReader(open('ra2.mix', "rb").read())
            mix_conquer = ra2_mix_conquer.findmix('conquer.mix')
        except Exception as e:
            print(f'加载 conquer.mix 失败: {e}')

    mix_conqmd = None
    if os.path.exists('ra2md.mix'):
        try:
            ra2md_mix_conqmd = MixReader(open('ra2md.mix', "rb").read())
            mix_conqmd = ra2md_mix_conqmd.findmix('conqmd.mix')
        except Exception as e:
            print(f'加载 conqmd.mix 失败: {e}')

    # 从 ra2.mix -> cache.mix 中读取 unittem.pal
    unittem_pal = None
    if os.path.exists('ra2.mix'):
        try:
            ra2_mix_for_pal = MixReader(open('ra2.mix', "rb").read())
            mix_cache = ra2_mix_for_pal.findmix('cache.mix')
            if mix_cache:
                key = mix_cache.filename_to_key('unittem.pal')
                entry = mix_cache.hash_map.get(key)
                if entry:
                    pal_data = mix_cache.data[entry.offset: entry.offset + entry.size]
                    if len(pal_data) == 768:
                        unittem_pal = [(v & 63) << 2 for v in pal_data]
        except Exception as e:
            print(f'加载 unittem.pal 失败: {e}')

    # 从 ra2.mix -> local.mix 中读取 voxels.vpl
    voxels_vpl = None
    if os.path.exists('ra2.mix') and mix_local is not None:
        try:
            from launcher_lib.utils.basereader import load_vpl_from_bytes
            key = mix_local.filename_to_key('voxels.vpl')
            entry = mix_local.hash_map.get(key)
            if entry:
                vpl_bytes = mix_local.data[entry.offset: entry.offset + entry.size]
                voxels_vpl = load_vpl_from_bytes(vpl_bytes)
        except Exception as e:
            print(f'加载 voxels.vpl 失败: {e}')

    window = WAWDatabaseWindow(
        rulesmd_value, csf_value, artmd_value,
        mix95=mix95, mix_cameo=mix_cameo, mix_cameomd=mix_cameomd,
        mix_sequence_list=[m for m in [
            mix95, mix_cameo, mix_cameomd, mix_local, mix_localmd,
            mix_conquer, mix_conqmd
        ] if m is not None],
        unittem_pal=unittem_pal,
        voxels_vpl=voxels_vpl
    )
    window.show()
    sys.exit(app.exec_())
