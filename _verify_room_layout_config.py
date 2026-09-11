# -*- coding: utf-8 -*-
"""Offscreen verification for the room-page appearance config knobs.

Covers (all config-driven, launched offscreen):
  1. Map list item vertical padding (MULTIPLAYER_ROOM_MAP_LIST_ITEM_PADDING)
  2. Map/chat left-split ratio   (MULTIPLAYER_ROOM_LEFT_SPLIT_MAP_RATIO)
  3. Combo font width adaptation (MULTIPLAYER_ROOM_COMBO_FONT_WIDTH_FACTOR)
     plus the single-player-style fit guard on the country column.
"""
import os
import re
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtWidgets, QtGui
from PyQt5.QtWidgets import QStyle, QStyleOptionComboBox

from launcher_lib.core import config as launcher_config
from launcher_lib.core.config import PathConfig
from launcher_lib.ui import multiplayer_window as mp_mod
from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale

PASS, FAIL = [], []


def install_font(app):
    """Load a real CJK font so offscreen geometry matches the desktop app."""
    for path in ('C:/Windows/Fonts/msyh.ttc', 'C:/Windows/Fonts/msyh.ttf',
                 'C:/Windows/Fonts/simsun.ttc'):
        if os.path.exists(path):
            index = QtGui.QFontDatabase.addApplicationFont(path)
            families = QtGui.QFontDatabase.applicationFontFamilies(index)
            if families:
                app.setFont(QtGui.QFont(families[0], 10))
                print('FONT LOADED:', families[0])
                return families[0]
    print('FONT NOT LOADED')
    return None


def check(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('PASS  ' if cond else 'FAIL  ') + name +
          ('   | ' + str(detail) if detail else ''))


def build_room(app):
    mp_mod.create_qt_sound_pools = lambda *a, **k: ([], [])
    MultiPlayerWindow._start_room_discovery = lambda self: None
    MultiPlayerWindow._check_audio_allow = lambda self: False
    MultiPlayerWindow._start_ping_timer = lambda self: None
    MultiPlayerWindow._run_cpu_benchmark = lambda self: None
    cm = PathConfig().country_mapping
    room = MultiPlayerWindow(country_mapping=cm)
    room._net_check_timer.stop()
    room.map_list = [
        {'name': '测试地图 %d' % i, 'maxplayers': 8, 'gamemodes': []}
        for i in range(5)
    ]
    room._stacked.setCurrentWidget(room._room_page)
    room._is_host = True
    room._is_in_room = True
    room._refresh_player_grid()
    room._populate_room_map_list()
    # 与启动器宿主一致：先撑满窗口再 show，避免顶层分栏在默认小尺寸下
    # 进入 compact 模式后不再切回 splitter（离屏 QStackedWidget 不自动铺满）。
    room.resize(1366, 864)
    room._stacked.resize(1366, 864)
    room._room_page.resize(1366, 864)
    room.show()
    return room


def relayout(room, app, width, height):
    room.resize(width, height)
    # 真实启动器中宿主会把房间页 resize 到 contentsRect，这里等价模拟：
    # 否则 QStackedWidget 在离屏下不会把当前页撑满窗口。
    room._stacked.resize(width, height)
    room._room_page.resize(width, height)
    room.apply_visual_metrics(ThemeMetrics(VisualScale(height, room.logicalDpiY())))
    # 先激活页面布局，让顶层分栏拿到真实宽度，再按新几何重排。
    room._room_page.layout().activate()
    app.processEvents()
    for _ in range(5):
        room.relayout_for_size(room.size())
        app.processEvents()


def country_combo(room):
    return room._slot_rows[0]['country_combo']


def qss_font_px(combo):
    match = re.search(
        r'QComboBox\s*{\s*min-height:\s*0px;\s*padding:\s*0px;\s*'
        r'font-size:\s*(\d+)px', combo.styleSheet())
    return int(match.group(1)) if match else None


def edit_field_room(combo):
    option = QStyleOptionComboBox()
    combo.initStyleOption(option)
    rect = combo.style().subControlRect(
        QStyle.CC_ComboBox, option, QStyle.SC_ComboBoxEditField, combo)
    width = rect.width()
    if not combo.itemIcon(combo.currentIndex()).isNull():
        width -= combo.iconSize().width() + 4
    return width


