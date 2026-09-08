# -*- coding: utf-8 -*-
"""WAW 总体数据窗口

按多维度筛选，展示各国家的出场率和胜率统计。
风格与主界面 ui_state=0 保持一致（深红色背景 + 黄色文字）。
"""
import json
import logging
import traceback

from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QFrame, QComboBox, QGridLayout
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QColor, QPixmap
from launcher_lib.utils.mix_resources import get_global_data_background_path
from launcher_lib.ui.wrapping_layout import WrappingLayout
from launcher_lib.ui.metrics_widgets import apply_control_metrics, apply_page_layout_metrics

# ============================================================
# 样式常量（与主界面 ui_state=0 保持一致）
# ============================================================
_WINDOW_STYLE = """
WawGlobalDataWindow {
    background-color: transparent;
}
QLabel#titleLabel {
    color: rgb(255, 255, 0);
    font: bold 18pt "微软雅黑";
    background-color: transparent;
}
QLabel#subLabel {
    color: rgb(200, 200, 200);
    font: 11pt "微软雅黑";
    background-color: transparent;
}
QLabel#filterLabel {
    color: rgb(255, 220, 100);
    font: bold 11pt "微软雅黑";
    background-color: transparent;
}
QComboBox {
    background-color: rgb(60, 0, 0);
    color: rgb(255, 255, 200);
    font: 11pt "微软雅黑";
    border: 1px solid rgb(150, 0, 0);
    border-radius: 4px;
    padding: 3px 8px;
    min-width: 110px;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
}
QComboBox::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid rgb(255, 220, 100);
    margin-right: 4px;
}
QComboBox QAbstractItemView {
    background-color: rgb(60, 0, 0);
    color: rgb(255, 255, 200);
    selection-background-color: rgb(150, 0, 0);
    border: 1px solid rgb(150, 0, 0);
}
QTableWidget {
    background-color: transparent;
    color: rgb(255, 255, 200);
    font: 10pt "微软雅黑";
    gridline-color: rgb(120, 0, 0);
    border: 1px solid rgb(120, 0, 0);
    selection-background-color: rgb(150, 0, 0);
}
QTableWidget::viewport {
    background-color: transparent;
}
QTableWidget::item,
QTableWidget::item:alternate {
    background-color: transparent;
}
QHeaderView::section {
    background-color: rgb(120, 0, 0);
    color: rgb(255, 255, 0);
    font: bold 10pt "微软雅黑";
    border: 1px solid rgb(80, 0, 0);
    padding: 4px;
}
QPushButton#refreshBtn {
    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5,
        stop:0 rgba(255,0,0,255), stop:0.5 rgba(150,0,0,255), stop:1 rgba(0,0,0,255));
    color: rgb(255, 255, 0);
    font: bold 12pt "微软雅黑";
    border: none;
    border-radius: 6px;
    padding: 6px 20px;
}
QPushButton#refreshBtn:hover {
    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5,
        stop:0 rgba(235,0,0,255), stop:0.5 rgba(130,0,0,255), stop:1 rgba(0,0,0,255));
}
QScrollBar:vertical {
    background: rgb(50, 0, 0);
    width: 10px;
}
QScrollBar::handle:vertical {
    background: rgb(150, 0, 0);
    border-radius: 5px;
}
QFrame#divider {
    color: rgb(120, 0, 0);
}
"""

# 表格列定义
_STAT_COLUMNS = [
    ("排名",      55),
    ("国家",      130),
    ("出场次数",  80),
    ("出场率",    80),
    ("胜场",      65),
    ("败场",      65),
    ("胜率",      80),
]

# AI难度映射（与 playerinfo_system 保持一致）
_DIFF_MAP = {
    "all": "全部AI难度",
    "6": "士官：初出茅庐",
    "5": "中等：久经沙场",
    "4": "困难：冷酷凶残",
}

