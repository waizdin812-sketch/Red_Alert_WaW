# -*- coding: utf-8 -*-
"""
单人设置页面（QWidget）

包含地图随机策略、国家随机策略等全部 UI 与状态管理。
通过 close_requested 信号通知父窗口关闭本页面。
"""
from PyQt5 import QtCore
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QRadioButton, QCheckBox, QPushButton,
    QScrollArea, QFrame, QSpacerItem, QSizePolicy
)
from PyQt5.QtGui import QFont
import re
from launcher_lib.core import config


def country_side_for_id(country_id):
    try:
        country_id = int(country_id)
    except (TypeError, ValueError):
        return 'other'
    if country_id <= 4 or 12 <= country_id <= 20:
        return 'allies'
    if 5 <= country_id <= 8 or 21 <= country_id <= 30:
        return 'soviet'
    if 9 <= country_id <= 11:
        return 'yuri'
    return 'other'
from launcher_lib.ui.metrics_widgets import apply_control_metrics, apply_page_layout_metrics
from launcher_lib.ui.page_contract import ResponsivePage


class SinglePlayerSettings(ResponsivePage):
    """抽离的随机设置页面 — 自己管状态，通知父窗口关闭。"""

    close_requested = pyqtSignal()

    def _apply_subpage_font_scale(self):
        reduction = int(config.SINGLEPLAYER_SUBPAGE_FONT_REDUCTION)
        for widget in self.findChildren(QWidget):
            # Action buttons use the shared launcher button font calculation;
            # the subpage content reduction must not shrink them again.
            if isinstance(widget, QPushButton):
                continue
            base_font = getattr(widget, '_subpage_base_font', None)
            if base_font is None:
                base_font = QFont(widget.font())
                widget._subpage_base_font = base_font
            font = QFont(base_font)
            if font.pixelSize() > 0:
                font.setPixelSize(max(1, font.pixelSize() - reduction))
            elif font.pointSize() > 0:
                font.setPointSize(max(1, font.pointSize() - reduction))
            widget.setFont(font)

    def apply_visual_metrics(self, metrics):
        self._theme_metrics = metrics
        for button in (getattr(self, '_cancel_btn', None),
                       getattr(self, '_confirm_btn', None)):
            if button is not None:
                apply_control_metrics(button, metrics, base_height=45,
                                      base_font=13, min_width=120)
        if hasattr(self, '_page_layout'):
            apply_page_layout_metrics(self._page_layout, metrics, margin=20,
                                      spacing=12)
        self.relayout_for_size(self.size())
        self.updateGeometry()

    def relayout_for_size(self, size):
        self.setMinimumSize(0, 0)
        title_font = self._title_label.font()
        title_font.setPointSize(int(config.SINGLEPLAYER_SUBPAGE_TITLE_FONT_SIZE))
        self._title_label.setFont(title_font)
        action_height = max(config.SINGLEPLAYER_ACTION_HEIGHT_MIN,
                            config.SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN,
                            round(min(size.height() / config.SINGLEPLAYER_ACTION_HEIGHT_HEIGHT_DIVISOR,
                                      size.width() / config.SINGLEPLAYER_ACTION_HEIGHT_WIDTH_DIVISOR)
                                  * config.SINGLEPLAYER_ACTION_HEIGHT_FACTOR))
        button_width = max(int(config.SINGLEPLAYER_ACTION_BUTTON_WIDTH),
                           round(size.width() * float(config.SINGLEPLAYER_ACTION_BUTTON_WIDTH_FACTOR)))
        gap = max(1, round(min(size.width() / config.SINGLEPLAYER_LAYOUT_MARGIN_WIDTH_DIVISOR,
                               size.height() / config.SINGLEPLAYER_LAYOUT_MARGIN_HEIGHT_DIVISOR)
                           / config.SINGLEPLAYER_LAYOUT_GAP_DIVISOR))
        row = max(3, int((size.height() - config.SINGLEPLAYER_ROW_RESERVED_HEIGHT
                          - config.SINGLEPLAYER_ROW_RESERVED_GAPS * gap) / config.SINGLEPLAYER_ROW_COUNT))
        pixels = max(1, int(min(row * config.SINGLEPLAYER_FONT_ROW_FACTOR,
                                size.width() * (1 - config.SINGLEPLAYER_MAP_WIDTH_RATIO)
                                / config.SINGLEPLAYER_FONT_WIDTH_DIVISOR)))
        for button in (getattr(self, '_cancel_btn', None), getattr(self, '_confirm_btn', None)):
            if button is None:
                continue
            button.setFixedSize(button_width, action_height)
            button.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            font = button.font()
            metrics = getattr(self, '_theme_metrics', None)
            font.setPointSizeF(metrics.scaled_font(15) if metrics is not None else 15.0)
            button.setFont(font)
            button.setStyleSheet(re.sub(r'font-size:\s*[\d.]+(?:pt|px)',
                                        'font-size: %.6fpt' % font.pointSizeF(),
                                        button.styleSheet()))
            button.setStyleSheet(re.sub(r'border-radius:\s*\d+px',
                                        f'border-radius: {int(config.SINGLEPLAYER_ACTION_BUTTON_BORDER_RADIUS)}px',
                                        button.styleSheet()))
        if hasattr(self, '_button_layout'):
            self._button_layout.setSpacing(int(config.SINGLEPLAYER_ACTION_BUTTON_SPACING))
        self._apply_subpage_font_scale()
        if size.width() < 700:
            for grid in getattr(self, '_option_grids', []):
                grid.setHorizontalSpacing(4)
        else:
            for grid in getattr(self, '_option_grids', []):
                grid.setHorizontalSpacing(10)

    MAP_RANDOM_MODES = {'all', '2', '3', '4', '5', '6', '7', '8'}
    COUNTRY_RANDOM_MODES = {
        'all', 'allies', 'soviet', 'yuri', 'allies_yuri',
        'soviet_yuri', 'custom',
    }

    def __init__(self, country_mapping, country_side_map,
                 country_id_to_name, max_country_id, user_config=None,
                 parent=None, game_root=None):
        super().__init__(parent)
        self._game_root = game_root
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.country_mapping = country_mapping
        self._country_side_map = country_side_map
        self._country_id_to_name = country_id_to_name
        self._max_country_id = max_country_id
        self._user_config = user_config

        # ── 状态（供父窗口轮询） ──
        state = read_random_settings(user_config, country_mapping)
        self.map_random_mode = state.map_random_mode
        self.country_random_mode = state.country_random_mode
        self.country_random_custom_pool = state.country_random_custom_pool

        self._init_ui()

    def _config_get(self, key, default):
        if self._user_config is None:
            return default
        return self._user_config.get(key, default)

    def _save_preference(self, key, value):
        if self._user_config is None:
            return
        self._user_config.set(key, value)
        self._user_config.save_if_dirty()

    def _set_map_random_mode(self, mode):
        self.map_random_mode = mode
        self._save_preference('singleplayer_random_map_mode', mode)

    def _set_country_random_mode(self, mode):
        self.country_random_mode = mode
        if hasattr(self, '_custom_country_grid'):
            self._custom_country_grid.setVisible(mode == 'custom')
        self._save_preference('singleplayer_random_country_mode', mode)

    def _set_custom_country_enabled(self, country_name, enabled):
        if enabled and country_name not in self.country_random_custom_pool:
            self.country_random_custom_pool.append(country_name)
        elif not enabled and country_name in self.country_random_custom_pool:
            self.country_random_custom_pool.remove(country_name)
        self._save_preference(
            'singleplayer_random_country_pool',
            list(self.country_random_custom_pool),
        )

    # ---------- public ----------
    def reset(self):
        """将随机设置恢复到默认值。"""
        self.map_random_mode = 'all'
        self.country_random_mode = 'all'
        self.country_random_custom_pool.clear()
        if hasattr(self, '_map_radios'):
            self._map_radios['all'].setChecked(True)
        if hasattr(self, '_country_radios'):
            self._country_radios['all'].setChecked(True)
        if hasattr(self, '_custom_country_cbs'):
            for cb in self._custom_country_cbs.values():
                cb.setChecked(False)
        if hasattr(self, '_custom_country_grid'):
            self._custom_country_grid.setVisible(False)

    # ---------- UI ----------
    def _init_ui(self):
        vbox = QVBoxLayout(self)
        self._page_layout = vbox
        self._option_grids = []
        vbox.setContentsMargins(40, 30, 40, 30)
        vbox.setSpacing(20)

        # 标题
        title = QLabel("设置")
        self._title_label = title
        title.setFont(QFont("SimSun", config.SINGLEPLAYER_SUBPAGE_TITLE_FONT_SIZE, QFont.Bold))
        title.setStyleSheet("color: #FFD400; background: transparent;")
        title.setAlignment(Qt.AlignCenter)
        vbox.addWidget(title)

        # 可滚动内容
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background: transparent;")
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.setSpacing(18)

        # 区域1：地图随机
        scroll_layout.addWidget(self._build_map_random_section())

        # 区域2：国家随机
        scroll_layout.addWidget(self._build_country_random_section())

        if self._game_root is not None:
            from launcher_lib.ui.game_preferences import GamePreferences
            self.game_preferences = GamePreferences(self._game_root, self)
            scroll_layout.addWidget(self.game_preferences)

        scroll_layout.addStretch()
        scroll.setWidget(scroll_content)
        vbox.addWidget(scroll, 1)

        # 底部按钮
        vbox.addLayout(self._build_button_row())

    def _build_map_random_section(self):
        group = self.build_option_group(
            "地图随机设置",
            "选择地图随机的范围，开启地图随机后程序将自动从符合条件的池中抽取一张地图。")
        self._map_radios = {}
        map_opts = [
            ('all', '随机全部（默认）'),
            ('2',   '随机2人图'),
            ('3',   '随机3人图'),
            ('4',   '随机4人图'),
            ('5',   '随机5人图'),
            ('6',   '随机6人图'),
            ('7',   '随机7人图'),
            ('8',   '随机8人图'),
        ]
        grid = QGridLayout()
        self._option_grids.append(grid)
        grid.setSpacing(10)
        for i, (mode, label) in enumerate(map_opts):
            rb = QRadioButton(label)
            rb.setFont(QFont("SimSun", 12))
            rb.setStyleSheet(
                "QRadioButton { color: #e0e0e0; spacing: 8px; }"
                "QRadioButton::indicator { width: 16px; height: 16px; }"
                "QRadioButton:checked { color: #FFD400; font-weight: bold; }")
            if mode == self.map_random_mode:
                rb.setChecked(True)
            rb.toggled.connect(
                lambda checked, m=mode: self._set_map_random_mode(m)
                if checked else None)
            self._map_radios[mode] = rb
            grid.addWidget(rb, i // 2, i % 2)
        group.layout().addLayout(grid)
        return group

    def _build_country_random_section(self):
        group = self.build_option_group(
            "国家随机设置",
            "选择玩家国家的随机范围。自定义模式下可以自己挑选加入随机池的国家。")
        self._country_radios = {}
        country_opts = [
            ('all',         '随机全部（默认）'),
            ('allies',      '随机盟军'),
            ('soviet',      '随机苏军'),
            ('yuri',        '随机尤里'),
            ('allies_yuri', '随机盟军和尤里'),
            ('soviet_yuri', '随机苏军和尤里'),
            ('custom',      '自定义随机池'),
        ]
        grid = QGridLayout()
        self._option_grids.append(grid)
        grid.setSpacing(10)
        for i, (mode, label) in enumerate(country_opts):
            rb = QRadioButton(label)
            rb.setFont(QFont("SimSun", 12))
            rb.setStyleSheet(
                "QRadioButton { color: #e0e0e0; spacing: 8px; }"
                "QRadioButton::indicator { width: 16px; height: 16px; }"
                "QRadioButton:checked { color: #FFD400; font-weight: bold; }")
            if mode == self.country_random_mode:
                rb.setChecked(True)
            rb.toggled.connect(
                lambda checked, m=mode: self._set_country_random_mode(m)
                if checked else None)
            self._country_radios[mode] = rb
            grid.addWidget(rb, i // 2, i % 2)
        group.layout().addLayout(grid)

        # 自定义国家池
        group.layout().addWidget(self._build_custom_country_grid())
        return group

    def _build_custom_country_grid(self):
        self._custom_country_grid = QWidget()
        layout = QVBoxLayout(self._custom_country_grid)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(10)

        side_labels = {
            'allies': '🔵 盟军',
            'soviet': '🔴 苏军',
            'yuri':   '🟣 尤里',
        }
        hidden_name = self._country_id_to_name.get(self._max_country_id, None)
        self._custom_country_cbs = {}

        for side_key, side_label in side_labels.items():
            side_countries = [n for n in self._country_side_map.get(side_key, [])
                            if n != hidden_name]
            if not side_countries:
                continue

            side_frame = QFrame()
            side_frame.setStyleSheet(
                "QFrame { background: rgba(30,10,10,0.40);"
                " border: 1px solid rgba(255,100,100,0.12); border-radius: 8px; padding: 6px; }")
            side_fl = QVBoxLayout(side_frame)
            side_fl.setSpacing(4)

            side_title = QLabel(side_label)
            side_title.setFont(QFont("SimSun", 11, QFont.Bold))
            side_title.setStyleSheet("color: #FFD400; background: transparent;")
            side_fl.addWidget(side_title)

            cb_grid = QGridLayout()
            self._option_grids.append(cb_grid)
            cb_grid.setSpacing(4)
            for j, cname in enumerate(
                sorted(side_countries,
                       key=lambda n: self.country_mapping.get(n, {}).get('id', 99))):
                cb = QCheckBox(cname)
                cb.setFont(QFont("SimSun", 10))
                cb.setStyleSheet(
                    "QCheckBox { color: #c0c0c0; }"
                    "QCheckBox:checked { color: #FFD400; }")
                cb.setChecked(cname in self.country_random_custom_pool)
                cb.stateChanged.connect(
                    lambda state, cn=cname: self._set_custom_country_enabled(
                        cn, state == Qt.Checked))
                self._custom_country_cbs[cname] = cb
                cb_grid.addWidget(cb, j // 4, j % 4)
            side_fl.addLayout(cb_grid)
            layout.addWidget(side_frame)

        self._custom_country_grid.setVisible(self.country_random_mode == 'custom')
        return self._custom_country_grid

    def _build_button_row(self):
        btn_row = QHBoxLayout()
        btn_row.setSpacing(config.SINGLEPLAYER_ACTION_BUTTON_SPACING)
        self._button_layout = btn_row
        btn_row.addStretch()

        cancel_btn = QPushButton("取消")
        self._cancel_btn = cancel_btn
        cancel_btn.setFont(QFont("SimSun", 13, QFont.Bold))
        cancel_btn.setFixedSize(config.SINGLEPLAYER_ACTION_BUTTON_WIDTH,
                                config.SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN)
        cancel_btn.setStyleSheet("""
            QPushButton {
                background: rgba(60,60,60,0.80); color: #ccc;
                border: 1px solid #666; border-radius: 0px;
            }
            QPushButton:hover { background: rgba(80,80,80,0.90); color: #fff; }
        """)
        cancel_btn.clicked.connect(self.close_requested.emit)
        btn_row.addWidget(cancel_btn)

        confirm_btn = QPushButton("确定")
        self._confirm_btn = confirm_btn
        confirm_btn.setFont(QFont("SimSun", 13, QFont.Bold))
        confirm_btn.setFixedSize(config.SINGLEPLAYER_ACTION_BUTTON_WIDTH,
                                 config.SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN)
        confirm_btn.setStyleSheet("""
            QPushButton {
                background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5,
                    fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255),
                    stop:0.5 rgba(150, 0, 0, 255), stop:1 rgba(80, 0, 0, 255));
                color: rgb(255, 255, 0); border-radius: 0px;
                border: 2px solid #800000;
            }
            QPushButton:hover {
                background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5,
                    fx:0.5, fy:0.5, stop:0 rgba(235, 0, 0, 255),
                    stop:0.5 rgba(130, 0, 0, 255), stop:1 rgba(60, 0, 0, 255));
            }
        """)
        confirm_btn.clicked.connect(self.close_requested.emit)
        btn_row.addWidget(confirm_btn)
        btn_row.addStretch()
        return btn_row

    # ---------- static helpers ----------
    @staticmethod
    def build_option_group(title_text, desc_text):
        """构建一个带标题和描述的选项组 QFrame"""
        group = QFrame()
        group.setStyleSheet(
            "QFrame { background: rgba(20,5,5,0.50);"
            " border: 1px solid rgba(255,100,100,0.15); border-radius: 12px; }")
        layout = QVBoxLayout(group)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        title_lbl = QLabel(title_text)
        title_lbl.setFont(QFont("SimSun", 14, QFont.Bold))
        title_lbl.setStyleSheet("color: #FFA500; background: transparent;")
        layout.addWidget(title_lbl)

        desc_lbl = QLabel(desc_text)
        desc_lbl.setFont(QFont("SimSun", 11))
        desc_lbl.setStyleSheet("color: #888; background: transparent;")
        desc_lbl.setWordWrap(True)
        layout.addWidget(desc_lbl)
        return group


def read_random_settings(user_config, country_mapping):
    get = user_config.get if user_config is not None else lambda key, default: default
    map_mode = str(get('singleplayer_random_map_mode', 'all'))
    country_mode = str(get('singleplayer_random_country_mode', 'all'))
    pool = get('singleplayer_random_country_pool', [])
    from types import SimpleNamespace
    return SimpleNamespace(
        map_random_mode=map_mode if map_mode in SinglePlayerSettings.MAP_RANDOM_MODES else 'all',
        country_random_mode=country_mode if country_mode in SinglePlayerSettings.COUNTRY_RANDOM_MODES else 'all',
        country_random_custom_pool=[name for name in pool
            if isinstance(name, str) and name in country_mapping] if isinstance(pool, list) else [])