def main():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    install_font(app)
    room = build_room(app)

    # ========== 1. 地图列表行间距 ==========
    launcher_config.MULTIPLAYER_ROOM_MAP_LIST_ROW_SPACING = 0
    relayout(room, app, 1366, 864)
    ml = room._room_map_list
    check('map-list-has-items', ml.count() >= 2, 'count=%d' % ml.count())
    rect0_p0 = ml.visualItemRect(ml.item(0))
    rect1_p0 = ml.visualItemRect(ml.item(1))
    gap_p0 = rect1_p0.top() - rect0_p0.bottom()

    launcher_config.MULTIPLAYER_ROOM_MAP_LIST_ROW_SPACING = 10
    relayout(room, app, 1366, 864)
    rect0_p10 = ml.visualItemRect(ml.item(0))
    rect1_p10 = ml.visualItemRect(ml.item(1))
    gap_p10 = rect1_p10.top() - rect0_p10.bottom()
    check('map-list-row-spacing-grows-gap',
          gap_p10 > gap_p0,
          'gap spacing0=%d spacing10=%d' % (gap_p0, gap_p10))
    check('map-list-setSpacing-applied',
          ml.spacing() >= 8,
          'actual spacing=%d' % ml.spacing())

    # ========== 2. 地图/聊天分栏比例 ==========
    for ratio in (0.3, 0.7):
        launcher_config.MULTIPLAYER_ROOM_LEFT_SPLIT_MAP_RATIO = ratio
        relayout(room, app, 1400, 900)
        sizes = room._room_left_splitter._splitter.sizes()
        actual = sizes[0] / float(sum(sizes)) if sum(sizes) else -1
        check('left-split-ratio-%.1f' % ratio,
              abs(actual - ratio) < 0.03,
              'actual=%.3f sizes=%s' % (actual, sizes))
    launcher_config.MULTIPLAYER_ROOM_LEFT_SPLIT_MAP_RATIO = 0.5

    # ========== 3. combo 字号宽度自适应 ==========
    combo = country_combo(room)
    combo.setCurrentText('苏维埃俄罗斯')
    relayout(room, app, 1366, 864)
    font_default = combo.font().pixelSize()
    check('default-combo-font-set', font_default > 0, 'font=%d' % font_default)
    check('default-qss-font-matches-widget', qss_font_px(combo) == font_default,
          'widget=%d qss=%s' % (font_default, qss_font_px(combo)))
    # 公式一致性：字号 = max(行高*系数, 国家列宽*宽度系数)（适配兜底未收缩时）。
    expected = max(
        max(1, round(combo.height()
                     * launcher_config.MULTIPLAYER_ROOM_COMBO_FONT_ROW_FACTOR)),
        max(1, round(combo.width()
                     * launcher_config.MULTIPLAYER_ROOM_COMBO_FONT_WIDTH_FACTOR)))
    check('combo-font-formula-consistent', font_default == expected,
          'font=%d expected=%d height=%d width=%d' % (
              font_default, expected, combo.height(), combo.width()))
    # 宽度系数放大 → 字号随之放大，证明宽度自适应链路生效（真实窗口中
    # 国家列会随窗口加宽，字号即随之增大）。
    launcher_config.MULTIPLAYER_ROOM_COMBO_FONT_WIDTH_FACTOR = 0.2
    relayout(room, app, 1366, 864)
    font_wide = combo.font().pixelSize()
    check('combo-font-width-factor-drives-size', font_wide > font_default,
          'default_factor font=%d factor0.2 font=%d' % (font_default, font_wide))
    launcher_config.MULTIPLAYER_ROOM_COMBO_FONT_WIDTH_FACTOR = 0.09
    relayout(room, app, 1366, 864)
    check('width-factor-restore', combo.font().pixelSize() == font_default,
          'after restore font=%d default=%d' % (combo.font().pixelSize(), font_default))

    # ========== 4. 国家列“放不下就收缩”兜底 ==========
    launcher_config.MULTIPLAYER_ROOM_COMBO_FONT_WIDTH_FACTOR = 0.3
    relayout(room, app, 1366, 864)
    fit_font = combo.font().pixelSize()
    fm = QtGui.QFontMetrics(combo.font())
    measure = getattr(fm, 'horizontalAdvance', None) or fm.width
    text_w = measure(combo.currentText() or '')
    cell_room = edit_field_room(combo)
    check('fit-guard-shrinks-oversized-font', fit_font < font_default * 2,
          'with WIDTH_FACTOR=0.3 font=%d (default font=%d)' % (fit_font, font_default))
    check('fit-guard-text-fits-cell', text_w <= cell_room,
          'text=%d room=%d font=%d' % (text_w, cell_room, fit_font))
    launcher_config.MULTIPLAYER_ROOM_COMBO_FONT_WIDTH_FACTOR = 0.09

    # 恢复普通比例后无副作用
    relayout(room, app, 1366, 864)
    check('width-factor-restore', combo.font().pixelSize() >= font_default,
          'after restore font=%d default=%d' % (combo.font().pixelSize(), font_default))

    room.hide()
    room.deleteLater()
    print('\n%d passed, %d failed' % (len(PASS), len(FAIL)))
    if FAIL:
        print('FAILED: %s' % ', '.join(FAIL))
        sys.exit(1)
    print('ALL CHECKS PASSED')


if __name__ == '__main__':
    main()
