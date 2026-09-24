import os
import sys
import json
import hashlib
import logging
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QFileDialog,
    QPushButton, QVBoxLayout, QWidget, QLabel,
    QHBoxLayout, QComboBox, QToolButton, QProgressBar,
    QGridLayout, QSizePolicy, QSpacerItem, QStackedWidget
)
from PyQt5.QtCore import Qt, pyqtSignal, pyqtSlot, QThread, QTimer
from PyQt5.QtWidgets import QMessageBox, QDialog
import urllib.request
from PyQt5.QtGui import QPainter, QFont, QPixmap, QFont, QIcon, QPen, QImage
from PyQt5.QtWidgets import QToolTip, QScrollArea, QFrame, QSplitter, QTabWidget
from PyQt5.QtCore import QPoint, QMargins, QRect
from PyQt5.QtWidgets import QMenu, QWidgetAction, QListWidget
from PyQt5.QtGui import QColor
from datetime import datetime
from launcher_lib.ui.battle_timeline import BattleTimelinePage
from launcher_lib.ui.metrics_widgets import append_metric_stylesheet, apply_control_metrics
from launcher_lib.ui.wrapping_layout import WrappingLayout
from launcher_lib.ui.responsive_sections import ResponsiveSections
from launcher_lib.ui.record_layout import (
    apply_record_metrics,
    layout_record_dashboard,
    ResponsiveScoreTable,
    RecordMetricsWatcher,
)
from launcher_lib.ui.page_contract import ResponsivePage
from launcher_lib.core.config import (
    RECORD_STATS_TITLE_FONT_SIZE, RECORD_DETAIL_TITLE_FONT_SIZE,
    RECORD_GAME_LABEL_FONT_SIZE,
    RECORD_LEFT_COLUMN_STRETCH, RECORD_RIGHT_COLUMN_STRETCH,
    RECORD_SIGNIN_MODULE_STRETCH, RECORD_STATS_MODULE_STRETCH,
    RECORD_DETAIL_HEADER_STRETCH, RECORD_DETAIL_CONTENT_STRETCH,
    RECORD_SIGNIN_BUTTON_FONT_SIZE, RECORD_COMBAT_VISIBLE_ROWS,
    RECORD_COMBAT_ROW_HEIGHT, RECORD_COMBAT_TITLE_HEIGHT,
    RECORD_COMBAT_VERTICAL_MARGINS,
    RECORD_STATS_FILTER_ROW_SPACING, RECORD_STATS_FILTER_TO_GRID_SPACING,
    RECORD_DETAIL_COMBAT_STRETCH, RECORD_DETAIL_SCORE_STRETCH,
    RECORD_COMBAT_ICON_WIDTH, RECORD_COMBAT_ICON_HEIGHT,
)
from launcher_lib.utils.mix_resources import (
    get_achievement_rewards_background_path,
    get_record_system_commander_background_path,
)
try:
    from launcher_lib.core.helpers import get_shp_image, get_heros_info, get_name_from_id, DatReader
except ImportError:
    sys.path.append("D:\wenjian\moxing\qt5\waw_setup_test20260314")
    from launcher_lib.core.helpers import get_shp_image, get_heros_info, get_name_from_id, DatReader

try:
    from launcher_lib.core.logger import log_info, log_error, log_warning
except ImportError:
    def log_info(msg, force=False): logging.info(msg)
    def log_error(msg): logging.error(msg)
    def log_warning(msg): logging.warning(msg)

# ============================================================
# 音乐包下载线程
# ============================================================

class MusicPackDownloadThread(QThread):
    """后台下载 expandmd97.mix 的线程，支持单个URL或分片URL列表，带进度回调。
    多个分片并发下载（绕过单连接限速），下载完成后按顺序合并。"""
    progress_signal = pyqtSignal(int)   # 0~100
    finished_signal = pyqtSignal(bool, str)  # (成功与否, 错误信息)

    def __init__(self, urls, dest_path: str, parent=None):
        super().__init__(parent)
        # 兼容单个字符串和列表两种格式
        self._urls = [urls] if isinstance(urls, str) else list(urls)
        self._dest_path = dest_path

    def run(self):
        import threading
        total = len(self._urls)
        tmp_dir = os.path.dirname(self._dest_path) or '.'
        tmp_parts = [os.path.join(tmp_dir, f'_music_part_{idx}.tmp') for idx in range(total)]

        # 每个分片的下载进度（0~100），用于汇总总进度
        part_progress = [0] * total
        lock = threading.Lock()
        errors = [None] * total

        def _download_part(idx, url, part_path):
            try:
                def _reporthook(block_num, block_size, total_size):
                    if total_size > 0:
                        pct = min(100, int(block_num * block_size * 100 / total_size))
                    else:
                        pct = 0
                    with lock:
                        part_progress[idx] = pct
                        overall = int(sum(part_progress) / total)
                        self.progress_signal.emit(min(99, overall))
                urllib.request.urlretrieve(url, part_path, reporthook=_reporthook)
            except Exception as e:
                errors[idx] = str(e)

        try:
            # 并发下载所有分片
            threads = []
            for idx, (url, part_path) in enumerate(zip(self._urls, tmp_parts)):
                t = threading.Thread(target=_download_part, args=(idx, url, part_path), daemon=True)
                threads.append(t)
                t.start()
            for t in threads:
                t.join()

            # 检查是否有分片下载失败
            failed = [e for e in errors if e is not None]
            if failed:
                raise Exception(f'分片下载失败：{failed[0]}')

            # 所有分片下载完成，按顺序合并到目标文件
            final_tmp = self._dest_path + '.merging'
            with open(final_tmp, 'wb') as out_f:
                for part_path in tmp_parts:
                    with open(part_path, 'rb') as in_f:
                        out_f.write(in_f.read())

            # 原子替换目标文件
            if os.path.exists(self._dest_path):
                os.remove(self._dest_path)
            os.rename(final_tmp, self._dest_path)

            # 清理分片临时文件
            for part_path in tmp_parts:
                try:
                    os.remove(part_path)
                except Exception:
                    pass

            self.progress_signal.emit(100)
            self.finished_signal.emit(True, '')
        except Exception as e:
            # 清理所有临时文件
            for p in tmp_parts:
                try:
                    if os.path.exists(p):
                        os.remove(p)
                except Exception:
                    pass
            merging = self._dest_path + '.merging'
            if os.path.exists(merging):
                try:
                    os.remove(merging)
                except Exception:
                    pass
            self.finished_signal.emit(False, str(e))


def xor_encrypt(data: bytes, key: bytes) -> bytes:
    return bytes([b ^ key[i % len(key)] for i, b in enumerate(data)])


def xor_decrypt(data: bytes, key: bytes) -> bytes:
    return xor_encrypt(data, key)


def _extract_music_urls(entry) -> list:
    """从 info.json 的音乐包条目中提取 URL 列表。
    兼容三种格式：
      - 旧格式字符串: "https://..."
      - 新格式字典含 url 字段（字符串或列表）: {"url": [...], "unlock": ...}
      - 直接列表: ["https://...", ...]
    """
    if isinstance(entry, str):
        return [entry] if entry else []
    if isinstance(entry, list):
        return entry
    if isinstance(entry, dict):
        url_val = entry.get('url', '')
        if isinstance(url_val, list):
            return url_val
        if isinstance(url_val, str) and url_val:
            return [url_val]
    return []

def _extract_music_unlock(entry) -> list:
    """从 info.json 的音乐包条目中提取解锁条件列表。
    条件格式统一为: [{"type": "sign_days", "value": 3}, ...]
    兼容：
      - 无 unlock 字段 -> 返回 []（即无条件，直接可下载）
      - unlock 为单个对象: {"type": "...", "value": ...} -> 包装成列表
      - unlock 为列表: 直接返回
    """
    if not isinstance(entry, dict):
        return []
    unlock_val = entry.get('unlock')
    if unlock_val is None:
        return []
    if isinstance(unlock_val, dict):
        return [unlock_val]
    if isinstance(unlock_val, list):
        return [c for c in unlock_val if isinstance(c, dict)]
    return []



class NoWheelComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        # 弹出列表是顶层窗口，必须在控件自身的 stylesheet 里设置才能生效
        self.setStyleSheet(
            "QComboBox QAbstractItemView {"
            "  background: rgba(20,8,8,0.97);"
            "  color: #dde0f0;"
            "  selection-background-color: rgba(200,40,40,0.70);"
            "  selection-color: #ffffff;"
            "  border: 1px solid rgba(255,100,100,0.25);"
            "  border-radius: 8px;"
            "  padding: 4px;"
            "  outline: none;"
            "}"
            "QComboBox QAbstractItemView::item {"
            "  height: 32px;"
            "  border-radius: 5px;"
            "  padding-left: 10px;"
            "  color: #dde0f0;"
            "}"
            "QComboBox QAbstractItemView::item:hover {"
            "  background: rgba(180,30,30,0.45);"
            "  color: #ffffff;"
            "}"
            "QComboBox QAbstractItemView::item:selected {"
            "  background: rgba(200,40,40,0.70);"
            "  color: #ffffff;"
            "}"
        )

    def wheelEvent(self, event):
        event.ignore()  # 或者直接 return

def clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)

        if item.widget():
            item.widget().deleteLater()
        elif item.layout():
            clear_layout(item.layout())

def create_loss_item(name, dead, total, pixmap=None):
    row = QHBoxLayout()
    row.setSpacing(10)
    row.setContentsMargins(6, 0, 6, 0)

    # 左边图标（优先使用图标，没有则用文字）
    if pixmap is not None:
        icon_label = QLabel()
        icon_label.setProperty('recordIconBaseline', (
            RECORD_COMBAT_ICON_WIDTH, RECORD_COMBAT_ICON_HEIGHT))
        icon_label.setProperty('recordOriginalPixmap', pixmap)
        icon_label.setPixmap(pixmap)
        icon_label.setFixedSize(pixmap.width(), pixmap.height())
        icon_label.setToolTip(name)
        row.addWidget(icon_label)
    else:
        name_label = QLabel(name)
        name_label.setMinimumWidth(100)
        name_label.setMaximumWidth(130)
        name_label.setFont(QFont("Microsoft YaHei", 10))
        name_label.setStyleSheet("color: #c8c8d8;")
        row.addWidget(name_label)

    # 中间进度条 —— 渐变红色，带圆角和发光感
    bar = QProgressBar()
    bar.setMaximum(total if total > 0 else 1)
    bar.setValue(dead)
    bar.setFixedHeight(16)
    bar.setTextVisible(False)
    bar.setStyleSheet("""
        QProgressBar {
            border: none;
            border-radius: 8px;
            background-color: rgba(255,255,255,0.07);
        }
        QProgressBar::chunk {
            border-radius: 8px;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #c0392b, stop:0.5 #e74c3c, stop:1 #ff6b6b);
        }
    """)

    # 右侧文字
    pct = int(dead / total * 100) if total > 0 else 0
    label = QLabel(f"{dead}/{total}  <span style='color:#e74c3c;font-size:10pt'>{pct}%</span>")
    label.setTextFormat(Qt.RichText)
    label.setFont(QFont("Microsoft YaHei", 10))
    label.setStyleSheet("color: #d0d0e0;")
    label.setMinimumWidth(90)
    row.addWidget(bar, 1)
    row.addWidget(label)

    return row

def create_kill_item(name, kill_value, total_kill_value, pixmap=None):
    """创建击杀率条目：展示某类单位击杀价值占总击杀价值的比重"""
    row = QHBoxLayout()
    row.setSpacing(10)
    row.setContentsMargins(6, 0, 6, 0)

    # 左边图标（优先使用图标，没有则用文字）
    if pixmap is not None:
        icon_label = QLabel()
        icon_label.setProperty('recordIconBaseline', (
            RECORD_COMBAT_ICON_WIDTH, RECORD_COMBAT_ICON_HEIGHT))
        icon_label.setProperty('recordOriginalPixmap', pixmap)
        icon_label.setPixmap(pixmap)
        icon_label.setFixedSize(pixmap.width(), pixmap.height())
        icon_label.setToolTip(name)
        row.addWidget(icon_label)
    else:
        name_label = QLabel(name)
        name_label.setMinimumWidth(100)
        name_label.setMaximumWidth(130)
        name_label.setFont(QFont("Microsoft YaHei", 10))
        name_label.setStyleSheet("color: #c8c8d8;")
        row.addWidget(name_label)

    # 中间进度条 —— 渐变蓝色，带圆角和发光感
    bar = QProgressBar()
    bar.setMaximum(total_kill_value if total_kill_value > 0 else 1)
    bar.setValue(kill_value)
    bar.setFixedHeight(16)
    bar.setTextVisible(False)
    bar.setStyleSheet("""
        QProgressBar {
            border: none;
            border-radius: 8px;
            background-color: rgba(255,255,255,0.07);
        }
        QProgressBar::chunk {
            border-radius: 8px;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #1a6fa8, stop:0.5 #3498db, stop:1 #5dade2);
        }
    """)

    # 右侧文字：击杀价值 / 百分比
    percent = (kill_value / total_kill_value * 100) if total_kill_value > 0 else 0
    label = QLabel(f"{kill_value}  <span style='color:#3498db;font-size:10pt'>{percent:.1f}%</span>")
    label.setTextFormat(Qt.RichText)
    label.setFont(QFont("Microsoft YaHei", 10))
    label.setStyleSheet("color: #d0d0e0;")
    label.setMinimumWidth(90)
    row.addWidget(bar, 1)
    row.addWidget(label)

    return row


class CollapsibleBox(QWidget):
    def __init__(self, title="阵亡率"):
        super().__init__()

        # ── 折叠按钮：科技感卡片头部 ──
        self.toggle_button = QToolButton()
        self.toggle_button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.toggle_button.setArrowType(Qt.RightArrow)   # 默认折叠 → 右箭头
        self.toggle_button.setText(f"  {title}")
        self.toggle_button.setCheckable(True)
        self.toggle_button.setChecked(False)
        self.toggle_button.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        self.toggle_button.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.toggle_button.setFixedHeight(42)
        self.toggle_button.setStyleSheet("""
            QToolButton {
                border: none;
                border-radius: 8px;
                color: #e8e8f0;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(80,20,20,0.85), stop:1 rgba(50,10,10,0.85));
                padding: 0 12px;
                text-align: left;
            }
            QToolButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(160,30,30,0.9), stop:1 rgba(100,15,15,0.9));
                color: #FFD700;
            }
            QToolButton:checked {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(180,40,40,0.95), stop:1 rgba(120,20,20,0.95));
                color: #FFD700;
                border-bottom: 2px solid rgba(255,200,0,0.5);
                border-bottom-left-radius: 0px;
                border-bottom-right-radius: 0px;
            }
        """)
        self.toggle_button.clicked.connect(self.on_toggle)

        # ── 内容区域：带左侧彩色竖线的卡片 ──
        self.content_area = QWidget()
        self.content_area.setVisible(False)
        self.content_area.setStyleSheet("""
            QWidget {
                background: rgba(30, 10, 10, 0.6);
                border: 1px solid rgba(255,200,0,0.12);
                border-top: none;
                border-bottom-left-radius: 8px;
                border-bottom-right-radius: 8px;
            }
        """)

        self.content_layout = QVBoxLayout()
        self.content_layout.setContentsMargins(14, 10, 14, 10)
        self.content_layout.setSpacing(8)
        self.content_area.setLayout(self.content_layout)

        # 总布局
        layout = QVBoxLayout()
        layout.addWidget(self.toggle_button)
        layout.addWidget(self.content_area)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setLayout(layout)

    def on_toggle(self):
        checked = self.toggle_button.isChecked()
        # 展开 → 下箭头；折叠 → 右箭头
        self.toggle_button.setArrowType(Qt.DownArrow if checked else Qt.RightArrow)
        self.content_area.setVisible(checked)

# ============================================================
# 损失率/击杀率专用容器（无折叠，带标题+滚动区域）
# ============================================================

class _CombatBox(QWidget):
    """损失率/击杀率专用容器：固定显示标题，内容区域带滚动条，无折叠功能"""
    def __init__(self, title=""):
        super().__init__()
        self.setObjectName("combatPanel")

        # 标题
        title_label = QLabel(title)
        title_label.setFont(QFont("Microsoft YaHei", 11, QFont.Bold))
        title_label.setStyleSheet("color: #FFD700; background: transparent;")
        title_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        title_label.setFixedHeight(RECORD_COMBAT_TITLE_HEIGHT)
        self.title_label = title_label

        # 内容区域（放在滚动区域内）
        self._content_widget = QWidget()
        self._content_widget.setStyleSheet("background: transparent;")
        self.content_layout = QVBoxLayout()
        self.content_layout.setContentsMargins(4, 0, 4, 0)
        self.content_layout.setSpacing(0)
        # 注意：不在此处 addStretch，由 update_*_box 方法控制
        self._content_widget.setLayout(self.content_layout)

        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setWidget(self._content_widget)
        scroll.setStyleSheet("background: transparent;")
        self.scroll = scroll

        layout = QVBoxLayout()
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)
        layout.addWidget(title_label)
        layout.addWidget(scroll, 1)
        self.setLayout(layout)


# ============================================================
# 看板娘奖励：从 kbn_data_0411.json 解析解锁条件
# ============================================================

# 解锁条件类型 -> 中文描述模板
_CONDITION_DESC = {
    'sign_days':    lambda v: f"累计签到 {v} 天",
    'battle_wins':  lambda v: f"累计胜场 {v} 局",
    'battle_games': lambda v: f"累计对局 {v} 场",
    'battle_score': lambda v: f"任意一局评分超 {v}",
}

def _parse_kbn_rewards(kbn_data: dict, rule: dict = None, csf: dict = None) -> list:
    """从 kbn_data_0411.json 解析看板娘奖励列表
    参数:
        kbn_data: 看板娘数据字典
        rule: 从 rulesmd.ini 解析出来的字典，用于获取英雄名字
        csf: 从 ra2md.csf 解析出来的字典，用于获取英雄名字
    
    返回: [{'hero_id', 'skin_id', 'hero_name', 'locked', 'conditions_text', 'unlock_conditions'}, ...]
    """
    rewards = []
    heros = kbn_data.get('heros', {})
    for hero_id, skins in heros.items():
        # 使用 get_name_from_id 获取真实英雄名字
        if rule and csf:
            hero_name = get_name_from_id(hero_id, rule, csf)
        else:
            hero_name = hero_id
        for skin_id, skin_info in skins.items():
            locked = skin_info.get('locked', False)
            conditions = skin_info.get('unlock_conditions', [])
            if not locked:
                # 默认解锁的皮肤不显示为奖励
                continue
            # 生成条件文字
            cond_texts = []
            for cond in conditions:
                ctype = cond.get('type', '')
                cval  = cond.get('value', 0)
                cdesc = cond.get('desc', '')
                if cdesc:
                    cond_texts.append(cdesc)
                elif ctype in _CONDITION_DESC:
                    cond_texts.append(_CONDITION_DESC[ctype](cval))
                else:
                    cond_texts.append(f"{ctype}={cval}")
            rewards.append({
                'hero_id':          hero_id,
                'skin_id':          skin_id,
                'hero_name':        hero_name,
                'locked':           locked,
                'conditions_text':  '、'.join(cond_texts) if cond_texts else '无条件',
                'unlock_conditions': conditions,
            })
    return rewards


# ============================================================
# 头像裁剪对话框
# ============================================================