# 地图难度映射（与 playerinfo_system 保持一致）
_MAP_DIFF_MAP = {
    "all": "全部地图难度",
    "3": "作战：简单",
    "4": "作战：中等",
    "5": "作战：困难",
    "23": "比赛模式",
}

# 单机/联机映射
_LAN_MAP = {
    "all": "单机 + 联机",
    "0":   "仅单机",
    "1":   "仅联机",
}


def _win_rate_color(rate_float):
    """根据胜率返回颜色"""
    if rate_float >= 0.55:
        return QColor(100, 255, 100)   # 绿色：强势
    elif rate_float >= 0.45:
        return QColor(255, 255, 200)   # 默认黄白：均衡
    else:
        return QColor(255, 120, 120)   # 红色：弱势


class WawGlobalDataWindow(QWidget):
    """WAW 总体数据展示窗口 — 按多维度筛选，统计出场率与胜率"""

    def set_embedded_mode(self, enabled=True):
        self._embedded_mode = bool(enabled)
        if self._embedded_mode:
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            self.setSizePolicy(QtWidgets.QSizePolicy.Expanding,
                               QtWidgets.QSizePolicy.Expanding)

    def apply_visual_metrics(self, metrics):
        self._theme_metrics = metrics
        if hasattr(self, '_main_layout'):
            apply_page_layout_metrics(self._main_layout, metrics,
                                      margin=12, spacing=8)
        if hasattr(self, 'refresh_btn'):
            apply_control_metrics(
                self.refresh_btn, metrics, base_height=36, base_font=10,
                min_width=90,
                style_factory=lambda current: (
                    'QPushButton { font-size: %.6fpt; }'
                    % current.scaled_font(10)))
        combo_style = lambda current: (
            'QComboBox { font-size: %.6fpt; }' % current.scaled_font(11))
        for combo in (getattr(self, 'map_combo', None),
                      getattr(self, 'map_diff_combo', None),
                      getattr(self, 'diff_combo', None),
                      getattr(self, 'lan_combo', None),
                      getattr(self, 'sort_combo', None)):
            if combo is not None:
                apply_control_metrics(combo, metrics, base_height=36,
                                      base_font=11, min_width=110,
                                      style_factory=combo_style)
        label_specs = (
            (getattr(self, '_title_label', None), 18, True),
            (getattr(self, 'total_label', None), 11, False),
            (getattr(self, 'status_label', None), 11, False),
            (getattr(self, 'summary_label', None), 11, False),
        )
        label_specs += tuple((label, 11, True)
                             for label in getattr(self, '_filter_labels', ()))
        for label, base_font, bold in label_specs:
            if label is None:
                continue
            font = label.font()
            font.setPointSizeF(metrics.scaled_font(base_font))
            font.setBold(bold)
            label.setFont(font)
        table = getattr(self, 'table', None)
        if table is not None:
            font = table.font()
            font.setPointSizeF(metrics.scaled_font(10))
            table.setFont(font)
            table.verticalHeader().setDefaultSectionSize(
                max(metrics.scaled_size(30), table.fontMetrics().height() + 10))
            QTimer.singleShot(0, self._set_equal_table_column_widths)
        self.updateGeometry()

    def relayout_for_size(self, size):
        self.setMinimumSize(0, 0)
        QTimer.singleShot(0, self._set_equal_table_column_widths)

    def paint_shared_background(self, painter, top_offset=0, canvas_size=None):
        """Draw the global-data MIX background in embedded-page coordinates."""
        if not hasattr(self, '_options_bg_pixmap'):
            image_path = get_global_data_background_path()
            self._options_bg_pixmap = QPixmap(image_path) if image_path else QPixmap()
        if not self._options_bg_pixmap.isNull():
            painter.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
            if canvas_size is None:
                canvas_size = self.size()
            painter.drawPixmap(
                QtCore.QRect(0, -int(top_offset), canvas_size.width(), canvas_size.height()),
                self._options_bg_pixmap)
        else:
            painter.fillRect(self.rect(), QColor(85, 0, 0))

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        embedded_offset = getattr(self, '_embedded_background_top_offset', 0)
        canvas_size = self.parentWidget().size() if embedded_offset and self.parentWidget() else None
        self.paint_shared_background(painter, embedded_offset, canvas_size)
        painter.end()

    def __init__(self, parent=None, rulesmd_value=None, csf_value=None, map_value=None):
        super().__init__(parent)
        self.setProperty('responsivePageManaged', True)
        self.setWindowTitle("WAW 总体数据")
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding,
                           QtWidgets.QSizePolicy.Expanding)

        # 设置窗口图标
        try:
            icon = QtGui.QIcon("logo_trans.png")
            if not icon.isNull():
                self.setWindowIcon(icon)
        except Exception as e:
            logging.warning(f'[WawGlobalDataWindow] 设置窗口图标失败: {e}')

        self.setStyleSheet(_WINDOW_STYLE)
        self._data = []          # 原始战绩数据列表
        self._parsed = []        # 解析后列表（简略格式直接使用）
        self.rulesmd_value = rulesmd_value
        self.csf_value = csf_value
        self.map_value = map_value
        self.country_map = {}    # 国家代码 -> 中文名
        self.map_map = {}        # 地图索引(str) -> 地图名

        if rulesmd_value and csf_value:
            self._build_country_map()
        if map_value and csf_value:
            self._build_map_map()

        self._setup_ui()

    # ============================================================
    # 映射构建
    # ============================================================

    def _build_country_map(self):
        """构建国家代码 -> 中文名映射"""
        try:
            countries = self.rulesmd_value.get('countries', {})
            self.country_map = {}
            for cname in countries:
                if cname in ['35', '36']:
                    continue
                country_key = countries[cname]
                if country_key not in self.rulesmd_value:
                    continue
                ini_info = self.rulesmd_value[country_key]
                uiname = ini_info.get('uiname', '')
                uiname = uiname.split(':')[-1] if ':' in uiname else uiname
                csfname = f'name:{uiname}'
                if csfname in self.csf_value:
                    cn_name = self.csf_value[csfname].get('text', country_key)
                    self.country_map[country_key] = cn_name
                else:
                    self.country_map[country_key] = country_key
            logging.info(f'[WawGlobalDataWindow] 国家映射构建成功: {len(self.country_map)} 个')
        except Exception as e:
            logging.error(f'[WawGlobalDataWindow] 构建国家映射失败: {e}')
            self.country_map = {}

    def _build_map_map(self):
        """构建地图索引(str) -> 地图中文名映射"""
        try:
            maps = self.map_value.get('multimaps', {})
            self.map_map = {}
            for key in maps:
                try:
                    desc = self.map_value[maps[key]]['description'].lower()
                    csf_info = self.csf_value.get(desc, {})
                    map_name = csf_info.get('text', f'地图{key}')
                    self.map_map[str(int(key) - 1)] = map_name
                except Exception:
                    pass
            logging.info(f'[WawGlobalDataWindow] 地图映射构建成功: {len(self.map_map)} 个')
        except Exception as e:
            logging.error(f'[WawGlobalDataWindow] 构建地图映射失败: {e}')
            self.map_map = {}

    def _get_country_cn_name(self, country_code):
        return self.country_map.get(country_code, country_code)

    def _get_map_name(self, map_index):
        """地图索引(int/str) -> 地图名称"""
        key = str(map_index)
        if key in self.map_map:
            return self.map_map[key]
        return f'地图{map_index}'

    # ============================================================
    # UI 构建
    # ============================================================

    def _make_filter_label(self, text):
        lbl = QLabel(text, self)
        lbl.setObjectName("filterLabel")
        self._filter_labels.append(lbl)
        return lbl

    def _setup_ui(self):
        self._filter_labels = []
        main_layout = QVBoxLayout(self)
        self._main_layout = main_layout
        main_layout.setContentsMargins(16, 12, 16, 12)
        main_layout.setSpacing(8)

        # ---- 标题行 ----
        title_row = WrappingLayout()
        title_label = QLabel("WAW 总体数据", self)
        self._title_label = title_label
        title_label.setObjectName("titleLabel")
        title_row.addWidget(title_label)

        self.total_label = QLabel("共 0 条记录", self)
        self.total_label.setObjectName("subLabel")
        title_row.addWidget(self.total_label)

        self.refresh_btn = QPushButton("刷新数据", self)
        self.refresh_btn.setObjectName("refreshBtn")
        self.refresh_btn.clicked.connect(self.refresh_data)
        title_row.addWidget(self.refresh_btn)

        main_layout.addLayout(title_row)

        # ---- 分隔线 ----
        line = QFrame(self)
        line.setObjectName("divider")
        line.setFrameShape(QFrame.HLine)
        main_layout.addWidget(line)

        # ---- 筛选区（两行 Grid） ----
        filter_layout = WrappingLayout(spacing=10)

        def add_filter(text, control):
            group = QtWidgets.QWidget(self)
            row = QHBoxLayout(group)
            row.setContentsMargins(0, 0, 0, 0)
            row.addWidget(self._make_filter_label(text))
            row.addWidget(control)
            filter_layout.addWidget(group)

        # 第一行：地图筛选 | 地图难度 | AI难度
        self.map_combo = QComboBox(self)
        self.map_combo.addItem("全部地图", userData=None)
        self.map_combo.currentIndexChanged.connect(self._on_filter_changed)
        add_filter("地图：", self.map_combo)

        self.map_diff_combo = QComboBox(self)
        for k, v in _MAP_DIFF_MAP.items():
            self.map_diff_combo.addItem(v, userData=k)
        self.map_diff_combo.currentIndexChanged.connect(self._on_filter_changed)
        add_filter("地图难度：", self.map_diff_combo)

        self.diff_combo = QComboBox(self)
        for k, v in _DIFF_MAP.items():
            self.diff_combo.addItem(v, userData=k)
        self.diff_combo.currentIndexChanged.connect(self._on_filter_changed)
        add_filter("AI难度：", self.diff_combo)

        # 第二行：单机/联机 | 排序方式 | 状态
        self.lan_combo = QComboBox(self)
        for k, v in _LAN_MAP.items():
            self.lan_combo.addItem(v, userData=k)
        self.lan_combo.currentIndexChanged.connect(self._on_filter_changed)
        add_filter("模式：", self.lan_combo)

        self.sort_combo = QComboBox(self)
        self.sort_combo.addItem("按出场率排序", userData='appearance')
        self.sort_combo.addItem("按胜率排序",   userData='winrate')
        self.sort_combo.addItem("按出场次数排序", userData='count')
        self.sort_combo.currentIndexChanged.connect(self._on_filter_changed)
        add_filter("排序：", self.sort_combo)

        self.status_label = QLabel("", self)
        self.status_label.setObjectName("subLabel")
        self.status_label.setWordWrap(True)
        filter_layout.addWidget(self.status_label)

        main_layout.addLayout(filter_layout)

        # ---- 统计摘要 ----
        self.summary_label = QLabel("", self)
        self.summary_label.setObjectName("subLabel")
        self.summary_label.setWordWrap(True)
        main_layout.addWidget(self.summary_label)

        # ---- 数据表格 ----
        self.table = QTableWidget(self)
        self.table.setColumnCount(len(_STAT_COLUMNS))
        self.table.setHorizontalHeaderLabels([c[0] for c in _STAT_COLUMNS])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setAutoFillBackground(False)
        self.table.viewport().setAutoFillBackground(False)
        self.table.viewport().setAttribute(Qt.WA_TranslucentBackground)
        self.table.setStyleSheet(
            "QTableWidget { alternate-background-color: transparent; }"
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.verticalHeader().setVisible(False)
        main_layout.addWidget(self.table)
        QTimer.singleShot(0, self._set_equal_table_column_widths)

    def _set_equal_table_column_widths(self):
        """Set equal initial widths while keeping headers manually resizable."""
        column_count = self.table.columnCount()
        available_width = self.table.viewport().width()
        if column_count <= 0 or available_width <= 0:
            return
        column_width, remainder = divmod(available_width, column_count)
        for index in range(column_count):
            self.table.setColumnWidth(index, column_width + (1 if index < remainder else 0))

    # ============================================================
    # 数据加载
    # ============================================================

    def load_data(self, data_list):
        """加载战绩数据列表（由外部调用，传入简略战绩列表）"""
        self._data = data_list or []
        self._parsed = self._data
        self._rebuild_map_combo()
        self._refresh_table()

    def refresh_data(self):
        """点击刷新按钮：重新从 Supabase 拉取所有用户简略战绩"""
        self.refresh_btn.setEnabled(False)
        self.refresh_btn.setText("查询中...")
        QtWidgets.QApplication.processEvents()
        try:
            from launcher_lib.core.supabase_client import download_all_battle_records_slim
            result = download_all_battle_records_slim(limit=2000)
            self._data = result or []
            self._parsed = self._data
            self._rebuild_map_combo()
            self._refresh_table()
        except Exception as e:
            logging.error(f'[WawGlobalDataWindow] 刷新数据失败: {e}')
            self.status_label.setText(f"刷新失败：{e}")
        finally:
            self.refresh_btn.setEnabled(True)
            self.refresh_btn.setText("刷新数据")

    def _rebuild_map_combo(self):
        """根据数据中出现的地图索引重建地图下拉框"""
        current = self.map_combo.currentData()
        map_indices = sorted(
            {str(m.get('m', '')).strip() for m in self._parsed if str(m.get('m', '')).strip()},
            key=lambda x: int(x) if x.isdigit() else 0
        )

        self.map_combo.blockSignals(True)
        self.map_combo.clear()
        self.map_combo.addItem("全部地图", userData=None)
        for idx in map_indices:
            name = self._get_map_name(idx)
            self.map_combo.addItem(name, userData=idx)

        restore_idx = self.map_combo.findData(current)
        if restore_idx >= 0:
            self.map_combo.setCurrentIndex(restore_idx)
        self.map_combo.blockSignals(False)

    # ============================================================
    # 筛选 & 统计
    # ============================================================

    def _on_filter_changed(self):
        self._refresh_table()

    def _get_filtered(self):
        """根据当前所有筛选条件返回过滤后的列表"""
        result = self._parsed

        # 地图筛选
        map_idx = self.map_combo.currentData()
        if map_idx is not None:
            result = [m for m in result if str(m.get('m', '')).strip() == map_idx]

        # 地图难度筛选（gm 字段）
        map_diff = self.map_diff_combo.currentData()
        if map_diff and map_diff != 'all':
            result = [m for m in result if str(m.get('gm', '')).strip() == map_diff]

        # AI难度筛选（ecm 字段）
        diff = self.diff_combo.currentData()
        if diff and diff != 'all':
            result = [m for m in result if str(m.get('ecm', '')).strip() == diff]

        # 单机/联机筛选（il 字段）
        lan = self.lan_combo.currentData()
        if lan and lan != 'all':
            want_lan = (lan == '1')
            result = [m for m in result if bool(m.get('il', False)) == want_lan]

        return result

    def _is_win(self, msg):
        v = msg.get('v', False)
        if isinstance(v, bool):
            return v
        try:
            return int(v) == 1
        except (ValueError, TypeError):
            pass
        v_str = str(v).lower()
        return 'win' in v_str or '胜' in v_str or 'true' in v_str

    def _is_lose(self, msg):
        v = msg.get('v', False)
        if isinstance(v, bool):
            return not v
        try:
            return int(v) == 0
        except (ValueError, TypeError):
            pass
        v_str = str(v).lower()
        return 'lose' in v_str or '败' in v_str or 'false' in v_str

    def _compute_stats(self, records):
        """统计各国家的出场次数、胜场、败场"""
        stats = {}
        for msg in records:
            country = str(msg.get('c', '')).strip()
            if not country:
                country = '未知'
            if country not in stats:
                stats[country] = {'count': 0, 'win': 0, 'lose': 0}
            stats[country]['count'] += 1
            if self._is_win(msg):
                stats[country]['win'] += 1
            elif self._is_lose(msg):
                stats[country]['lose'] += 1
        return stats

    def _refresh_table(self):
        """根据当前筛选条件重新计算并填充表格"""
        filtered = self._get_filtered()
        total = len(filtered)
        self.total_label.setText(f"共 {len(self._parsed)} 条记录")

        if not filtered:
            self.table.setRowCount(0)
            self.summary_label.setText("当前筛选条件下暂无数据")
            self.status_label.setText(f"筛选后：0 条")
            return

        self.status_label.setText(f"筛选后：{total} 条")
        stats = self._compute_stats(filtered)

        # 排序
        sort_key = self.sort_combo.currentData()
        if sort_key == 'winrate':
            def _key(item):
                s = item[1]
                denom = s['win'] + s['lose']
                return s['win'] / denom if denom > 0 else 0.0
            sorted_stats = sorted(stats.items(), key=_key, reverse=True)
        elif sort_key == 'count':
            sorted_stats = sorted(stats.items(), key=lambda x: x[1]['count'], reverse=True)
        else:  # appearance
            sorted_stats = sorted(stats.items(), key=lambda x: x[1]['count'], reverse=True)

        # 填充表格
        self.table.setRowCount(0)
        for rank, (country, s) in enumerate(sorted_stats, start=1):
            count  = s['count']
            win    = s['win']
            lose   = s['lose']
            denom  = win + lose
            appear_rate = count / total if total > 0 else 0.0
            win_rate    = win / denom  if denom  > 0 else None

            row = self.table.rowCount()
            self.table.insertRow(row)

            def _item(text, align=Qt.AlignCenter, color=None):
                it = QTableWidgetItem(text)
                it.setTextAlignment(align)
                if color:
                    it.setForeground(color)
                return it

            country_cn = self._get_country_cn_name(country)
            self.table.setItem(row, 0, _item(str(rank)))
            self.table.setItem(row, 1, _item(country_cn, Qt.AlignLeft | Qt.AlignVCenter))
            self.table.setItem(row, 2, _item(str(count)))
            self.table.setItem(row, 3, _item(f"{appear_rate * 100:.1f}%"))
            self.table.setItem(row, 4, _item(str(win)))
            self.table.setItem(row, 5, _item(str(lose)))

            if win_rate is not None:
                self.table.setItem(row, 6, _item(f"{win_rate * 100:.1f}%", color=_win_rate_color(win_rate)))
            else:
                self.table.setItem(row, 6, _item("—"))

        # 统计摘要
        total_win  = sum(s['win']  for s in stats.values())
        total_lose = sum(s['lose'] for s in stats.values())
        denom = total_win + total_lose
        overall_wr = f"{total_win / denom * 100:.1f}%" if denom > 0 else "—"
        top_country_code = sorted_stats[0][0] if sorted_stats else "—"
        top_country = self._get_country_cn_name(top_country_code) if top_country_code != "—" else "—"
        top_appear  = sorted_stats[0][1]['count'] if sorted_stats else 0
        top_appear_rate = top_appear / total * 100 if total > 0 else 0

        self.summary_label.setText(
            f"筛选场次：{total}  |  总胜场：{total_win}  |  总败场：{total_lose}  |  "
            f"整体胜率：{overall_wr}  |  "
            f"出场率最高：{top_country}（{top_appear_rate:.1f}%）"
        )