class _AvatarCropDialog(QDialog):
    """头像裁剪对话框：支持拖拽移动裁剪框、滚轮缩放图片"""

    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle('裁剪头像')
        self.setModal(True)
        self.setFixedSize(480, 560)
        self.setStyleSheet("""
            QDialog {
                background: #1a1a2e;
                color: #e0e0e0;
            }
            QLabel {
                color: #e0e0e0;
                font: 9pt 'Microsoft YaHei';
            }
            QPushButton {
                background: #e94560;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 20px;
                font: 9pt 'Microsoft YaHei';
            }
            QPushButton:hover { background: #c73652; }
            QPushButton#btnCancel {
                background: #2a2a4a;
                color: #aaa;
            }
            QPushButton#btnCancel:hover { background: #3a3a5a; }
        """)

        # 加载原图
        self._orig_pixmap = QPixmap(image_path)
        if self._orig_pixmap.isNull():
            self._orig_pixmap = QPixmap(200, 200)
            self._orig_pixmap.fill(QColor('#16213e'))

        # 画布尺寸
        self._canvas_w = 460
        self._canvas_h = 460

        # 图片缩放比例（相对于原图）
        self._scale = 1.0
        self._fit_to_canvas()  # 初始化时让图片适应画布

        # 图片左上角在画布中的位置
        self._img_x = (self._canvas_w - int(self._orig_pixmap.width() * self._scale)) // 2
        self._img_y = (self._canvas_h - int(self._orig_pixmap.height() * self._scale)) // 2

        # 裁剪框：固定在画布中央，大小为画布短边的 70%
        crop_size = int(min(self._canvas_w, self._canvas_h) * 0.7)
        self._crop_size = crop_size
        self._crop_x = (self._canvas_w - crop_size) // 2
        self._crop_y = (self._canvas_h - crop_size) // 2

        # 拖拽状态
        self._drag_start = None
        self._drag_img_start = None

        # 结果
        self.result_pixmap = None

        self._build_ui()

    def _fit_to_canvas(self):
        """初始缩放：让图片短边填满裁剪框（70% 画布）"""
        crop_size = int(min(self._canvas_w, self._canvas_h) * 0.7)
        w, h = self._orig_pixmap.width(), self._orig_pixmap.height()
        if w == 0 or h == 0:
            return
        # 让图片的短边 >= crop_size
        scale_w = crop_size / w
        scale_h = crop_size / h
        self._scale = max(scale_w, scale_h)
        # 限制最大缩放
        self._scale = min(self._scale, 10.0)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # 提示文字
        hint = QLabel('滚轮缩放图片，拖拽移动图片，圆形区域即为头像')
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet('color: #aaa; font: 8pt "Microsoft YaHei";')
        layout.addWidget(hint)

        # 画布
        self._canvas = QLabel()
        self._canvas.setFixedSize(self._canvas_w, self._canvas_h)
        self._canvas.setStyleSheet('background: #0d0d1a; border: 1px solid #333;')
        self._canvas.setMouseTracking(True)
        self._canvas.installEventFilter(self)
        layout.addWidget(self._canvas, 0, Qt.AlignCenter)

        # 按钮行
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        self._btn_ok = QPushButton('确认裁剪')
        self._btn_cancel = QPushButton('取消')
        self._btn_cancel.setObjectName('btnCancel')
        self._btn_ok.clicked.connect(self._on_confirm)
        self._btn_cancel.clicked.connect(self.reject)
        btn_row.addStretch()
        btn_row.addWidget(self._btn_ok)
        btn_row.addWidget(self._btn_cancel)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self._render_canvas()

    def _render_canvas(self):
        """重绘画布：图片 + 半透明遮罩 + 圆形裁剪框"""
        canvas = QPixmap(self._canvas_w, self._canvas_h)
        canvas.fill(QColor('#0d0d1a'))
        p = QPainter(canvas)
        p.setRenderHint(QPainter.Antialiasing)

        # 绘制缩放后的图片
        scaled_w = int(self._orig_pixmap.width() * self._scale)
        scaled_h = int(self._orig_pixmap.height() * self._scale)
        scaled_img = self._orig_pixmap.scaled(
            scaled_w, scaled_h, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        p.drawPixmap(self._img_x, self._img_y, scaled_img)

        # 半透明遮罩（裁剪框外变暗）
        from PyQt5.QtGui import QPainterPath
        mask_path = QPainterPath()
        mask_path.addRect(0, 0, self._canvas_w, self._canvas_h)
        circle_path = QPainterPath()
        circle_path.addEllipse(
            self._crop_x, self._crop_y, self._crop_size, self._crop_size
        )
        mask_path = mask_path.subtracted(circle_path)
        p.fillPath(mask_path, QColor(0, 0, 0, 140))

        # 裁剪框圆形边框
        pen = QPen(QColor('#e94560'), 2)
        p.setPen(pen)
        p.drawEllipse(self._crop_x, self._crop_y, self._crop_size, self._crop_size)

        p.end()
        self._canvas.setPixmap(canvas)

    def eventFilter(self, obj, event):
        """拦截画布的鼠标和滚轮事件"""
        from PyQt5.QtCore import QEvent
        if obj is self._canvas:
            if event.type() == QEvent.Wheel:
                delta = event.angleDelta().y()
                factor = 1.1 if delta > 0 else 0.9
                new_scale = self._scale * factor
                new_scale = max(0.05, min(new_scale, 20.0))
                # 以画布中心为缩放锚点
                cx, cy = self._canvas_w // 2, self._canvas_h // 2
                self._img_x = int(cx - (cx - self._img_x) * (new_scale / self._scale))
                self._img_y = int(cy - (cy - self._img_y) * (new_scale / self._scale))
                self._scale = new_scale
                self._render_canvas()
                return True
            elif event.type() == QEvent.MouseButtonPress:
                if event.button() == Qt.LeftButton:
                    self._drag_start = event.pos()
                    self._drag_img_start = (self._img_x, self._img_y)
                return True
            elif event.type() == QEvent.MouseMove:
                if self._drag_start is not None:
                    dx = event.pos().x() - self._drag_start.x()
                    dy = event.pos().y() - self._drag_start.y()
                    self._img_x = self._drag_img_start[0] + dx
                    self._img_y = self._drag_img_start[1] + dy
                    self._render_canvas()
                return True
            elif event.type() == QEvent.MouseButtonRelease:
                self._drag_start = None
                self._drag_img_start = None
                return True
        return super().eventFilter(obj, event)

    def _on_confirm(self):
        """确认裁剪：从当前视图中截取圆形区域，缩放到 32×32，JPEG 压缩"""
        # 计算裁剪框在原图坐标系中的位置
        src_x = (self._crop_x - self._img_x) / self._scale
        src_y = (self._crop_y - self._img_y) / self._scale
        src_size = self._crop_size / self._scale

        # 从原图裁剪
        src_rect_x = max(0, int(src_x))
        src_rect_y = max(0, int(src_y))
        src_rect_size = int(src_size)
        cropped = self._orig_pixmap.copy(src_rect_x, src_rect_y, src_rect_size, src_rect_size)
        if cropped.isNull() or cropped.width() == 0 or cropped.height() == 0:
            # 回退：直接用画布截图
            cropped = self._orig_pixmap.scaled(
                self._crop_size, self._crop_size,
                Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
            )

        # 缩放到 32×32
        final = cropped.scaled(32, 32, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)

        # 做圆形蒙版（透明背景）
        from PyQt5.QtGui import QPainterPath
        rounded = QPixmap(32, 32)
        rounded.fill(Qt.transparent)
        p = QPainter(rounded)
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addEllipse(0, 0, 32, 32)
        p.setClipPath(path)
        p.drawPixmap(0, 0, final)
        p.end()

        self.result_pixmap = rounded
        self.accept()


class _AvatarLabel(QLabel):
    """可右键点击的用户头像控件，悬停时高亮边框。"""
    change_avatar_requested = pyqtSignal()       # 请求换头像
    show_user_code_requested = pyqtSignal()      # 请求打开用户码界面
    change_nickname_requested = pyqtSignal()     # 请求修改昵称

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(64, 64)
        self.setCursor(Qt.ArrowCursor)  # 默认箭头，右键才有效
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet(
            '_AvatarLabel { border: none; background: transparent; }')
        self._base_size = 64
        self._hovered = False

    def enterEvent(self, event):
        """鼠标进入：保持纯圆形头像，不添加方形背景或边框。"""
        self._hovered = True
        self.setCursor(Qt.PointingHandCursor)
        super().enterEvent(event)

    def leaveEvent(self, event):
        """鼠标离开：恢复默认边框。"""
        self._hovered = False
        self.setCursor(Qt.ArrowCursor)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        """只响应右键"""
        if event.button() == Qt.RightButton:
            menu = QMenu(self)
            menu.setStyleSheet("""
                QMenu {
                    background: #1a1a2e;
                    border: 1px solid #e94560;
                    border-radius: 6px;
                    padding: 4px;
                }
                QMenu::item {
                    color: #e0e0e0;
                    font: 10pt 'Microsoft YaHei';
                    padding: 8px 20px;
                    border-radius: 4px;
                }
                QMenu::item:selected {
                    background: #e94560;
                    color: white;
                }
            """)
            act_avatar = menu.addAction('更换头像')
            act_nick   = menu.addAction('修改昵称')
            act_code   = menu.addAction('用户码设置')
            action = menu.exec_(self.mapToGlobal(event.pos()))
            if action == act_avatar:
                self.change_avatar_requested.emit()
            elif action == act_nick:
                self.change_nickname_requested.emit()
            elif action == act_code:
                self.show_user_code_requested.emit()
        else:
            super().mousePressEvent(event)


class _AchievementBackgroundPage(ResponsivePage):
    """Achievement page whose MIX background also extends into the embed bar."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAutoFillBackground(False)
        self._background_pixmap = None

    def apply_visual_metrics(self, metrics):
        super().apply_visual_metrics(metrics)
        layout = getattr(self, '_achievement_layout', None)
        if layout is not None:
            value = metrics.scaled_spacing
            layout.setContentsMargins(value(24), value(16), value(24), value(16))
            layout.setSpacing(value(16))
        scroll = getattr(self, '_achievement_scroll', None)
        if scroll is not None:
            scroll.setMinimumSize(0, 0)
            scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        for label in self.findChildren(QLabel):
            base_font = label.property('achievementBaseFont')
            if base_font is None:
                base_font = label.font().pointSizeF()
                if base_font <= 0:
                    base_font = 10.0
                label.setProperty('achievementBaseFont', float(base_font))
            font = label.font()
            font.setPointSizeF(metrics.scaled_font(float(base_font)))
            label.setFont(font)
            label.setProperty('visualMetricsManaged', True)
        for button in self.findChildren(QPushButton):
            apply_control_metrics(button, metrics, base_height=40,
                                  base_font=9, min_width=120)
        for progress in self.findChildren(QProgressBar):
            progress.setMinimumWidth(metrics.scaled_size(100))
            progress.setMaximumWidth(metrics.scaled_size(150))
            progress.setFixedHeight(metrics.scaled_size(14))
            progress.setProperty('visualMetricsManaged', True)
        for card in self.findChildren(QFrame):
            if card.objectName() not in ('rewardCard', 'rewardCardUnlocked'):
                continue
            card.setMinimumHeight(metrics.scaled_size(80))
            card_layout = card.layout()
            if card_layout is not None:
                gap = metrics.scaled_spacing
                card_layout.setContentsMargins(gap(12), gap(6), gap(12), gap(6))
                card_layout.setSpacing(gap(10))
            append_metric_stylesheet(
                card, 'achievement-card-metrics',
                'QFrame#rewardCard, QFrame#rewardCardUnlocked {'
                ' border-radius: %dpx; padding: %dpx; }' % (
                    metrics.scaled_spacing(10), metrics.scaled_spacing(12)))
        self.updateGeometry()

    def relayout_for_size(self, size):
        self.setMinimumSize(0, 0)
        scroll = getattr(self, '_achievement_scroll', None)
        if scroll is not None:
            scroll.setMinimumSize(0, 0)

    def paint_shared_background(self, painter, top_offset=0, canvas_size=None):
        if self._background_pixmap is None:
            image_path = get_achievement_rewards_background_path()
            self._background_pixmap = QPixmap(image_path) if image_path else QPixmap()
        if not self._background_pixmap.isNull():
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            if canvas_size is None:
                canvas_size = self.size()
            painter.drawPixmap(
                QRect(0, -int(top_offset), canvas_size.width(), canvas_size.height()),
                self._background_pixmap)
        else:
            painter.fillRect(self.rect(), QColor('#0d0d1a'))

    def paintEvent(self, event):
        painter = QPainter(self)
        top_offset = getattr(self, '_embedded_background_top_offset', 0)
        canvas_size = self.parentWidget().size() if top_offset and self.parentWidget() else None
        self.paint_shared_background(painter, top_offset, canvas_size)
        painter.end()


class PlayinfoSystem(QWidget):
    """战绩系统：签到/等级/奖励 + 战绩数据可视化"""
    signin_signal = pyqtSignal()  # 签到信号，通知主窗口执行签到逻辑
    show_user_code_dialog_signal = pyqtSignal()  # 请求主窗口弹出用户码界面

    def set_embedded_mode(self, enabled=True):
        self._embedded_mode = bool(enabled)
        if self._embedded_mode:
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            for child in (getattr(self, '_page_stack', None),
                          getattr(self, '_record_page', None),
                          getattr(self, '_record_left_scroll', None),
                          getattr(self, '_record_left_scroll_content', None),
                          getattr(self, '_record_right_panel', None)):
                if child is not None:
                    child.setMinimumSize(0, 0)
                    child.setSizePolicy(QSizePolicy.Expanding,
                                        QSizePolicy.Expanding)

    def apply_visual_metrics(self, metrics):
        self._theme_metrics = metrics
        button_specs = (
            ('btn', 44, 100),
            ('_signin_btn', 42, 130),
            ('_refresh_btn', 42, 90),
            ('timeline_btn', 45, 96),
            ('_expand_btn', 30, 80),
        )
        for name, height, min_width in button_specs:
            button = getattr(self, name, None)
            if button is not None:
                apply_control_metrics(button, metrics, base_height=height,
                                      base_font=10, min_width=min_width)
        combo = getattr(self, 'combo', None)
        if combo is not None:
            apply_control_metrics(combo, metrics, base_height=36,
                                  base_font=10, min_width=120)
        timeline = getattr(self, '_timeline_page', None)
        if timeline is not None:
            hook = getattr(timeline, 'apply_visual_metrics', None)
            if callable(hook):
                hook(metrics)
        apply_record_metrics(self, metrics)
        combo = getattr(self, 'combo', None)
        if combo is not None:
            combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        # Theme/DPI metrics reset control sizes to their screen baseline.
        # Re-apply the module-local layout afterwards so resize and theme
        # refresh follow the same idempotent calculation order.
        self.relayout_for_size(self.size())
        self.updateGeometry()

    def relayout_for_size(self, size):
        self.setMinimumSize(0, 0)
        splitter = getattr(self, '_record_page', None)
        if splitter is None:
            return
        layout_record_dashboard(self, size)
        timeline = getattr(self, '_timeline_page', None)
        if timeline is not None:
            hook = getattr(timeline, 'relayout_for_size', None)
            if callable(hook):
                hook(timeline.contentsRect().size())

    def resizeEvent(self, event):
        """Use the same layout owner for standalone and embedded resizes."""
        super().resizeEvent(event)
        self.relayout_for_size(event.size())

    def _sync_record_left_content_width(self):
        left_scroll = getattr(self, '_record_left_scroll', None)
        left_content = getattr(self, '_record_left_scroll_content', None)
        if left_scroll is None or left_content is None:
            return
        viewport_width = left_scroll.contentsRect().width()
        if viewport_width <= 0:
            return
        left_content.setMinimumWidth(0)
        left_content.setMaximumWidth(16777215)

    def paint_shared_background(self, painter, top_offset=0, canvas_size=None):
        """Draw the record-system background in embedded-page coordinates."""
        if not hasattr(self, '_record_background_pixmap'):
            image_path = get_record_system_commander_background_path()
            self._record_background_pixmap = QPixmap(image_path) if image_path else QPixmap()
        if not self._record_background_pixmap.isNull():
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            if canvas_size is None:
                canvas_size = self.size()
            painter.drawPixmap(
                QRect(0, -int(top_offset), canvas_size.width(), canvas_size.height()),
                self._record_background_pixmap)
        else:
            painter.fillRect(self.rect(), QColor('#0d0d1a'))

    def paintEvent(self, event):
        painter = QPainter(self)
        top_offset = getattr(self, '_embedded_background_top_offset', 0)
        canvas_size = self.parentWidget().size() if top_offset and self.parentWidget() else None
        self.paint_shared_background(painter, top_offset, canvas_size)
        painter.end()

    def __init__(self, rulesmd_value, csf_value, artmd_value, map_value,
                 mix95=None, mix_cameo=None, mix_cameomd=None,
                 sign_in_days=0, rewards_url=None, game_data_provider=None,
                 info_data=None, user_config=None, user_code=None,
                 commander_window=None):
        super().__init__()
        self.setProperty('responsivePageManaged', True)

        # The record window is normally opened as a standalone top-level
        # window. Keep an explicit owner so its shared navigation button can
        # return to the launcher command center without creating a second
        # window-level back button.
        self._commander_window = commander_window
        
        self.rulesmd_value = rulesmd_value
        self.csf_value = csf_value
        self.artmd_value = artmd_value
        self.map_value = map_value
        self.mix95 = mix95
        self.mix_cameo = mix_cameo
        self.mix_cameomd = mix_cameomd
        self._icon_cache = {}  # 缓存已加载的单位图标 {unitname: QPixmap}
        self._icon_size = 48  # 图标显示尺寸（像素）增大到48px
        self.fps = 60
        self.base_types = ["infantry", "vehicle", "aircraft", "building"]

        # 签到/等级/奖励相关
        self._sign_in_days = sign_in_days
        self._rewards_url = rewards_url
        self._rewards_data = []  # 从线上加载的奖励列表
        self._game_data_provider = game_data_provider  # 用于获取战绩条件判断
        self._has_beaten_hard_general = False  # 是否击败过困难上将
        # 音乐包相关
        self._info_data = info_data or {}   # info.json 解析后的字典
        self._user_config = user_config     # UserConfig 实例，用于持久化当前音乐包
        self._music_pack_buttons = {}       # {pack_name: QPushButton}，用于跨卡片刷新
        self._music_dl_thread = None        # 当前下载线程（同时只允许一个）
        self._user_code = user_code or ''       # 用户码，用于拉取云端简略战绩

        self.setWindowTitle("战绩系统")
        icon = QIcon()
        icon.addPixmap(QPixmap("./logo_trans.png"), QIcon.Normal, QIcon.Off)
        self.setWindowIcon(icon)
        self.setMinimumSize(0, 0)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.all_data = []  # 存所有对局
        self.data_list = [] # 存筛选后的所有对局
        self.data_list_2 = [] # 存筛选后的所有对局_2
        self.current_data_list = [] # 存当前选中的所有对局
        self.filtered_data = None

        # ===== 控件 =====
        self.btn = QPushButton("加载战绩")
        self.btn.setMinimumHeight(44)
        self.btn.setObjectName("signinBtn")
        self.btn.clicked.connect(self.load_dat)

        self.combo = NoWheelComboBox()
        self.combo.setMinimumHeight(36)
        # AdjustToContents measures every row whenever the popup is opened.
        # The battle history can contain hundreds/thousands of records, so
        # that synchronous size pass blocks the GUI and makes the dropdown
        # appear to freeze.  Keep a stable width based on the minimum content
        # length instead; the popup itself remains fully scrollable.
        self.combo.setSizeAdjustPolicy(
            NoWheelComboBox.AdjustToMinimumContentsLengthWithIcon
        )
        self.combo.setMinimumContentsLength(12)
        self.combo.currentIndexChanged.connect(self.on_select_game)

        # 损失率/击杀率：不再使用折叠框，改为普通容器
        self.loss_box = _CombatBox("损失率")
        self.kill_box = _CombatBox("击杀率")
        self._combat_expanded = False  # 是否展开更多
        self._loss_count = 0           # 损失率数据总行数
        self._kill_count = 0           # 击杀率数据总行数
        self._expand_btn = None        # 展开按钮（布局构建后才赋值）

        self.parse_country_map()
        self.try_auto_load()
        self.parse_text()

        # ============================================================
        # 布局重制：左右双栏 Splitter 设计
        # 左栏：签到/奖励 + 总体统计 + 阵亡率/击杀率
        # 右栏：顶部工具栏 + 筛选区 + 图表
        # ============================================================

        # ============================================================
        # 左栏内容构建
        # ============================================================
        left_panel_layout = QVBoxLayout()
        left_panel_layout.setContentsMargins(12, 12, 8, 12)
        left_panel_layout.setSpacing(12)
        self._record_left_layout = left_panel_layout

        # ── 签到 / 奖励面板 ──
        profile_widget = QWidget()
        profile_widget.setObjectName("profilePanel")
        profile_layout = QVBoxLayout()
        profile_layout.setContentsMargins(18, 14, 18, 14)
        profile_layout.setSpacing(12)
        self._profile_layout = profile_layout
        self._profile_widget = profile_widget

        # 紧凑签到行：头像在左，状态与操作在右。
        level_row = QHBoxLayout()
        level_row.setSpacing(10)
        level_row.setAlignment(Qt.AlignTop)
        self._profile_level_layout = level_row

        # ── 用户头像（最左边，右键菜单）+ 昵称 ──
        avatar_col = QVBoxLayout()
        avatar_col.setSpacing(4)
        avatar_col.setAlignment(Qt.AlignHCenter)
        self._avatar_label = _AvatarLabel()
        self._avatar_label.change_avatar_requested.connect(self._on_change_avatar)
        self._avatar_label.show_user_code_requested.connect(self.show_user_code_dialog_signal)
        self._avatar_label.change_nickname_requested.connect(self._on_change_nickname)
        self._load_avatar()  # 加载头像图片
        avatar_col.addWidget(self._avatar_label, 0, Qt.AlignHCenter)

        # 昵称 label（头像正下方）
        _init_display_name = ''
        if self._user_config:
            _init_display_name = self._user_config.get('display_name', '')
        self._display_name_label = QLabel(_init_display_name or '未设置昵称')
        self._display_name_label.setAlignment(Qt.AlignHCenter)
        self._display_name_label.setStyleSheet(
            "color: #aaddff; font: 9pt 'Microsoft YaHei'; "
            "background: transparent;"
        )
        avatar_col.addWidget(self._display_name_label, 0, Qt.AlignHCenter)

        level_row.addLayout(avatar_col, 0)

        self._days_label = QLabel(f"累计签到 {self._sign_in_days} 天")
        self._days_label.setFont(QFont("Microsoft YaHei", 14))
        self._days_label.setStyleSheet("color: #FFD700;")
        signin_controls = QVBoxLayout()
        signin_controls.setContentsMargins(0, 0, 0, 0)
        signin_controls.setSpacing(5)
        signin_controls.addWidget(self._days_label, 0, Qt.AlignTop)
        self._signin_btn = QPushButton("打卡签到")
        self._signin_btn.setProperty(
            'recordFontBaseline', RECORD_SIGNIN_BUTTON_FONT_SIZE)
        self._signin_btn.setMinimumSize(130, 42)
        self._signin_btn.setSizePolicy(QSizePolicy.MinimumExpanding,
                                       QSizePolicy.Fixed)
        self._signin_btn.setObjectName("signinBtn")
        self._signin_btn.clicked.connect(self._on_signin_clicked)
        # 刷新按钮（刷新战绩+奖励，放在签到旁边）
        self._refresh_btn = QPushButton("刷新")
        self._refresh_btn.setMinimumSize(90, 42)
        self._refresh_btn.setSizePolicy(QSizePolicy.MinimumExpanding,
                                        QSizePolicy.Fixed)
        self._refresh_btn.setToolTip("重新从本地和云端加载最新战绩及奖励状态")
        self._refresh_btn.setStyleSheet(
            "QPushButton { background: rgba(40,80,140,0.7); color: #aaddff; "
            "border: 1px solid rgba(100,160,255,0.4); border-radius: 8px; "
            "font: bold 11pt 'Microsoft YaHei'; }"
            "QPushButton:hover { background: rgba(60,120,200,0.85); border-color: rgba(140,200,255,0.7); color: #ffffff; }"
            "QPushButton:pressed { background: rgba(30,60,120,0.9); }"
            "QPushButton:disabled { background: rgba(40,40,40,0.5); color: #555555; border-color: rgba(80,80,80,0.3); }"
        )
        self._refresh_btn.clicked.connect(self._on_refresh_clicked)
        signin_controls.addWidget(self._signin_btn, 0, Qt.AlignLeft)
        signin_controls.addStretch()
        level_row.addLayout(signin_controls, 1)
        profile_layout.addLayout(level_row)
        self._signin_controls_layout = signin_controls

        # 奖励成就（可折叠）
        self._rewards_collapsible = CollapsibleBox("🏆 奖励成就")
        self._rewards_collapsible.toggle_button.setStyleSheet(
            "QToolButton { border: none; color: #FFD700; }"
        )
        self._kbn_rewards_layout   = QVBoxLayout()
        self._unit_rewards_layout  = QVBoxLayout()
        self._music_rewards_layout = QVBoxLayout()
        self._kbn_rewards_layout.setSpacing(4)
        self._unit_rewards_layout.setSpacing(4)
        self._music_rewards_layout.setSpacing(4)

        # ── 子折叠框：看板娘成就奖励 ──
        _kbn_sub = CollapsibleBox("🎭 一、看板娘成就奖励")
        _kbn_sub.toggle_button.setStyleSheet(
            "QToolButton { border: none; font-size: 10pt; color: #FFA500; "
            "background: rgba(60,20,10,0.7); border-radius: 6px; }"
            "QToolButton:checked { color: #FFD700; background: rgba(100,30,10,0.85); }"
        )
        _kbn_sub.content_layout.addWidget(
            QLabel("解锁指定条件后，可在看板娘选择界面使用对应皮肤。"))
        _kbn_sub.content_layout.addLayout(self._kbn_rewards_layout)
        for lbl in _kbn_sub.content_area.findChildren(QLabel):
            if lbl.font().pointSize() < 12:
                lbl.setStyleSheet("color: #c0c0c0; font: 10pt 'Microsoft YaHei';")

        # ── 子折叠框：单位成就奖励 ──
        _unit_sub = CollapsibleBox("🦏 二、单位成就奖励（功能预留）")
        _unit_sub.toggle_button.setStyleSheet(
            "QToolButton { border: none; font-size: 10pt; color: #FFA500; "
            "background: rgba(60,20,10,0.7); border-radius: 6px; }"
            "QToolButton:checked { color: #FFD700; background: rgba(100,30,10,0.85); }"
        )
        _unit_sub.content_layout.addWidget(
            QLabel("解锁后可在游戏中使用特殊单位皮肤（功能预留，敬请期待）。"))
        _unit_sub.content_layout.addLayout(self._unit_rewards_layout)
        for lbl in _unit_sub.content_area.findChildren(QLabel):
            if lbl.font().pointSize() < 12:
                lbl.setStyleSheet("color: #c0c0c0; font: 10pt 'Microsoft YaHei';")

        # ── 子折叠框：音乐包成就奖励 ──
        _music_sub = CollapsibleBox("🎵 三、音乐包成就奖励（功能预留）")
        _music_sub.toggle_button.setStyleSheet(
            "QToolButton { border: none; font-size: 10pt; color: #FFA500; "
            "background: rgba(60,20,10,0.7); border-radius: 6px; }"
            "QToolButton:checked { color: #FFD700; background: rgba(100,30,10,0.85); }"
        )
        _music_sub.content_layout.addWidget(
            QLabel("音乐包成就功能预留，敬请期待。"))
        _music_sub.content_layout.addLayout(self._music_rewards_layout)
        for lbl in _music_sub.content_area.findChildren(QLabel):
            if lbl.font().pointSize() < 12:
                lbl.setStyleSheet("color: #c0c0c0; font: 10pt 'Microsoft YaHei';")

        # ── 子折叠框：其他奖励（占位）──
        _other_sub = CollapsibleBox("🎁 四、其他奖励（功能预留）")
        _other_sub.toggle_button.setStyleSheet(
            "QToolButton { border: none; font-size: 10pt; color: #FFA500; "
            "background: rgba(60,20,10,0.7); border-radius: 6px; }"
            "QToolButton:checked { color: #FFD700; background: rgba(100,30,10,0.85); }"
        )
        _other_placeholder = QLabel("🚧 其他奖励功能预留，敬请期待。")
        _other_placeholder.setStyleSheet("color: #888888; font: 10pt 'Microsoft YaHei'; padding: 8px 4px;")
        _other_placeholder.setAlignment(Qt.AlignCenter)
        _other_sub.content_layout.addWidget(_other_placeholder)

        self._rewards_collapsible.content_layout.addWidget(_kbn_sub)
        self._rewards_collapsible.content_layout.addWidget(_unit_sub)
        self._rewards_collapsible.content_layout.addWidget(_music_sub)
        self._rewards_collapsible.content_layout.addWidget(_other_sub)

        # 默认展开外层奖励成就（已迁移至独立"成就奖励"页面）
        self._rewards_collapsible.toggle_button.click()

        profile_widget.setLayout(profile_layout)
        left_panel_layout.addWidget(
            profile_widget, RECORD_SIGNIN_MODULE_STRETCH)

        # ── 总体统计面板 ──
        stats_widget = QWidget()
        stats_widget.setObjectName("statsPanel")
        self._record_stats_widget = stats_widget
        stats_layout = QVBoxLayout()
        stats_layout.setContentsMargins(18, 14, 18, 14)
        stats_layout.setSpacing(10)

        stats_title_row = QHBoxLayout()
        self.subtitle1 = QLabel("总体战绩")
        self.subtitle1.setFont(QFont("Microsoft YaHei", RECORD_STATS_TITLE_FONT_SIZE, QFont.Bold))
        self.subtitle1.setProperty('recordFontBaseline', RECORD_STATS_TITLE_FONT_SIZE)
        self.subtitle1.setStyleSheet("color: #FFD700;")
        stats_title_row.addWidget(self.subtitle1)
        stats_title_row.addStretch()
        stats_title_row.addWidget(
            self._refresh_btn, 0, Qt.AlignRight | Qt.AlignTop)
        stats_layout.addLayout(stats_title_row)

        # 筛选条件（竖排，紧凑）
        info_panel = self.create_info_panel()
        stats_layout.addLayout(info_panel)
        stats_widget.setLayout(stats_layout)
        stats_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        left_panel_layout.addWidget(
            stats_widget, RECORD_STATS_MODULE_STRETCH)

        # 左栏滚动容器
        left_scroll_content = QWidget()
        left_scroll_content.setLayout(left_panel_layout)
        left_scroll = QWidget()
        left_shell_layout = QVBoxLayout(left_scroll)
        left_shell_layout.setContentsMargins(0, 0, 0, 0)
        left_shell_layout.addWidget(left_scroll_content)
        left_scroll.setObjectName("leftScroll")
        left_scroll.setMinimumWidth(0)
        left_scroll.setMaximumWidth(16777215)
        left_scroll_content.setMinimumWidth(0)
        left_scroll_content.setMaximumWidth(16777215)
        left_scroll_content.setSizePolicy(QSizePolicy.Ignored,
                                          QSizePolicy.Expanding)
        self._record_left_scroll_content = left_scroll_content
        left_scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # ============================================================
        # 右栏内容构建
        # ============================================================
        right_panel_layout = QVBoxLayout()
        right_panel_layout.setContentsMargins(8, 12, 12, 12)
        right_panel_layout.setSpacing(10)
        self._record_right_layout = right_panel_layout

        # ── 顶部工具栏：标题 + 加载按钮 ──
        top_bar = QWidget()
        top_bar.setObjectName("topBar")
        top_bar_layout = QVBoxLayout()
        top_bar_layout.setContentsMargins(20, 12, 20, 12)
        self._record_top_layout = top_bar_layout
        self.title = QLabel("详细战绩数据")
        self.title.setFont(QFont("Microsoft YaHei", 17, QFont.Bold))
        self.title.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.title.setWordWrap(True)
        # 标题和加载按钮共用首行，按钮固定在标题右侧。
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(12)
        header_layout.addWidget(self.title, 1)
        header_layout.addWidget(
            self.btn, 0, Qt.AlignRight | Qt.AlignVCenter)
        top_bar_layout.addLayout(header_layout)

        # 文件提示保留在第二行，避免与标题和按钮争抢横向空间。
        _hint_label = QLabel("战绩文件：游戏根目录game_info.dat，卸载前请自行备份")
        _hint_label.setStyleSheet("color: #a0a0c0; font: 9pt 'Microsoft YaHei';")
        _hint_label.setAlignment(Qt.AlignRight)
        _hint_label.setWordWrap(True)
        _hint_label.setMinimumWidth(0)
        _hint_label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        top_bar_layout.addWidget(_hint_label)
        self._record_header_layout = header_layout
        self._record_hint_label = _hint_label
        top_bar.setLayout(top_bar_layout)
        right_panel_layout.addWidget(top_bar, RECORD_DETAIL_HEADER_STRETCH)

        # ── 图表区域 ──
        chart_container = QWidget()
        chart_container.setObjectName("chartContainer")
        self._record_chart_widget = chart_container
        chart_layout = QVBoxLayout()
        chart_layout.setContentsMargins(14, 12, 14, 12)
        chart_layout.setSpacing(10)
        self._record_chart_layout = chart_layout

        # 第一行：标题 + 对局选择
        ctrl_row1 = QHBoxLayout()
        ctrl_row1.setContentsMargins(0, 0, 0, 0)
        ctrl_row1.setSpacing(8)
        self.title2 = QLabel("对局详情")
        self.title2.setFont(QFont("Microsoft YaHei", RECORD_DETAIL_TITLE_FONT_SIZE, QFont.Bold))
        self.title2.setProperty('recordFontBaseline', RECORD_DETAIL_TITLE_FONT_SIZE)
        self.title2.setStyleSheet("color: #FFD700;")
        ctrl_row1.addWidget(self.title2)

        game_label = QLabel("选择对局")
        game_label.setFont(QFont("Microsoft YaHei", RECORD_GAME_LABEL_FONT_SIZE))
        game_label.setProperty('recordFontBaseline', RECORD_GAME_LABEL_FONT_SIZE)
        ctrl_row1.addWidget(game_label)
        self.combo.setMinimumHeight(34)
        self.combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        ctrl_row1.addWidget(self.combo, 1)
        self.combo.setMinimumWidth(160)
        self.timeline_btn = QPushButton('时间线')
        self.timeline_btn.setMinimumHeight(45)
        self.timeline_btn.setMinimumWidth(96)
        self.timeline_btn.setToolTip('查看当前对局时间线')
        self.timeline_btn.clicked.connect(self._show_timeline)
        ctrl_row1.addWidget(self.timeline_btn)
        self._record_detail_layout = ctrl_row1
        self._record_game_label = game_label
        chart_layout.addLayout(ctrl_row1)

        # ── 损失率 / 击杀率滚动区 + 单局分数 ──
        combat_row = QHBoxLayout()
        combat_row.setSpacing(14)
        combat_row.addWidget(self.loss_box, 1)
        combat_row.addWidget(self.kill_box, 1)

        self._expand_btn = None

        # 将两个独立滚动栏打包成一个 widget。
        combat_widget = QWidget()
        combat_widget.setObjectName("combatContainer")
        combat_vbox = QVBoxLayout()
        combat_vbox.setContentsMargins(0, 0, 0, 0)
        combat_vbox.setSpacing(4)
        combat_vbox.addLayout(combat_row)
        combat_widget.setLayout(combat_vbox)

        # 单局分数展示（替换原曲线图表）：展示自己/队友/AI 的建造/损失/摧毁等统计
        self._score_display_widget = QWidget()
        self._score_display_layout = QVBoxLayout(self._score_display_widget)
        self._score_display_layout.setContentsMargins(10, 10, 10, 10)
        self._score_display_layout.setSpacing(10)
        self._score_display_label = QLabel('请先加载/选择一局战绩')
        self._score_display_label.setAlignment(Qt.AlignCenter)
        self._score_display_label.setStyleSheet(
            "color: #888; font: 15pt 'Microsoft YaHei'; background: transparent;"
        )
        self._score_display_layout.addWidget(self._score_display_label)

        self._score_display_scroll = QScrollArea()
        self._score_display_scroll.setWidgetResizable(True)
        self._score_display_scroll.setFrameShape(QFrame.NoFrame)
        self._score_display_scroll.setObjectName("scoreDisplayScroll")
        self._score_display_scroll.setWidget(self._score_display_widget)

        # 垂直 Splitter：上方 combat，下方单局分数，拖动时总高度不变
        self._combat_chart_splitter = QSplitter(Qt.Vertical)
        self._combat_chart_splitter.setHandleWidth(4)
        self._combat_chart_splitter.addWidget(combat_widget)
        self._combat_chart_splitter.addWidget(self._score_display_scroll)
        self._combat_chart_splitter.setStretchFactor(0, RECORD_DETAIL_COMBAT_STRETCH)
        self._combat_chart_splitter.setStretchFactor(1, RECORD_DETAIL_SCORE_STRETCH)
        # 初始比例先给一个合理默认值，窗口显示后由 _update_combat_splitter_size 动态调整
        self._combat_chart_splitter.setSizes([200, 500])
        chart_layout.addWidget(self._combat_chart_splitter, 1)

        chart_container.setLayout(chart_layout)
        right_panel_layout.addWidget(
            chart_container, RECORD_DETAIL_CONTENT_STRETCH)

        right_panel = QWidget()
        right_panel.setLayout(right_panel_layout)
        right_panel.setMinimumSize(0, 0)
        right_panel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # ============================================================
        # 主 Splitter：左右分栏
        # ============================================================
        main_splitter = ResponsiveSections(Qt.Horizontal, ['总体战绩', '对局详情'])
        main_splitter.setObjectName("mainSplitter")
        main_splitter.addWidget(left_scroll)
        main_splitter.addWidget(right_panel)
        main_splitter.setStretchFactor(0, RECORD_LEFT_COLUMN_STRETCH)
        main_splitter.setStretchFactor(1, RECORD_RIGHT_COLUMN_STRETCH)
        main_splitter.setSizes(
            [RECORD_LEFT_COLUMN_STRETCH, RECORD_RIGHT_COLUMN_STRETCH])
        main_splitter.setHandleWidth(4)
        main_splitter.setChildrenCollapsible(False)

        self._record_page = main_splitter
        self._record_left_scroll = left_scroll
        self._record_right_panel = right_panel
        self._timeline_page = BattleTimelinePage(
            self._get_unit_icon_pixmap,
            rulesmd_value=self.rulesmd_value,
        )
        self._page_stack = QStackedWidget()
        self._page_stack.addWidget(self._record_page)
        self._page_stack.addWidget(self._timeline_page)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        root_layout.addWidget(self._page_stack)
        self._root_layout = root_layout
        self._set_record_navigation()

        # 填充奖励数据
        self._fill_rewards_from_kbn_data()
        self._fill_placeholder_rewards()

        self.apply_style()
        self._record_metrics_watcher = RecordMetricsWatcher(self)
        self.update_stats()
        self.update_score_display()
        # 延迟调整 combat/chart Splitter 比例（等窗口渲染完成后再计算实际高度）
        from PyQt5.QtCore import QTimer
        QTimer.singleShot(0, self._update_combat_splitter_size)

        # Personal match details are local-only; cloud data is reserved for
        # aggregate progress and the separate global statistics view.

    def setup_bottom_layout(self, bottom_layout):
        """兼容保留，实际布局已移至左栏 combatPanel"""
        pass

    def _show_timeline(self):
        data = self.current_data_list[0] if self.current_data_list else None
        battle_name = self.combo.currentText() if self.combo.currentIndex() >= 0 else ''
        self._timeline_page.set_battle(data, battle_name)
        self._page_stack.setCurrentWidget(self._timeline_page)
        self._set_timeline_navigation()

    def _show_record_page(self):
        self._page_stack.setCurrentWidget(self._record_page)
        self._set_record_navigation()

    def _set_record_navigation(self):
        self._update_embedded_navigation('record')

    def _set_timeline_navigation(self):
        self._update_embedded_navigation('timeline')

    def _update_embedded_navigation(self, mode):
        """Update the existing launcher embed button, when embedded.

        PlayinfoSystem is also usable as a standalone window, so the method
        quietly does nothing when the launcher has not attached an embed
        button. In the normal commander-center flow this is the one and only
        top-left navigation button.
        """
        button = getattr(self, '_embedded_back_btn', None)
        if button is None:
            return
        if mode == 'timeline':
            button.setText('← 返回战绩系统')
            self._embedded_back_target = self._show_record_page
        else:
            button.setText('← 返回指挥中心')
            self._embedded_back_target = getattr(
                self, '_embedded_default_back_target', None
            )

    def _return_to_commander_center(self):
        """Hide the record window and restore the launcher command center."""
        self.hide()
        owner = self._commander_window
        if owner is not None:
            try:
                owner.show()
                owner.raise_()
                owner.activateWindow()
            except RuntimeError:
                # The launcher may have already been closed during shutdown.
                pass

    def get_duiju_name(self, data):
        name = str(data.get('start_game_time', ''))
        name += '_' + self._country_display_name(data.get('country'))
        return name

    def _country_key(self, country):
        """Return the canonical rules country key for old/new record values."""
        # Control bytes from an invalid memory string are not Chinese text.
        value = ''.join(ch for ch in str(country or '') if ch.isprintable()).strip()
        if not value:
            return ''

        # Cloud records may contain the localized CSF name directly. Resolve
        # it from the canonical launcher mapping before consulting the parsed
        # rules/csf dictionaries (which can differ by language pack).
        try:
            from launcher_lib.core.config import PathConfig
            for localized, info in PathConfig().country_mapping.items():
                if value == str(localized).strip():
                    return str(info.get('eng', '')).strip() or value
        except Exception:
            pass

        # Records written before spawn.ini support used the rules key, while
        # newer records may contain the localized CSF name from spawn.ini.
        for key, display in self.country_map.items():
            if key in ('all', 'gdi', 'nod', 'thirdside'):
                continue
            if value == str(key) or value.casefold() == str(key).casefold():
                return key
            if value == str(display) or value.casefold() == str(display).casefold():
                return key

        # Some newer records were uploaded with the launcher's localized
        # country name (for example ``苏维埃北非``) instead of the rules key
        # (``Africans``).  Resolve those aliases to the same canonical key so
        # old and new records participate in identical filters/statistics.
        return value

    def _country_display_name(self, country):
        """Resolve a record country safely, preserving unknown localized names."""
        value = ''.join(ch for ch in str(country or '') if ch.isprintable()).strip()
        if not value:
            return '未知国家'

        key = self._country_key(value)
        display = self.country_map.get(key)
        if display:
            return display

        # An unknown/custom country can already be a localized display name.
        return value
        
    def change_bottom_combo(self):
        """Refresh detail selector with the newest ten local matches only.

        The left-side controls belong to aggregate statistics and must not
        change the detail history shown on the right.
        """
        self.data_list = list(reversed(self.all_data))[:10]
        self.data_list_2 = list(self.data_list)
        self.combo.blockSignals(True)
        self.combo.clear()
        for data in self.data_list:
            self.combo.addItem(self.get_duiju_name(data))
        if self.data_list:
            self.combo.setCurrentIndex(0)
        self.combo.blockSignals(False)
        self.current_data_list = self.data_list[:1]
        self._combat_expanded = False
        if self._expand_btn is not None:
            self._expand_btn.setText("▼ 展开更多")
        self.update_loss_box()
        self.update_kill_box()
        self.update_score_display()
        return

        # Legacy filtered-detail implementation retained below for reference.
        # 复用左栏的筛选条件（country_combo / map_combo / diff_combo / map_diff_combo / money_combo）
        combos = [self.country_combo, self.map_combo, self.diff_combo, self.map_diff_combo, self.money_combo]
        remaps = [self.country_remap, self.map_remap, self.diff_remap, self.map_diff_remap, self.money_remap]
        selected = []
        for combo in combos:
            text = combo.currentText()
            parse_text = remaps[combos.index(combo)][text]
            selected.append(parse_text)
        
        self.data_list = []
        for data in self.all_data:
            country_flag, map_flag, diff_flag, map_diff_flag, money_flag = 0, 0, 0, 0, 0 
            if selected[0] == 'all':
                country_flag = 1
            elif selected[0] in ['gdi', 'nod', 'thirdside'] and self._country_key(data.get('country')) in self.side_map[selected[0]]:
                country_flag = 1
            elif selected[0] == self._country_key(data.get('country')):
                country_flag = 1
            
            if selected[1] == 'all':
                map_flag = 1
            elif selected[1] == str(data.get('map_index', '')).strip():
                map_flag = 1
    
            if selected[2] == 'all':
                diff_flag = 1
            elif selected[2] == data['enemy_country_mode']:
                diff_flag = 1
            
            if selected[3] == 'all':
                map_diff_flag = 1
            elif selected[3] == data['game_mode']:
                map_diff_flag = 1
            
            if selected[4] == 'all':
                money_flag = 1
            elif selected[4] == '5000020' and data['start_money'] == '50000' and data['start_unitcount'] == '20':
                money_flag = 1
            elif selected[4] == '3000000' and data['start_money'] == '30000' and data['start_unitcount'] == '0':
                money_flag = 1
            elif selected[4] == '3000010' and data['start_money'] == '30000' and data['start_unitcount'] == '10':
                money_flag = 1

            if country_flag == 1 and map_flag == 1 and diff_flag == 1 and map_diff_flag == 1 and money_flag == 1:
                self.data_list.append(data)

        # ===== 填充下拉框（倒序，最新对局在前）=====
        self.data_list = list(reversed(self.data_list))
        self.combo.blockSignals(True)
        self.combo.clear()
        for i in range(len(self.data_list)):
            self.combo.addItem(self.get_duiju_name(self.data_list[i]))
        self.combo.setCurrentIndex(0)
        self.combo.blockSignals(False)
        self.current_data_list = self.data_list[:1]
        # 切换筛选条件时重置展开状态
        self._combat_expanded = False
        if self._expand_btn is not None:
            self._expand_btn.setText("▼ 展开更多")
        self.update_loss_box()
        self.update_kill_box()
        self.update_score_display()
    
    def change_bottom_combo_compare(self):
        """已废弃，保留兼容性"""
        pass

    def parse_country_map(self):
        countries = self.rulesmd_value['countries']
        self.country_map = {'all': '全部阵营', 'gdi': '全部盟军', 'nod': '全部苏军', 'thirdside': '全部尤里'}
        for cname in countries:
            if cname in ['35', '36']:
                continue
            ini_info = self.rulesmd_value[countries[cname]]
            UIName = ini_info['uiname']
            UIName = UIName.split(':')[-1]
            csfname = f'name:{UIName}'
            csf_info = self.csf_value[csfname]
            self.country_map[countries[cname]] = csf_info['text']
        self.country_remap = {value: key for key, value in self.country_map.items()}

    def parse_text(self):
        # 读取阵营国家集合
        self.side_map = {}
        sides = self.rulesmd_value['sides']
        for key in sides:
            if key in self.country_map:
                self.side_map[key] = sides[key].split(',')

        self.map_map = {"all": "全部地图"}
        self.map_modes = {}
        self.map_sections = {}
        maps = self.map_value['multimaps']
        for key in maps:
            section = self.map_value[maps[key]]
            desc = section['description'].lower()
            csf_info = self.csf_value[desc]
            map_key = str(int(key) - 1)
            self.map_map[map_key] = csf_info['text']
            self.map_sections[map_key] = str(maps[key]).strip()
            raw_modes = str(section.get('gamemode', '') or '').strip()
            self.map_modes[map_key] = [m.strip().lower() for m in raw_modes.split(',') if m.strip()]
        self.map_remap = {value: key for key, value in self.map_map.items()}

        self.diff_map = {
            "all": "全部AI难度",
            "6": "士官：初出茅庐",
            "5": "中等：久经沙场",
            "4": "困难：冷酷凶残"
        }
        self.diff_remap = {value: key for key, value in self.diff_map.items()}

        self.map_diff_map = {
            "3": "作战：简单",
            "4": "作战：中等",
            "5": "作战：困难",
            "23": "比赛模式",
        }
        self.map_diff_remap = {value: key for key, value in self.map_diff_map.items()}

        self.money_map = {
            "all": "全部资金全部队",
            "5000020": "5万20",
            "3000010": "3万10",
            "3000000": "3万0"
        }
        self.money_remap = {value: key for key, value in self.money_map.items()}

    def create_info_panel(self):
        """左栏总体数据面板：筛选条件竖排 + 统计数据 2×3 网格"""
        panel = QVBoxLayout()
        filter_widget = QWidget()
        filter_widget.setLayout(panel)
        panel.setSpacing(RECORD_STATS_FILTER_ROW_SPACING)

        # ===== 筛选条件标题 =====
        filter_title = QLabel("筛选条件")
        filter_title.setFont(QFont("Microsoft YaHei", 11, QFont.Bold))
        filter_title.setStyleSheet("color: #a0c8ff; margin-bottom: 2px;")
        panel.addWidget(filter_title)

        # ===== 筛选条件（标签 + 下拉框，模式位于最上方） =====
        self.country_combo = NoWheelComboBox()
        self.country_combo.addItems(self.country_map.values())
        self.map_combo = NoWheelComboBox()
        self.map_combo.addItems(self.map_map.values())
        self.diff_combo = NoWheelComboBox()
        self.diff_combo.addItems(self.diff_map.values())
        self.map_diff_combo = NoWheelComboBox()
        self.map_diff_combo.addItems(self.map_diff_map.values())
        self.map_diff_combo.setCurrentIndex(self.map_diff_combo.findText("作战：简单"))
        self.money_combo = NoWheelComboBox()
        self.money_combo.addItems(self.money_map.values())

        filter_rows = [
            ("模式：", self.map_diff_combo),
            ("阵营：", self.country_combo),
            ("地图：", self.map_combo),
            ("难度：", self.diff_combo),
            ("条件：", self.money_combo),
        ]
        self._record_filter_labels = []
        for label_text, combo in filter_rows:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(6)
            label = QLabel(label_text)
            self._record_filter_labels.append(label)
            label.setFixedWidth(72)
            label.setStyleSheet("color: #a0c8ff;")
            combo.setFixedHeight(34)
            combo.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            row_layout.addWidget(label)
            row_layout.addWidget(combo, 1)
            panel.addWidget(row)

        panel.addSpacing(RECORD_STATS_FILTER_TO_GRID_SPACING)

        # ===== 统计数据：2列 × 3行 网格 =====
        self.stat_games   = QLabel("场次\n0")
        self.stat_winrate = QLabel("胜率\n0%")
        self.stat_value   = QLabel("评分\n0")
        self.stat_loss    = QLabel("损失价值\n0")
        self.stat_kd      = QLabel("战损比\n0")
        self.stat_time    = QLabel("时长\n0min")

        stats_grid = QGridLayout()
        stats_grid.setSpacing(6)
        stat_items = [self.stat_games, self.stat_winrate,
                      self.stat_value, self.stat_loss,
                      self.stat_kd,    self.stat_time]
        # 每个卡片的强调色（顶部高亮线颜色）
        _card_accent = [
            "rgba(255,200,0,0.70)",    # 场次 - 金
            "rgba(80,200,120,0.70)",   # 胜率 - 绿
            "rgba(90,160,255,0.70)",   # 评分 - 蓝
            "rgba(233,69,96,0.70)",    # 损失 - 红
            "rgba(180,100,255,0.70)",  # 战损比 - 紫
            "rgba(0,210,210,0.70)",    # 时长 - 青
        ]
        for i, s in enumerate(stat_items):
            s.setAlignment(Qt.AlignCenter)
            s.setMinimumHeight(120)
            s.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
            accent = _card_accent[i % len(_card_accent)]
            s.setStyleSheet(f"""
                QLabel {{
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                        stop:0 rgba(80,20,20,0.80), stop:1 rgba(40,8,8,0.80));
                    border: 1px solid rgba(255,255,255,0.10);
                    border-top: 2px solid {accent};
                    border-radius: 10px;
                    padding: 10px 4px;
                    color: #f0f8ff;
                    font: bold 12pt "Microsoft YaHei";
                }}
            """)
            stats_grid.addWidget(s, i // 2, i % 2)

        stats_widget = QWidget()
        stats_widget.setLayout(stats_grid)
        sections = ResponsiveSections(Qt.Vertical, ['筛选条件', '统计结果'])
        sections.addWidget(filter_widget)
        sections.addWidget(stats_widget)
        sections.setStretchFactor(0, 1)
        sections.setStretchFactor(1, 1)
        self._record_stats_sections = sections

        for cb in [self.country_combo, self.map_combo, self.diff_combo,
                   self.map_diff_combo, self.money_combo]:
            cb.currentIndexChanged.connect(self.update_stats)
            cb.currentIndexChanged.connect(self.change_bottom_combo)
        self.map_diff_combo.currentIndexChanged.connect(self._on_stats_mode_changed)
        # Apply the default mode's map set immediately (before the user opens
        # the filter), matching the single-player map selector behavior.
        self._on_stats_mode_changed(self.map_diff_combo.currentIndex())
        result = QVBoxLayout()
        result.addWidget(sections)
        return result

    def _map_matches_stats_mode(self, map_key, mode_key):
        """Match missionsmd.pkt gamemode values like single-player does."""
        if mode_key == 'all':
            return True
        modes = self.map_modes.get(str(map_key), [])
        if not modes:
            return False
        if mode_key == '23':
            # mpmodesmd.ini maps GameMode=23 (比赛模式) to ``pvematch``.
            # These are the special referee/PVE match maps, not pvpgame.
            return any(m == 'pvematch' or m.startswith('pvematch_') for m in modes)
        return any(m == 'standard' or m.startswith('standard_') for m in modes)

    def _on_stats_mode_changed(self, _index):
        """Rebuild map choices when the selected game mode changes."""
        mode_key = self.map_diff_remap.get(self.map_diff_combo.currentText(), '3')
        current_key = self.map_remap.get(self.map_combo.currentText(), 'all')
        available = {'all': '全部地图'}
        for key, name in self.map_map.items():
            if key != 'all' and self._map_matches_stats_mode(key, mode_key):
                available[key] = name
        self.map_combo.blockSignals(True)
        self.map_combo.clear()
        self.map_combo.addItems(available.values())
        restore_name = available.get(current_key, '全部地图')
        self.map_combo.setCurrentIndex(self.map_combo.findText(restore_name))
        self.map_remap = {value: key for key, value in available.items()}
        self.map_combo.blockSignals(False)
        self.update_stats()
        self.change_bottom_combo()


    def filter_data(self):
        country = self.country_combo.currentText()
        map_ = self.map_combo.currentText()
        diff = self.diff_combo.currentText()
        map_diff = self.map_diff_combo.currentText()
        money = self.money_combo.currentText()

        result = []

        for case in self.all_data:
            # ===== 国家 =====
            if '全部' not in country:
                if self._country_display_name(case.get("country")) != country:
                    continue
            else:
                label = self.country_remap[country]
                if label != 'all':
                    casecountry = self._country_key(case.get("country"))
                    if casecountry not in self.side_map[label]:
                        continue
            # ===== 地图 =====
            if map_ != "全部地图":
                # Cloud/slim records may deserialize the index as int while
                # map_map uses string keys (and legacy records use strings).
                # Normalize before lookup so selecting a map never drops all
                # otherwise matching records.
                map_index = case.get("map_index", "")
                recorded_map_name = str(case.get("map_name", "") or "").strip()
                resolved_map_name = recorded_map_name or self.map_map.get(
                    str(map_index).strip(), ""
                )
                if resolved_map_name != map_:
                    continue

            # ===== 难度 =====
            if diff != "全部AI难度":
                if self.diff_map.get(case.get("enemy_country_mode"), "") != diff:
                    continue

            # ===== 地图难度 =====
            if map_diff != "全部地图难度":
                if self.map_diff_map.get(case.get("game_mode"), "") != map_diff:
                    continue

            # ===== 金钱 =====
            if money != "全部资金全部队":
                cmoney = case.get("start_money", "")
                cucount = case.get("start_unitcount", "")
                if money == "5万20" and cmoney == '50000' and cucount == '20':
                    pass
                elif money == "3万10" and cmoney == '30000' and cucount == '10':
                    pass
                elif money == "3万0" and cmoney == '30000' and cucount == '0':
                    pass
                else:
                    continue

            result.append(case)

        return result

    def update_stats(self):
        data = self.filter_data()

        # Aggregate statistics must use one coherent source.  Cloud slim
        # records are the authoritative history (the local DAT is capped at
        # ten rows), and their player country is stored in ``ac``; ``c`` is a
        # scenario/map country and must not be used for country filters.
        cloud_records = getattr(self, '_cloud_slim_stats_records', None) or []
        stats_data = self._filter_stats_records(cloud_records) if cloud_records else data

        local_games = len(data)
        cloud_games = 0
        cloud_wins = 0
        if self._user_config is not None:
            try:
                cloud_games = int(self._user_config.get('total_battle_games', 0) or 0)
                cloud_wins = int(self._user_config.get('total_battle_wins', 0) or 0)
            except (TypeError, ValueError):
                cloud_games = cloud_wins = 0
        total_games = cloud_games or local_games
        # When a country filter is active, derive the aggregate from cloud
        # slim records so the label follows the selected country as well.
        selected_country = ''
        if hasattr(self, 'country_combo'):
            selected_country = str(self.country_combo.currentText() or '')
        if cloud_records:
            total_games = len(stats_data)
            wins = sum(1 for r in stats_data if r.get('v', r.get('victory_label', False)))
        else:
            wins = cloud_wins if cloud_games else sum(1 for d in stats_data if d.get("victory_label", False))
            total_games = cloud_games or len(stats_data)

        if total_games == 0:
            self.stat_games.setText("场次\n0")
            self.stat_winrate.setText("胜率\n0%")
            self.stat_value.setText("评分\n0")
            self.stat_loss.setText("损失价值\n0")
            self.stat_kd.setText("战损比\n0")
            self.stat_time.setText("平均时间\n0")
            return

        # ===== 场次 =====
        self.stat_games.setText(f"场次\n{total_games}")

        # ===== 胜率（先假设有字段）=====
        winrate = wins / total_games * 100
        self.stat_winrate.setText(f"胜率\n{winrate:.1f}%")
        
        # ===== 评分 =====
        total_values = []
        total_kd = 0
        for d in stats_data:
            if 's' in d:
                total_values.append(float(d.get('s', 0) or 0))
                continue
            if d.get('_is_slim'):
                # 简略战绩：直接用 _slim_score
                total_values.append(d.get('_slim_score', 0))
            else:
                for key in d.get('gameover_player_info', {}):
                    score = d['gameover_player_info'][key].get("score", 0)
                    total_values.append(score)
                    break
                else:
                    total_values.append(0)
            
        total_value = sum(total_values) / len(stats_data) if stats_data else 0
        self.stat_value.setText(f"评分\n{total_value:.2f}")
        
        # ===== 战损比 =====
        relative_list = ['infantry', 'vehicle', 'aircraft', 'building']
        total_losses = []
        for d in stats_data:
            if 'tl' in d:
                total_losses.append(float(d.get('tl', 0) or 0))
                continue
            if d.get('_is_slim'):
                # 简略战绩：直接用 _slim_total_loss（单位数，无法精确计算价值，用数量代替）
                total_losses.append(d.get('_slim_total_loss', 0))
            else:
                total_loss = 0
                for rl in relative_list:
                    if rl not in d:
                        continue
                    for each_unit in d[rl]:
                        unit_data = d[rl][each_unit]
                        unit_cost = int(unit_data.get('cost', 0))
                        # 新格式：从 all_keys 推算损失
                        all_keys = unit_data.get('all_keys', {})
                        dead_count = sum(1 for t in all_keys.values() if t.get('is_dead', False))
                        total_loss += dead_count * unit_cost
                total_losses.append(total_loss)
        
        kd = sum(total_values) / sum(total_losses) if sum(total_losses) > 0 else 1e-5
        # kd = sum(total_kills) / total_games if total_games > 0 else 0
        self.stat_kd.setText(f"战损比\n{kd:.2f}")

        loss = sum(total_losses) / len(stats_data) if stats_data else 0
        self.stat_loss.setText(f"损失价值\n{loss:.2f}")

        total_times = []
        for d in stats_data:
            if 'd' in d:
                dur = float(d.get('d', 0) or 0)
                if dur > 0:
                    total_times.append(dur)
                continue
            if d.get('_is_slim'):
                # 简略战绩：直接用 _slim_duration（秒）
                dur = d.get('_slim_duration', 0)
                if dur > 0:
                    total_times.append(dur)
            else:
                st = datetime.strptime(d["start_game_time"], "%Y-%m-%d %H:%M:%S")
                if 'end_game_time' not in d:
                    continue
                et = datetime.strptime(d["end_game_time"], "%Y-%m-%d %H:%M:%S")
                total_times.append((et - st).total_seconds())
        avg_time = (sum(total_times) / len(total_times) / 60) if total_times else 0
        self.stat_time.setText(f"平均时间\n{avg_time:.1f}min")

    def _filter_stats_records(self, records):
        """Filter cloud slim records using the same controls as the UI."""
        selected = [self.country_remap[self.country_combo.currentText()],
                    self.map_remap[self.map_combo.currentText()],
                    self.diff_remap[self.diff_combo.currentText()],
                    self.map_diff_remap[self.map_diff_combo.currentText()],
                    self.money_remap[self.money_combo.currentText()]]
        log_info(
            f'[stats-debug] filters country_text={self.country_combo.currentText()!r} '
            f'country_key={selected[0]!r} mode={selected[3]!r} records={len(records)}',
            force=True,
        )
        result = []
        country_debug = {}
        for rec in records:
            # ``c`` is the player's country; ``ac`` contains AI countries.
            countries = {self._country_key(rec.get('c', ''))}
            if str(rec.get('gm', '')).strip() == selected[3]:
                country_debug.setdefault(tuple(sorted(countries)), 0)
                country_debug[tuple(sorted(countries))] += 1
            country = selected[0]
            if country != 'all':
                if country in ('gdi', 'nod', 'thirdside'):
                    side_keys = {str(k).casefold() for k in self.side_map.get(country, [])}
                    if not {str(k).casefold() for k in countries}.intersection(side_keys):
                        continue
                elif self._country_key(country).casefold() not in {str(k).casefold() for k in countries}:
                    continue
            if selected[1] != 'all':
                selected_map_key = str(selected[1]).strip()
                selected_map_name = self.map_map.get(selected_map_key, '')
                selected_map_section = self.map_sections.get(selected_map_key, '')
                record_section = str(rec.get('ms', rec.get('map_section', '')) or '').strip()
                record_name = str(rec.get('mn', rec.get('map_name', '')) or '').strip()
                # ScenIndex is mode-local (not a stable map identity).  Match
                # the section/name first, then support legacy rows by index.
                if record_section or record_name:
                    if not ({selected_map_name, selected_map_section} & {record_section, record_name}):
                        continue
                elif str(rec.get('m', rec.get('map_index', ''))).strip() != str(selected[1]).strip():
                    continue
            if selected[2] != 'all' and str(rec.get('ecm', rec.get('enemy_country_mode', ''))) != selected[2]:
                continue
            if selected[3] != 'all' and str(rec.get('gm', rec.get('game_mode', ''))) != selected[3]:
                continue
            if selected[4] != 'all':
                money = str(rec.get('sm', rec.get('start_money', '')))
                units = str(rec.get('uc', rec.get('start_unitcount', '')))
                expected = {'5000020': ('50000', '20'), '3000010': ('30000', '10'), '3000000': ('30000', '0')}[selected[4]]
                if (money, units) != expected:
                    continue
            result.append(rec)
        log_info(f'[stats-debug] mode-matching country_keys={country_debug!r} result={len(result)}', force=True)
        return result

    def try_auto_load(self):
        default_path = "game_info.dat"

        success = self.load_dat_from_path(default_path)

        if success:
            print("已自动加载 game_info.dat")
        else:
            print("未找到 game_info.dat，跳过自动加载")
            # 本地无DAT文件，尝试从云端战绩重建
            # Personal detail history is local-only.  Do not rebuild it from
            # cloud slim records when the local DAT is missing.
            self.all_data = []

    def _rebuild_dat_from_cloud(self, dat_path: str):
        # Deprecated: personal detail records must never be reconstructed from
        # the cloud.  The method remains only for compatibility.
        return
        """当本地 DAT 不存在时，从云端简略战绩重建本地 DAT 文件。

    重建后立即加载，保证战绩系统战绩显示与云端一致。
        后续 _merge_cloud_slim_records 调用时，因本地已有这些记录（时间去重），不会重复添加。
        """
        try:
            from launcher_lib.core.supabase_client import download_battle_records_slim
            slim_records = download_battle_records_slim(self._user_code)
        except Exception as e:
            log_error(f'[playerinfo_system.py] _rebuild_dat_from_cloud: 拉取云端战绩失败 - {e}')
            return

        if not slim_records:
            log_info('[playerinfo_system.py] _rebuild_dat_from_cloud: 云端无战绩，无需重建', force=True)
            return

        # 将简略战绩转换为 all_data 兼容格式（与 _merge_cloud_slim_records 保持一致）
        # 按 start_game_time 去重（云端可能存在重复记录），保留最后一条
        rebuilt_data = []
        seen_times = set()
        for rec in slim_records:
            t = rec.get('t', '')
            if not t:
                continue
            if t in seen_times:
                continue  # 云端重复记录，跳过
            seen_times.add(t)
            slim_entry = {
                'start_game_time': t,
                'country': rec.get('c', ''),
                'map_index': rec.get('m', 0),
                'map_name': rec.get('mn', ''),
                'map_section': rec.get('ms', ''),
                'victory_label': rec.get('v', False),
                'enemy_country_mode': rec.get('ecm', ''),
                'game_mode': rec.get('gm', ''),
                'start_money': '',
                'start_unitconut': '',
                'map_diff': '',
                'is_lan': rec.get('il', False),
                '_is_slim': True,
                '_slim_score': rec.get('s', 0),
                '_slim_duration': rec.get('d', 0),
                '_slim_total_loss': rec.get('tl', 0),
                '_slim_total_kill': rec.get('tk', 0),
                'gameover_player_info': {
                    '__slim__': {'score': rec.get('s', 0)}
                },
            }
            rebuilt_data.append(slim_entry)

        if not rebuilt_data:
            return

        # 写入本地 DAT 文件（与 load_dat_from_path 使用相同的加密格式）
        try:
            key = b"wawisverygood"
            secret = "wawisverygoodcc"
            raw = json.dumps(rebuilt_data, sort_keys=True).encode()
            sig = hashlib.sha256(raw + secret.encode()).hexdigest()
            package = {"data": rebuilt_data, "sig": sig}
            plain = json.dumps(package, ensure_ascii=False).encode("utf-8")
            encrypted = xor_encrypt(plain, key)
            with open(dat_path, "wb") as f:
                f.write(encrypted)
            log_info(f'[playerinfo_system.py] _rebuild_dat_from_cloud: 已从云端重建 DAT，共 {len(rebuilt_data)} 条', force=True)
        except Exception as e:
            log_error(f'[playerinfo_system.py] _rebuild_dat_from_cloud: 写入 DAT 失败 - {e}')
            return

        # 重新加载刚写入的 DAT
        self.load_dat_from_path(dat_path)

    def sort_by_start_game_time(self, data):
        return sorted(
            data,
            key=lambda x: datetime.strptime(
                x["start_game_time"],
                "%Y-%m-%d %H:%M:%S"
            ),
            reverse=False  # 时间晚的在前，时间早的在后
        )

    def _merge_cloud_slim_records(self):
        # Personal match details are local-only.  Compatibility callers must
        # not download or merge cloud detail records.
        return 0
        """从云端拉取简略战绩，与本地 all_data 合并（以开始时间去重）。

        简略战绩格式（字段含义）：
            t   - 开始时间 (start_game_time)
            c   - 玩家国家 (country)
            m   - 地图索引 (map_index)
            v   - 胜负 (victory_label, bool)
            s   - 评分 (score, int)
            d   - 时长秒数 (duration_seconds, int)
            tl  - 总损失单位数 (total_loss, int)
            tk  - 总击杀单位数 (total_kill, int)
            st  - 游戏开始帧数 (start_time, int)
        gm  - 游戏模式/地图难度 (game_mode，含比赛模式 23)
            ecm - AI难度 (enemy_country_mode)
            il  - 是否联机 (is_lan, bool)
        
        简略记录会被标记 _is_slim=True，供 update_stats / update_loss_box 等函数跳过详细计算。
        """
        slim_records = self._download_cloud_slim_records()
        if slim_records:
            self._apply_cloud_slim_records(slim_records)

    def _download_cloud_slim_records(self):
        # Cloud slim records belong to aggregate/global statistics only.
        return []
        """仅从云端下载简略战绩（无 UI 操作，可安全在后台线程调用）。

        Returns:
            list: 简略战绩字典列表，失败或无数据返回空列表
        """
        if not self._user_code:
            return []
        try:
            from launcher_lib.core.supabase_client import download_battle_records_slim
            return download_battle_records_slim(self._user_code)
        except Exception as e:
            log_error(f'[playerinfo_system.py] _download_cloud_slim_records: 拉取云端战绩失败 - {e}')
            return []

    def _apply_cloud_slim_records(self, slim_records):
        # Never merge cloud detail rows into the personal history.
        return
        """将已下载的云端简略战绩合并到 all_data 并刷新 UI（必须在主线程调用）。"""
        if not slim_records:
            return

        # 建立本地已有记录的时间集合（用于去重）
        local_times = set()
        for d in self.all_data:
            t = d.get('start_game_time', '')
            if t:
                local_times.add(t)

        added = 0
        for rec in slim_records:
            t = rec.get('t', '')
            if not t or t in local_times:
                continue  # 本地已有，跳过
            # 将简略格式转换为 all_data 兼容格式
            slim_entry = {
                'start_game_time': t,
                'country': rec.get('c', ''),
                'map_index': rec.get('m', 0),
                'map_name': rec.get('mn', ''),
                'map_section': rec.get('ms', ''),
                'victory_label': rec.get('v', False),
                'enemy_country_mode': rec.get('ecm', ''),  # AI难度
                'game_mode': rec.get('gm', ''),             # 地图难度
                'start_money': '',
                'start_unitconut': '',
                'map_diff': '',
                'is_lan': rec.get('il', False),             # 是否联机
                # 简略战绩专用字段
                '_is_slim': True,
                '_slim_score': rec.get('s', 0),
                '_slim_duration': rec.get('d', 0),
                '_slim_total_loss': rec.get('tl', 0),
                '_slim_total_kill': rec.get('tk', 0),
                # 兼容 update_stats 中对 gameover_player_info 的访问
                'gameover_player_info': {
                    '__slim__': {'score': rec.get('s', 0)}
                },
            }
            self.all_data.append(slim_entry)
            local_times.add(t)
            added += 1

        if added > 0:
            self.all_data = self.sort_by_start_game_time(self.all_data)
            log_info(f'[playerinfo_system.py] _apply_cloud_slim_records: 合并了 {added} 条云端简略战绩', force=True)
            # 重新填充下拉框（倒序，最新对局在前）
            self.combo.blockSignals(True)
            self.combo.clear()
            for d in reversed(self.all_data):
                self.combo.addItem(self.get_duiju_name(d))
            self.combo.blockSignals(False)
            self.data_list = list(reversed(self.all_data))
            self.data_list_2 = list(reversed(self.all_data))
            self.current_data_list = self.data_list[:1]
            self.update_stats()

    def reload_cloud_records_async(self, on_done=None):
        """后台下载云端简略战绩，下载完成后回到主线程合并并刷新 UI。

        用于打开个人中心时避免 UI 线程被网络请求阻塞。
        跨线程回调采用 QObject + pyqtSignal 模式（QTimer.singleShot 在子线程不可靠）。

        Args:
            on_done: 合并完成后在主线程执行的回调（可选）
        """
        from PyQt5.QtCore import QObject, pyqtSignal as _pyqtSignal
        import threading as _thr

        outer = self  # PlayerInfoSystem 实例

        class _CloudRecordsWorker(QObject):
            done = _pyqtSignal(list)

            def run(self):
                records = outer._download_cloud_slim_records()
                self.done.emit(records)

        def _apply(records):
            if records:
                try:
                    outer._apply_cloud_slim_records(records)
                except Exception as e:
                    log_error(f'[playerinfo_system.py] reload_cloud_records_async: 应用云端战绩失败 - {e}')
            if on_done:
                try:
                    on_done()
                except Exception as e:
                    log_error(f'[playerinfo_system.py] reload_cloud_records_async: on_done 回调失败 - {e}')

        worker = _CloudRecordsWorker()
        worker.done.connect(_apply)
        _thr.Thread(target=worker.run, daemon=True).start()

    def update_score_display(self):
        """更新单局分数展示：自己/队友/AI 的建造、损失、摧毁等统计"""
        if not hasattr(self, '_score_display_layout'):
            return
        self._clear_score_display()
        data = self.current_data_list[0] if self.current_data_list else None
        if data is None:
            self._add_score_placeholder('暂无对局数据')
            return
        if data.get('_is_slim'):
            self._add_score_placeholder('云端简略战绩无详细分数数据')
            return
        rows = self._build_player_score_rows(data)
        if not rows:
            self._add_score_placeholder('该对局无玩家分数数据')
            return
        self._score_display_layout.addWidget(self._create_score_table(rows))
        self._score_display_layout.addStretch()

    def _clear_score_display(self):
        while self._score_display_layout.count():
            item = self._score_display_layout.takeAt(0)
            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()

    def _add_score_placeholder(self, text):
        label = QLabel(text)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("color: #888; font: 15pt 'Microsoft YaHei'; background: transparent;")
        self._score_display_layout.addWidget(label, 1)

    def _create_score_card(self, row):
        role_colors = {'玩家自己': '#4fc3f7', '队友': '#81c784', 'AI': '#ffb74d'}
        accent = role_colors.get(row['role'], '#e8e8f0')
        card = QFrame()
        card.setObjectName('scoreCard')
        card.setStyleSheet(f"""
            QFrame#scoreCard {{
                background: rgba(40, 18, 18, 0.78);
                border: 1px solid rgba(255,255,255,0.12);
                border-top: 2px solid {accent};
                border-radius: 10px;
            }}
            QFrame#scoreCard QLabel {{
                background: transparent;
                color: #e8e8f0;
                font: 15pt 'Microsoft YaHei';
            }}
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(8)
        title = QLabel(f"{row['role']} · {row['name']}")
        title.setStyleSheet(f"color: {accent}; font-weight: bold;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(6)
        values = [
            ('建造', f"{row['build_num']:,}"), ('损失', f"{row['lost_num']:,}"),
            ('摧毁', f"{row['destroy_num']:,}"), ('采矿', f"${row['mining_score']:,}"),
            ('建造价值', f"${row['build_value']:,}"), ('损失价值', f"${row['loss_value']:,}"),
            ('总分', f"{row['total_score']:,}"),
        ]
        for index, (name, value) in enumerate(values):
            cell = QLabel(f"{name}\n{value}")
            cell.setAlignment(Qt.AlignCenter)
            cell.setMinimumHeight(48)
            if name == '总分':
                cell.setStyleSheet("color: #FFD700; font-weight: bold;")
            grid.addWidget(cell, index // 4, index % 4)
        layout.addLayout(grid)
        return card

    def _create_score_table(self, rows):
        """Render one header row followed by exactly one row per player."""
        role_colors = {'玩家自己': '#4fc3f7', '队友': '#81c784', 'AI': '#ffb74d'}
        table = ResponsiveScoreTable()
        table.setObjectName('scoreTable')
        table.setStyleSheet("""
            QFrame#scoreTable { background: rgba(40, 18, 18, 0.78); border: 1px solid rgba(255,255,255,0.12); border-radius: 8px; }
            QFrame#scoreTable QLabel { background: transparent; color: #e8e8f0; font: 12pt 'Microsoft YaHei'; }
            QFrame#scoreTable QLabel#scoreHeader { color: #a0a0c0; font-weight: bold; }
        """)
        grid = QGridLayout(table)
        grid.setContentsMargins(10, 8, 10, 8)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(4)
        headers = ['玩家', '建造', '损失', '摧毁', '采矿', '建造价值', '损失价值', '摧毁价值', '总分']
        for col, header in enumerate(headers):
            label = QLabel(header)
            label.setObjectName('scoreHeader')
            label.setAlignment(Qt.AlignLeft if col == 0 else Qt.AlignCenter)
            grid.addWidget(label, 0, col)
        for row_idx, row in enumerate(rows, 1):
            values = [
                f"{row['name']}", f"{row['build_num']:,}", f"{row['lost_num']:,}",
                f"{row['destroy_num']:,}", f"{row['mining_score']:,}", f"{row['build_value']:,}",
                f"{row['loss_value']:,}", f"{row['kill_score']:,}", f"{row['total_score']:,}",
            ]
            for col, value in enumerate(values):
                label = QLabel(value)
                label.setAlignment(Qt.AlignLeft if col == 0 else Qt.AlignCenter)
                if col == 0:
                    label.setStyleSheet(f"color: {role_colors.get(row['role'], '#e8e8f0')}; font-weight: bold;")
                elif col == len(values) - 1:
                    label.setStyleSheet("color: #FFD700; font-weight: bold;")
                grid.addWidget(label, row_idx, col)
        grid.setColumnStretch(0, 3)
        for col in range(1, len(headers)):
            grid.setColumnStretch(col, 1)
        table.capture_cells()
        return table

    @staticmethod
    def _last_trend_value(trend):
        """取阶梯趋势序列的最终值"""
        if not trend:
            return 0
        last = trend[-1]
        if isinstance(last, (list, tuple)) and len(last) >= 2:
            try:
                return int(round(float(last[1])))
            except (TypeError, ValueError):
                return 0
        try:
            return int(last)
        except (TypeError, ValueError):
            return 0

    def _unit_cost_from_rules(self, unit_id):
        """从 rulesmd 读取单位造价，兼容 INI 注释格式"""
        if not unit_id or not self.rulesmd_value:
            return 0
        section = self.rulesmd_value.get(str(unit_id)) or self.rulesmd_value.get(str(unit_id).lower())
        if not isinstance(section, dict):
            return 0
        raw = section.get('cost', 0)
        try:
            return max(0, int(str(raw).split(';', 1)[0].strip()))
        except (TypeError, ValueError):
            return 0

    def _build_player_score_rows(self, data):
        """提取单局各玩家（自己/队友/AI）的分数统计"""
        gameover_info = data.get('gameover_player_info') or {}
        player_records = data.get('player_records') or {}
        if not isinstance(player_records, dict):
            return []

        # unit_id -> cost 映射（优先用顶层数据中已注入的 cost）
        cost_map = {}
        for category in self.base_types:
            for unit_id, unit_data in (data.get(category) or {}).items():
                if isinstance(unit_data, dict):
                    raw = unit_data.get('cost')
                    if raw:
                        try:
                            cost_map[str(unit_id).lower()] = int(raw)
                        except (TypeError, ValueError):
                            pass

        rows = []
        for key, record in player_records.items():
            if not isinstance(record, dict):
                continue
            player_type = str(record.get('player_type') or '').strip().casefold()
            if player_type not in ('computer', '<human player>'):
                continue
            is_current = bool(record.get('is_current_player_controlled'))
            is_human = bool(record.get('is_human'))
            if is_current:
                role = '玩家自己'
            elif is_human:
                role = '队友'
            else:
                role = 'AI'
            # AI player_name is usually only a difficulty label (and repeats).
            # Use the country display name as the stable, meaningful label.
            lookup_name = str(record.get('player_name') or record.get('country') or key)
            name = (self._country_display_name(record.get('country'))
                    if role == 'AI' else lookup_name)

            # gameover_player_info is keyed by the original player_name.
            go = gameover_info.get(lookup_name) or gameover_info.get(name) or {}
            build_num = int(go.get('build_num', 0) or 0)
            lost_num = int(go.get('lost_num', 0) or 0)
            destroy_num = int(go.get('destroy_num', 0) or 0)
            total_score = int(go.get('score', 0) or 0)

            build_value = 0
            loss_value = 0
            for category in self.base_types:
                for unit_id, unit_data in (record.get(category) or {}).items():
                    if not isinstance(unit_data, dict):
                        continue
                    uid = str(unit_id).lower()
                    cost = cost_map.get(uid)
                    if cost is None:
                        cost = self._unit_cost_from_rules(unit_id)
                    all_keys = unit_data.get('all_keys')
                    if isinstance(all_keys, dict):
                        for trends in all_keys.values():
                            if isinstance(trends, dict):
                                build_value += cost
                                if trends.get('is_dead'):
                                    loss_value += cost
                    else:
                        build_value += cost

            sb = record.get('score_breakdown') or {}
            kill_score = self._last_trend_value(sb.get('kill'))
            mining_score = self._last_trend_value(sb.get('mining'))
            # 总分优先用结算面板权威值，缺失则回退到分数账本
            if total_score == 0:
                total_score = self._last_trend_value(sb.get('total'))

            rows.append({
                'role': role,
                'name': name,
                'build_num': build_num,
                'lost_num': lost_num,
                'destroy_num': destroy_num,
                'build_value': build_value,
                'loss_value': loss_value,
                'kill_score': kill_score,
                'mining_score': mining_score,
                'total_score': total_score,
            })

        order = {'玩家自己': 0, '队友': 1, 'AI': 2}
        rows.sort(key=lambda r: (order.get(r['role'], 3), r['name']))
        return rows

    def _render_player_score_rows(self, rows):
        """把玩家分数统计渲染成富文本 HTML 表格"""
        from html import escape as _html_escape
        role_colors = {'玩家自己': '#4fc3f7', '队友': '#81c784', 'AI': '#ffb74d'}
        header = (
            '<table align="center" cellspacing="0" cellpadding="4" style="border-collapse:collapse;'
            'font-size:12pt;color:#e8e8f0;">'
            '<tr style="color:#a0a0c0;background:rgba(255,255,255,0.04);">'
            '<th align="left">玩家</th><th>建造数</th><th>损失数</th><th>摧毁数</th>'
            '<th>建造价值</th><th>损失价值</th><th>摧毁价值</th><th>采矿价值</th><th>总分</th>'
            '</tr>'
        )
        body = []
        for row in rows:
            color = role_colors.get(row['role'], '#e8e8f0')
            body.append(
                '<tr>'
                f'<td style="color:{color};font-weight:bold;">{row["role"]} · {_html_escape(row["name"])}</td>'
                f'<td align="center">{row["build_num"]:,}</td>'
                f'<td align="center">{row["lost_num"]:,}</td>'
                f'<td align="center">{row["destroy_num"]:,}</td>'
                f'<td align="right">{row["build_value"]:,}</td>'
                f'<td align="right">{row["loss_value"]:,}</td>'
                f'<td align="right">{row["kill_score"]:,}</td>'
                f'<td align="right">{row["mining_score"]:,}</td>'
                f'<td align="right" style="color:#FFD700;font-weight:bold;">{row["total_score"]:,}</td>'
                '</tr>'
            )
        return header + ''.join(body) + '</table>'

    # ===== UI样式 =====
    def apply_style(self):
        self.setStyleSheet("""
    /* ============================================================
       全局背景：深邃宇宙黑 + 微红渐变，科技感底色
    ============================================================ */
    PlayinfoSystem { background: transparent; }

    QLabel {
        color: #e8e8f0;
        font: 11pt "Microsoft YaHei";
        background: transparent;
    }

    /* ============================================================
       按钮：玻璃拟态 + 渐变边框 + 悬停光晕
    ============================================================ */
    QPushButton {
        font: 12pt "Microsoft YaHei";
        color: #e8e8f0;
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 rgba(255,255,255,0.10), stop:1 rgba(255,255,255,0.04));
        border: 1px solid rgba(255,255,255,0.18);
        border-radius: 8px;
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

    /* ===== 签到按钮：金色光晕 ===== */
    QPushButton#signinBtn {
        font: bold 13pt "Microsoft YaHei";
        color: #FFD700;
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 rgba(180,80,0,0.80), stop:0.5 rgba(140,40,0,0.80),
            stop:1 rgba(100,20,0,0.80));
        border: 1px solid rgba(255,200,0,0.50);
        border-radius: 10px;
        padding: 0px 12px;
    }
    QPushButton#signinBtn:hover {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 rgba(230,100,0,0.90), stop:1 rgba(180,50,0,0.90));
        border: 1px solid rgba(255,220,0,0.80);
        color: #FFFACD;
    }
    QPushButton#signinBtn:pressed {
        background: rgba(120,30,0,0.95);
        padding: 0px 12px;
    }
    QPushButton#signinBtn[signedToday="true"] {
        background: rgba(80,80,80,0.6);
        color: #888888;
        border: 1px solid rgba(120,120,120,0.4);
        border-radius: 8px;
        padding: 0px 12px;
    }

    /* ============================================================
       下拉框：深色玻璃 + 细边框
    ============================================================ */
    QComboBox {
        border: 1px solid rgba(255,255,255,0.18);
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 rgba(40,20,20,0.58), stop:1 rgba(25,10,10,0.58));
        font: 11pt "Microsoft YaHei";
        color: #dde0f0;
        border-radius: 8px;
        padding: 5px 12px;
        min-width: 6em;
        min-height: 34px;
    }
    QComboBox:hover {
        border: 1px solid rgba(255,150,150,0.45);
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 rgba(60,25,25,0.68), stop:1 rgba(40,15,15,0.68));
    }
    QComboBox:focus {
        border: 1px solid rgba(255,200,0,0.50);
    }
    QComboBox::drop-down {
        subcontrol-origin: padding;
        subcontrol-position: top right;
        width: 36px;
        border-left: 1px solid rgba(255,255,255,0.10);
        border-top-right-radius: 8px;
        border-bottom-right-radius: 8px;
    }
    QComboBox::down-arrow {
        image: url("./image/down.png");
        width: 18px;
        height: 18px;
    }
    QComboBox QAbstractItemView {
        border: 1px solid rgba(255,100,100,0.25);
        background: rgba(20,8,8,0.97);
        border-radius: 8px;
        padding: 4px;
        outline: none;
        selection-background-color: rgba(180,30,30,0.70);
        selection-color: #FFFFFF;
    }
    QComboBox QAbstractItemView::item {
        height: 32px;
        border-radius: 5px;
        padding-left: 10px;
        color: #dde0f0;
        font: 10pt "Microsoft YaHei";
    }
    QComboBox QAbstractItemView::item:hover {
        background: rgba(180,30,30,0.45);
        color: #FFFFFF;
    }
    QComboBox QAbstractItemView::item:selected {
        background: rgba(200,40,40,0.70);
        color: #FFFFFF;
    }

    /* ============================================================
       个人中心面板：深红玻璃卡片
    ============================================================ */
    #profilePanel {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 rgba(70,10,10,0.52), stop:1 rgba(40,5,5,0.52));
        border: 1px solid rgba(255,200,0,0.22);
        border-radius: 14px;
        margin: 0px;
    }

    /* ============================================================
       等级进度条：金色流光
    ============================================================ */
    QProgressBar#levelProgress {
        border: 1px solid rgba(255,200,0,0.35);
        border-radius: 11px;
        background: rgba(255,255,255,0.05);
        text-align: center;
        color: #FFD700;
        font: bold 11pt "Microsoft YaHei";
        min-height: 22px;
    }
    QProgressBar#levelProgress::chunk {
        border-radius: 10px;
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 #7B5800, stop:0.3 #B8860B,
            stop:0.6 #FFD700, stop:1 #DAA520);
    }

    /* ============================================================
       奖励卡片
    ============================================================ */
    QFrame#rewardCard {
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(255,255,255,0.09);
        border-radius: 10px;
        padding: 8px;
    }
    QFrame#rewardCard:hover {
        background: rgba(255,255,255,0.07);
        border: 1px solid rgba(255,200,0,0.25);
    }
    QFrame#rewardCardUnlocked {
        background: rgba(0,180,80,0.10);
        border: 1px solid rgba(0,220,100,0.35);
        border-radius: 10px;
        padding: 8px;
    }

    /* ============================================================
       顶部工具栏
    ============================================================ */
    #topBar {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 rgba(100,10,10,0.50), stop:0.5 rgba(70,5,5,0.50),
            stop:1 rgba(50,0,0,0.50));
        border-radius: 12px;
        border: 1px solid rgba(255,200,0,0.20);
    }
    #topBar QLabel {
        color: #FFD700;
        font: bold 17pt "Microsoft YaHei";
        background: transparent;
    }

    /* ============================================================
       统计面板：带顶部高亮线的卡片
    ============================================================ */
    #statsPanel {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 rgba(80,15,15,0.52), stop:1 rgba(45,5,5,0.52));
        border: 1px solid rgba(255,200,0,0.18);
        border-top: 2px solid rgba(255,200,0,0.45);
        border-radius: 12px;
    }

    /* ============================================================
       损失率/击杀率面板
    ============================================================ */
    #combatPanel {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 rgba(60,12,12,0.52), stop:1 rgba(35,5,5,0.52));
        border: 1px solid rgba(255,255,255,0.10);
        border-top: 2px solid rgba(233,69,96,0.50);
        border-radius: 12px;
    }

    /* ============================================================
       图表容器
    ============================================================ */
    #chartContainer {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 rgba(18,8,8,0.52), stop:1 rgba(10,4,4,0.52));
        border-radius: 14px;
        border: 1px solid rgba(233,69,96,0.20);
        border-top: 2px solid rgba(233,69,96,0.40);
    }
    #chartContainer QLabel {
        color: #e8e8f0;
        font: 11pt "Microsoft YaHei";
        background: transparent;
    }
    #chartView {
        border-radius: 12px;
        background: transparent;
    }

    /* ============================================================
       Splitter 分隔条：细金线
    ============================================================ */
    QSplitter#mainSplitter::handle {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 transparent, stop:0.3 rgba(255,200,0,0.20),
            stop:0.7 rgba(255,200,0,0.20), stop:1 transparent);
        width: 3px;
        border-radius: 2px;
    }
    QSplitter#mainSplitter::handle:hover {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 transparent, stop:0.3 rgba(255,200,0,0.55),
            stop:0.7 rgba(255,200,0,0.55), stop:1 transparent);
    }

    /* ============================================================
       左栏滚动区
    ============================================================ */
    #leftScroll {
        background: transparent;
        border: none;
    }
    #leftScroll > QWidget {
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
""")

        metrics = getattr(self, '_theme_metrics', None)
        if metrics is not None:
            apply_record_metrics(self, metrics)

    def _toggle_combat_expand(self):
        """切换损失率/击杀率的展开/收起状态"""
        self._combat_expanded = not self._combat_expanded
        if self._combat_expanded:
            self._expand_btn.setText("▲ 收起")
        else:
            self._expand_btn.setText("▼ 展开更多")
        self.update_loss_box()
        self.update_kill_box()
        self._update_combat_splitter_size()

    def _update_combat_splitter_size(self):
        """Apply the configured combat/score height ratio."""
        if not hasattr(self, '_combat_chart_splitter'):
            return
        total = self._combat_chart_splitter.height()
        if total <= 0:
            return
        available = max(2, total - self._combat_chart_splitter.handleWidth())
        total_weight = RECORD_DETAIL_COMBAT_STRETCH + RECORD_DETAIL_SCORE_STRETCH
        combat_h = round(available * RECORD_DETAIL_COMBAT_STRETCH / total_weight)
        self._combat_chart_splitter.setSizes([combat_h, available - combat_h])

    def update_loss_box(self):
        clear_layout(self.loss_box.content_layout)
        self.loss_box._content_widget.setMinimumHeight(0)
        if not self.current_data_list:
            return
        data = self.current_data_list[0]
        if data is None:
            return

        # 简略战绩：无详细单位数据，显示提示信息
        if data.get('_is_slim'):
            lbl = QLabel(
                f"📊 云端简略战绩\n"
                f"评分：{data.get('_slim_score', 0)}  "
                f"时长：{data.get('_slim_duration', 0)//60}min  "
                f"损失：{data.get('_slim_total_loss', 0)} 单位"
            )
            lbl.setStyleSheet("color: #aaaaaa; font: 10pt 'Microsoft YaHei'; padding: 8px;")
            lbl.setWordWrap(True)
            self.loss_box.content_layout.addWidget(lbl)
            self.loss_box.content_layout.addStretch()
            self._loss_count = 0
            if self._expand_btn is not None:
                self._expand_btn.setVisible(False)
            return
        
        loss_data = []
        for category in self.base_types:
            if category not in data:
                continue
            for unitname in data[category]:
                unit = data[category][unitname]
                time_num_list = unit.get('num', [])
                if not time_num_list:
                    all_keys = unit.get('all_keys', {})
                    total_num = len(all_keys)
                    loss_num = sum(1 for t in all_keys.values() if t.get('is_dead', False))
                else:
                    closs = 0
                    for i in range(1, len(time_num_list)):
                        prev = time_num_list[i-1][1]
                        curr = time_num_list[i][1]
                        if curr < prev:
                            closs += (prev - curr)
                    total_num = time_num_list[-1][1] + closs
                    loss_num = closs
                if loss_num == 0 or total_num == 0:
                    continue
                loss_data.append((unitname, unit.get('name', unitname), loss_num, total_num))

        # 按损失数量降序排列
        loss_data.sort(key=lambda x: x[2], reverse=True)

        self._loss_count = len(loss_data)  # 记录总行数，供 Splitter 计算使用
        show_items = loss_data

        for uid, display_name, dead, total in show_items:
            pixmap = self._get_unit_icon_pixmap(uid)
            row = create_loss_item(display_name, dead, total, pixmap=pixmap)
            self.loss_box.content_layout.addLayout(row)
        self.loss_box.content_layout.addStretch()
        self._sync_combat_scroll_content(self.loss_box, len(loss_data))

        # 展开按钮可见性：loss 或 kill 任意一侧超过5条才显示
        # 注意：此时 _kill_count 可能还是上一次的值，kill_box 刷新后会再次校正
        if self._expand_btn is not None:
            if len(loss_data) > 5 or self._kill_count > 5:
                self._expand_btn.setVisible(True)
            else:
                self._expand_btn.setVisible(False)


    def update_kill_box(self):
        """更新击杀率展示：每种单位类型的击杀价值占总击杀价值的比重"""
        clear_layout(self.kill_box.content_layout)
        self.kill_box._content_widget.setMinimumHeight(0)
        if not self.current_data_list:
            return
        data = self.current_data_list[0]
        if data is None:
            return

        # 简略战绩：无详细单位数据，显示提示信息
        if data.get('_is_slim'):
            lbl = QLabel(
                f"📊 云端简略战绩\n"
                f"击杀：{data.get('_slim_total_kill', 0)} 单位"
            )
            lbl.setStyleSheet("color: #aaaaaa; font: 10pt 'Microsoft YaHei'; padding: 8px;")
            lbl.setWordWrap(True)
            self.kill_box.content_layout.addWidget(lbl)
            self.kill_box.content_layout.addStretch()
            self._kill_count = 0
            if self._expand_btn is not None:
                self._expand_btn.setVisible(False)
            return
        
        # 收集每种单位的击杀价值
        # kill_data: [(单位名称, 该类型总击杀价值), ...]
        kill_data = []
        total_kill_value = 0
        
        for category in self.base_types:
            if category not in data:
                continue
            for unitname in data[category]:
                unit = data[category][unitname]
                unit_kill_value = 0
                
                all_keys = unit.get('all_keys', {})
                if all_keys:
                    # 新格式：从 all_keys 中的 kill_trend 获取击杀价值
                    for addr_key, trends in all_keys.items():
                        k_trend = trends.get('kill_trend', [])
                        if k_trend:
                            # 取最后一个时间点的击杀价值（即该实例的最终击杀价值）
                            unit_kill_value += k_trend[-1][1]
                else:
                    # 旧格式：从 kill_value 字段获取
                    kv_list = unit.get('kill_value', [])
                    if kv_list:
                        unit_kill_value = kv_list[-1][1] if isinstance(kv_list[-1], (list, tuple)) else 0
                
                if unit_kill_value > 0:
                    kill_data.append((unitname, unit.get('name', unitname), unit_kill_value))
                    total_kill_value += unit_kill_value
        
        if total_kill_value == 0:
            # 无击杀数据：重置计数并调整 Splitter，避免残留旧高度
            self._kill_count = 0
            if self._expand_btn is not None:
                self._expand_btn.setVisible(False)
            self._update_combat_splitter_size()
            return
        
        # 按击杀价值降序排列
        kill_data.sort(key=lambda x: x[2], reverse=True)

        self._kill_count = len(kill_data)  # 记录总行数，供 Splitter 计算使用
        show_items = kill_data

        for uid, display_name, kv in show_items:
            pixmap = self._get_unit_icon_pixmap(uid)
            row = create_kill_item(display_name, kv, total_kill_value, pixmap=pixmap)
            self.kill_box.content_layout.addLayout(row)
        self.kill_box.content_layout.addStretch()
        self._sync_combat_scroll_content(self.kill_box, len(kill_data))

        # 展开按钮可见性：loss 或 kill 任意一侧超过5条才显示
        if self._expand_btn is not None:
            if max(self._loss_count, len(kill_data)) > 5:
                self._expand_btn.setVisible(True)
            else:
                self._expand_btn.setVisible(False)

        # kill_box 更新完毕后统一调整 Splitter（两个 box 都已刷新）
        self._update_combat_splitter_size()

    def _sync_combat_scroll_content(self, box, row_count):
        """Give QScrollArea a concrete range for rows beyond the viewport."""
        metrics = getattr(self, '_theme_metrics', None)
        scale = metrics.scaled_size if metrics is not None else int
        margins = box.content_layout.contentsMargins()
        spacing = max(0, box.content_layout.spacing())
        local_scale = float(self.property('recordLocalScale') or 1.0)
        icon_height = min(
            RECORD_COMBAT_ICON_HEIGHT,
            round(RECORD_COMBAT_ICON_HEIGHT
                  * (metrics.scale.scale_factor if metrics is not None else 1.0)
                  * local_scale))
        row_height = max(1, icon_height)
        content_height = (
            row_height * row_count
            + spacing * max(0, row_count - 1)
            + margins.top() + margins.bottom()
        )
        box._content_widget.setMinimumHeight(content_height)
        box._content_widget.updateGeometry()

    def _get_unit_icon_pixmap(self, unitname):
        """根据单位ID获取对应的 cameo 图标 QPixmap
        
        查找流程：
          1. 先查缓存
          2. 从 rulesmd 获取 image 字段（如果有），否则用 unitname 本身
          3. 从 artmd 获取 cameo 字段
          4. 用 get_shp_image 从 mix95/mix_cameo 中读取 shp 图标
          5. 将 numpy 数组转为 QPixmap 并缓存
        
        参数:
            unitname: 单位ID（如 'e1', 'mtnk'）
        返回:
            QPixmap 或 None（找不到图标时）
        """
        if unitname in self._icon_cache:
            return self._icon_cache[unitname]
        
        pixmap = None
        try:
            if self.rulesmd_value is None or self.artmd_value is None:
                return None
            
            # 获取 art 节名：优先使用 rulesmd 中的 image 字段
            unit_info = self.rulesmd_value.get(unitname, {})
            art_key = unit_info.get('image', unitname)
            
            # 从 artmd 获取 cameo 名称
            art_info = self.artmd_value.get(art_key, {})
            cameo_name = art_info.get('cameo', None)
            if not cameo_name:
                # 尝试直接用 unitname 查找 artmd
                art_info = self.artmd_value.get(unitname, {})
                cameo_name = art_info.get('cameo', None)
            if not cameo_name:
                self._icon_cache[unitname] = None
                return None
            
            # 用 get_shp_image 从 mix 中读取图标
            img_array = get_shp_image(self.mix95, cameo_name, self.mix_cameo, self.mix_cameomd)
            if img_array is None:
                self._icon_cache[unitname] = None
                return None
            
            # numpy RGB 数组 -> QPixmap
            h, w = img_array.shape[:2]
            if img_array.ndim == 3 and img_array.shape[2] == 3:
                bytes_per_line = 3 * w
                qimg = QImage(img_array.data, w, h, bytes_per_line, QImage.Format_RGB888)
            else:
                self._icon_cache[unitname] = None
                return None
            
            # 缓存原始清晰图。显示尺寸由响应式布局从该原图重采样。
            pixmap = QPixmap.fromImage(qimg.copy())
        except Exception as e:
            logging.warning(f'获取单位 {unitname} 图标失败: {e}')
            pixmap = None
        
        self._icon_cache[unitname] = pixmap
        return pixmap

    # ===== 加载DAT =====
    def load_dat_from_path(self, path):
        log_info(f'[playerinfo_system.py] PlayerInfoSystem.load_dat_from_path: 加载战绩文件 path={path}', force=True)
        if not path:
            return
        key = b"wawisverygood"
        secret = "wawisverygoodcc"
        try:
            with open(path, "rb") as f:
                encrypted = f.read()
        except:
            log_error(f'[playerinfo_system.py] PlayerInfoSystem.load_dat_from_path: 文件读取失败 path={path}')
            return False

        try:
            decoded = xor_decrypt(encrypted, key)
            package = json.loads(decoded)

            # 校验签名
            raw = json.dumps(package["data"], sort_keys=True).encode()
            check_sig = hashlib.sha256(raw + secret.encode()).hexdigest()

            if check_sig != package["sig"]:
                raise Exception("数据被篡改！")

            self.all_data = package["data"]

            # 按 start_game_time 去重（清理历史遗留的重复记录），保留最后一条
            seen_times = set()
            deduped_all = []
            for d in self.all_data:
                st = d.get('start_game_time', '')
                if st and st not in seen_times:
                    seen_times.add(st)
                    deduped_all.append(d)
            if len(deduped_all) < len(self.all_data):
                log_info(f'[playerinfo_system.py] load_dat_from_path: 去重清理了 {len(self.all_data) - len(deduped_all)} 条重复记录', force=True)
            self.all_data = DatReader.keep_latest_records(deduped_all)
            if len(self.all_data) < len(deduped_all):
                log_info(
                    f'[playerinfo_system.py] load_dat_from_path: 仅保留最新 {DatReader.MAX_RECORDS} 条本地战绩',
                    force=True,
                )
                # Persist cleanup so old records are removed from disk too.
                DatReader().save_dat(self.all_data, path)

            # ===== 填充下拉框（倒序，最新对局在前）=====
            self.combo.clear()
            self.combo.blockSignals(True)
            for i in range(len(self.all_data) - 1, -1, -1):
                self.combo.addItem(self.get_duiju_name(self.all_data[i]))
            self.combo.blockSignals(False)

            self.preprocess_data()

            self.data_list = list(reversed(self.all_data))
            self.data_list_2 = list(reversed(self.all_data))
            self.current_data_list = self.data_list[:1]
            self.update_loss_box()
            self.update_kill_box()
            # 默认显示第一个
            log_info(f'[playerinfo_system.py] PlayerInfoSystem.load_dat_from_path: 加载成功，共 {len(self.all_data)} 条战绩', force=True)
            self.update_score_display()
            return True
        except Exception as e:
            log_error(f'[playerinfo_system.py] PlayerInfoSystem.load_dat_from_path: 加载失败 - {e}')
            print("加载失败:", e)
            return False

    def load_dat(self):
        log_info('[playerinfo_system.py] PlayerInfoSystem.load_dat: 用户选择战绩文件')
        path, _ = QFileDialog.getOpenFileName(
            self, "选择 DAT 文件", "", "DAT Files (*.dat)"
        )
        if not path:
            log_warning('[playerinfo_system.py] PlayerInfoSystem.load_dat: 用户取消选择文件')
            return

        self.load_dat_from_path(path)

    # ===== 选择对局 绑定下拉框选择 =====
    def on_select_game(self):
        index1 = self.combo.currentIndex()
        self.current_data_list = [None]
        if 0 <= index1 < len(self.data_list):
            self.current_data_list[0] = self.data_list[index1]
        # 切换对局时重置展开状态，避免旧展开状态残留导致空白
        self._combat_expanded = False
        if self._expand_btn is not None:
            self._expand_btn.setText("▼ 展开更多")
        self.update_loss_box()
        self.update_kill_box()
        self.update_score_display()
    
    
    def _is_new_format(self, data):
        """检测数据是否为新格式（包含 all_keys 和 money_trend）"""
        if 'money_trend' in data:
            return True
        for category in self.base_types:
            if category in data and isinstance(data[category], dict):
                for unit_id, unit_data in data[category].items():
                    if isinstance(unit_data, dict) and 'all_keys' in unit_data:
                        return True
        return False

    def _convert_new_to_compatible(self, data):
        """将新格式数据转换为兼容旧格式的结构
        
        新格式:
            money_trend: [[t, money], ...]
            vehicle: { 'mtnk': { 'name': '灰熊坦克', 'all_keys': { '0x1234': { 'health_trend': [...], 'kill_trend': [...], 'is_dead': bool } } } }
        
        转换后（兼容旧格式）:
            money: [[t, money], ...]
            vehicle: { 'mtnk': { 'name': '灰熊坦克', 'num': [[t, count], ...], 'all_keys': {...} } }
        
        num 的推算逻辑：
            在每个时间点，统计该单位ID下有多少个存活的实例（地址）。
            一个实例在其 health_trend 的第一个时间点"出生"，
            在 is_dead=True 时，以其 health_trend 最后一个时间点作为"死亡"时间。
        """
        # 1. money_trend → money
        if 'money_trend' in data:
            data['money'] = data['money_trend']
        
        # 2. 对每种单位类型，从 all_keys 推算 num
        for category in self.base_types:
            if category not in data or not isinstance(data[category], dict):
                continue
            
            for unit_id, unit_data in data[category].items():
                if 'all_keys' not in unit_data:
                    continue
                
                all_keys = unit_data['all_keys']
                
                # 收集每个实例的"出生"和"死亡"事件
                # events: [(time, +1/-1), ...]
                events = []
                for addr_key, trends in all_keys.items():
                    h_trend = trends.get('health_trend', [])
                    if not h_trend:
                        continue
                    
                    birth_time = h_trend[0][0]
                    events.append((birth_time, 1))  # 出生 +1
                    
                    if trends.get('is_dead', False):
                        death_time = h_trend[-1][0]
                        events.append((death_time, -1))  # 死亡 -1
                
                if not events:
                    unit_data['num'] = []
                    continue
                
                # 按时间排序（同一时间先+1后-1，保证出生在死亡前计算）
                events.sort(key=lambda x: (x[0], -x[1]))
                
                # 收集所有时间点并计算数量
                time_points = sorted(set(t for t, _ in events))
                current_count = 0
                num_list = []
                
                for t in time_points:
                    for et, delta in events:
                        if et == t:
                            current_count += delta
                    # 确保数量不为负
                    current_count = max(0, current_count)
                    # 只记录变化点
                    if not num_list or num_list[-1][1] != current_count:
                        num_list.append([t, current_count])
                
                unit_data['num'] = num_list
        
        return data

    def preprocess_data(self):
        log_info(f'[playerinfo_system.py] PlayerInfoSystem.preprocess_data: 开始预处理 {len(self.all_data)} 条战绩数据')
        self.new_all_data = []
        for data in self.all_data:
            # 检测并转换新格式
            if self._is_new_format(data):
                data = self._convert_new_to_compatible(data)
            else:
                data = self.check_unit_data(data)
            self.new_all_data.append(data)
        self.all_data = self.new_all_data
        log_info(f'[playerinfo_system.py] PlayerInfoSystem.preprocess_data: 预处理完成，有效数据 {len(self.all_data)} 条')

        record_keys = ['cost', 'techlevel']
        for i in range(len(self.all_data)):
            for key in self.all_data[i].keys():
                if not isinstance(self.all_data[i][key], dict):
                    continue
                if key in ('gameover_player_info', 'money', 'money_trend'):
                    continue
                for sub_key in self.all_data[i][key].keys():
                    try:
                        iniinfo = self.rulesmd_value[sub_key]
                        for rk in record_keys:
                            if rk in iniinfo:
                                self.all_data[i][key][sub_key][rk] = iniinfo[rk]
                    except (KeyError, TypeError):
                        # 新格式中的单位ID可能在rulesmd中找不到，跳过
                        pass

    # ===== 过滤无效单位 =====
    def is_useless_unit(self, num_list, level):
        if not num_list:
            return True

        if level in ['secrettech', 'stolen', 'herobar', 'resc', 'mixtech']:
            return True
            if num_list[0][1] > 0:
                return True
            elif len(num_list) == 1:
                return True
            elif len(num_list) >= 2:
                nums = num_list[1][1] - num_list[0][1]
                if nums > 2:
                    return True
        if num_list[0][1] != 0:
            return False

        return all(v == 0 for _, v in num_list)

    def check_unit_data(self, data):
        def is_kaijubudui(clist, index):
            if index == 0:
                return False
            if clist[index - 1][0] == 0 and clist[index - 1][1] == 0: # 说明是时间为0，且刚开始，极大可能是开局部队
                # 检查接下来4个值是否相等
                if clist[index][1] == clist[index + 1][1] and clist[index + 1][1] == clist[index + 2][1] and clist[index + 2][1] == clist[index + 3][1]:
                    return True
            return False
        
        for category in data:
            if category not in self.base_types:
                continue
            to_delete = []
            for key in data[category]:
                unit = data[category][key]
                num_list = unit.get("num", [])
                level = unit.get("level", "")
                if self.is_useless_unit(num_list, level):
                    to_delete.append(key)
                start_index = 0
                for i in range(len(num_list)):
                    if num_list[i][0] == 0:
                        data[category][key]["num"][i][1] = 0 # 异常处理
                    if num_list[i][0] == 0 and num_list[i][1] == 0:
                        start_index = i
                    elif num_list[i][0] > 0 and i >= 1 and num_list[i][1] - num_list[i - 1][1] > 5:
                        if is_kaijubudui(num_list, i):
                            continue
                        else:
                            data[category][key]["num"][i][1] = data[category][key]["num"][i - 1][1] # 杜绝异常值
                data[category][key]["num"] = num_list[start_index:] # 总共有start_index+1个[0,0]，但是我们只去掉start_index个，剩下一个需要填值（下一行）
                data[category][key]["num"][0][1] = data[category][key]["num"][1][1] 
            
            for key in to_delete:
                del data[category][key]
        return data        
        
    # ============================================================
    # 签到 / 奖励相关方法
    # ============================================================

    def update_sign_in_days(self, days):
        """外部调用：更新签到天数并刷新UI"""
        log_info(f'[playerinfo_system.py] PlayerInfoSystem.update_sign_in_days: 更新签到天数 days={days}', force=True)
        self._sign_in_days = days
        self._days_label.setText(f"累计签到 {days} 天")
        # 刷新奖励状态
        self._refresh_rewards_ui()
        # 检查战绩条件
        self._check_game_conditions()

    def set_signed_today(self):
        """外部调用：将签到按钮设为"今日已签到"并禁用（当日不可再签）"""
        if hasattr(self, '_signin_btn'):
            self._signin_btn.setText("今日已签到")
            self._signin_btn.setEnabled(False)
            self._signin_btn.setProperty('signedToday', True)
            self._signin_btn.style().unpolish(self._signin_btn)
            self._signin_btn.style().polish(self._signin_btn)
            self.relayout_for_size(self.size())

    def reload_for_user_code(self, new_user_code: str, sync_cloud: bool = False):
        """切换账号时调用：清空旧账号的云端简略战绩，用新 user_code 重新拉取。

        本地实际对局记录（非 _is_slim）保留，因为这些属于本台机器上的真实战绩。

        Args:
            new_user_code: 新用户码
            sync_cloud: 是否同步拉取云端简略战绩。
                        False 时仅用本地数据快速渲染（打开界面时先用，
                        云端战绩稍后通过 reload_cloud_records_async 异步合并）。
        """
        log_info(f'[playerinfo_system.py] PlayerInfoSystem.reload_for_user_code: 切换用户码 {self._user_code} -> {new_user_code}', force=True)
        # ``sync_cloud`` remains in the signature for compatibility, but cloud
        # detail rows are no longer part of the personal record view.
        sync_cloud = False
        self._user_code = new_user_code or ''
        # 剔除所有旧账号的云端简略战绩（保留本地真实对局）
        try:
            before = len(self.all_data)
            self.all_data = [d for d in self.all_data if not d.get('_is_slim')]
            after = len(self.all_data)
            log_info(f'[playerinfo_system.py] PlayerInfoSystem.reload_for_user_code: 清理旧云端战绩 {before - after} 条', force=True)
        except Exception as e:
            log_error(f'[playerinfo_system.py] PlayerInfoSystem.reload_for_user_code: 清理旧战绩失败 - {e}')
        # 重新填充下拉框（倒序，最新对局在前）
        try:
            self.combo.blockSignals(True)
            self.combo.clear()
            for d in reversed(self.all_data):
                self.combo.addItem(self.get_duiju_name(d))
            self.combo.blockSignals(False)
            self.data_list = list(reversed(self.all_data))
            self.data_list_2 = list(reversed(self.all_data))
            self.current_data_list = self.data_list[:1] if self.data_list else []
        except Exception as e:
            log_error(f'[playerinfo_system.py] PlayerInfoSystem.reload_for_user_code: 重填下拉框失败 - {e}')
        # 拉取新账号的云端简略战绩并合并
        if sync_cloud:
            try:
                self._merge_cloud_slim_records()
            except Exception as e:
                log_error(f'[playerinfo_system.py] PlayerInfoSystem.reload_for_user_code: 合并新账号云端战绩失败 - {e}')
        # 刷新统计面板
        try:
            self.update_stats()
        except Exception as e:
            log_error(f'[playerinfo_system.py] PlayerInfoSystem.reload_for_user_code: 刷新统计失败 - {e}')

    # ============================================================
    # 头像相关方法
    # ============================================================

    def update_display_name(self, name: str):
        """更新个人中心头像下方的昵称显示（切换用户码时硬同步调用）"""
        if hasattr(self, '_display_name_label'):
            self._display_name_label.setText(name if name else '未设置昵称')

    def _load_avatar(self):
        """加载头像图片到 _avatar_label（圆形裁剪）

        优先级：
        1. user_config 中的 avatar_jpeg（Base64 JPEG，云端同步的 32×32 头像）
        2. user_config 中的 avatar_path（本地文件路径，旧版兼容）
        3. 默认 logo_trans.png
        """
        size = self._avatar_label.width()  # 当前控件尺寸（64 或 70）
        pixmap = None

        # 优先从 Base64 JPEG 加载（云端同步头像）
        if self._user_config:
            avatar_b64 = self._user_config.get('avatar_jpeg', '')
            if avatar_b64:
                try:
                    import base64
                    jpeg_bytes = base64.b64decode(avatar_b64)
                    img = QImage()
                    img.loadFromData(jpeg_bytes, 'JPEG')
                    if not img.isNull():
                        pixmap = QPixmap.fromImage(img)
                except Exception as e:
                    log_warning(f'[playerinfo_system.py] _load_avatar: Base64头像解码失败 - {e}')

        # 回退到本地路径
        if pixmap is None or pixmap.isNull():
            avatar_path = ''
            if self._user_config:
                avatar_path = self._user_config.get('avatar_path', '')
            if not avatar_path or not os.path.exists(avatar_path):
                avatar_path = 'logo_trans.png'
            pixmap = QPixmap(avatar_path)

        if pixmap is None or pixmap.isNull():
            pixmap = QPixmap(size, size)
            pixmap.fill(QColor('#16213e'))

        # 缩放到正方形后居中裁剪
        pixmap = pixmap.scaled(size, size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        if pixmap.width() != size or pixmap.height() != size:
            x = (pixmap.width() - size) // 2
            y = (pixmap.height() - size) // 2
            pixmap = pixmap.copy(x, y, size, size)

        # 圆形蒙版
        from PyQt5.QtGui import QPainterPath
        rounded = QPixmap(size, size)
        rounded.fill(Qt.transparent)
        p = QPainter(rounded)
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addEllipse(0, 0, size, size)
        p.setClipPath(path)
        p.drawPixmap(0, 0, pixmap)
        p.end()

        self._avatar_label.setPixmap(rounded)

    def _on_change_avatar(self):
        """更换头像：打开文件选择器 → 裁剪对话框 → JPEG压缩 → 保存本地 + 上传云端"""
        path, _ = QFileDialog.getOpenFileName(
            self, '选择头像图片', '',
            '图片文件 (*.png *.jpg *.jpeg *.bmp *.gif *.webp)'
        )
        if not path:
            return

        # 打开裁剪对话框
        dlg = _AvatarCropDialog(path, self)
        if dlg.exec_() != QDialog.Accepted or dlg.result_pixmap is None:
            return

        cropped_pixmap = dlg.result_pixmap  # 32×32 圆形 QPixmap

        # 将 32×32 QPixmap 转为 JPEG bytes（白色背景填充透明区域）
        import base64
        from PyQt5.QtCore import QBuffer, QIODevice
        bg = QPixmap(32, 32)
        bg.fill(QColor('#16213e'))  # 深色背景填充透明
        p = QPainter(bg)
        p.drawPixmap(0, 0, cropped_pixmap)
        p.end()
        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        bg.save(buf, 'JPEG', 85)  # quality=85，平衡质量与体积
        jpeg_bytes = bytes(buf.data())
        buf.close()
        avatar_b64 = base64.b64encode(jpeg_bytes).decode('ascii')
        log_info(f'[playerinfo_system.py] _on_change_avatar: JPEG大小={len(jpeg_bytes)}字节, Base64={len(avatar_b64)}字节')

        # 保存到本地 user_config
        if self._user_config:
            self._user_config.set('avatar_jpeg', avatar_b64)
            # 同步写入该用户码的本地缓存
            _uc = self._user_code or self._user_config.get('user_code', '')
            if _uc:
                self._user_config.update_user_profile_cache(_uc, avatar_jpeg=avatar_b64)
            self._user_config.save_if_dirty()

        # 刷新显示
        self._load_avatar()

        # 异步上传到云端（不阻塞UI）
        user_code = self._user_code or (self._user_config.get('user_code', '') if self._user_config else '')
        if user_code:
            self._upload_avatar_async(user_code, avatar_b64)
        else:
            log_warning('[playerinfo_system.py] _on_change_avatar: 未登录用户码，跳过云端上传')

        log_info(f'[playerinfo_system.py] _on_change_avatar: 头像已更换并保存')

    def _on_change_nickname(self):
        """修改昵称：弹出对话框 → 输入新昵称 → 校验 → 保存本地 + 上传云端"""
        import re, threading

        current = ''
        if self._user_config:
            current = self._user_config.get('display_name', '')
        user_code = self._user_code or (self._user_config.get('user_code', '') if self._user_config else '')

        # 未登录提示
        if not user_code:
            QMessageBox.warning(
                self, '未登录', '请先注册或登录用户码，才能修改昵称。\n\n'
                '右键头像 → 用户码设置'
            )
            return

        # 构建对话框
        from PyQt5.QtWidgets import QInputDialog
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QLineEdit, QPushButton, QHBoxLayout, QMessageBox

        dlg = QDialog(self)
        dlg.setWindowTitle('修改昵称')
        dlg.setMinimumWidth(380)
        dlg.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #0d0d1a, stop:0.4 #1a0a0a, stop:1 #0d0d1a);
            }
            QLabel { color: #e8e8f0; font: 11pt "Microsoft YaHei"; background: transparent; }
            QLabel#hint { color: #888; font: 9pt "Microsoft YaHei"; }
            QLineEdit {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(50,15,15,0.92), stop:1 rgba(30,8,8,0.92));
                color: #f0e8e0;
                border: 1px solid rgba(180,50,50,0.45);
                border-radius: 8px;
                padding: 8px 12px;
                font: 11pt "Microsoft YaHei";
                selection-background-color: rgba(180,30,30,0.70);
            }
            QLineEdit:focus {
                border: 1px solid rgba(255,100,100,0.70);
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(60,18,18,0.96), stop:1 rgba(35,10,10,0.96));
            }
            QPushButton {
                font: 12pt "Microsoft YaHei";
                color: #e8e8f0;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(255,255,255,0.10), stop:1 rgba(255,255,255,0.04));
                border: 1px solid rgba(255,255,255,0.18);
                border-radius: 8px;
                padding: 8px 20px;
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
                padding-top: 10px;
                padding-bottom: 6px;
            }
        """)

        layout = QVBoxLayout(dlg)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 16)

        layout.addWidget(QLabel(f'当前昵称：{current or "（未设置）"}'))

        layout.addWidget(QLabel('新昵称：'))
        nick_input = QLineEdit()
        nick_input.setPlaceholderText('输入新昵称（英文+数字+下划线+中划线，1~16位）')
        nick_input.setText(current)
        nick_input.selectAll()
        nick_input.setMaxLength(16)
        layout.addWidget(nick_input)

        hint = QLabel('⚠ 昵称只能包含英文字母、数字、下划线和中划线（1~16位），修改后即时生效')
        hint.setObjectName('hint')
        hint.setWordWrap(True)
        layout.addWidget(hint)

        result_label = QLabel('')
        result_label.setWordWrap(True)
        layout.addWidget(result_label)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        btn_cancel = QPushButton('取消')
        btn_confirm = QPushButton('确认修改')
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_confirm)
        layout.addLayout(btn_row)

        btn_cancel.clicked.connect(dlg.reject)

        def on_confirm():
            new_nick = nick_input.text().strip()
            if not re.match(r'^[A-Za-z0-9_-]{1,16}$', new_nick):
                result_label.setStyleSheet('color: #ff8888; font: 10pt "Microsoft YaHei";')
                result_label.setText('❌ 昵称格式不正确，只能包含英文字母、数字、下划线和中划线（1~16位）')
                return
            if new_nick == current:
                result_label.setStyleSheet('color: #ffcc66; font: 10pt "Microsoft YaHei";')
                result_label.setText('⚠ 新昵称与当前昵称相同，无需修改')
                return

            btn_confirm.setEnabled(False)
            btn_cancel.setEnabled(False)
            result_label.setStyleSheet('color: #aaaaaa; font: 10pt "Microsoft YaHei";')
            result_label.setText('⏳ 正在保存昵称，请稍候...')

            # 1. 保存到本地
            if self._user_config:
                self._user_config.set('display_name', new_nick)
                if user_code:
                    self._user_config.update_user_profile_cache(
                        user_code, display_name=new_nick)
                self._user_config.save_if_dirty()

            # 2. 刷新UI显示
            self.update_display_name(new_nick)

            # 3. 异步上传到云端
            def _do_upload():
                try:
                    from launcher_lib.core.supabase_client import upload_user_display_name
                    ok = upload_user_display_name(user_code, new_nick)
                    if ok:
                        log_info(f'[playerinfo_system.py] _on_change_nickname: 昵称上传成功 {new_nick}')
                    else:
                        log_warning(f'[playerinfo_system.py] _on_change_nickname: 昵称上传失败')
                except Exception as e:
                    log_error(f'[playerinfo_system.py] _on_change_nickname: 上传异常 - {e}')
            t = threading.Thread(target=_do_upload, daemon=True)
            t.start()

            dlg.accept()

        btn_confirm.clicked.connect(on_confirm)
        nick_input.returnPressed.connect(on_confirm)

        nick_input.setFocus()
        dlg.exec_()
        log_info(f'[playerinfo_system.py] _on_change_nickname: 昵称修改对话框已关闭')

    def _upload_avatar_async(self, user_code: str, avatar_b64: str):
        """在后台线程中上传头像到云端，不阻塞UI"""
        import threading
        def _do_upload():
            try:
                from launcher_lib.core.supabase_client import upload_user_avatar
                ok = upload_user_avatar(user_code, avatar_b64)
                if ok:
                    log_info(f'[playerinfo_system.py] _upload_avatar_async: 头像上传成功')
                else:
                    log_warning(f'[playerinfo_system.py] _upload_avatar_async: 头像上传失败')
            except Exception as e:
                log_error(f'[playerinfo_system.py] _upload_avatar_async: 上传异常 - {e}')
        t = threading.Thread(target=_do_upload, daemon=True)
        t.start()

    def _on_signin_clicked(self):
        """签到按钮点击：发射信号给主窗口处理"""
        self.signin_signal.emit()

    # ============================================================
    # 奖励填充方法
    # ============================================================

    def _make_reward_card(self, icon: str, name: str, reward_content: str,
                          condition: str, unlocked: bool) -> QFrame:
        """创建一个奖励卡片 QFrame
        icon: emoji 图标
        name: 奖励名称
        reward_content: 奖励内容描述
        condition: 达成条件
        unlocked: 是否已解锁
        """
        card = QFrame()
        card.setObjectName("rewardCardUnlocked" if unlocked else "rewardCard")
        card.setFrameShape(QFrame.NoFrame)

        card_layout = QHBoxLayout()
        card_layout.setContentsMargins(12, 6, 12, 6)
        card_layout.setSpacing(10)

        # 图标
        icon_lbl = QLabel(icon)
        icon_lbl.setFont(QFont("Segoe UI Emoji", 18))
        icon_lbl.setFixedWidth(36)
        icon_lbl.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(icon_lbl)

        # 奖励内容 + 达成条件
        text_layout = QVBoxLayout()
        text_layout.setSpacing(1)
        name_lbl = QLabel(name)
        name_lbl.setFont(QFont("Microsoft YaHei", 10, QFont.Bold))
        name_lbl.setStyleSheet("color: #ffffff;" if unlocked else "color: #a0a0a0;")
        cond_lbl = QLabel(f"{condition}")
        cond_lbl.setFont(QFont("Microsoft YaHei", 9))
        cond_lbl.setStyleSheet("color: #c0c0c0;" if unlocked else "color: #666666;")
        text_layout.addWidget(name_lbl)
        text_layout.addWidget(cond_lbl)
        card_layout.addLayout(text_layout, 1)

        # 状态
        status_lbl = QLabel("✅ 已解锁" if unlocked else "🔒 未达成")
        status_lbl.setFont(QFont("Microsoft YaHei", 9, QFont.Bold))
        status_lbl.setStyleSheet("color: #00E676;" if unlocked else "color: #666666;")
        status_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        card_layout.addWidget(status_lbl)

        card.setLayout(card_layout)
        return card

    def _fill_rewards_from_kbn_data(self):
        """从 kbn_data_0411.json 填充看板娘奖励区域"""
        # 尝试加载 kbn_data_0411.json
        kbn_data = {}
        kbn_paths = [
            'image/kbn/kbn_data_0411.json',
            './image/kbn/kbn_data_0411.json',
        ]
        for p in kbn_paths:
            try:
                with open(p, 'r', encoding='utf-8') as f:
                    kbn_data = json.load(f)
                break
            except Exception:
                pass

        # 如果本地没有，尝试从已下载的缓存（kbn_mixin 可能已经下载到内存）
        if not kbn_data and hasattr(self, '_kbn_config_data') and self._kbn_config_data:
            kbn_data = self._kbn_config_data

        rewards = _parse_kbn_rewards(kbn_data, self.rulesmd_value, self.csf_value)
        clear_layout(self._kbn_rewards_layout)

        if not rewards:
            lbl = QLabel("暂无看板娘奖励数据")
            lbl.setStyleSheet("color: #888888; font: 10pt 'Microsoft YaHei';")
            self._kbn_rewards_layout.addWidget(lbl)
            return

        for r in rewards:
            # 判断是否已解锁（根据签到天数 / 战绩条件）
            unlocked = self._is_kbn_reward_unlocked(r)
            hero_name = r['hero_name']
            name = f"{hero_name} 动画"
            reward_content = f"解锁 {hero_name} 看板娘动画"
            card = self._make_reward_card(
                icon='🎭',
                name=name,
                reward_content=reward_content,
                condition=r['conditions_text'],
                unlocked=unlocked,
            )
            self._kbn_rewards_layout.addWidget(card)
        self._request_achievement_metrics()

    def _fill_placeholder_rewards(self):
        """填充单位成就占位数据，并填充音乐包成就"""
        clear_layout(self._unit_rewards_layout)

        # 单位成就（预留）
        unit_rewards = [
            ('🦏', '黄金犀牛', '单位成就奖励功能预留，敬请期待', '功能预留，敬请期待'),
        ]
        for icon, name, content, cond in unit_rewards:
            card = self._make_reward_card(
                icon=icon, name=name, reward_content=content,
                condition=cond, unlocked=False
            )
            self._unit_rewards_layout.addWidget(card)

        # 音乐包成就（从 info_data 读取）
        self._fill_music_rewards()
        self._request_achievement_metrics()

    def _request_achievement_metrics(self):
        page = getattr(self, '_achievement_page', None)
        dispatcher = getattr(page, 'visual_dispatcher', None)
        if dispatcher is not None:
            QTimer.singleShot(0, dispatcher.request_refresh)

    def _fill_music_rewards(self):
        """从 info_data['97mix'] 填充音乐包成就区域"""
        clear_layout(self._music_rewards_layout)
        self._music_pack_buttons.clear()

        music_packs = self._info_data.get('97mix', {})
        if not music_packs:
            lbl = QLabel("暂无音乐包奖励数据")
            lbl.setStyleSheet("color: #888888; font: 10pt 'Microsoft YaHei';")
            self._music_rewards_layout.addWidget(lbl)
            return

        # 统一说明文字，只显示一次
        hint_lbl = QLabel("💡 音乐包成就功能预留，敬请期待。")
        hint_lbl.setFont(QFont("Microsoft YaHei", 9))
        hint_lbl.setStyleSheet("color: #a0a0c0; padding: 2px 4px;")
        self._music_rewards_layout.addWidget(hint_lbl)

        # 当前已下载的音乐包名称（存在 user_config 中）
        current_pack = self._get_current_music_pack()

        for pack_name, pack_entry in music_packs.items():
            pack_urls = _extract_music_urls(pack_entry)
            unlock_conds = _extract_music_unlock(pack_entry)
            # 复用看板娘奖励的解锁判断逻辑：包装成含 'unlock_conditions' 的字典
            unlocked = self._is_kbn_reward_unlocked({'unlock_conditions': unlock_conds})
            card = self._make_music_reward_card(
                pack_name, pack_urls, current_pack, unlock_conds, unlocked
            )
            self._music_rewards_layout.addWidget(card)

    def _get_current_music_pack(self) -> str:
        """从 user_config 读取当前使用的音乐包名称，无记录则默认为 'default'（玩家本地初始就是默认音乐包）"""
        if self._user_config is not None:
            return self._user_config.get('current_music_pack', 'default')
        # 兜底：读取本地标记文件
        marker = './src/current_music_pack.txt'
        try:
            with open(marker, 'r', encoding='utf-8') as f:
                val = f.read().strip()
                return val if val else 'default'
        except Exception:
            return 'default'

    def _set_current_music_pack(self, pack_name: str):
        """将当前音乐包名称写入 user_config（或本地标记文件）"""
        if self._user_config is not None:
            self._user_config.set('current_music_pack', pack_name)
            self._user_config.save_if_dirty()
        else:
            marker = './src/current_music_pack.txt'
            try:
                os.makedirs('./src', exist_ok=True)
                with open(marker, 'w', encoding='utf-8') as f:
                    f.write(pack_name)
            except Exception as e:
                log_error(f'[playerinfo_system.py] _set_current_music_pack: 写入失败 {e}')

    def _make_music_reward_card(self, pack_name: str, pack_urls, current_pack: str,
                                unlock_conds: list = None, unlocked: bool = True) -> QFrame:
        """创建音乐包奖励卡片（含下载按钮/进度条）
        unlock_conds: 解锁条件列表，格式 [{'type': 'sign_days', 'value': 3}, ...]
        unlocked: 是否满足解锁条件
        """
        unlock_conds = unlock_conds or []
        card = QFrame()
        card.setObjectName("rewardCard")
        card.setFrameShape(QFrame.NoFrame)

        card_layout = QHBoxLayout()
        card_layout.setContentsMargins(12, 6, 12, 6)
        card_layout.setSpacing(10)

        # 音乐包奖励当前为功能预留，统一显示占位状态。
        icon_lbl = QLabel("🚧")
        icon_lbl.setFont(QFont("Segoe UI Emoji", 18))
        icon_lbl.setFixedWidth(36)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setStyleSheet("color: #888888;")
        card_layout.addWidget(icon_lbl)

        # 文字区
        text_layout = QVBoxLayout()
        text_layout.setSpacing(1)
        name_lbl = QLabel(pack_name)
        name_lbl.setFont(QFont("Microsoft YaHei", 10, QFont.Bold))
        name_lbl.setStyleSheet("color: #aaaaaa;")
        text_layout.addWidget(name_lbl)
        reserve_lbl = QLabel("功能预留，敬请期待")
        reserve_lbl.setFont(QFont("Microsoft YaHei", 8))
        reserve_lbl.setStyleSheet("color: #ffb74d;")
        text_layout.addWidget(reserve_lbl)
        # 未解锁：显示解锁条件文案
        if not unlocked and unlock_conds:
            cond_texts = []
            for cond in unlock_conds:
                ctype = cond.get('type', '')
                cval  = cond.get('value', 0)
                cdesc = cond.get('desc', '')
                if cdesc:
                    cond_texts.append(cdesc)
                elif ctype in _CONDITION_DESC:
                    cond_texts.append(_CONDITION_DESC[ctype](cval))
                else:
                    cond_texts.append(f"{ctype}={cval}")
            cond_lbl = QLabel("解锁条件：" + "，".join(cond_texts))
            cond_lbl.setFont(QFont("Microsoft YaHei", 8))
            cond_lbl.setStyleSheet("color: #ffb74d;")
            text_layout.addWidget(cond_lbl)
        card_layout.addLayout(text_layout, 1)

        # 右侧：进度条（隐藏）+ 预留按钮
        right_layout = QVBoxLayout()
        right_layout.setSpacing(3)
        right_layout.setAlignment(Qt.AlignVCenter)

        progress_bar = QProgressBar()
        progress_bar.setFixedSize(120, 14)
        progress_bar.setRange(0, 100)
        progress_bar.setValue(0)
        progress_bar.setTextVisible(False)
        progress_bar.setVisible(False)
        progress_bar.setStyleSheet("""
            QProgressBar {
                border: none; border-radius: 7px;
                background-color: rgba(255,255,255,0.1);
            }
            QProgressBar::chunk {
                border-radius: 7px;
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #1565C0, stop:1 #42A5F5);
            }
        """)
        right_layout.addWidget(progress_bar)

        dl_btn = QPushButton("功能预留，敬请期待")
        dl_btn.setFixedSize(150, 40)
        dl_btn.setFont(QFont("Microsoft YaHei", 9))
        dl_btn.setEnabled(False)
        dl_btn.setStyleSheet(
            "QPushButton { background: #555555; color: #999999; border-radius: 6px; }"
            "QPushButton:disabled { background: #555555; color: #999999; }"
        )
        right_layout.addWidget(dl_btn)
        card_layout.addLayout(right_layout)
        card.setLayout(card_layout)

        # 保存按钮引用，供下载完成后统一刷新
        self._music_pack_buttons[pack_name] = (dl_btn, progress_bar)

        return card

    def get_achievement_widget(self):
        """创建一个独立的成就奖励全屏页面Widget（从原个人中心左栏扩展）。
        
        返回一个 QWidget，包含：
        - 顶部标题
        - 三列卡片式网格：看板娘奖励 / 单位奖励 / 音乐包奖励
        - 底部"其他奖励"区域
        
        卡片设计与原小尺寸不同：使用更大的图标、更清晰的布局，
        适合全页显示。
        """
        page = _AchievementBackgroundPage()
        self._achievement_page = page
        page.setStyleSheet('background: transparent;')
        main_layout = QVBoxLayout(page)
        page._achievement_layout = main_layout
        main_layout.setContentsMargins(24, 16, 24, 16)
        main_layout.setSpacing(16)

        # ── 页面标题 ──
        title = QLabel('🏆 成就奖励')
        title.setFont(QFont('Microsoft YaHei', 20, QFont.Bold))
        title.setStyleSheet('color: #FFD700; background: transparent; padding: 4px 0;')
        main_layout.addWidget(title)

        subtitle = QLabel('完成指定条件即可解锁对应奖励；单位奖励、音乐包奖励与其他奖励当前为功能预留，敬请期待。')
        subtitle.setFont(QFont('Microsoft YaHei', 11))
        subtitle.setStyleSheet('color: #a0a0c0; background: transparent;')
        subtitle.setWordWrap(True)
        main_layout.addWidget(subtitle)

        # ── 可滚动区域 ──
        scroll = QScrollArea()
        page._achievement_scroll = scroll
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setAutoFillBackground(False)
        scroll.viewport().setAutoFillBackground(False)
        scroll.viewport().setAttribute(Qt.WA_TranslucentBackground)
        scroll.setStyleSheet('QScrollArea { background: transparent; border: none; }')

        scroll_content = QWidget()
        scroll_content.setAutoFillBackground(False)
        scroll_content.setAttribute(Qt.WA_TranslucentBackground)
        scroll_content.setStyleSheet('background: transparent;')
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.setSpacing(18)

        # ── 一、看板娘成就奖励 ──
        kbn_section = self._build_achievement_section(
            '🎭 一、看板娘成就奖励',
            '解锁指定条件后，可在看板娘选择界面使用对应皮肤。',
            self._kbn_rewards_layout,
        )
        scroll_layout.addWidget(kbn_section)

        # ── 二、单位成就奖励 ──
        unit_section = self._build_achievement_section(
            '🦏 二、单位成就奖励（功能预留）',
            '解锁后可在游戏中使用特殊单位皮肤（功能预留，敬请期待）。',
            self._unit_rewards_layout,
        )
        scroll_layout.addWidget(unit_section)

        # ── 三、音乐包成就奖励 ──
        music_section = self._build_achievement_section(
            '🎵 三、音乐包成就奖励（功能预留）',
            '音乐包成就功能预留，敬请期待。',
            self._music_rewards_layout,
        )
        scroll_layout.addWidget(music_section)

        # ── 四、其他奖励 ──
        other_section = QFrame()
        other_section.setFrameShape(QFrame.NoFrame)
        other_section.setStyleSheet(
            'QFrame { background: rgba(30,10,10,0.50); border: 1px solid rgba(255,100,100,0.15);'
            ' border-radius: 12px; }'
        )
        other_sec_layout = QVBoxLayout(other_section)
        other_sec_layout.addWidget(QLabel('🎁 四、其他奖励（功能预留）'))
        for lbl in other_section.findChildren(QLabel):
            lbl.setFont(QFont('Microsoft YaHei', 13, QFont.Bold))
            lbl.setStyleSheet('color: #FFA500; background: transparent; padding: 4px 0;')
        other_placeholder = QLabel('🚧 其他奖励功能预留，敬请期待。')
        other_placeholder.setFont(QFont('Microsoft YaHei', 11))
        other_placeholder.setStyleSheet('color: #888; background: transparent; padding: 20px 4px;')
        other_placeholder.setAlignment(Qt.AlignCenter)
        other_sec_layout.addWidget(other_placeholder)
        scroll_layout.addWidget(other_section)

        scroll_layout.addStretch()
        scroll.setWidget(scroll_content)
        main_layout.addWidget(scroll, 1)

        return page

    def _build_achievement_section(self, title_text, description, rewards_layout):
        """构建一个成就分类区块：标题 + 说明 + 奖励卡片网格"""
        section = QFrame()
        section.setFrameShape(QFrame.NoFrame)
        section.setStyleSheet(
            'QFrame { background: rgba(20,5,5,0.45); border: 1px solid rgba(255,100,100,0.12);'
            ' border-radius: 12px; }'
        )
        sec_layout = QVBoxLayout(section)
        sec_layout.setContentsMargins(16, 12, 16, 12)
        sec_layout.setSpacing(10)

        # 标题
        sec_title = QLabel(title_text)
        sec_title.setFont(QFont('Microsoft YaHei', 13, QFont.Bold))
        sec_title.setStyleSheet('color: #FFA500; background: transparent;')
        sec_layout.addWidget(sec_title)

        # 说明
        if description:
            desc_lbl = QLabel(description)
            desc_lbl.setFont(QFont('Microsoft YaHei', 10))
            desc_lbl.setStyleSheet('color: #888; background: transparent;')
            desc_lbl.setWordWrap(True)
            sec_layout.addWidget(desc_lbl)

        # 奖励卡片根据可用宽度自然换行；窄屏不再被固定三列撑宽。
        cards_layout = WrappingLayout(spacing=12)

        # 从原 rewards_layout 中提取卡片widget
        card_widgets = []
        for i in range(rewards_layout.count()):
            item = rewards_layout.itemAt(i)
            if item and item.widget():
                card_widgets.append(item.widget())

        # 重新设置卡片尺寸为适配全屏的大卡片
        for card in card_widgets:
            card.setMinimumHeight(80)
            card.setMinimumWidth(0)
            card.setMaximumWidth(16777215)
            card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
            card.setStyleSheet(card.styleSheet() + (
                'QFrame { border: 1px solid rgba(255,100,100,0.18);'
                ' border-radius: 10px; padding: 12px;'
                ' background: rgba(30,10,10,0.55); }'
                'QFrame#rewardCardUnlocked { border-color: rgba(0,230,118,0.40);'
                ' background: rgba(10,30,10,0.45); }'
            ))
            cards_layout.addWidget(card)

        sec_layout.addLayout(cards_layout)
        return section

    def _on_music_download_clicked(self, pack_name: str, pack_url: str,
                                   btn: QPushButton, progress_bar: QProgressBar):
        """用户点击下载音乐包按钮"""
        QMessageBox.information(self, "提示", "音乐包成就奖励功能预留，敬请期待。")
        return

        # 如果已经是使用中，不重复下载
        if btn.text() == "✅ 使用中":
            return

        # 未解锁的包拒绝下载（双保险，按钮本身已禁用）
        if btn.text() == "🔒 未解锁":
            QMessageBox.information(self, "提示", f"【{pack_name}】音乐包尚未解锁，请先完成解锁条件。")
            return

        # 如果有下载正在进行，拒绝
        if self._music_dl_thread is not None and self._music_dl_thread.isRunning():
            QMessageBox.information(self, "提示", "当前有音乐包正在下载，请稍候...")
            return

        # 提示覆盖（使用自定义对话框，避免系统QMessageBox字体颜色被全局样式污染）
        confirm_dlg = QDialog(self)
        confirm_dlg.setWindowTitle("下载确认")
        confirm_dlg.setFixedWidth(420)
        confirm_dlg.setStyleSheet(
            "QDialog { background: #1a0a0a; border: 1px solid rgba(200,50,50,0.5); border-radius: 8px; }"
            "QLabel { color: #e8d5d5; font-size: 13px; }"
            "QPushButton { color: #ffffff; font-size: 12px; border-radius: 5px; padding: 6px 20px; }"
            "QPushButton#btn_ok { background: #c0392b; } QPushButton#btn_ok:hover { background: #e74c3c; }"
            "QPushButton#btn_cancel { background: #444; } QPushButton#btn_cancel:hover { background: #555; }"
        )
        dlg_layout = QVBoxLayout(confirm_dlg)
        dlg_layout.setContentsMargins(20, 18, 20, 14)
        dlg_layout.setSpacing(14)
        msg_label = QLabel(f"下载【{pack_name}】音乐包后将覆盖原有音乐包\n（expandmd97.mix），是否继续？")
        msg_label.setWordWrap(True)
        dlg_layout.addWidget(msg_label)
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_ok = QPushButton("确定")
        btn_ok.setObjectName("btn_ok")
        btn_cancel = QPushButton("取消")
        btn_cancel.setObjectName("btn_cancel")
        btn_ok.clicked.connect(confirm_dlg.accept)
        btn_cancel.clicked.connect(confirm_dlg.reject)
        btn_row.addWidget(btn_ok)
        btn_row.addWidget(btn_cancel)
        dlg_layout.addLayout(btn_row)
        if confirm_dlg.exec_() != QDialog.Accepted:
            return

        # 检查游戏是否在运行
        try:
            from launcher_lib.core.helpers import is_game_process_running
            if is_game_process_running(('gamemd.exe', 'YURI.exe', 'Ra2md.exe')):
                QMessageBox.warning(
                    self, "游戏运行中",
                    "检测到游戏正在运行，请先退出游戏再下载音乐包。"
                )
                return
        except Exception:
            pass

        # 确定目标路径（与 gamemd.exe 同目录）
        dest_path = 'expandmd97.mix'

        # 禁用所有音乐包按钮（防止下载中途触发其他下载）
        for _pn, (_btn, _pb) in self._music_pack_buttons.items():
            _btn.setEnabled(False)
        btn.setText("下载中...")
        progress_bar.setValue(0)
        progress_bar.setVisible(True)

        # 启动下载线程
        self._music_dl_thread = MusicPackDownloadThread(pack_url, dest_path, parent=self)
        self._music_dl_thread.progress_signal.connect(progress_bar.setValue)
        self._music_dl_thread.finished_signal.connect(
            lambda ok, err, pn=pack_name, btn_ref=btn, pb_ref=progress_bar:
                self._on_music_download_finished(ok, err, pn, btn_ref, pb_ref)
        )
        self._music_dl_thread.start()
        log_info(f'[playerinfo_system.py] _on_music_download_clicked: 开始下载音乐包 {pack_name}，共 {len(pack_url) if isinstance(pack_url, list) else 1} 个分片', force=True)

    def _on_music_download_finished(self, ok: bool, err: str, pack_name: str,
                                    btn: QPushButton, progress_bar: QProgressBar):
        """下载完成回调"""
        progress_bar.setVisible(False)
        if ok:
            log_info(f'[playerinfo_system.py] _on_music_download_finished: 音乐包 {pack_name} 下载成功', force=True)
            # 持久化当前音乐包
            self._set_current_music_pack(pack_name)
            # 刷新所有音乐包按钮状态
            self._refresh_music_pack_buttons(pack_name)
            QMessageBox.information(self, "下载完成", f"【{pack_name}】音乐包已下载并替换成功！")
        else:
            log_error(f'[playerinfo_system.py] _on_music_download_finished: 音乐包 {pack_name} 下载失败: {err}')
            # 下载失败：恢复所有按钮到正常可点击状态
            self._refresh_music_pack_buttons(self._get_current_music_pack())
            QMessageBox.warning(self, "下载失败", f"音乐包下载失败，请检查网络后重试。\n错误：{err}")

    def _refresh_music_pack_buttons(self, current_pack: str):
        """下载完成后，刷新所有音乐包按钮的状态。
        直接重建整个音乐包奖励区域，这样解锁条件会重新判断，
        避免未解锁的包被错误地刷新为可下载状态。
        """
        self._fill_music_rewards()
    def _is_kbn_reward_unlocked(self, reward) -> bool:
        """判断看板娘奖励是否已解锁（兼容本地完整战绩和云端简略战绩）"""
        for cond in reward.get('unlock_conditions', []):
            ctype = cond.get('type', '')
            cval  = cond.get('value', 0)
            if ctype == 'sign_days':
                if self._sign_in_days < cval:
                    return False
            elif ctype == 'battle_wins':
                wins = sum(1 for d in self.all_data if d.get('victory_label') == 1 or d.get('victory_label') is True)
                if wins < cval:
                    return False
            elif ctype == 'battle_games':
                if len(self.all_data) < cval:
                    return False
            elif ctype == 'battle_score':
                max_score = 0
                for d in self.all_data:
                    if d.get('_is_slim'):
                        # 简略战绩：直接用 _slim_score
                        max_score = max(max_score, d.get('_slim_score', 0))
                    else:
                        for key in d.get('gameover_player_info', {}):
                            sc = d['gameover_player_info'][key].get('score', 0)
                            max_score = max(max_score, sc)
                            break
                if max_score < cval:
                    return False
        return True

    def _check_game_conditions(self):
        """检查战绩数据中的条件（如是否击败过困难上将）"""
        self._has_beaten_hard_general = False
        if self.all_data:
            for d in self.all_data:
                # 检查是否在困难难度下获胜
                if (d.get('enemy_country_mode') == '4' and
                        d.get('victory_label', False)):
                    self._has_beaten_hard_general = True
                    log_info('[playerinfo_system.py] PlayerInfoSystem._check_game_conditions: 检测到玩家曾击败困难上将', force=True)
                    break

    @pyqtSlot()
    def _refresh_rewards_ui(self):
        """刷新奖励列表UI（签到天数更新后调用）"""
        self._fill_rewards_from_kbn_data()
        self._fill_placeholder_rewards()

    def update_info_data(self, info_data: dict):
        """外部调用：更新 info_data 并刷新音乐包奖励区域"""
        self._info_data = info_data or {}
        self._fill_music_rewards()

    def _on_refresh_clicked(self):
        """刷新按钮点击：重新从本地DAT和云端加载最新战绩，并刷新统计面板"""
        log_info('[playerinfo_system.py] PlayerInfoSystem._on_refresh_clicked: 开始刷新战绩数据', force=True)
        # 禁用按钮防止重复点击
        if hasattr(self, '_refresh_btn'):
            self._refresh_btn.setEnabled(False)
            self._refresh_btn.setText("⏳")
        try:
            # 重新加载本地DAT
            self.try_auto_load()
            # 重新合并云端简略战绩
            # Personal details are refreshed from the local DAT only.
            # 刷新统计面板
            self.update_stats()
            # 刷新奖励状态（解锁条件可能已满足）
            self._refresh_rewards_ui()
            self._check_game_conditions()
            log_info('[playerinfo_system.py] PlayerInfoSystem._on_refresh_clicked: 战绩数据刷新完成', force=True)
        except Exception as e:
            log_error(f'[playerinfo_system.py] PlayerInfoSystem._on_refresh_clicked: 刷新失败 - {e}')
        finally:
            # 恢复按钮
            if hasattr(self, '_refresh_btn'):
                self._refresh_btn.setEnabled(True)
                self._refresh_btn.setText("刷新")


if __name__ == "__main__":
    
    sys.path.append("D:\wenjian\moxing\qt5\waw_setup_test20260314")
    from launcher_lib.utils.basereader import (
        MixReader
    )
    mix = MixReader(open("expandmd99.mix","rb").read())
    rulesmd_value = mix.findini('rulesmd.ini')
    artmd_value = mix.findini('artmd.ini')
    mix95 = MixReader(open("expandmd95.mix","rb").read()) if os.path.exists("expandmd95.mix") else None
    mix = MixReader(open("langmd.mix","rb").read())
    csf_value = mix.findcsf('ra2md.csf')
    map_value = mix.findini('missionsmd.pkt')
    app = QApplication(sys.argv)
    
    window = PlayinfoSystem(rulesmd_value, csf_value, artmd_value, map_value, mix95=mix95)
    window.show()

    sys.exit(app.exec_())
