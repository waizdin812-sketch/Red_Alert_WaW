# -*- coding: utf-8 -*-
"""
多人游戏窗口 - 大厅 + 房间

架构：
- 大厅层：显示可用房间列表，创建/加入房间
- 房间层：复用 SinglePlayerWindow 的 UI 风格，实现多人配置和游戏启动

UI 风格与启动器服务器区域保持一致（深红色背景、白色微软雅黑标题、红警风格控件）
"""

from launcher_lib.utils.bundled_assets import artwork_path
import os
from launcher_lib.core.game_launch import (
    protect_start, launch_syringe,
)
import uuid
import json
import configparser
import time
import random
import logging
import re
import subprocess
import socket
import html
import hashlib
import base64
import threading
import math
import shutil
from concurrent.futures import ThreadPoolExecutor

from PyQt5 import QtCore, QtGui
from PyQt5.QtCore import Qt, pyqtSignal, QSize, QTimer, QObject, QEvent, QThread, QEventLoop
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QBoxLayout, QSplitter, QListWidget,
    QLabel, QComboBox, QPushButton, QGroupBox, QGridLayout,
    QWidget, QScrollArea, QFrame, QSpacerItem, QSizePolicy,
    QListWidgetItem, QMessageBox, QCheckBox, QSlider,
    QStackedWidget, QLineEdit, QTextEdit, QTableWidget, QLayout,
    QTableWidgetItem, QHeaderView, QAbstractItemView,
    QStyle, QStyleOptionViewItem, QStyledItemDelegate, QApplication,
    QToolTip, QMenu, QAction, QInputDialog
)
from PyQt5.QtGui import (QPixmap, QImage, QFont,
                         QColor, QPainter, QIcon, QPen, QBrush)

from launcher_lib.core.mp_network import (
    RoomBroadcaster, RoomDiscovery, RoomServer,
    RoomClient, TCP_ROOM_PORT, send_message
)
from launcher_lib.core.lobby_discovery import GameLobbyDiscovery
from launcher_lib.core.mp_spawn_config import (
    MULTIPLAYER_GAME_PORT,
    apply_map_directives, build_spawn_ini_contents, process_monitor_state, log_spawn_endpoints,
    validate_multiplayer_port, validate_peer_routes,
)
from launcher_lib.core.mp_diagnostics import (
    append_snapshot, calculate_np2_key_report, key_input_evidence, runtime_snapshot,
)
from launcher_lib.core.helpers import (
    is_game_process_running, adapter_has_ipv4, get_adapter_ipv4,
)
from launcher_lib.core.performance_diagnostics import slow_stage
from launcher_lib.core.voice_chat import VoiceChatManager, VOICE_UDP_PORT, PYAUDIO_AVAILABLE
from launcher_lib.core.config import (
    MIX_UI_CHECKBOX_CHECKED_PCX,
    MIX_UI_CHECKBOX_CLEAR_PCX,
    MIX_UI_COMBO_ARROW_PCX,
    MIX_UI_DIFFICULTY_SLIDER_GRIP_PCX,
    MIX_UI_SLIDER_GRIP_PCX,
    MIX_UI_SOUND_FALLBACK_FILES,
    MIX_UI_SOUND_NAMES,
    MULTIPLAYER_PING_INTERVAL_MS,
    MULTIPLAYER_CPU_INTERVAL_MS,
    MAP_SECTION_TITLE_FONT_SIZE,
    CONFIG_SECTION_TITLE_FONT_SIZE,
)

from launcher_lib.utils.map_preview import (get_map_preview_with_positions, draw_waypoints_on_full_map,
    MapPreviewWidget, parse_map_data, render_map_thumbnail)
from launcher_lib.utils.local_maps import discover_local_yrm_maps, read_local_map
from launcher_lib.utils.map_cache import start_map_cache
from launcher_lib.ui.map_search import MapSearchEdit

_MAP_PREVIEW_EXECUTOR = ThreadPoolExecutor(
    max_workers=1, thread_name_prefix='WAWMapPreview')


def _load_map_preview_from_mix(section_name, root=None):
    """Load map archives and decode one preview in an isolated worker context."""
    from launcher_lib.utils.basereader import MixReader
    root = os.path.abspath(root or os.getcwd())

    readers = []
    for mix_path in ('expandmd96.mix', 'expandmd94.mix'):
        mix_path = os.path.join(root, mix_path)
        if not os.path.exists(mix_path):
            continue
        with open(mix_path, 'rb') as stream:
            readers.append(MixReader(stream.read()))
    mix_maps = _CompositeMixReader(readers)
    local_entry = next((entry for entry in discover_local_yrm_maps(root)
                        if entry.get('section') == section_name), None)
    if local_entry:
        map_data = (read_local_map(local_entry), local_entry.get('map_ext', '.yrm'))
    else:
        map_data = _read_map_data_from_mix(mix_maps, section_name)
    if not map_data:
        return None
    data, ext = map_data
    info = parse_map_data(data)
    if info.get('preview_size'):
        try:
            image, info = render_map_thumbnail(data, ext, section_name,
                info['preview_size'], root,
                'https://gitee.com/ccworld/maprander/releases/download/cc/CNCMaps.Renderer.zip')
            return image, info
        except Exception:
            logging.exception('[MultiPlayerWindow] 地图小预览渲染失败: %s', section_name)
    image = get_map_preview_with_positions(mix_maps, section_name, as_image=True)
    return (image, info) if image else None


def _read_map_data_from_mix(mix_maps, section_name):
    for ext in ('.yrm', '.map'):
        try:
            key = mix_maps.filename_to_key(section_name + ext)
            if key in mix_maps.hash_map:
                return mix_maps.read(mix_maps.hash_map[key]), ext
        except Exception:
            continue
    return None


class _MapPreviewNotifier(QObject):
    completed = pyqtSignal(str, object)


class _OperationWorker(QThread):
    def __init__(self, operation, args):
        super().__init__()
        self.operation = operation
        self.args = args
        self.result = None
        self.error = None

    def run(self):
        try:
            self.result = self.operation(*self.args)
        except BaseException as exc:
            self.error = exc


def _run_operation_responsively(operation, *args):
    """Run a blocking lobby check off-thread while Qt continues dispatching."""
    if QApplication.instance() is None:
        return operation(*args)
    worker = _OperationWorker(operation, args)
    loop = QEventLoop()
    worker.finished.connect(loop.quit)
    worker.start()
    loop.exec_()
    worker.wait()
    error = worker.error
    result = worker.result
    worker.deleteLater()
    if error is not None:
        raise error
    return result


def _validate_selected_adapter(adapter_name, expected_ip):
    valid = adapter_has_ipv4(adapter_name, expected_ip)
    adapter_ip = '' if valid else get_adapter_ipv4(adapter_name)
    return valid, adapter_ip


from launcher_lib.utils.mix_resources import (
    create_qt_sound_pools,
    get_mix_image_path,
    get_multiplayer_room_background_path,
)

# 从公共样式模块导入遭遇战样式和数据
from launcher_lib.ui.singleplayer_window import (
    ClickableSlider, StretchBackgroundLabel, _CompositeMixReader, _decode_ini_bytes, _set_ini_value,
    _resolve_spawn_locations, FullMapRenderThread,
)
from launcher_lib.styles.style import (
    SKIRMISH_MAIN_BG as MAIN_BG,
    SKIRMISH_COMBO_HEIGHT as COMBO_HEIGHT,
    SKIRMISH_COMBO_STYLE_TEMPLATE as RA_COMBO_STYLE_TEMPLATE,
    get_skirmish_combo_style,
    SKIRMISH_BUTTON_STYLE as RA_BUTTON_STYLE,
    SKIRMISH_READY_BUTTON_STYLE as READY_BUTTON_STYLE,
    SKIRMISH_UNREADY_BUTTON_STYLE as UNREADY_BUTTON_STYLE,
    SKIRMISH_START_BUTTON_STYLE as START_BUTTON_STYLE,
    SKIRMISH_LIST_STYLE as LIST_STYLE,
    SKIRMISH_INPUT_STYLE as INPUT_STYLE,
    get_skirmish_slider_style,
    get_skirmish_track_value_style,
    SKIRMISH_SLIDER_BOX_STYLE as SLIDER_BOX_STYLE,
    SKIRMISH_CHAT_STYLE as CHAT_STYLE,
    get_skirmish_checkbox_style,
    SKIRMISH_GROUPBOX_STYLE as GROUPBOX_STYLE,
    SKIRMISH_COLOR_MAPPING as color_mapping,
    SKIRMISH_COLOR_LIST as color_list,
    SKIRMISH_COLOR_LIST_TO_TEXT as color_list_to_text,
)
from launcher_lib.ui.metrics_widgets import (
    append_metric_stylesheet, apply_control_metrics, apply_page_layout_metrics,
)
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale
from launcher_lib.ui.lobby_styles import lobby_button_style
from launcher_lib.ui.wrapping_layout import WrappingLayout
from launcher_lib.ui.responsive_sections import ResponsiveSections
from launcher_lib.core import config as launcher_config


def _default_metrics(owner):
    parent = owner.parentWidget() if hasattr(owner, 'parentWidget') else None
    metrics = getattr(parent, '_theme_metrics', None)
    return metrics or ThemeMetrics.from_scale(VisualScale(1600 / 1.5))


# 与主界面“请选择服务器”保持相同的字体族和文字颜色。各标题保留原有
# 字号与字重，以免多人页面的紧凑布局被 20pt 字号挤压。
LAUNCHER_LABEL_FONT = "微软雅黑"
LAUNCHER_LABEL_COLOR = "rgb(255, 255, 255)"
ROOM_GROUPBOX_STYLE = GROUPBOX_STYLE + f"""
QGroupBox::title {{
    color: {LAUNCHER_LABEL_COLOR};
    font-family: \"{LAUNCHER_LABEL_FONT}\";
}}
"""
# The room page uses an image background.  Keep the group borders and titles,
# but let the image show through the structural group-box surfaces.
ROOM_TRANSPARENT_GROUPBOX_STYLE = ROOM_GROUPBOX_STYLE + """
QGroupBox {
    background-color: transparent;
}
"""
ROOM_MAP_LIST_STYLE = LIST_STYLE + """
QListWidget {
    background-color: rgba(43, 11, 11, 150);
}
QListWidget::viewport {
    background-color: transparent;
}
"""
ROOM_CHAT_STYLE = CHAT_STYLE + """
QTextEdit {
    background-color: transparent;
}
QTextEdit::viewport {
    background-color: transparent;
}
"""
ROOM_MAP_PREVIEW_STYLE = (
    "background-color: transparent; border-radius: 4px; "
    "color: #888; font-size: 11pt;"
)
ROOM_MAP_PREVIEW_IMAGE_STYLE = "background-color: transparent; border-radius: 4px;"
LOBBY_BUTTON_STYLE = f"""
QPushButton {{
    font: 10pt \"{LAUNCHER_LABEL_FONT}\";
    color: #2f3640;
    background-color: #f5f6fa;
    border: 2px solid #2f3640;
    border-radius: 15px;
    padding: 5px;
}}
QPushButton:hover {{
    color: #ffffff;
    background-color: #cc0000;
    border-color: #2f3640;
}}
QPushButton:pressed, QPushButton:checked {{
    color: #ffffff;
    background-color: qlineargradient(
        spread: pad, x1: 0, y1: 0, x2: 0, y2: 1,
        stop: 0 #273c75, stop: 1 #487eb0);
}}
QPushButton:disabled {{
    color: #ffffff;
    background-color: #dcdde1;
    border-color: #dcdde1;
}}
"""
LOBBY_ROOM_NAME_INPUT_STYLE = INPUT_STYLE + """
QLineEdit {
    border-radius: 10px;
}
QLineEdit:disabled {
    color: #808080;
}
"""
LOBBY_LIST_STYLE = LIST_STYLE + """
QListWidget {
    background-color: #1a1a2e;
    border: 2px solid #ffffff;
}
QListWidget::item,
QListWidget::item:selected,
QListWidget::item:selected:active,
QListWidget::item:selected:!active {
    padding: 1px 8px;
}
"""
LOBBY_CHAT_STYLE = CHAT_STYLE + """
QTextEdit {
    background-color: #1a1a2e;
    border: 2px solid #ffffff;
}
"""
LOBBY_CHAT_INPUT_STYLE = INPUT_STYLE + """
QLineEdit {
    border-radius: 10px;
}
"""
LOBBY_ROOM_ITEM_ID = '__lobby__'


class ZoomableImageWidget(QWidget):
    """支持鼠标滚轮缩放（以鼠标位置为中心）和拖拽平移的图片显示控件"""

    def __init__(self, pixmap, parent=None):
        super().__init__(parent)
        self._pixmap = pixmap
        self._scale = 1.0
        self._min_scale = 0.1
        self._max_scale = 10.0
        self._offset = QtCore.QPointF(0, 0)
        self._dragging = False
        self._drag_start = QtCore.QPointF()
        self._drag_offset_start = QtCore.QPointF()
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self._fit_scale = 1.0

    def set_pixmap(self, pixmap):
        self._pixmap = pixmap
        self._fit_to_view()
        self.update()

    def _fit_to_view(self):
        if not self._pixmap or self._pixmap.isNull():
            return
        w_ratio = self.width() / self._pixmap.width() if self._pixmap.width() > 0 else 1.0
        h_ratio = self.height() / self._pixmap.height() if self._pixmap.height() > 0 else 1.0
        self._fit_scale = min(w_ratio, h_ratio) * 0.95
        self._scale = self._fit_scale
        self._offset = QtCore.QPointF(0, 0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, '_launch_countdown_overlay'):
            self._set_launch_countdown_geometry()
        if self._scale == self._fit_scale or self._fit_scale == 1.0:
            self._fit_to_view()
            self.update()

    def paintEvent(self, event):
        if not self._pixmap or self._pixmap.isNull():
            return
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
        painter.fillRect(self.rect(), QColor(26, 26, 46))
        img_w = self._pixmap.width() * self._scale
        img_h = self._pixmap.height() * self._scale
        center = QtCore.QPointF(self.width() / 2, self.height() / 2)
        top_left = center + self._offset - QtCore.QPointF(img_w / 2, img_h / 2)
        target_rect = QtCore.QRectF(top_left.x(), top_left.y(), img_w, img_h)
        source_rect = QtCore.QRectF(0, 0, self._pixmap.width(), self._pixmap.height())
        painter.drawPixmap(target_rect, self._pixmap, source_rect)
        painter.end()

    def wheelEvent(self, event):
        if not self._pixmap or self._pixmap.isNull():
            return
        mouse_pos = QtCore.QPointF(event.pos())
        center = QtCore.QPointF(self.width() / 2, self.height() / 2)
        mouse_rel_center = mouse_pos - center - self._offset
        delta = event.angleDelta().y()
        factor = 1.15 if delta > 0 else 1.0 / 1.15
        new_scale = max(self._min_scale, min(self._max_scale, self._scale * factor))
        actual_factor = new_scale / self._scale
        self._scale = new_scale
        self._offset = mouse_pos - center - mouse_rel_center * actual_factor
        self.update()
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._drag_start = QtCore.QPointF(event.pos())
            self._drag_offset_start = QtCore.QPointF(self._offset)
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
        elif event.button() == Qt.MiddleButton:
            self._fit_to_view()
            self.update()
            event.accept()
        elif event.button() == Qt.RightButton:
            self._show_context_menu(event.globalPos())
            event.accept()

    def mouseMoveEvent(self, event):
        if self._dragging:
            delta = QtCore.QPointF(event.pos()) - self._drag_start
            self._offset = self._drag_offset_start + delta
            self.update()
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._dragging:
            self._dragging = False
            self.setCursor(Qt.OpenHandCursor)
            event.accept()

    def mouseDoubleClickEvent(self, event):
        self._fit_to_view()
        self.update()

    def _show_context_menu(self, global_pos):
        """右键弹出菜单：复制图片 / 保存图片"""
        from PyQt5.QtWidgets import QMenu, QFileDialog
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #2b0b0b;
                color: #FFD400;
                border: 1px solid #800000;
                font-size: 11pt;
            }
            QMenu::item:selected {
                background-color: #5a0f0f;
            }
        """)
        act_copy = menu.addAction("复制图片")
        act_save = menu.addAction("保存地图图片")
        action = menu.exec_(global_pos)
        if action == act_copy:
            self._copy_image()
        elif action == act_save:
            self._save_image()

    def _copy_image(self):
        """将当前图片复制到剪贴板"""
        if not self._pixmap or self._pixmap.isNull():
            return
        QApplication.clipboard().setPixmap(self._pixmap)

    def _save_image(self):
        """弹出文件对话框，将图片保存到本地"""
        from PyQt5.QtWidgets import QFileDialog
        if not self._pixmap or self._pixmap.isNull():
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "保存地图图片", "map_preview.png",
            "PNG 图片 (*.png);;JPEG 图片 (*.jpg *.jpeg);;所有文件 (*)"
        )
        if path:
            self._pixmap.save(path)


class PingWidget(QLabel):
    """Display a player's measured network round-trip time.

    The value is shown as a bare number (no "ms" suffix); the unit is kept in
    the tooltip.  Font size is owned by apply_ping_metrics so the column keeps
    following the shared visual baseline instead of a fixed pt value.
    """
    def __init__(self, parent=None):
        super().__init__('--', parent)
        self.setAlignment(Qt.AlignCenter)
        self._ping_color = '#555555'
        # Fallback matches the historical hardcoded 10pt; the scaled baseline
        # replaces it as soon as apply_visual_metrics runs.
        self._ping_font_pt = 10.0
        self.set_ping(-1)

    def apply_ping_metrics(self, font_pt):
        """Adopt the scaled font size while keeping the current color/text."""
        self._ping_font_pt = font_pt
        self._update_style()

    def set_ping(self, ms):
        if ms < 0:
            self.setText('--')
            self._ping_color = '#555555'
        else:
            self.setText(f'{ms}')
            self._ping_color = ('#00cc44' if ms <= 80
                                else ('#ffcc00' if ms <= 200 else '#ff2222'))
        self._update_style()
        self.setToolTip('延迟: ' + ('超时' if ms < 0 else f'{ms} ms'))

    def _update_style(self):
        self.setStyleSheet('color: %s; font-size: %.6fpt;'
                           % (self._ping_color, self._ping_font_pt))


class RoomBackgroundPage(QWidget):
    """Room-page surface that paints the shared skirmish background behind widgets."""
    def __init__(self, parent=None, background_image=None):
        super().__init__(parent)
        # Do not inherit the launcher's window-color fill.  paintEvent below
        # paints this full surface with the stock multiplayer-room SHP.
        self.setAutoFillBackground(False)
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        if background_image is not None:
            self._background_pixmap = QPixmap.fromImage(background_image)
        else:
            image_path = get_multiplayer_room_background_path()
            self._background_pixmap = QPixmap(image_path) if image_path else QPixmap()

    def paint_shared_background(self, painter, top_offset=0, canvas_size=None):
        """Draw the room background using the embedded page's shared coordinates."""
        if self._background_pixmap.isNull():
            painter.fillRect(self.rect(), QColor(MAIN_BG))
            return
        if canvas_size is None:
            canvas_size = self.size()
        width, height = canvas_size.width(), canvas_size.height()
        from launcher_lib.ui.shared_background import cached_scaled_pixmap
        scaled = cached_scaled_pixmap(self, self._background_pixmap, width, height)
        if not scaled.isNull():
            painter.drawPixmap(0, -int(top_offset), scaled)
        else:
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            painter.drawPixmap(
                QtCore.QRect(0, -int(top_offset), width, height),
                self._background_pixmap)

    def paintEvent(self, event):
        painter = QPainter(self)
        top_offset = getattr(self, '_embedded_background_top_offset', 0)
        canvas_size = self.parentWidget().size() if top_offset and self.parentWidget() else None
        self.paint_shared_background(painter, top_offset, canvas_size)
        painter.end()


class SoundComboBox(QComboBox):
    """下拉框：弹出列表时播放音效1，选中选项时再播放音效1（共两次）。
    通过 set_sound_func(fn) 注入音效回调。
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._sound_func = None
        self._room_avatar_mode = False
        self._room_avatar_pixmap = QPixmap()

    def setStyleSheet(self, style):
        # Switching a row between player, AI and empty must retain its scaled font.
        marker = '/* multiplayer-combo-metrics */'
        current = self.styleSheet()
        if marker in current and marker not in style:
            self.setProperty('visualMetricsBaseStyle_multiplayer_combo_metrics', style)
            style += '\n' + marker + current.split(marker, 1)[1]
        if style != current:
            super().setStyleSheet(style)

    def set_room_avatar_display(self, pixmap):
        self._room_avatar_mode = True
        self._room_avatar_pixmap = pixmap
        self.update()

    def clear_room_avatar_display(self):
        self._room_avatar_mode = False
        self._room_avatar_pixmap = QPixmap()
        self.update()

    def paintEvent(self, event):
        if not self._room_avatar_mode:
            return super().paintEvent(event)
        painter = QPainter(self)
        option = QStyleOptionViewItem()
        option.initFrom(self)
        option.rect = self.rect()
        self.style().drawPrimitive(QStyle.PE_Widget, option, painter, self)
        icon_side = min(self.iconSize().width(), self.height() - 2)
        x = 2
        y = max(0, (self.height() - icon_side) // 2)
        if not self._room_avatar_pixmap.isNull() and icon_side > 0:
            painter.drawPixmap(x, y, icon_side, icon_side, self._room_avatar_pixmap)
        # Keep a small, explicit 2px gap between the avatar and name.
        text_x = x + icon_side + 2
        painter.setFont(self.font())
        painter.setPen(self.palette().color(self.foregroundRole()))
        painter.drawText(text_x, 0, max(0, self.width() - text_x), self.height(),
                         Qt.AlignVCenter | Qt.AlignLeft, self.currentText())
        painter.end()

    def set_sound_func(self, fn):
        self._sound_func = fn

    def showPopup(self):
        super().showPopup()
        if self._sound_func:
            from PyQt5.QtCore import QTimer
            QTimer.singleShot(0, lambda fn=self._sound_func: fn(1))


class CountryDelegate(QStyledItemDelegate):
    """Delegate that paints a flag thumbnail and country name in combo dropdown."""
    def __init__(self, parent=None, icon_size=QSize(48, 30)):
        super().__init__(parent)
        self.setProperty('responsivePageManaged', True)
        self.icon_size = icon_size

    def paint(self, painter, option, index):
        painter.save()
        rect = option.rect
        try:
            if option.state & QStyle.State_Selected:
                painter.fillRect(rect, option.palette.highlight())
            elif option.state & QStyle.State_MouseOver:
                hover_color = option.palette.highlight().color().lighter(120)
                painter.fillRect(rect, hover_color)
            else:
                painter.fillRect(rect, option.palette.base())
        except Exception:
            painter.fillRect(rect, option.palette.base())

        margin = 6
        icon_w = self.icon_size.width()
        icon_h = self.icon_size.height()
        icon_x = rect.left() + margin
        icon_y = rect.top() + (rect.height() - icon_h) // 2
        icon_rect = QtCore.QRect(icon_x, icon_y, icon_w, icon_h)

        pm = None
        img_path = index.data(Qt.UserRole + 1)
        if img_path:
            try:
                pm = QPixmap(img_path)
                if not pm.isNull():
                    pm = pm.scaled(self.icon_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            except Exception:
                pm = None
        if pm is None:
            deco = index.data(Qt.DecorationRole)
            try:
                if isinstance(deco, QIcon):
                    pm = deco.pixmap(self.icon_size)
            except Exception:
                pm = None

        if pm is not None and not pm.isNull():
            painter.drawPixmap(icon_rect, pm)

        text = index.data(Qt.DisplayRole) or ''
        text_x = icon_rect.right() + 8
        text_rect = QtCore.QRect(text_x, rect.top(), rect.width() - (text_x - rect.left()) - margin, rect.height())
        if option.state & QStyle.State_Selected:
            pen_color = option.palette.highlightedText().color()
        else:
            pen_color = option.palette.text().color()
        painter.setPen(pen_color)
        painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, text)
        painter.restore()

    def sizeHint(self, option, index):
        fm = option.fontMetrics
        height = max(self.icon_size.height() + 6, fm.height() + 8)
        return QSize(150, height)


class RoomListDelegate(QStyledItemDelegate):
    """Draw room title on the left and its game version on the right."""
    def paint(self, painter, option, index):
        painter.save()
        rect = option.rect.adjusted(10, 0, -10, 0)
        selected = bool(option.state & QStyle.State_Selected)
        hovered = bool(option.state & QStyle.State_MouseOver)
        if selected:
            painter.fillRect(option.rect, option.palette.highlight().color())
        elif hovered:
            painter.fillRect(option.rect, option.palette.highlight().color().lighter(120))
        painter.setPen(option.palette.highlightedText().color() if selected
                       else option.palette.text().color())
        text = index.data(Qt.DisplayRole) or ''
        icon = index.data(Qt.DecorationRole)
        if isinstance(icon, QIcon) and not icon.isNull():
            side = min(29, rect.height() - 4)
            icon.paint(painter, QtCore.QRect(rect.left(),
                                             rect.center().y() - side // 2,
                                             side, side))
            rect.setLeft(rect.left() + side + 6)
        painter.drawText(rect, Qt.AlignVCenter | Qt.AlignLeft, text)
        version = str(index.data(Qt.UserRole + 3) or '')
        if version:
            painter.drawText(rect, Qt.AlignVCenter | Qt.AlignRight, version)
        painter.restore()

    def sizeHint(self, option, index):
        return QSize(150, option.fontMetrics.height() + 20)


# ============================================================
# 原生风格弹窗辅助函数（清除继承的自定义样式表，使用系统默认外观）
# ============================================================

def _native_msgbox(icon, parent, title, text, buttons=None, default_button=None):
    """创建一个使用原生Qt风格的QMessageBox（parent=None 脱离父窗口样式继承链）"""
    # 不传 parent，让弹窗脱离父窗口的 QSS 级联继承，使用系统原生外观
    mb = QMessageBox(icon, title, text, parent=None)
    mb.setStyleSheet('')
    if buttons is not None:
        mb.setStandardButtons(buttons)
    if default_button is not None:
        mb.setDefaultButton(default_button)
    return mb.exec_()


def _msg_warning(parent, title, text):
    _native_msgbox(QMessageBox.Warning, parent, title, text,
                   QMessageBox.Ok, QMessageBox.Ok)


def _msg_information(parent, title, text):
    _native_msgbox(QMessageBox.Information, parent, title, text,
                   QMessageBox.Ok, QMessageBox.Ok)


def _msg_critical(parent, title, text):
    _native_msgbox(QMessageBox.Critical, parent, title, text,
                   QMessageBox.Ok, QMessageBox.Ok)


def _msg_question(parent, title, text, buttons=QMessageBox.Yes | QMessageBox.No,
                  default=QMessageBox.No):
    return _native_msgbox(QMessageBox.Question, parent, title, text, buttons, default)


class _ReadOnlyComboFilter(QObject):
    """事件过滤器：让 QComboBox 保持 Enabled 状态（图标不变灰）但屏蔽所有鼠标/键盘交互"""
    def eventFilter(self, obj, event):
        blocked = (
            QEvent.MouseButtonPress,
            QEvent.MouseButtonRelease,
            QEvent.MouseButtonDblClick,
            QEvent.Wheel,
            QEvent.KeyPress,
            QEvent.KeyRelease,
            QEvent.ContextMenu,
        )
        if event.type() in blocked:
            return True  # 拦截，不传递给 combo
        return super().eventFilter(obj, event)


_READONLY_COMBO_FILTER = None  # 全局单例，避免重复创建


def _set_combo_readonly(combo, readonly: bool):
    """设置 combo 为只读（保持 Enabled，图标彩色）或恢复可操作"""
    global _READONLY_COMBO_FILTER
    if readonly:
        if _READONLY_COMBO_FILTER is None:
            _READONLY_COMBO_FILTER = _ReadOnlyComboFilter()
        combo.installEventFilter(_READONLY_COMBO_FILTER)
        combo.setFocusPolicy(Qt.NoFocus)
    else:
        if _READONLY_COMBO_FILTER is not None:
            combo.removeEventFilter(_READONLY_COMBO_FILTER)
        combo.setFocusPolicy(Qt.StrongFocus)


class MultiPlayerWindow(QWidget):
    _ping_result_signal = pyqtSignal(int, object)
    _cpu_result_signal = pyqtSignal(int, int)
    """多人游戏窗口 - 包含大厅和房间两层"""

    # 信号：用户开始游戏时发射，父窗口据此启动 GameDetectThread（一次性模式）
    game_start_requested = pyqtSignal(dict)

    def __init__(self, parent=None, map_value=None, csf_value=None,
                 country_mapping=None, mix_lang=None, mix99=None, player_name='', display_name='',
                 n2n_ip=None, mix_localmd=None, resource_paths=None):
        super().__init__(parent)
        # Keep all game artifacts relative to the launcher installation, not
        # the shell's current directory. Embedded windows do not inherit a
        # ``realpath`` attribute automatically from their parent.
        self.realpath = getattr(parent, 'realpath', None) or os.path.abspath(
            os.path.join(os.path.dirname(__file__), '..', '..'))
        # While constructing, skip lazy sound-pool creation so building the UI
        # never synchronously instantiates QMediaPlayers.
        self._constructing = True
        self.map_value = map_value or {}
        self.csf_value = csf_value or {}
        self.country_mapping = country_mapping or {}
        self.mix_lang = mix_lang
        self.mix99 = mix99
        self.mix_localmd = mix_localmd
        self._room_background_image = (resource_paths.get('_room_background_image')
                                       if resource_paths is not None else None)
        # The launcher supplies predecoded PNG paths. Standalone callers can
        # still use the legacy reader API; an empty dict means fallback styles.
        image_path = (resource_paths.get if resource_paths is not None else
                      lambda name: get_mix_image_path(self.mix_localmd, name))
        self._room_combo_style = get_skirmish_combo_style(
            image_path(MIX_UI_COMBO_ARROW_PCX))
        # 国家列 combo 专属样式：下拉列表每项上下内边距由 config 控制，
        # 使其下拉列表比其它列更紧凑（模板默认 4px，config 默认 1px）。
        self._room_country_combo_style = self._room_combo_style + (
            '\nQComboBox QAbstractItemView::item { padding: %dpx 8px; min-height: 0px; }'
            % launcher_config.MULTIPLAYER_ROOM_COUNTRY_COMBO_ITEM_PADDING)
        self._checkbox_style = get_skirmish_checkbox_style(
            image_path(MIX_UI_CHECKBOX_CHECKED_PCX),
            image_path(MIX_UI_CHECKBOX_CLEAR_PCX)).replace(
                'font-size: 13pt',
                'font-size: %.6fpt' % launcher_config.MULTIPLAYER_ROOM_OPTION_CHECK_FONT_SIZE)
        self._slider_style = get_skirmish_slider_style(
            image_path(MIX_UI_SLIDER_GRIP_PCX))
        self._track_value_background_path = image_path(MIX_UI_DIFFICULTY_SLIDER_GRIP_PCX)
        self._track_value_style = get_skirmish_track_value_style(
            self._track_value_background_path)
        self.player_name = player_name or '玩家'
        self.display_name = display_name or ''

        # 网络组件
        self._game_lobby_discovery = None
        self._room_broadcaster = None
        self._room_server = None
        self._room_client = None
        self._re_capture_session = None
        self._re_evidence_pending = {}
        self._re_evidence_received = {}
        self._re_evidence_announced = set()

        # 本实例的 n2n 虚拟 IP（由调用方传入，已在进入大厅前确认）
        # 物理IP对联机完全没用，只看虚拟IP
        self._my_n2n_ip = n2n_ip or None
        self._lobby_connected = bool(self._my_n2n_ip)
        # Set by the launcher when the lobby is embedded.  Keeping navigation
        # callbacks here avoids coupling the networking window to the launcher's
        # page stack implementation.
        self._show_room_callback = None
        self._show_lobby_callback = None
        if self._my_n2n_ip:
            logging.info(f'[MultiPlayerWindow] 使用虚拟IP: {self._my_n2n_ip}')
        else:
            logging.warning('[MultiPlayerWindow] 未传入虚拟IP，将尝试自动检测（不推荐）')

        # 大厅玩家列表数据
        self._lobby_players = {}  # {ip: player_name}
        self._lobby_avatar_cache = {}
        self._lobby_remote_avatars = {}

        # 语音功能
        self._voice_manager = None
        self._voice_mic_muted = True
        self._voice_speaker_muted = True
        self._audio_allow = self._check_audio_allow()

        # 房间状态
        self._is_host = False
        self._is_in_room = False
        # Default state is needed because room creation refreshes the player
        # grid before networking callbacks update the room status.
        self._room_game_status = 'waiting'
        self._my_player_id = ''
        self._my_ready = False
        self._room_players = {}  # {player_id: {'name', 'ip', 'ready', 'config'}}
        self._cpu_score = 0
        self._cpu_test_started = False
        self._cpu_session_id = 0
        self._metrics_paused = True
        self._ping_inflight = False
        self._cpu_cancel_event = None
        self._room_settings = {}  # 房主的游戏设置
        self._settings_signals_connected = False
        self._available_rooms = {}  # 大厅中发现的可用房间
        self._preview_cache = {}  # 地图预览缓存
        self._mix_maps = None  # expandmd96.mix 的 MixReader 实例
        self._pending_preview_sections = set()
        self._map_preview_notifier = _MapPreviewNotifier(self)
        self._map_preview_notifier.completed.connect(self._finish_map_preview)
        self._embedded_mode = False

        # 加载游戏模式
        self.battle_modes = {}
        self._load_battle_modes()

        # 构建地图列表
        self.map_list = self._build_map_list()
        # Communist International is a hidden/random-only faction, matching
        # the single-player country selector. Keep it in the random pool but
        # omit it from manually editable room combo boxes.
        self._random_country_names = list(self.country_mapping.keys())
        self.country_list = ['随机'] + [
            name for name in self._random_country_names
            if self.country_mapping[name].get('eng') != 'Communist'
        ]

        # 音效播放器池（每个音效4个播放器轮换，避免mp3解码延迟导致音效丢失）
        # 音效1=下拉框, 2=地图列表, 3=单选框, 4=slider, 5=按钮
        # 延迟到首次播放时创建：打开大厅时同步创建约 20 个 QMediaPlayer 会造成明显卡顿。
        self._sound_pool_size = 4  # 每个音效的播放器数量
        self._sound_pools = []   # list of list: [[p0,p1,p2,p3], ...]
        self._sound_buffers = []  # QMediaPlayer 异步读取期间必须保持 QBuffer 存活
        self._sound_pool_idx = [0, 0, 0, 0, 0]  # 每个音效当前轮到哪个播放器
        self._sound_players = []  # 兼容旧代码（不再使用）
        self._sound_idx = 0
        self._sound_pools_ready = False

        # UI. Standalone window geometry belongs to PageDialogShell; this
        # object remains a size-neutral page when embedded in the launcher.
        self.setWindowTitle("多人游戏")
        self.setMinimumSize(0, 0)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setStyleSheet(f"color: {LAUNCHER_LABEL_COLOR};")

        self._init_ui()
        self._stacked.currentChanged.connect(lambda _index: self.update())

        self._set_lobby_connection_state(self._lobby_connected)

        # 启动房间发现
        self._start_room_discovery()

        # 启动网络状态监控定时器（每5秒检查一次 n2n_ip 是否仍有效）
        self._net_check_timer = QTimer(self)
        self._net_check_timer.setInterval(5000)
        self._net_check_timer.timeout.connect(self._check_n2n_connection)
        self._net_check_timer.start()
        logging.info('[MultiPlayerWindow] 网络状态监控定时器已启动（每5秒检查一次）')
        self._constructing = False

    def _ensure_sound_pools(self):
        """按需创建音效播放器池（首次播放时），避免打开大厅时同步创建造成卡顿。"""
        if self._sound_pools_ready or getattr(self, '_constructing', False):
            return
        self._sound_pools_ready = True
        try:
            self._sound_pools, self._sound_buffers = create_qt_sound_pools(
                self,
                self.mix_lang,
                MIX_UI_SOUND_NAMES,
                fallback_paths=MIX_UI_SOUND_FALLBACK_FILES,
                pool_size=self._sound_pool_size,
                volume=60,
            )
        except Exception as _e:
            logging.warning(f'[MultiPlayerWindow] 音效初始化失败: {_e}')
            self._sound_pools = []

    def _play_sound(self, idx=1):
        """播放指定编号的点击音效（1=下拉框, 2=地图列表, 3=单选框, 4=slider, 5=按钮）
        策略：立即停止该音效的所有播放器，然后用第一个播放器播放，
        确保用户快速点击时不会堆积延迟，始终播放最新一次操作的音效。
        """
        try:
            if not self._sound_pools:
                # Do not synchronously extract/load the full MIX sound pool
                # from a click handler.  The first room action must remain
                # responsive; sound pools are initialized by the deferred UI
                # startup path when available.
                return
            if not self._sound_pools:
                return
            i = max(0, min(idx - 1, len(self._sound_pools) - 1))
            pool = self._sound_pools[i]
            # 停止所有播放器（清除任何未完成的播放），然后用第一个立即播放
            player_index = self._sound_pool_idx[i] % len(pool)
            self._sound_pool_idx[i] = (player_index + 1) % len(pool)
            player = pool[player_index]
            player.stop()
            player.setPosition(0)
            player.play()
        except Exception:
            pass

    def set_embedded_mode(self, enabled=True):
        """Detach page layout from the standalone dialog geometry contract."""
        self._embedded_mode = bool(enabled)
        if self._embedded_mode:
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            for page in (getattr(self, '_lobby_page', None),
                         getattr(self, '_room_page', None)):
                if page is not None:
                    page.setMinimumSize(0, 0)
                    page.setSizePolicy(QSizePolicy.Expanding,
                                       QSizePolicy.Expanding)

    def apply_visual_metrics(self, metrics):
        """Apply shared baseline metrics to both multiplayer page surfaces."""
        self._theme_metrics = metrics
        preview_hint = getattr(self, '_room_preview_hint_label', None)
        if preview_hint is not None:
            preview_hint.setProperty('visualMetricsManaged', True)
            append_metric_stylesheet(
                preview_hint, 'room-preview-hint-metrics',
                'QLabel { font-size: %.6fpt; padding: %dpx %dpx; }' % (
                    metrics.scaled_font(8), metrics.scaled_spacing(2),
                    metrics.scaled_spacing(4)))
        settings_page = getattr(self, '_room_random_settings', None)
        if settings_page is not None:
            settings_page.apply_visual_metrics(metrics)
        settings_button = getattr(self, '_room_settings_btn', None)
        if settings_button is not None:
            settings_button.setFixedSize(
                metrics.scaled_size(launcher_config.SINGLEPLAYER_ACTION_BUTTON_WIDTH),
                metrics.scaled_size(launcher_config.SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN))
            font = settings_button.font()
            font.setPointSizeF(metrics.scaled_font(11))
            settings_button.setFont(font)
        if getattr(self, '_room_build_steps', None) is not None:
            return  # Apply the latest metrics once all room controls exist.
        for button in (getattr(self, '_btn_create_room', None),
                       getattr(self, '_btn_refresh', None),
                       getattr(self, '_btn_join_room', None),
                       getattr(self, '_btn_lobby_send', None)):
            if button is not None:
                apply_control_metrics(button, metrics, min_width=100,
                                      style_factory=lobby_button_style)
        for name in ('_btn_create_room', '_btn_refresh',
                     '_btn_join_room', '_btn_lobby_send'):
            button = getattr(self, name, None)
            if button is not None:
                self._size_lobby_action(button, metrics)
        for line_edit, base_style in (
                (getattr(self, '_room_name_input', None), LOBBY_ROOM_NAME_INPUT_STYLE),
                (getattr(self, '_room_password_input', None), LOBBY_ROOM_NAME_INPUT_STYLE),
                (getattr(self, '_lobby_chat_input', None), LOBBY_CHAT_INPUT_STYLE),
                (getattr(self, '_room_map_search', None), INPUT_STYLE),
                (getattr(self, '_chat_input', None), INPUT_STYLE)):
            if line_edit is not None:
                apply_control_metrics(
                    line_edit, metrics, base_font=10,
                    style_factory=lambda m, style=base_style: style + (
                        '\nQLineEdit { font-size: %.6fpt; padding: %dpx %dpx; '
                        'border-width: %dpx; border-radius: %dpx; }' % (
                            m.scaled_font(10), m.scaled_spacing(4),
                            m.scaled_spacing(8), m.scaled_spacing(2),
                            m.scaled_spacing(6))))
        for widget, base_style, selector in (
                (getattr(self, '_lobby_player_list', None), LOBBY_LIST_STYLE, 'QListWidget'),
                (getattr(self, '_room_list_widget', None), LOBBY_LIST_STYLE, 'QListWidget'),
                (getattr(self, '_lobby_chat_display', None), LOBBY_CHAT_STYLE, 'QTextEdit'),
                (getattr(self, '_room_map_list', None), ROOM_MAP_LIST_STYLE, 'QListWidget'),
                (getattr(self, '_chat_display', None), ROOM_CHAT_STYLE, 'QTextEdit')):
            if widget is None:
                continue
            # 房间左侧地图列表文字字号由 config 控制，其余列表/聊天窗口保持 10pt 基准。
            base_font = (launcher_config.MULTIPLAYER_ROOM_MAP_LIST_FONT_SIZE
                         if widget is getattr(self, '_room_map_list', None) else 10)
            widget.setFont(QFont(LAUNCHER_LABEL_FONT, base_font))
            font = widget.font()
            font.setPointSizeF(metrics.scaled_font(base_font))
            widget.setFont(font)
            # 房间左侧地图列表的行距由两个 config 控制：ROW_SPACING 经
            # QListView::setSpacing 在相邻行之间插空隙；ITEM_PADDING_V 经
            # QListWidget::item 的上下 padding 控制 label 自身内部留白
            # （QSS 的 ::item padding 会影响实际行高，因此不能只靠行间距；
            # 同时覆盖 :selected 防止选中项的行高跳回基础样式）。
            if widget is getattr(self, '_room_map_list', None):
                widget.setSpacing(metrics.scaled_spacing(
                    launcher_config.MULTIPLAYER_ROOM_MAP_LIST_ROW_SPACING))
                pad_v = metrics.scaled_spacing(
                    launcher_config.MULTIPLAYER_ROOM_MAP_LIST_ITEM_PADDING_V)
                append_metric_stylesheet(
                    widget, 'multiplayer-map-list-item-metrics',
                    'QListWidget::item { padding-top: %dpx; padding-bottom: %dpx; }'
                    ' QListWidget::item:selected {'
                    ' padding-top: %dpx; padding-bottom: %dpx; }'
                    % (pad_v, pad_v, pad_v, pad_v))
            append_metric_stylesheet(
                widget, 'multiplayer-content-metrics',
                '%s { font-size: %.6fpt; padding: %dpx; border-width: %dpx; }' % (
                    selector, metrics.scaled_font(base_font), metrics.scaled_spacing(4),
                    metrics.scaled_spacing(2)))
        lobby_chat = getattr(self, '_lobby_chat_display', None)
        if lobby_chat is not None:
            lobby_chat.setMinimumHeight(
                lobby_chat.fontMetrics().lineSpacing() * 6
                + lobby_chat.frameWidth() * 2 + metrics.scaled_spacing(8))
        for label, base_font in getattr(self, '_multiplayer_metric_labels', ()):
            font = label.font()
            font.setPointSizeF(metrics.scaled_font(base_font))
            label.setFont(font)
            label.setProperty('visualMetricsManaged', True)
        for label, color, base_font in (
                (getattr(self, '_lobby_status', None),
                 '#aaaaaa' if getattr(self, '_lobby_connected', False) else '#FF6666', 10),
                (getattr(self, '_player_list_hint', None), '#888888', 9)):
            if label is not None:
                append_metric_stylesheet(
                    label, 'multiplayer-label-metrics',
                    'QLabel { color: %s; font-size: %.6fpt; }' % (
                        color, metrics.scaled_font(base_font)))
        for combo in (getattr(self, '_room_mode_combo', None),
                      getattr(self, '_room_player_filter', None)):
            if combo is not None:
                apply_control_metrics(
                    combo, metrics,
                    base_font=launcher_config.MULTIPLAYER_ROOM_FILTER_COMBO_FONT_SIZE,
                                      style_factory=lambda _m, style=self._room_combo_style: style)
                self._apply_room_combo_metrics(combo, metrics)
        room_send = getattr(self, '_btn_room_send', None)
        if room_send is not None:
            apply_control_metrics(room_send, metrics, min_width=70,
                                  style_factory=lambda _m: RA_BUTTON_STYLE)
        for name in ('_btn_ready', '_btn_load_game', '_btn_start_game', '_btn_leave_room'):
            button = getattr(self, name, None)
            if button is not None:
                base_font = 13 if name == '_btn_ready' else (14 if name == '_btn_start_game' else 12)
                base_style = (READY_BUTTON_STYLE if name == '_btn_ready' else
                              START_BUTTON_STYLE if name == '_btn_start_game' else RA_BUTTON_STYLE)
                padding = (10, 20) if name == '_btn_start_game' else (8, 16)
                apply_control_metrics(button, metrics, min_width=100,
                                      base_font=base_font,
                                      style_factory=(lambda m, b=base_font, s=base_style, p=padding:
                                          s + '\nQPushButton { font-size: %.6fpt; '
                                          'padding: %dpx %dpx; border-width: %dpx; '
                                          'border-radius: %dpx; }' %
                                          (m.scaled_font(b), m.scaled_spacing(p[0]),
                                           m.scaled_spacing(p[1]), m.scaled_spacing(2),
                                           m.scaled_spacing(4))))
        mic = getattr(self, '_btn_mic', None)
        if mic is not None:
            side = metrics.scaled_size(launcher_config.MULTIPLAYER_ROOM_MIC_BUTTON_SIZE)
            mic.setFixedSize(side, side)
        preview = getattr(self, '_room_map_preview_label', None)
        if preview is not None:
            # The preview must consume the space allocated by its splitter;
            # a fixed minimum would force the room column wider than its
            # target ratio on smaller logical windows.
            preview.setMinimumSize(0, 0)
            preview.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
            self._rescale_room_preview()
        if hasattr(self, '_lobby_page') and self._lobby_page.layout() is not None:
            apply_page_layout_metrics(self._lobby_page.layout(), metrics)
        if self._room_page is not None and self._room_page.layout() is not None:
            apply_page_layout_metrics(self._room_page.layout(), metrics)
            edge = metrics.scaled_spacing(10)
            self._room_page.layout().setContentsMargins(edge, 0, edge, edge)
            left_top = metrics.scaled_spacing(
                launcher_config.MULTIPLAYER_ROOM_LEFT_TOP_MARGIN)
            right_top = metrics.scaled_spacing(
                launcher_config.MULTIPLAYER_ROOM_RIGHT_TOP_MARGIN)
            panes = self._room_splitter._panes
            panes[0].layout().setContentsMargins(0, left_top, 0, 0)
            panes[1].layout().setContentsMargins(
                0, right_top, 0, max(0, left_top - right_top))
        self.updateGeometry()
        self._apply_player_grid_metrics(metrics)
        self._set_ready_button_style(getattr(self, '_my_ready', False))
        room_page = getattr(self, '_room_page', None)
        if room_page is not None:
            # 左侧列宽度由 MULTIPLAYER_ROOM_LEFT_SPLIT_WIDTH_RATIO 控制（旧代码
            # 硬编码 scaled 300 会把窄 ratio 撑大：ResponsiveSections.setSizes
            # 对低于最小值的尺寸 weight 归零）。这里只保留一个不随 UI 缩放的
            # 窄窗口保护下限，正常尺寸窗口下比例完全生效。
            self._room_splitter._panes[0].setMinimumWidth(
                launcher_config.MULTIPLAYER_ROOM_LEFT_SPLIT_MIN_WIDTH)
            self._room_splitter._panes[1].setMinimumWidth(
                self._player_grid.minimumSize().width() + metrics.scaled_spacing(16))
            for sections in room_page.findChildren(ResponsiveSections):
                sections.apply_visual_metrics(metrics)
                if room_page.isVisible():
                    sections.reflow()
            # “选择地图”与“玩家与AI配置”标题字号由 config 控制，
            # 其余房间内 label 仍统一按 10pt 基准缩放。
            title_labels = (
                (getattr(self, '_room_map_title_label', None),
                 launcher_config.MAP_SECTION_TITLE_FONT_SIZE),
                (getattr(self, '_room_config_title_label', None),
                 launcher_config.CONFIG_SECTION_TITLE_FONT_SIZE),
            )
            for label in room_page.findChildren(QLabel):
                if label in (self._speed_label, self._funds_label, self._troops_label):
                    continue
                if label in getattr(self, '_room_ping_widgets', ()):
                    # 延迟列字号由 config 控制且经 apply_ping_metrics 缩放，
                    # 不能被子页默认的 10pt 基准规则覆盖。
                    continue
                if any(label is title_label for title_label, _ in title_labels):
                    continue
                append_metric_stylesheet(label, 'room-label-metrics',
                    'QLabel { font-size: %.6fpt; }' % metrics.scaled_font(10))
            for title_label, base_pt in title_labels:
                if title_label is not None:
                    append_metric_stylesheet(title_label, 'room-title-metrics',
                        'QLabel { font-size: %.6fpt; }' % metrics.scaled_font(base_pt))
            # 状态列对勾字号由 config 控制；该规则追加在 room-label-metrics
            # 之后，按 QSS 级联顺序覆盖默认的 10pt 基准。
            for status_label in getattr(self, '_room_status_labels', ()):
                append_metric_stylesheet(
                    status_label, 'room-status-metrics',
                    'QLabel { font-size: %.6fpt; }' % metrics.scaled_font(
                        launcher_config.MULTIPLAYER_ROOM_STATUS_CHECK_FONT_SIZE))
            for name in ('_btn_room_send', '_btn_ready', '_btn_load_game', '_btn_start_game', '_btn_leave_room'):
                button = getattr(self, name, None)
                if button is not None:
                    self._size_lobby_action(button, metrics)
            apply_control_metrics(self._btn_room_send, metrics, base_font=10,
                style_factory=lambda m: RA_BUTTON_STYLE +
                '\nQPushButton { font-size: %.6fpt; padding: %dpx; }' %
                (m.scaled_font(10), m.scaled_spacing(4)))
            self._size_lobby_action(self._btn_room_send, metrics)
            # 发送按钮只保留“发送”文本的宽度下限，不做固定 100 逻辑px：
            # 低 MULTIPLAYER_ROOM_LEFT_SPLIT_WIDTH_RATIO 下左列会被按钮的
            # 固定宽度撑破。Minimum 策略让布局在空间充裕时按 sizeHint 扩展、
            # 空间不足时压缩到文本下限，把余宽让给聊天输入框。
            send_btn = self._btn_room_send
            if send_btn is not None:
                send_btn.setMinimumWidth(metrics.scaled_size(36))
                send_btn.setMaximumWidth(16777215)
                send_btn.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)

    @staticmethod
    def _size_lobby_action(button, metrics):
        button.ensurePolished()
        button.setFixedWidth(max(metrics.scaled_size(100), button.sizeHint().width()))
        button.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    @staticmethod
    def _room_left_map_ratio():
        """房间左侧“选择地图”区块的垂直高度比例（0 < ratio < 1）。"""
        ratio = launcher_config.MULTIPLAYER_ROOM_LEFT_SPLIT_MAP_RATIO
        try:
            ratio = float(ratio)
        except (TypeError, ValueError):
            ratio = 0.5
        if not math.isfinite(ratio) or not 0 < ratio < 1:
            ratio = 0.5
        return ratio

    @staticmethod
    def _room_left_width_ratio():
        """房间左右分栏宽度比例：左侧“选择地图”列占比（0 < ratio < 1）。"""
        ratio = launcher_config.MULTIPLAYER_ROOM_LEFT_SPLIT_WIDTH_RATIO
        try:
            ratio = float(ratio)
        except (TypeError, ValueError):
            ratio = 0.25
        if not math.isfinite(ratio) or not 0 < ratio < 1:
            ratio = 0.25
        return ratio

    def _apply_player_grid_metrics(self, metrics, config_height=None):
        """Refresh fixed multiplayer slot rows from the shared visual baseline."""
        row_height = metrics.scaled_size(36)
        if config_height is not None and config_height > 0:
            gap = metrics.scaled_spacing(2)
            header_height = max(
                metrics.scaled_size(20),
                getattr(self, '_btn_leave_room', QWidget()).height())
            reserved = (metrics.scaled_spacing(
                launcher_config.MULTIPLAYER_ROOM_CONFIG_FIXED_SPACING)
                + gap * len(getattr(self, '_slot_rows', ()))
                + header_height)
            row_height = max(3, int(
                (config_height - reserved)
                / launcher_config.MULTIPLAYER_ROOM_CONFIG_ROW_COUNT))
        else:
            header_height = max(
                row_height, getattr(self, '_btn_leave_room', QWidget()).height())
        grid = getattr(self, '_player_grid', None)
        if grid is not None:
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setHorizontalSpacing(metrics.scaled_spacing(4))
            grid.setVerticalSpacing(metrics.scaled_spacing(2))
            for col, width in enumerate((150, 160, 60, 48, 55, 30, 44, 56)):
                grid.setColumnMinimumWidth(col, metrics.scaled_size(width))
            grid.setRowMinimumHeight(0, row_height)
            for row_index in range(1, len(getattr(self, '_slot_rows', ())) + 1):
                grid.setRowMinimumHeight(row_index, row_height)
        # 表格 combo 字号只随行高缩放（与单人页一致），并把每个 combo 的最大宽度
        # 限制为行高的固定倍数：宽度 = min(所在列宽, 行高 * 系数)。行高随窗口高度
        # 等比缩放，combo 随之“同比例放大”而不会被横向拉长；最大化后列变宽时
        # 多出的空间留白，字号也不会变得过大。
        combo_max_width = max(1, round(
            row_height * launcher_config.MULTIPLAYER_ROOM_COMBO_WIDTH_ROW_FACTOR))
        for row in getattr(self, '_slot_rows', ()):
            for key in ('slot_combo', 'country_combo', 'color_combo', 'team', 'position'):
                widget = row.get(key)
                if widget is not None:
                    font = (QFont(LAUNCHER_LABEL_FONT) if key == 'country_combo'
                            else widget.font())
                    font.setPixelSize(max(1, round(
                        row_height * launcher_config.MULTIPLAYER_ROOM_COMBO_FONT_ROW_FACTOR)))
                    widget.setFont(font)
                    self._apply_room_combo_metrics(widget, metrics, row_height)
                    widget.setFixedHeight(row_height)
                    widget.setMaximumWidth(combo_max_width)
            for key, width in (('color_label', 48), ('status', 30), ('cpu', 44), ('ping', 56)):
                widget = row.get(key)
                if widget is not None:
                    widget.setFixedWidth(metrics.scaled_size(width))
            # 延迟列字号由 config 控制，随窗口高度等比缩放（QSS 覆盖 QFont，
            # 因此字体经 PingWidget.apply_ping_metrics 写入其样式表）。
            ping_widget = row.get('ping')
            if ping_widget is not None:
                ping_widget.apply_ping_metrics(metrics.scaled_font(
                    launcher_config.MULTIPLAYER_ROOM_PING_FONT_SIZE))
            for key in ('country_label', 'color_label'):
                widget = row.get(key)
                if widget is not None:
                    widget.setFixedHeight(row_height)
        # Map-filter combos sit outside the player grid, so re-apply the same
        # country-config row baseline to keep their arrows in sync with the
        # slot-row combos when the window (and thus the computed row height)
        # changes.
        for combo in (getattr(self, '_room_mode_combo', None),
                      getattr(self, '_room_player_filter', None)):
            if combo is not None:
                self._apply_room_combo_metrics(combo, metrics, row_height)
                combo.setFixedHeight(row_height)
        checks = getattr(self, '_room_checks_widget', None)
        if checks is not None:
            # 游戏选项（快速游戏/超级武器等）文字字号由 config 控制（pt，随窗口缩放）
            check_font_pt = metrics.scaled_font(
                launcher_config.MULTIPLAYER_ROOM_OPTION_CHECK_FONT_SIZE)
            for checkbox in checks.findChildren(QCheckBox):
                font = checkbox.font()
                font.setPointSizeF(check_font_pt)
                checkbox.setFont(font)
                checkbox.setFixedHeight(row_height)
                append_metric_stylesheet(checkbox, 'room-check-metrics',
                    'QCheckBox { font-size: %.6fpt; spacing: %dpx; } '
                    'QCheckBox::indicator { width: %dpx; height: %dpx; }' % (
                        check_font_pt, metrics.scaled_spacing(4),
                        max(1, row_height - 4), max(1, row_height - 4)))
        for label in (getattr(self, '_observer_names_label', None),
                      getattr(self, '_room_title_label', None)):
            if label is not None:
                label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        header = getattr(self, '_room_config_header_widget', None)
        observer_row = getattr(self, '_room_observer_row', None)
        sliders_widget = getattr(self, '_room_sliders_widget', None)
        if header is not None:
            header.setFixedHeight(header_height)
        if observer_row is not None:
            observer_row.setMinimumHeight(row_height)
            observer_row.setFixedHeight(row_height)
            self._observer_names_label.setMinimumHeight(0)
        if sliders_widget is not None:
            sliders_widget.setMinimumHeight(0)
            sliders_widget.setMaximumHeight(16777215)
            sliders_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            for slider_name, label_name in (
                    ('_speed_slider', '_speed_label'),
                    ('_funds_slider', '_funds_label'),
                    ('_troops_slider', '_troops_label')):
                slider = getattr(self, slider_name, None)
                label = getattr(self, label_name, None)
                if slider is None or label is None:
                    continue
                append_metric_stylesheet(
                    label, 'room-slider-value-metrics',
                    'QLabel { font-size: %.6fpt; padding: 0px; border: 2px solid white; '
                    'min-width: %dpx; max-width: %dpx; }' % (
                        metrics.scaled_font(11), max(0, metrics.scaled_size(60) - 4),
                        max(0, metrics.scaled_size(60) - 4)))
                label.setAlignment(Qt.AlignCenter)
                label.setFixedSize(metrics.scaled_size(60), row_height)
                slider.setMinimumWidth(metrics.scaled_size(50))
                append_metric_stylesheet(slider, 'room-slider-metrics',
                    'QSlider { min-height: 0px; } '
                    'QSlider::groove:horizontal { height: %dpx; } '
                    'QSlider::handle:horizontal { width: %dpx; height: %dpx; }' %
                    (row_height, metrics.scaled_size(12), row_height))
                slider.setFixedHeight(row_height)
                slider.parentWidget().setFixedHeight(row_height)
        self._sync_player_area_height()

    @staticmethod
    def _apply_room_combo_metrics(combo, metrics, row_height=None):
        """Make room combo boxes obey their grid cell instead of stock QSS."""
        if combo is None:
            return
        font_size = metrics.scaled_font(
            launcher_config.MULTIPLAYER_ROOM_FILTER_COMBO_FONT_SIZE)
        font_rule = '%.6fpt' % font_size
        if row_height is not None:
            font_rule = '%dpx' % max(1, round(
                row_height * launcher_config.MULTIPLAYER_ROOM_COMBO_FONT_ROW_FACTOR))
        icon_h = metrics.scaled_size(30)
        icon_w = metrics.scaled_size(48)
        arrow = metrics.scaled_size(12)
        effective_height = row_height
        if effective_height is None:
            # Map filters are laid out outside the player grid. Match the
            # country-config row baseline instead of the widget height: the
            # stock QSS min-height (39px) inflates combo.height() and makes
            # the map-filter arrows far larger than the slot-row arrows.
            effective_height = metrics.scaled_size(36)
        if effective_height > 0:
            icon_h = max(1, effective_height - 2)
            icon_w = max(1, round(icon_h * 1.6))
            arrow = max(1, effective_height - 4)
        combo.setIconSize(QSize(icon_w, icon_h))
        append_metric_stylesheet(
            combo, 'multiplayer-combo-metrics',
            'QComboBox { min-height: 0px; padding: 0px; font-size: %s; }'
            ' QComboBox::drop-down { width: %dpx; }'
            ' QComboBox::down-arrow { width: %dpx; height: %dpx; '
            'position: relative; left: %dpx; }'
            ' QComboBox QAbstractItemView { font-size: %s; }' %
            (font_rule, max(1, arrow + 4), arrow, arrow,
             metrics.scaled_spacing(launcher_config.MULTIPLAYER_ROOM_COMBO_ARROW_RIGHT_OFFSET),
             font_rule))
        combo.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)

    def _set_ready_button_style(self, ready):
        if ready:
            self._stop_ready_prompt()
        button = getattr(self, '_btn_ready', None)
        if button is None:
            return
        base = UNREADY_BUTTON_STYLE if ready else READY_BUTTON_STYLE
        metrics = getattr(self, '_theme_metrics', None)
        if metrics is not None:
            gap = metrics.scaled_spacing
            base += ('\nQPushButton { font-size: %.6fpt; padding: %dpx %dpx; '
                     'border-width: %dpx; border-radius: %dpx; }' %
                     (metrics.scaled_font(13), gap(8), gap(16), gap(2), gap(4)))
        button.setStyleSheet(base)
        if metrics is not None:
            button.setMaximumHeight(16777215)
            button.setMinimumWidth(metrics.scaled_size(100))
            button.ensurePolished()
            button.setMinimumHeight(max(metrics.scaled_size(36),
                                        button.minimumSizeHint().height()))
            button.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
            self._size_lobby_action(button, metrics)

    def relayout_for_size(self, size):
        """Keep stacked pages expanding after host layout changes."""
        if getattr(self, '_room_build_steps', None) is not None:
            return
        for page in (getattr(self, '_lobby_page', None),
                     getattr(self, '_room_page', None)):
            if page is not None:
                page.setMinimumSize(0, 0)
                page.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        room_page = getattr(self, '_room_page', None)
        if room_page is None or not room_page.isVisible():
            return  # Hidden room geometry is not the lobby's layout work.
        metrics = getattr(self, '_theme_metrics', None)
        room_splitter = getattr(self, '_room_splitter', None)
        if room_splitter is not None:
            room_splitter.reflow()
            # Desktop targets keep the configured width ratio; sections page
            # their original panes when the measured minima cannot coexist in
            # the allocation.
            if room_splitter.orientation() != Qt.Horizontal:
                room_splitter.setOrientation(Qt.Horizontal)
            if room_splitter.width() > 0 and room_splitter.height() > 0:
                extent = room_splitter.width()
                first = max(1, int(extent * self._room_left_width_ratio()))
                room_splitter.setSizes([first, max(1, extent - first)])
        # The left column ratio (map vs chat) is config-driven; the right
        # column is region-first: reserve 55% for configuration, then fit
        # every row into that region.
        left_nested = getattr(self, '_room_left_splitter', None)
        if left_nested is not None and left_nested.height() > 0:
            left_nested.reflow()
            map_ratio = self._room_left_map_ratio()
            available = max(2, left_nested.height()
                            - left_nested._splitter.handleWidth())
            map_height = max(1, round(available * map_ratio))
            left_nested.setSizes([map_height, max(1, available - map_height)])
        right_nested = getattr(self, '_room_right_splitter', None)
        if right_nested is not None and right_nested.height() > 0:
            ratio = launcher_config.MULTIPLAYER_ROOM_CONFIG_HEIGHT_RATIO
            try:
                ratio = float(ratio)
            except (TypeError, ValueError):
                ratio = 0.55
            if not math.isfinite(ratio) or not 0 < ratio < 1:
                ratio = 0.55
            available = max(2, right_nested.height() - right_nested._splitter.handleWidth())
            config_height = max(1, round(available * ratio))
            metrics = getattr(self, '_theme_metrics', None)
            if metrics is not None:
                self._apply_player_grid_metrics(metrics, config_height)
            right_nested.reflow()
            right_nested._splitter.setSizes(
                [config_height, max(1, available - config_height)])
        player_layout = getattr(self, '_player_area_layout', None)
        if player_layout is not None:
            player_layout.setDirection(QBoxLayout.LeftToRight)
        sections = getattr(self, '_room_player_sections', None)
        if sections is not None:
            sections.reflow()
        sliders_layout = getattr(self, '_room_sliders_layout', None)
        if sliders_layout is not None:
            slider_items = [sliders_layout.itemAt(i).widget()
                            for i in range(sliders_layout.count())
                            if sliders_layout.itemAt(i).widget() is not None]
            required = sum(w.minimumSizeHint().width() for w in slider_items)
            required += sliders_layout.spacing() * max(0, len(slider_items) - 1)
            direction = (QBoxLayout.LeftToRight
                         if self._room_sliders_widget.width() >= required
                         else QBoxLayout.TopToBottom)
            if sliders_layout.direction() != direction:
                sliders_layout.setDirection(direction)
            padding = launcher_config.MULTIPLAYER_ROOM_SLIDERS_RIGHT_PADDING
            sliders_layout.setContentsMargins(
                0, 0, metrics.scaled_spacing(padding) if metrics is not None else padding, 0)
        observer_layout = getattr(self, '_room_observer_layout', None)
        if observer_layout is not None:
            # 观察者行右边界相对玩家表格右边界内缩的间距由 config 控制
            # （逻辑像素，随 UI 缩放）；其余三边保持 0，与表格 grid 左对齐。
            _metrics = getattr(self, '_theme_metrics', None)
            _right_pad = (_metrics.scaled_spacing(
                launcher_config.MULTIPLAYER_ROOM_OBSERVER_RIGHT_PADDING)
                if _metrics is not None else 0)
            observer_layout.setContentsMargins(0, 0, _right_pad, 0)
        self._rescale_room_preview()

    def _check_n2n_connection(self):
        """定时检查 n2n 虚拟网络是否仍然连接，断开则提示并关闭大厅"""
        parent = self.parent()
        if parent is None:
            return
        parent_n2n_ip = getattr(parent, 'n2n_ip', None)

        # The multiplayer window can be created before the async n2n connect
        # finishes.  Promote a newly available IP into the lobby immediately.
        if parent_n2n_ip and parent_n2n_ip != self._my_n2n_ip and not self._is_in_room:
            self._my_n2n_ip = parent_n2n_ip
            self._set_lobby_connection_state(True)
            return
        if (parent_n2n_ip is None and self._my_n2n_ip and
                hasattr(parent, 'online_server') and getattr(parent, 'online_server', None) is None and
                not self._is_in_room):
            self._my_n2n_ip = None
            self._set_lobby_connection_state(False)
            return

        # 判断逻辑：
        # 1. 如果 parent.n2n_ip 有值，说明是通过启动器正常连接的，以 parent.n2n_ip 为准
        # 2. 如果 parent.n2n_ip 为 None，但窗口自身 _my_n2n_ip 有值，
        #    说明是手动指定IP（如 easyn2n）打开的，不能误判为断线，直接跳过检查
        # 3. 两者都为 None，才真正视为断线
        if parent_n2n_ip is None and self._my_n2n_ip:
            # 手动指定IP场景：parent 不持有 n2n_ip，但窗口本身有IP，属于正常情况
            logging.debug('[MultiPlayerWindow] parent.n2n_ip=None 但 _my_n2n_ip 有值，跳过断线检查（手动指定IP模式）')
            return

        if parent_n2n_ip is None and not self._my_n2n_ip:
            # 初始进入时 n2n_ip 本就为 None（未连接模式），属于正常情况，跳过断线检查
            logging.debug('[MultiPlayerWindow] parent.n2n_ip=None 且 _my_n2n_ip=None，未连接模式，跳过断线检查')
            return

        # parent.n2n_ip 有值时，检查是否与窗口持有的IP一致（防止切换服务器后IP变化）
        if parent_n2n_ip and self._my_n2n_ip and parent_n2n_ip != self._my_n2n_ip:
            logging.warning(f'[MultiPlayerWindow] n2n IP 已变更（旧={self._my_n2n_ip}, 新={parent_n2n_ip}），关闭多人大厅')
            self._net_check_timer.stop()
            _msg_warning(
                self, "网络已变更",
                "检测到虚拟网络IP已变更，当前大厅连接已失效。\n\n"
                "请重新进入多人游戏大厅。"
            )
            self.close()

    def _set_lobby_connection_state(self, connected):
        """Enable lobby actions only while the launcher has a server link."""
        connected = bool(connected)
        self._lobby_connected = connected
        if not hasattr(self, '_btn_create_room'):
            return
        for widget in (
            self._btn_create_room, self._btn_refresh, self._btn_join_room,
            self._room_name_input, self._room_password_input,
            self._lobby_chat_input, self._btn_lobby_send,
        ):
            widget.setEnabled(connected)
        if not connected:
            self._lobby_players.clear()
            self._lobby_remote_avatars.clear()
            self._lobby_avatar_cache.clear()
            self._available_rooms.clear()
            self._room_list_widget.clear()
            self._lobby_player_list.clear()
            self._btn_join_room.setEnabled(False)
            self._lobby_status.setText('未连接联机服务器，连接后显示在线玩家和房间')
            self._lobby_status.setStyleSheet('color: #FF6666; font-size: 10pt;')
            if self._game_lobby_discovery:
                self._game_lobby_discovery.stop()
                self._game_lobby_discovery.wait(1000)
                self._game_lobby_discovery = None
            if getattr(self, '_room_discovery', None):
                self._room_discovery.stop()
                self._room_discovery.wait(1000)
                self._room_discovery = None
        else:
            self._lobby_status.setText('正在搜索可用房间...')
            self._lobby_status.setStyleSheet('color: #aaaaaa; font-size: 10pt;')
            self._on_rooms_updated(self._available_rooms)
            if self._game_lobby_discovery is None:
                self._start_room_discovery()

        # State changes invalidate size hints. Refresh the page-owned
        # dispatcher after Qt has processed them so controls keep the same
        # metrics without calling back into the launcher's legacy scaler.
        QTimer.singleShot(0, self.request_visual_refresh)

    def request_visual_refresh(self):
        requested = False
        for page in (getattr(self, '_lobby_page', None),
                     getattr(self, '_room_page', None)):
            dispatcher = getattr(page, 'visual_dispatcher', None)
            if dispatcher is not None:
                dispatcher.request_refresh()
                requested = True
        if requested:
            return
        # Construction can update connection state before either content page
        # has been attached. Keep the compatibility path only for that phase.
        parent = self.parent()
        refresh_visuals = getattr(
            parent, '_refresh_screen_height_page_visual_scaling', None)
        if callable(refresh_visuals):
            refresh_visuals()

    def handle_server_disconnected(self):
        """Reset embedded lobby state after the launcher loses its server link."""
        logging.info('[MultiPlayerWindow] 联机服务器已断开，清空大厅和房间状态')
        self._my_n2n_ip = None
        self._cleanup_room()
        self._stacked.setCurrentIndex(0)
        self._set_lobby_connection_state(False)

    # ============================================================
    # 初始化
    # ============================================================

    def _load_battle_modes(self):
        """从 mix99 加载游戏模式"""
        if self.mix99:
            try:
                raw_modeini = self.mix99.findini('mpmodesmd.ini')
                if raw_modeini and 'battle' in raw_modeini:
                    for mode_id, value_str in raw_modeini['battle'].items():
                        parts = [p.strip() for p in value_str.split(',')]
                        if len(parts) >= 4:
                            gui_key = parts[0]
                            map_mode = parts[3]
                            display_name = gui_key
                            csf_key = gui_key.lower()
                            if csf_key in self.csf_value:
                                display_name = self.csf_value[csf_key].get('text', gui_key)
                            self.battle_modes[mode_id] = {
                                'gui_key': gui_key,
                                'ini_file': parts[2],
                                'map_mode': map_mode,
                                'display_name': display_name,
                            }
            except Exception as e:
                logging.error(f'[MultiPlayerWindow] 加载游戏模式失败: {e}')

    def _build_map_list(self):
        """构建地图列表"""
        result = []
        try:
            maps = self.map_value.get('multimaps', {})
            for key in sorted(maps.keys(), key=lambda x: int(x)):
                section_name = maps[key]
                section = self.map_value.get(section_name, {})
                desc = section.get('description', '').lower()
                if desc and desc in self.csf_value:
                    map_name = self.csf_value[desc].get('text', f'地图{key}')
                else:
                    map_name = f'地图{key}'
                gamemode = section.get('gamemode', '').strip() or '默认'
                gamemodes = [g.strip() for g in gamemode.split(',') if g.strip()]
                if not gamemodes:
                    gamemodes = ['默认']
                try:
                    maxplayers = int(section.get('maxplayers', 8))
                except Exception:
                    maxplayers = 8
                if 'cochallenge' in gamemodes:
                    from launcher_lib.utils.map_capacity import cooperative_map_maxplayers
                    maxplayers = cooperative_map_maxplayers(
                        getattr(self, 'realpath', None) or os.getcwd(),
                        section_name, maxplayers)
                result.append({
                    'name': map_name,
                    'section': section_name,
                    'gamemode': gamemode,
                    'gamemodes': gamemodes,
                    'maxplayers': maxplayers,
                    'minplayers': section.get('minplayers', maxplayers),
                })
            result.extend(discover_local_yrm_maps(self.realpath))
        except Exception as e:
            logging.error(f'[MultiPlayerWindow] 构建地图列表失败: {e}')
        return result

    # ============================================================
    # UI 构建
    # ============================================================

    def _init_ui(self):
        """初始化 UI - 使用 QStackedWidget 切换大厅/房间"""
        main_layout = QVBoxLayout(self)
        main_layout.setSizeConstraint(QLayout.SetNoConstraint)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self._stacked = QStackedWidget()
        self._stacked.setStyleSheet("QStackedWidget { background: transparent; border: none; }")
        self._stacked.setAutoFillBackground(False)
        main_layout.addWidget(self._stacked)

        # 页面0：大厅
        self._lobby_page = self._create_lobby_page()
        self._lobby_page.setProperty('responsivePageManaged', True)
        self._stacked.addWidget(self._lobby_page)

        # 房间页包含大量地图、国家、玩家配置控件，只在真正创建或加入
        # 房间时构建。打开多人游戏大厅不需要承担这部分成本。
        self._room_page = None

        # 默认显示大厅
        self._stacked.setCurrentIndex(0)

    def _ensure_room_page(self):
        if self._room_page is not None:
            return self._room_page
        if getattr(self, '_room_build_steps', None) is not None:
            raise RuntimeError('Room preparation is still in progress')
        started_at = time.perf_counter()
        page = self._create_room_page()
        return self._attach_room_page(page, started_at)

    def _attach_room_page(self, page, started_at):
        page.setProperty('responsivePageManaged', True)
        self._stacked.addWidget(page)
        self._room_page = page
        metrics = getattr(self, '_theme_metrics', None)
        if metrics is not None:
            self.apply_visual_metrics(metrics)
        logging.info('[performance] stage=multiplayer.room_page_build elapsed=%.1fms widgets=%d',
                     (time.perf_counter() - started_at) * 1000,
                     len(page.findChildren(QWidget)))
        return page

    def prepare_room_page(self, callback=None):
        """After lobby entry, build hidden controls one short stage per tick."""
        if self._room_page is not None:
            if callback:
                QTimer.singleShot(0, callback)
            return
        if callback is not None:
            if getattr(self, '_room_ready_action', None) is not None:
                return
            self._room_ready_action = callback
            self._btn_create_room.setEnabled(False)
            self._btn_join_room.setEnabled(False)
            self._lobby_status.setText('正在准备房间界面，请稍候…')
        if getattr(self, '_room_build_steps', None) is not None:
            return
        self._room_build_started_at = time.perf_counter()
        self._room_build_steps = self._iter_room_page_build()
        self._room_build_timer = QTimer(self)
        self._room_build_timer.setInterval(8)
        self._room_build_timer.timeout.connect(self._advance_room_build)
        self._room_build_timer.start()

    def _advance_room_build(self):
        started_at = time.perf_counter()
        try:
            try:
                next(self._room_build_steps)
            except StopIteration as result:
                self._room_build_timer.stop()
                self._room_build_steps = None
                self._attach_room_page(result.value, self._room_build_started_at)
                self._room_build_page = None
                action = getattr(self, '_room_ready_action', None)
                self._room_ready_action = None
                if action:
                    self._set_lobby_connection_state(self._lobby_connected)
                    QTimer.singleShot(0, action)
        except Exception:
            self._room_build_timer.stop()
            steps = self._room_build_steps
            self._room_build_steps = None
            if steps is not None:
                steps.close()
            page = getattr(self, '_room_build_page', None)
            if page is not None:
                self._stacked.removeWidget(page)
                page.deleteLater()
            self._room_page = self._room_build_page = None
            self._room_ready_action = None
            self._set_lobby_connection_state(self._lobby_connected)
            self._lobby_status.setText('房间界面准备失败，请重试')
            logging.exception('[MultiPlayerWindow] 房间界面分阶段准备失败')
        finally:
            elapsed = (time.perf_counter() - started_at) * 1000
            logging.info('[performance] stage=multiplayer.room_build_slice elapsed=%.1fms', elapsed)

    def _resume_room_action(self, action, host_ip=None):
        # A disconnect, navigation or selection change during preparation must
        # not create/join a room after the user has moved on.
        if not self._lobby_connected or not self._lobby_page.isVisible():
            return
        if host_ip is not None:
            item = self._room_list_widget.currentItem()
            if item is None or item.data(Qt.UserRole) != host_ip:
                return
        action()

    def _show_room_page(self):
        self._ensure_room_page()
        self._stacked.setCurrentWidget(self._room_page)
        if callable(self._show_room_callback):
            self._show_room_callback()

    def _create_lobby_page(self):
        """创建大厅页面 - 上方玩家列表+房间列表并排，下方大厅聊天"""
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(12, 10, 12, 10)
        page_layout.setSpacing(6)

        # 标题
        self._multiplayer_metric_labels = []
        title = QLabel("游戏大厅")
        self._lobby_title = title
        title.setFont(QFont(LAUNCHER_LABEL_FONT, 18, QFont.Bold))
        title.setStyleSheet(f"color: {LAUNCHER_LABEL_COLOR};")
        title.setContentsMargins(0, 0, 0, 4)
        page_layout.addWidget(title)
        self._multiplayer_metric_labels.append((title, 18))

        # ========== 顶部操作栏 ==========
        top_row = QHBoxLayout()
        top_row.setSpacing(6)

        # 房间名输入
        name_label = QLabel("房间名")
        name_label.setStyleSheet(
            f'color: {LAUNCHER_LABEL_COLOR}; font: 11pt "{LAUNCHER_LABEL_FONT}";')
        self._multiplayer_metric_labels.append((name_label, 11))
        self._room_name_input = QLineEdit()
        self._room_name_input.setPlaceholderText("输入房间名称...")
        self._room_name_input.setText(f"{self.display_name}的房间" if self.display_name else f"{self.player_name}的房间")
        self._room_name_input.setStyleSheet(LOBBY_ROOM_NAME_INPUT_STYLE)
        self._room_name_input.setMaximumWidth(300)
        self._room_name_input.setSizePolicy(QSizePolicy.Preferred,
                                            QSizePolicy.Fixed)

        self._room_password_input = QLineEdit()
        self._room_password_input.setPlaceholderText('房间密码（可选）')
        self._room_password_input.setEchoMode(QLineEdit.Normal)
        self._room_password_input.setValidator(
            QtGui.QRegularExpressionValidator(
                QtCore.QRegularExpression(r'[0-9]*'),
                self._room_password_input,
            ))
        self._room_password_input.setMaximumWidth(150)
        self._room_password_input.setStyleSheet(LOBBY_ROOM_NAME_INPUT_STYLE)
        self._room_password_input.setToolTip('留空表示无密码')
        self._room_password_input.setSizePolicy(QSizePolicy.Preferred,
                                                QSizePolicy.Fixed)

        self._btn_create_room = QPushButton("创建房间")
        self._btn_create_room.setStyleSheet(LOBBY_BUTTON_STYLE)
        apply_control_metrics(self._btn_create_room, _default_metrics(self), min_width=100)
        self._btn_create_room.clicked.connect(lambda _checked=False: self._on_create_room())
        top_row.addWidget(self._btn_create_room)
        top_row.addWidget(self._room_password_input)
        top_row.addStretch(1)
        top_row.addWidget(name_label)
        top_row.addWidget(self._room_name_input)

        self._btn_refresh = QPushButton("刷新")
        self._btn_refresh.setStyleSheet(LOBBY_BUTTON_STYLE)
        apply_control_metrics(self._btn_refresh, _default_metrics(self), min_width=100)
        self._btn_refresh.clicked.connect(self._on_refresh_rooms)


        # 状态栏（右侧）
        self._lobby_status = QLabel("正在搜索可用房间...")
        self._lobby_status.setWordWrap(False)
        self._lobby_status.setSizePolicy(QSizePolicy.Expanding,
                                         QSizePolicy.Fixed)
        self._lobby_status.setStyleSheet("color: #aaaaaa; font-size: 10pt;")
        page_layout.addLayout(top_row)
        # Keep the potentially long status message out of the horizontal
        # action row.  Its previous 420px minimum width forced the entire
        # multiplayer page wider than the launcher viewport before connect.
        status_row = QHBoxLayout()
        status_row.addWidget(self._lobby_status)
        page_layout.addLayout(status_row)

        # ========== 主体区域：固定比例的列表区 + 聊天区 ==========
        main_content = QWidget()
        main_content.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        main_layout = QVBoxLayout(main_content)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(4)

        # ------ 上半部分：玩家列表 + 房间列表 左右并排 ------
        upper_widget = QWidget()
        upper_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        upper_layout = QHBoxLayout(upper_widget)
        upper_layout.setContentsMargins(0, 0, 0, 0)
        upper_layout.setSpacing(0)

        # 玩家列表面板
        player_panel = QWidget()
        player_panel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        player_panel_layout = QVBoxLayout(player_panel)
        player_panel_layout.setContentsMargins(0, 0, 4, 0)
        player_panel_layout.setSpacing(4)

        player_header = QHBoxLayout()
        player_title = QLabel("在线玩家")
        player_title.setFont(QFont(LAUNCHER_LABEL_FONT, 12, QFont.Bold))
        player_title.setStyleSheet(f"color: {LAUNCHER_LABEL_COLOR};")
        player_header.addWidget(player_title)
        self._multiplayer_metric_labels.append((player_title, 12))
        player_header.addStretch()
        player_panel_layout.addLayout(player_header)

        self._lobby_player_list = QListWidget()
        self._lobby_player_list.setStyleSheet(LOBBY_LIST_STYLE)
        self._lobby_player_list.setIconSize(QSize(29, 29))
        self._lobby_player_list.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        player_panel_layout.addWidget(self._lobby_player_list, stretch=1)

        self._player_list_hint = QLabel("显示大厅中未进入房间的玩家")
        self._player_list_hint.setStyleSheet("color: #888888; font-size: 9pt;")
        player_panel_layout.addWidget(self._player_list_hint)

        upper_layout.addWidget(player_panel, stretch=3)

        # 房间列表面板
        room_panel = QWidget()
        room_panel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        room_panel_layout = QVBoxLayout(room_panel)
        room_panel_layout.setContentsMargins(4, 0, 0, 0)
        room_panel_layout.setSpacing(4)

        room_header = QHBoxLayout()
        rooms_title = QLabel("房间列表")
        rooms_title.setFont(QFont(LAUNCHER_LABEL_FONT, 12, QFont.Bold))
        rooms_title.setStyleSheet(f"color: {LAUNCHER_LABEL_COLOR};")
        room_header.addWidget(rooms_title)
        self._multiplayer_metric_labels.append((rooms_title, 12))
        room_header.addStretch()
        room_panel_layout.addLayout(room_header)

        self._room_list_widget = QListWidget()
        self._room_list_widget.setStyleSheet(LOBBY_LIST_STYLE)
        self._room_list_widget.setItemDelegate(RoomListDelegate(self._room_list_widget))
        self._room_list_widget.itemDoubleClicked.connect(self._on_join_room)
        self._room_list_widget.currentRowChanged.connect(self._on_lobby_room_selected)
        room_panel_layout.addWidget(self._room_list_widget, stretch=1)

        # 加入房间按钮放在房间列表右下方，默认禁用
        join_btn_row = QHBoxLayout()
        join_btn_row.addStretch()
        join_btn_row.addWidget(self._btn_refresh)
        join_btn_row.addSpacing(8)
        self._btn_join_room = QPushButton("加入房间")
        self._btn_join_room.setStyleSheet(LOBBY_BUTTON_STYLE)
        apply_control_metrics(self._btn_join_room, _default_metrics(self), min_width=100)
        self._size_lobby_action(self._btn_join_room, _default_metrics(self))
        self._btn_join_room.setEnabled(False)   # 默认禁用，选中房间后才启用
        self._btn_join_room.clicked.connect(self._on_join_room)
        join_btn_row.addWidget(self._btn_join_room)
        room_panel_layout.addLayout(join_btn_row)

        lobby_item = QListWidgetItem("大厅")
        lobby_item.setData(Qt.UserRole, LOBBY_ROOM_ITEM_ID)
        lobby_item.setForeground(QColor('#FFD400'))
        self._room_list_widget.blockSignals(True)
        self._room_list_widget.addItem(lobby_item)
        self._room_list_widget.setCurrentRow(0)
        self._room_list_widget.blockSignals(False)

        upper_layout.addWidget(room_panel, stretch=7)
        main_layout.addWidget(upper_widget, stretch=7)

        # ------ 下半部分：大厅聊天 ------
        chat_widget = QWidget()
        chat_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        chat_widget_layout = QVBoxLayout(chat_widget)
        chat_widget_layout.setContentsMargins(0, 4, 0, 0)
        chat_widget_layout.setSpacing(4)

        chat_title = QLabel("大厅聊天")
        chat_title.setFont(QFont(LAUNCHER_LABEL_FONT, 11, QFont.Bold))
        chat_title.setStyleSheet(f"color: {LAUNCHER_LABEL_COLOR};")
        chat_widget_layout.addWidget(chat_title)
        self._multiplayer_metric_labels.append((chat_title, 11))

        self._lobby_chat_display = QTextEdit()
        self._lobby_chat_display.setReadOnly(True)
        self._lobby_chat_display.setStyleSheet(LOBBY_CHAT_STYLE)
        self._lobby_chat_display.ensurePolished()
        self._lobby_chat_display.setMinimumHeight(
            self._lobby_chat_display.fontMetrics().lineSpacing() * 6
            + self._lobby_chat_display.frameWidth() * 2)
        chat_widget_layout.addWidget(self._lobby_chat_display, stretch=1)

        chat_input_row = QHBoxLayout()
        self._lobby_chat_input = QLineEdit()
        self._lobby_chat_input.setPlaceholderText("输入消息，回车发送...")
        self._lobby_chat_input.setStyleSheet(LOBBY_CHAT_INPUT_STYLE)
        self._lobby_chat_input.returnPressed.connect(self._on_send_lobby_chat)
        chat_input_row.addWidget(self._lobby_chat_input, 1)
        self._btn_lobby_send = QPushButton("发送")
        self._btn_lobby_send.setStyleSheet(LOBBY_BUTTON_STYLE)
        self._btn_lobby_send.setMinimumWidth(100)
        apply_control_metrics(self._btn_lobby_send, _default_metrics(self),
                              min_width=100, style_factory=lobby_button_style)
        self._size_lobby_action(self._btn_lobby_send, _default_metrics(self))
        self._btn_lobby_send.clicked.connect(self._on_send_lobby_chat)
        chat_input_row.addWidget(self._btn_lobby_send)
        chat_widget_layout.addLayout(chat_input_row)

        main_layout.addWidget(chat_widget, stretch=3)
        page_layout.addWidget(main_content, stretch=1)

        # 未连接时禁用操作按钮，并显示提示条
        if not self._my_n2n_ip:
            self._btn_create_room.setEnabled(False)
            self._btn_refresh.setEnabled(False)
            self._btn_join_room.setEnabled(False)
            self._room_name_input.setEnabled(False)
            self._room_password_input.setEnabled(False)
            self._lobby_chat_input.setEnabled(False)
            self._lobby_status.setText('⚠️ 未连接联机服务器，请先进入多人联机页面点击「连接」')
            self._lobby_status.setStyleSheet('color: #FF6666; font-size: 10pt;')

        return page

    def _on_lobby_room_selected(self, row):
        """大厅中选中某个房间时，玩家窗口显示该房间内的玩家，并启用加入房间按钮"""
        if row < 0:
            # 未选中任何房间
            self._player_list_hint.setText("显示大厅中未进入房间的玩家")
            self._refresh_lobby_player_list(None)
            self._btn_join_room.setEnabled(False)
            return
        item = self._room_list_widget.item(row)
        if not item:
            self._btn_join_room.setEnabled(False)
            return
        host_ip = item.data(Qt.UserRole)
        if host_ip == LOBBY_ROOM_ITEM_ID:
            self._player_list_hint.setText("显示大厅中未进入房间的玩家")
            self._refresh_lobby_player_list(None)
            self._btn_join_room.setEnabled(False)
            return
        if not host_ip:
            self._btn_join_room.setEnabled(False)
            return
        # 选中了某个有效房间，显示该房间内的玩家，并启用加入按钮
        room_info = self._find_room_by_ip(host_ip)
        host_name = room_info.get('host_name', '未知')
        self._player_list_hint.setText(f"显示房间 [{host_name}] 中的玩家")
        self._refresh_lobby_player_list(host_ip)
        self._update_join_room_button(host_ip)

    def _is_current_room(self, host_ip):
        """Return whether a lobby entry is the room this instance already owns or joined."""
        if not self._is_in_room or not host_ip:
            return False
        if self._is_host:
            return host_ip == (self._my_n2n_ip or '127.0.0.1')
        return bool(self._room_client and self._room_client.host_ip == host_ip)

    def _update_join_room_button(self, host_ip):
        """Reflect whether the selected room can be joined or should be returned to."""
        if self._is_current_room(host_ip):
            self._btn_join_room.setText('返回房间')
            self._btn_join_room.setEnabled(True)
        elif self._is_in_room:
            self._btn_join_room.setText('已在其他房间')
            self._btn_join_room.setEnabled(False)
        else:
            # 满员和游戏中的房间仍允许点击，以便给出明确原因。
            self._btn_join_room.setText('加入房间')
            self._btn_join_room.setEnabled(True)

    def _on_lobby_players_updated(self, players_dict):
        """大厅玩家更新回调（来自 GameLobbyDiscovery）

        数据格式：{ip: {'name': str, 'last_seen': float}}
        """
        # Discovery can receive our own heartbeat through broadcast/peer
        # delivery.  Keep the local player out of the remote roster so the
        # lobby never renders a duplicate self entry.
        own_ip = self._my_n2n_ip
        own_name = str(self.player_name).strip()
        self._lobby_players = {
            ip: info for ip, info in (players_dict or {}).items()
            if ip != own_ip and str((info or {}).get('name', '')).strip() != own_name
        }
        # Players advertising a room are occupied and must not appear in the
        # free lobby roster.  Room discovery is the authoritative source for
        # this relationship; use both the explicit list and count fallback.
        room_ips = set()
        for room in getattr(self, '_available_rooms', {}).values():
            room_ips.add(room.get('host_ip'))
            for player in room.get('players', []) or []:
                if isinstance(player, dict):
                    room_ips.add(player.get('ip'))
        self._lobby_players = {
            ip: info for ip, info in self._lobby_players.items()
            if ip not in room_ips
        }
        state = (bool(self._lobby_connected), len(self._lobby_players), self._my_n2n_ip)
        if state != getattr(self, '_last_lobby_players_log_state', None):
            logging.info('[MultiPlayerWindow] 在线玩家状态变化: connected=%s count=%d my_ip=%s', *state)
            self._last_lobby_players_log_state = state
        # logging.info(f'[MultiPlayerWindow] 大厅玩家更新: {len(players_dict)} 人在线')
        # 只在显示空闲玩家时刷新（选中房间时不刷新）
        current_item = self._room_list_widget.currentItem()
        if (current_item is None
                or current_item.data(Qt.UserRole) == LOBBY_ROOM_ITEM_ID):
            self._refresh_lobby_player_list(None)
        logging.debug(f'[MultiPlayerWindow] 大厅玩家更新: {len(players_dict)} 人')

    def _refresh_lobby_player_list(self, selected_room_ip):
        """刷新大厅玩家列表
        - selected_room_ip=None: 显示所有在线玩家（通过 UDP 广播监听获取）
        - selected_room_ip=某IP: 显示该房间内的玩家
        """
        rows = []
        if selected_room_ip is None:
            # 先显示自己；列表只展示昵称，不暴露网络地址。
            rows.append((str(self.player_name), '#FFD400'))

            # 显示通过游戏原生协议发现的其他在线玩家
            if self._lobby_players:
                for _ip, info in self._lobby_players.items():
                    name = info.get('name', '未知玩家') if isinstance(info, dict) else info
                    rows.append((str(name), None))
            elif not hasattr(self, '_game_lobby_discovery') or self._game_lobby_discovery is None:
                # 发现模块未启动（异常情况）
                rows.append(("等待玩家数据...", '#888888'))
        else:
            # 显示选中房间内的玩家
            room_info = self._find_room_by_ip(selected_room_ip)
            players = room_info.get('players', [])
            host_name = room_info.get('host_name', '未知')
            if players:
                for p in players:
                    name = p.get('name', '未知玩家') if isinstance(p, dict) else p
                    rows.append((str(name), None))
            else:
                # 如果没有详细玩家列表，至少显示房主
                rows.append((f"{host_name} (房主)", '#FFD400'))
                cur = len(players)
                if cur > 1:
                    rows.append((f"... 还有 {cur - 1} 名玩家", '#888888'))

        # Discovery heartbeats often refresh timestamps while the visible roster
        # is unchanged. Avoid clearing/recreating QListWidgetItems in that case.
        player_list = self._lobby_player_list
        if player_list.count() == len(rows):
            unchanged = True
            for index, (text, color) in enumerate(rows):
                item = player_list.item(index)
                current_color = item.foreground().color().name()
                if item.text() != text or (color is not None and current_color != color.lower()):
                    unchanged = False
                    break
                if color is None and item.foreground().style() != Qt.NoBrush:
                    unchanged = False
                    break
            remote_avatars = getattr(self, '_lobby_remote_avatars', {})
            if unchanged and not any(
                    str(name) in remote_avatars for name, _color in rows):
                return

        player_list.clear()
        for text, color in rows:
            item = QListWidgetItem(text)
            if hasattr(self, '_lobby_avatar_icon'):
                item.setIcon(self._lobby_avatar_icon(text))
            if color is not None:
                item.setForeground(QColor(color))
            player_list.addItem(item)

    def _lobby_avatar_pixmap(self, name, size=40):
        """Return a circular lobby avatar; remote peers use the default logo."""
        cache_key = (str(name), int(size))
        cached = self._lobby_avatar_cache.get(cache_key)
        if cached is not None:
            return cached
        source = None
        try:
            remote_data = self._lobby_remote_avatars.get(str(name))
            if remote_data:
                image = QImage.fromData(remote_data)
                if not image.isNull():
                    source = QPixmap.fromImage(image)
            parent = self.parentWidget()
            config = getattr(parent, 'user_config', None)
            if source is None and str(name) == str(self.player_name) and config:
                encoded = config.get('avatar_jpeg', '') or ''
                if encoded:
                    import base64
                    image = QImage.fromData(base64.b64decode(encoded))
                    if not image.isNull():
                        source = QPixmap.fromImage(image)
        except Exception:
            logging.debug('[MultiPlayerWindow] local lobby avatar load failed', exc_info=True)
        if source is None or source.isNull():
            source = QPixmap(os.path.join(self.realpath, 'logo_trans.png'))
        if source.isNull():
            source = QPixmap(size, size)
            source.fill(QColor('#16213e'))
        source = source.scaled(size, size, Qt.KeepAspectRatioByExpanding,
                               Qt.SmoothTransformation)
        if source.width() != size or source.height() != size:
            source = source.copy((source.width() - size) // 2,
                                (source.height() - size) // 2, size, size)
        rounded = QPixmap(size, size)
        rounded.fill(Qt.transparent)
        painter = QPainter(rounded)
        painter.setRenderHint(QPainter.Antialiasing, True)
        path = QtGui.QPainterPath()
        path.addEllipse(0, 0, size, size)
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, source)
        painter.end()
        self._lobby_avatar_cache[cache_key] = rounded
        return rounded

    def _lobby_avatar_icon(self, name):
        return QIcon(self._lobby_avatar_pixmap(name, 40))

    def _lobby_avatar_data_uri(self, name):
        pixmap = self._lobby_avatar_pixmap(name, 32)
        buffer = QtCore.QBuffer()
        buffer.open(QtCore.QIODevice.WriteOnly)
        pixmap.save(buffer, 'PNG')
        import base64
        encoded = base64.b64encode(bytes(buffer.data())).decode('ascii')
        buffer.close()
        return 'data:image/png;base64,' + encoded

    def _create_room_page(self):
        steps = self._iter_room_page_build()
        while True:
            try:
                next(steps)
            except StopIteration as result:
                return result.value

    def _iter_room_page_build(self):
        """创建房间页面（复用 SinglePlayerWindow 的布局风格）"""
        page = RoomBackgroundPage(self._stacked, background_image=self._room_background_image)
        page.hide()
        self._room_build_page = page
        main_layout = QHBoxLayout(page)
        main_layout.setContentsMargins(10, 0, 10, 10)
        main_layout.setSpacing(10)

        # ========== 左侧：地图选择 ==========
        left_widget = QWidget(page)
        left_widget.setStyleSheet("background: transparent;")
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(
            0, launcher_config.MULTIPLAYER_ROOM_LEFT_TOP_MARGIN, 0, 0)

        map_label = QLabel("选择地图")
        self._room_map_title_label = map_label
        map_label.setFont(QFont(LAUNCHER_LABEL_FONT, MAP_SECTION_TITLE_FONT_SIZE, QFont.Bold))
        map_label.setStyleSheet(f"color: {LAUNCHER_LABEL_COLOR}; margin-bottom: 5px;")
        left_layout.addWidget(map_label)

        # 游戏模式筛选
        mode_row = QWidget(page)
        mode_row.setStyleSheet("background: transparent;")
        mode_row_layout = QHBoxLayout(mode_row)
        mode_row_layout.setContentsMargins(0, 0, 0, 0)
        mode_row_layout.setSpacing(6)
        mode_lbl = QLabel("游戏模式")
        mode_lbl.setStyleSheet(
            f'color: {LAUNCHER_LABEL_COLOR}; font-family: "{LAUNCHER_LABEL_FONT}";')
        mode_row_layout.addWidget(mode_lbl)
        self._room_mode_combo = SoundComboBox()
        self._room_mode_combo.set_sound_func(self._play_sound)
        self._room_mode_combo.setStyleSheet(self._room_combo_style)
        for mode_id in sorted(self.battle_modes.keys(), key=lambda x: int(x)):
            info = self.battle_modes[mode_id]
            self._room_mode_combo.addItem(info['display_name'], mode_id)
        default_mode_index = self._room_mode_combo.findData('5')
        if default_mode_index >= 0:
            self._room_mode_combo.setCurrentIndex(default_mode_index)
        mode_row_layout.addWidget(self._room_mode_combo, stretch=1)
        left_layout.addWidget(mode_row)

        # 人数筛选
        player_row = QWidget(page)
        player_row.setStyleSheet("background: transparent;")
        player_row_layout = QHBoxLayout(player_row)
        player_row_layout.setContentsMargins(0, 0, 0, 0)
        player_row_layout.setSpacing(6)
        player_lbl = QLabel("地图人数")
        player_lbl.setStyleSheet(
            f'color: {LAUNCHER_LABEL_COLOR}; font-family: "{LAUNCHER_LABEL_FONT}";')
        player_row_layout.addWidget(player_lbl)
        self._room_player_filter = SoundComboBox()
        self._room_player_filter.set_sound_func(self._play_sound)
        self._room_player_filter.setStyleSheet(self._room_combo_style)
        self._room_player_filter.addItem('全部人数', None)
        for n in range(2, 9):
            self._room_player_filter.addItem(f'{n}人图', n)
        player_row_layout.addWidget(self._room_player_filter, stretch=1)
        left_layout.addWidget(player_row)

        # 地图列表
        self._room_map_list = QListWidget()
        self._room_map_list.setStyleSheet(ROOM_MAP_LIST_STYLE)
        self._room_map_list.setAutoFillBackground(False)
        self._room_map_list.viewport().setAutoFillBackground(False)
        self._room_map_list.viewport().setAttribute(Qt.WA_TranslucentBackground)
        self._room_map_list.currentRowChanged.connect(lambda _: self._play_sound(2))
        self._room_map_list.currentRowChanged.connect(self._on_room_map_selected)
        left_layout.addWidget(self._room_map_list, stretch=1)
        self._room_map_search = MapSearchEdit(self._room_map_list)
        self._room_map_search.setStyleSheet(INPUT_STYLE)
        left_layout.addWidget(self._room_map_search)

        # 注意：筛选下拉框切换时不播放音效，避免与地图list的currentRowChanged叠加出现双重音效
        self._room_mode_combo.currentIndexChanged.connect(self._on_room_filter_changed)
        self._room_player_filter.currentIndexChanged.connect(self._on_room_filter_changed)

        # ------ 左下方：聊天窗口 ------
        chat_group = QGroupBox("聊天")
        chat_group.setFont(QFont(LAUNCHER_LABEL_FONT, 10, QFont.Bold))
        chat_group.setStyleSheet(ROOM_TRANSPARENT_GROUPBOX_STYLE)
        chat_layout = QVBoxLayout(chat_group)
        chat_layout.setContentsMargins(5, 15, 5, 5)

        self._chat_display = QTextEdit()
        self._chat_display.setReadOnly(True)
        self._chat_display.setStyleSheet(ROOM_CHAT_STYLE)
        self._chat_display.setAutoFillBackground(False)
        self._chat_display.viewport().setAutoFillBackground(False)
        self._chat_display.viewport().setAttribute(Qt.WA_TranslucentBackground)
        chat_layout.addWidget(self._chat_display)

        chat_input_row = QHBoxLayout()
        self._chat_input = QLineEdit()
        self._chat_input.setPlaceholderText("输入消息...")
        self._chat_input.setStyleSheet(INPUT_STYLE)
        self._chat_input.returnPressed.connect(self._on_send_chat)
        chat_input_row.addWidget(self._chat_input)
        self._btn_room_send = QPushButton("发送")
        self._btn_room_send.setStyleSheet(RA_BUTTON_STYLE)
        self._btn_room_send.clicked.connect(lambda: self._play_sound(5))
        self._btn_room_send.clicked.connect(self._on_send_chat)
        chat_input_row.addWidget(self._btn_room_send)
        chat_layout.addLayout(chat_input_row)

        # Keep map/filter controls and chat in independent vertical panes so
        # the chat editor can never consume the map list's geometry.
        map_widget = QWidget(page)
        map_widget.setStyleSheet("background: transparent;")
        map_layout = QVBoxLayout(map_widget)
        map_layout.setContentsMargins(0, 0, 0, 0)
        map_layout.setSpacing(0)
        while left_layout.count():
            item = left_layout.takeAt(0)
            if item.widget() is not None:
                stretch = 1 if item.widget() is self._room_map_list else 0
                map_layout.addWidget(item.widget(), stretch=stretch)
            elif item.layout() is not None:
                map_layout.addLayout(item.layout(), stretch=0)
        left_splitter = ResponsiveSections(Qt.Vertical, ['地图', '聊天'], parent=page, defer_layout=True)
        left_splitter.addWidget(map_widget)
        left_splitter.addWidget(chat_group)
        map_ratio = self._room_left_map_ratio()
        left_splitter.setStretchFactor(0, max(1, int(round(map_ratio * 100))))
        left_splitter.setStretchFactor(
            1, max(1, int(round((1 - map_ratio) * 100))))
        left_splitter.setChildrenCollapsible(False)
        left_splitter.setSizes([1, 1])
        self._room_left_splitter = left_splitter
        left_splitter.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        left_layout.addWidget(left_splitter, stretch=1)

        yield

        # ========== 右侧：配置 + 玩家列表 + 地图预览 ==========
        right_widget = QWidget(page)
        right_widget.setStyleSheet("background: transparent;")
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(
            0,
            launcher_config.MULTIPLAYER_ROOM_RIGHT_TOP_MARGIN,
            0,
            max(0, launcher_config.MULTIPLAYER_ROOM_LEFT_TOP_MARGIN
                - launcher_config.MULTIPLAYER_ROOM_RIGHT_TOP_MARGIN),
        )
        right_layout.setSpacing(8)

        # ------ 房间标题栏 ------
        room_header = QHBoxLayout()
        self._room_title_label = QLabel("房间")
        self._room_title_label.setFont(QFont(LAUNCHER_LABEL_FONT, 14, QFont.Bold))
        self._room_title_label.setStyleSheet(f"color: {LAUNCHER_LABEL_COLOR};")
        room_header.addWidget(self._room_title_label)
        room_header.addStretch()
        self._btn_leave_room = QPushButton("离开房间")
        self._btn_leave_room.setStyleSheet(RA_BUTTON_STYLE)
        self._btn_leave_room.clicked.connect(lambda: self._play_sound(5))
        self._btn_leave_room.clicked.connect(self._on_leave_room)
        room_header.addWidget(self._btn_leave_room)
        self._room_title_label.hide()

        # ------ 玩家与AI配置 + 游戏选项（合并为一个GroupBox，与单人游戏布局一致）------
        config_group = QGroupBox()
        config_group.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        config_group.setMinimumSize(0, 0)
        config_group.setFont(QFont(LAUNCHER_LABEL_FONT, 12, QFont.Bold))
        config_group.setStyleSheet(
            ROOM_TRANSPARENT_GROUPBOX_STYLE + "\nQGroupBox { margin-top: 0px; padding-top: 0px; }")
        config_layout = QVBoxLayout(config_group)
        config_layout.setSizeConstraint(QLayout.SetNoConstraint)
        config_layout.setContentsMargins(0, 0, 0, 0)
        config_layout.setSpacing(0)
        config_header_widget = QWidget(page)
        self._room_config_header_widget = config_header_widget
        config_header_widget.setStyleSheet("background: transparent;")
        config_header = QHBoxLayout(config_header_widget)
        config_header.setContentsMargins(0, 0, 0, 0)
        config_title = QLabel("玩家与AI配置")
        self._room_config_title_label = config_title
        config_title.setFont(QFont(LAUNCHER_LABEL_FONT, CONFIG_SECTION_TITLE_FONT_SIZE, QFont.Bold))
        config_title.setStyleSheet(f"color: {LAUNCHER_LABEL_COLOR};")
        config_header.addWidget(config_title)
        config_header.addStretch()
        config_header.addWidget(self._btn_leave_room)
        config_header_widget.setMinimumHeight(self._btn_leave_room.sizeHint().height())
        config_layout.addWidget(config_header_widget)

        # 玩家表格（使用 QGridLayout）
        self._player_grid_container = QWidget(page)
        self._player_grid_container.setStyleSheet("background: transparent;")
        # 外层垂直布局：玩家表格在上、观察者行在下，使观察者行的 label 与玩家表格
        # （国家配置 combo 所在区域）同宽，并与右侧“游戏选项”模块并列（与单人一致）。
        self._player_grid_vbox = QVBoxLayout(self._player_grid_container)
        self._player_grid_vbox.setContentsMargins(0, 0, 0, 0)
        self._player_grid_vbox.setSpacing(0)
        self._player_grid = QGridLayout()
        self._player_grid.setContentsMargins(22, 0, 9, 9)
        self._player_grid.setSpacing(2)
        self._player_grid.setHorizontalSpacing(10)
        self._player_grid_vbox.addLayout(self._player_grid)

        # 表头
        headers = ['玩家', '国家', '颜色', '位置', '小队', '状态', 'CPU', '延迟']
        for col, h in enumerate(headers):
            lbl = QLabel(h)
            lbl.setFont(QFont(LAUNCHER_LABEL_FONT, 10, QFont.Bold))
            lbl.setStyleSheet(f"color: {LAUNCHER_LABEL_COLOR};")
            lbl.setAlignment(Qt.AlignCenter)
            self._player_grid.addWidget(lbl, 0, col)

        self._slot_rows = []  # 统一槽位行，固定8行，每行可为空/真人/AI，初始化后不再重建
        self._slot_assignments = [None] * 8  # 每行的分配：None=空/AI，player_id=真人
        self._current_room_maxplayers = 8  # 当前地图最大人数，默认8
        self._authoritative_map_section = ''
        self._authoritative_map_name = ''
        self._room_map_sync_retries = 0
        self._room_map_sync_warning_shown = False
        # 状态列 label 列表（对勾字符与字号由 config 控制）
        self._room_status_labels = []
        # 延迟列 PingWidget 列表（字号由 config 控制，经 apply_ping_metrics 缩放）
        self._room_ping_widgets = []
        # 一次性创建所有固定行（8行统一槽位），后续只更新值，不重建
        yield from self._iter_player_grid_rows()

        self._ping_timer = QTimer(self)
        self._ping_timer.setInterval(MULTIPLAYER_PING_INTERVAL_MS)
        self._ping_timer.timeout.connect(self._update_all_pings)
        self._cpu_timer = QTimer(self)
        self._cpu_timer.setInterval(MULTIPLAYER_CPU_INTERVAL_MS)
        self._cpu_timer.timeout.connect(self._run_cpu_benchmark)
        self._ping_result_signal.connect(self._on_ping_result)
        self._cpu_result_signal.connect(self._on_cpu_score)

        # 设置每列的伸缩比例（与单人游戏一致，多出状态列）
        # 前 5 个 combo 列（玩家/国家/颜色/位置/小队）的宽度比例由 config 控制。
        # 列索引: 0=玩家,1=国家,2=颜色,3=位置,4=小队,5=状态,6=CPU,7=延迟
        try:
            stretches = (list(launcher_config.MULTIPLAYER_ROOM_COMBO_LIST_WIDTH_FACTOR)
                         + [0, 0, 0])
            for i, s in enumerate(stretches):
                self._player_grid.setColumnStretch(i, s)
            self._player_grid.setColumnMinimumWidth(5, 30)
            self._player_grid.setColumnMinimumWidth(6, 44)
            self._player_grid.setColumnMinimumWidth(7, 56)
        except Exception:
            pass

        # 右侧复选框列（与单人游戏一致）
        checks_widget = QWidget(page)
        checks_widget.setStyleSheet("background: transparent;")
        checks_layout = QVBoxLayout(checks_widget)
        checks_layout.setContentsMargins(6, 0, 6, 4)
        checks_layout.setSpacing(4)

        self._option_checks = {}
        check_options = ['快速游戏', '基地重新部署', '升级工具箱', '超级武器', '于盟友基地建设', '自动维修建筑', '多位工程师', '观察者']
        check_defaults = [True, True, False, False, True, True, False, False]
        for name, default in zip(check_options, check_defaults):
            cb = QCheckBox(name)
            cb.setChecked(default)
            cb.setStyleSheet(self._checkbox_style)
            cb.setFont(QFont(LAUNCHER_LABEL_FONT,
                             launcher_config.MULTIPLAYER_ROOM_OPTION_CHECK_FONT_SIZE))
            cb.stateChanged.connect(lambda _: self._play_sound(3))
            self._option_checks[name] = cb
            if name == '观察者':
                cb.toggled.connect(self._on_my_config_changed)
            checks_layout.addWidget(cb)
        checks_layout.addStretch()

        # 上半部分：左侧玩家表格 + 右侧复选框（水平并排，与单人一致）
        horiz_widget = QWidget(page)
        horiz_widget.setStyleSheet("background: transparent;")
        horiz_layout = QHBoxLayout(horiz_widget)
        horiz_layout.setContentsMargins(0, 0, 0, 0)
        horiz_layout.setSpacing(8)
        self._room_player_sections = ResponsiveSections(Qt.Horizontal, ['玩家', '游戏选项'], parent=page, defer_layout=True)
        yield
        self._room_player_sections.addWidget(self._player_grid_container)
        self._room_player_sections.addWidget(checks_widget)
        self._room_player_sections.setStretchFactor(0, 3)
        self._room_player_sections.setStretchFactor(1, 1)
        horiz_layout.addWidget(self._room_player_sections)
        self._player_area_widget = horiz_widget
        self._player_area_layout = horiz_layout
        self._room_checks_widget = checks_widget
        self._sync_player_area_height()
        yield
        config_layout.addWidget(horiz_widget)

        # Keep a visible separation between the country/player table and the
        # observer row while leaving the header spacing unchanged.
        observer_row = QWidget(page)
        self._room_observer_row = observer_row
        observer_row.setStyleSheet("background: transparent;")
        observer_layout = QHBoxLayout(observer_row)
        self._room_observer_layout = observer_layout
        # 右边界内缩间距由 config 控制（随 UI 缩放）；构造期 metrics 尚未下发时
        # 保持 0，运行期由 relayout_for_size 统一按 config 刷新。
        _init_right_pad = 0
        if getattr(self, '_theme_metrics', None) is not None:
            _init_right_pad = self._theme_metrics.scaled_spacing(
                launcher_config.MULTIPLAYER_ROOM_OBSERVER_RIGHT_PADDING)
        observer_layout.setContentsMargins(0, 0, _init_right_pad, 0)
        observer_layout.setSpacing(8)
        observer_title = QLabel('观察者:')
        observer_title.setStyleSheet(f'color: {LAUNCHER_LABEL_COLOR};')
        observer_title.setFont(QFont(LAUNCHER_LABEL_FONT, 11))
        self._observer_names_label = QWidget(page)
        self._observer_names_label.setObjectName('observerStatusContainer')
        self._observer_names_label.setStyleSheet(
            'QWidget#observerStatusContainer { border: 2px solid #FFFFFF; border-radius: 4px; }')
        self._observer_names_label.setMinimumHeight(COMBO_HEIGHT - 7)
        self._observer_names_layout = QHBoxLayout(self._observer_names_label)
        self._observer_names_layout.setContentsMargins(6, 2, 6, 2)
        self._observer_names_layout.setSpacing(12)
        self._observer_names_layout.addStretch()
        observer_layout.addWidget(observer_title)
        observer_layout.addWidget(self._observer_names_label, stretch=1)
        # 观察者行放入玩家表格容器（表格下方）：label 与玩家表格（国家配置 combo
        # 所在区域）同宽，并与右侧“游戏选项”模块并列；其下再加 10px 分隔 slider 区。
        observer_gap = (self._theme_metrics.scaled_spacing(
            launcher_config.MULTIPLAYER_ROOM_OBSERVER_VERTICAL_SPACING)
            if getattr(self, '_theme_metrics', None) is not None
            else launcher_config.MULTIPLAYER_ROOM_OBSERVER_VERTICAL_SPACING)
        self._player_grid_vbox.addSpacing(observer_gap)
        self._player_grid_vbox.addWidget(observer_row)
        config_layout.addSpacing(10)

        # 下半部分：三个 slider 同一行（与单人游戏一致）
        sliders_row = QWidget(page)
        self._room_sliders_widget = sliders_row
        sliders_row.setStyleSheet("background: transparent;")
        sliders_row_layout = QHBoxLayout(sliders_row)
        _slider_right_pad = (self._theme_metrics.scaled_spacing(
            launcher_config.MULTIPLAYER_ROOM_SLIDERS_RIGHT_PADDING)
            if getattr(self, '_theme_metrics', None) is not None
            else launcher_config.MULTIPLAYER_ROOM_SLIDERS_RIGHT_PADDING)
        sliders_row_layout.setContentsMargins(0, 0, _slider_right_pad, 0)
        sliders_row_layout.setSpacing(12)
        self._room_sliders_layout = sliders_row_layout

        def _make_mp_slider_item(label_text, min_v, max_v, init_v, value_formatter=None):
            lbl = QLabel(label_text)
            lbl.setStyleSheet(f'color: {LAUNCHER_LABEL_COLOR};')
            lbl.setFont(QFont(LAUNCHER_LABEL_FONT, 11))

            slider_box = QWidget(page)
            slider_box.setStyleSheet(SLIDER_BOX_STYLE)
            slider_box_layout = QHBoxLayout(slider_box)
            slider_box_layout.setContentsMargins(6, 0, 6, 0)
            slider_box_layout.setSpacing(0)

            slider = ClickableSlider(Qt.Horizontal)
            slider.setStyleSheet(self._slider_style)
            slider.setRange(min_v, max_v)
            slider.setSingleStep(1)
            slider.setTracking(True)
            slider.setValue(init_v)
            slider_box_layout.addWidget(slider)

            val_lbl = StretchBackgroundLabel(self._track_value_background_path)
            val_lbl.setStyleSheet(self._track_value_style)
            val_lbl.setFont(QFont('SimSun', 11))
            val_lbl.setFixedWidth(60)
            if value_formatter:
                val_lbl.setText(value_formatter(init_v))
            else:
                val_lbl.setText(str(init_v))

            def _on_change(v, vf=value_formatter, vl=val_lbl):
                if vf:
                    vl.setText(vf(v))
                else:
                    vl.setText(str(v))
            slider.valueChanged.connect(_on_change)
            slider.clicked.connect(lambda: self._play_sound(4))

            item = QWidget(page)
            item_layout = QHBoxLayout(item)
            item_layout.setContentsMargins(0, 0, 0, 0)
            item_layout.setSpacing(0)
            item_layout.addWidget(lbl)
            item_layout.addSpacing(8)
            item_layout.addWidget(slider_box, stretch=1)
            item_layout.addWidget(val_lbl)
            return item, slider, val_lbl, lbl

        speed_item, self._speed_slider, self._speed_label, self._speed_title_lbl = _make_mp_slider_item(
            '游戏速度:', 1, 6, 5)
        speed_item.layout().setContentsMargins(10, 0, 0, 0)
        funds_item, self._funds_slider, self._funds_label, self._funds_title_lbl = _make_mp_slider_item(
            '资金:', 0, 8, 8, lambda v: str(10000 + v * 5000))
        troops_item, self._troops_slider, self._troops_label, self._troops_title_lbl = _make_mp_slider_item(
            '部队数:', 0, 20, 20)

        # slider 松手时广播设置（房主专用，在 _on_options_changed 内部判断）
        self._speed_slider.sliderReleased.connect(self._on_options_changed)
        self._funds_slider.sliderReleased.connect(self._on_options_changed)
        self._troops_slider.sliderReleased.connect(self._on_options_changed)

        sliders_row_layout.addWidget(speed_item, stretch=2)
        sliders_row_layout.addWidget(funds_item, stretch=2)
        sliders_row_layout.addWidget(troops_item, stretch=2)

        config_layout.addWidget(sliders_row)

        yield

        # ------ 地图预览（独占右下角）------
        preview_group = QGroupBox("地图预览")
        preview_group.setFont(QFont(LAUNCHER_LABEL_FONT, 12, QFont.Bold))
        preview_group.setStyleSheet(ROOM_TRANSPARENT_GROUPBOX_STYLE)
        preview_layout = QVBoxLayout(preview_group)
        preview_layout.setContentsMargins(5, 5, 5, 5)

        # 用 QWidget 容器叠加 hint label 在地图左上角（不占额外行高）
        room_preview_container = QWidget(page)
        room_preview_container.setStyleSheet("background: transparent;")
        room_preview_container_layout = QVBoxLayout(room_preview_container)
        room_preview_container_layout.setContentsMargins(0, 0, 0, 0)

        self._room_map_preview_label = MapPreviewWidget(room_preview_container)
        self._room_map_preview_label.setAlignment(Qt.AlignCenter)
        self._room_map_preview_label.setMinimumSize(0, 0)
        self._room_map_preview_label.setSizePolicy(QSizePolicy.Ignored,
                                                   QSizePolicy.Ignored)
        self._room_map_preview_label.setStyleSheet(ROOM_MAP_PREVIEW_STYLE)
        self._room_map_preview_label.setText("选择地图后显示预览")
        self._room_map_preview_label.setCursor(Qt.ArrowCursor)
        self._room_map_preview_label.mousePressEvent = self._on_room_preview_mouse_press
        room_preview_container_layout.addWidget(self._room_map_preview_label)

        # 常驻左上角提示（叠加在地图上，不占行高）
        self._room_preview_hint_label = QLabel("右键点击查看细节图", self._room_map_preview_label)
        self._room_preview_hint_label.setStyleSheet(
            "color: #aaaaaa; font-size: 8pt; background: transparent; padding: 2px 4px;")
        self._room_preview_hint_label.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._room_preview_hint_label.setWordWrap(True)
        self._room_preview_hint_label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        # A one-time adjustSize becomes stale after font/DPI/theme changes.
        # Keep the overlay in a layout so Qt recomputes its text height and
        # wraps to the preview width without reserving another preview row.
        hint_layout = QVBoxLayout(self._room_map_preview_label)
        hint_layout.setContentsMargins(4, 4, 4, 4)
        hint_layout.setSpacing(0)
        hint_layout.addWidget(self._room_preview_hint_label)
        hint_layout.addStretch(1)
        self._room_preview_hint_label.raise_()

        preview_layout.addWidget(room_preview_container)

        config_scroll = config_group
        config_scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._room_config_scroll = config_scroll

        right_splitter = ResponsiveSections(Qt.Vertical, ['房间配置', '地图预览'], parent=page, defer_layout=True)
        yield
        right_splitter.addWidget(config_scroll)
        right_splitter.addWidget(preview_group)
        right_splitter.setStretchFactor(0, 1)
        right_splitter.setStretchFactor(1, 1)
        right_splitter.setChildrenCollapsible(False)
        right_splitter.setSizes([1, 1])
        self._room_right_splitter = right_splitter
        right_splitter.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        right_layout.addWidget(right_splitter, stretch=1)

        yield

        # ------ 底部按钮栏 ------
        bottom_row = QHBoxLayout()
        self._room_settings_btn = QPushButton("⚙ 设置")
        self._room_settings_btn.setFont(QFont("SimSun", 11))
        self._room_settings_btn.setFixedSize(
            launcher_config.SINGLEPLAYER_ACTION_BUTTON_WIDTH,
            launcher_config.SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN)
        self._room_settings_btn.setStyleSheet(
            "QPushButton { background: rgba(80,20,20,0.85); color: #FFD400;"
            "border: 1px solid #800000; padding: 4px 16px; }"
            "QPushButton:hover { background: rgba(120,30,30,0.90); }")
        self._room_settings_btn.clicked.connect(self._open_room_random_settings)
        bottom_row.addWidget(self._room_settings_btn)
        self._room_map_random_cb = QCheckBox('随机地图')
        self._room_map_random_cb.setFont(QFont('SimSun', 11, QFont.Bold))
        self._room_map_random_cb.setStyleSheet(
            'QCheckBox { color: #FFD400; }'
            'QCheckBox::indicator { width: 16px; height: 16px; }')
        self._room_map_random_cb.setToolTip('开始游戏时按随机设置抽取地图')
        self._room_map_random_cb.toggled.connect(self._on_room_random_map_toggled)
        bottom_row.addWidget(self._room_map_random_cb)
        bottom_row.addStretch()

        self._room_speaker_hint_label = QLabel()
        self._room_speaker_hint_label.setStyleSheet(
            'QLabel { color: #d8c27a; background: transparent; padding: 0 4px; }')
        self._room_speaker_hint_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self._update_room_shortcut_hints()
        bottom_row.addWidget(self._room_speaker_hint_label)

        # 麦克风按钮
        self._btn_mic = QPushButton()
        self._btn_mic.setFixedSize(launcher_config.MULTIPLAYER_ROOM_MIC_BUTTON_SIZE,
                                   launcher_config.MULTIPLAYER_ROOM_MIC_BUTTON_SIZE)
        self._btn_mic.setToolTip("点击开麦 / 关麦")
        self._btn_mic.clicked.connect(self._on_toggle_mic)
        self._update_mic_button_icon(muted=True)
        if not self._audio_allow:
            self._btn_mic.setEnabled(False)
            self._btn_mic.setToolTip("语音功能已被管理员禁用")
        bottom_row.addWidget(self._btn_mic)
        bottom_row.addSpacing(10)

        # 喇叭按钮：独立控制是否播放其他玩家的语音
        self._btn_speaker = QPushButton()
        self._btn_speaker.setFixedSize(launcher_config.MULTIPLAYER_ROOM_MIC_BUTTON_SIZE,
                                       launcher_config.MULTIPLAYER_ROOM_MIC_BUTTON_SIZE)
        self._btn_speaker.setToolTip("左键开关听筒，右键调整各玩家音量")
        self._btn_speaker.setContextMenuPolicy(Qt.CustomContextMenu)
        self._btn_speaker.customContextMenuRequested.connect(self._show_voice_volumes)
        self._voice_volumes = {}
        self._btn_speaker.clicked.connect(self._on_toggle_speaker)
        self._update_speaker_button_icon(muted=self._voice_speaker_muted)
        if not self._audio_allow:
            self._btn_speaker.setEnabled(False)
            self._btn_speaker.setToolTip("语音功能已被管理员禁用")
        bottom_row.addWidget(self._btn_speaker)
        bottom_row.addSpacing(10)

        self._btn_ready = QPushButton("准备")
        self._set_ready_button_style(False)
        self._btn_ready.clicked.connect(lambda: self._play_sound(5))
        self._btn_ready.clicked.connect(self._on_toggle_ready)
        bottom_row.addWidget(self._btn_ready)

        self._btn_load_game = QPushButton("联机读档")
        self._btn_load_game.setStyleSheet(RA_BUTTON_STYLE)
        self._btn_load_game.setToolTip("读取各自 Saved Games 目录中的同名联机存档")
        self._btn_load_game.clicked.connect(self._choose_multiplayer_save)
        bottom_row.addWidget(self._btn_load_game)

        self._btn_start_game = QPushButton("开始游戏")
        self._btn_start_game.setStyleSheet(START_BUTTON_STYLE)
        self._btn_start_game.setEnabled(False)
        self._btn_start_game.clicked.connect(lambda: self._play_sound(5))
        self._btn_start_game.clicked.connect(self._on_start_game)
        bottom_row.addWidget(self._btn_start_game)

        self._room_record_re_cb = QCheckBox('记录RE信息（可能拖慢游戏速度）')
        self._room_record_re_cb.setObjectName('room_record_re_checkbox')
        self._room_record_re_cb.setFont(QFont('SimSun', 10))
        self._room_record_re_cb.setStyleSheet(
            'QCheckBox { color: #d8c27a; spacing: 5px; }'
            'QCheckBox::indicator { width: 16px; height: 16px; }')
        self._room_record_re_cb.setChecked(False)
        self._room_record_re_cb.setToolTip(
            '勾选后在游戏进程中启用 Fuck_RE 帧采集，常规状态每 4 帧采集一次')
        bottom_row.addWidget(self._room_record_re_cb)

        right_layout.addLayout(bottom_row)

        yield

        # 使用 QSplitter 分割左右
        splitter = ResponsiveSections(Qt.Horizontal, ['地图与聊天', '玩家与设置'], parent=page, defer_layout=True)
        splitter.setStyleSheet("QSplitter::handle { background-color: #440000; width: 2px; }")
        splitter._selected = 1
        splitter.addWidget(left_widget)
        yield
        splitter.addWidget(right_widget)
        splitter.setStretchFactor(0, max(1, int(round(self._room_left_width_ratio() * 100))))
        splitter.setStretchFactor(
            1, max(1, int(round((1 - self._room_left_width_ratio()) * 100))))
        self._room_splitter = splitter
        left_widget.setMinimumWidth(0)
        main_layout.addWidget(splitter)

        yield
        for sections in page.findChildren(ResponsiveSections):
            sections.finish_construction()
            yield
        return page

    # ============================================================
    # 大厅逻辑
    # ============================================================

    def _get_lobby_avatar_data(self):
        """Encode the local profile as a small one-time lobby payload."""
        try:
            parent = self.parentWidget()
            config = getattr(parent, 'user_config', None)
            encoded = config.get('avatar_jpeg', '') if config else ''
            if encoded:
                import base64
                source = QImage.fromData(base64.b64decode(encoded))
                if not source.isNull():
                    image = source.scaled(64, 64, Qt.KeepAspectRatioByExpanding,
                                          Qt.SmoothTransformation)
                    x = (image.width() - 64) // 2
                    y = (image.height() - 64) // 2
                    image = image.copy(x, y, 64, 64).convertToFormat(QImage.Format_RGB32)
                    buffer = QtCore.QBuffer()
                    buffer.open(QtCore.QIODevice.WriteOnly)
                    image.save(buffer, 'JPEG', 68)
                    payload = bytes(buffer.data())
                    buffer.close()
                    return payload if len(payload) <= 4 * 1024 else b''
        except Exception:
            logging.debug('[MultiPlayerWindow] local lobby avatar encode failed', exc_info=True)
        return b''

    def _on_lobby_avatar_received(self, player_name, image_data):
        """Keep remote avatars in memory only while lobby discovery is active."""
        if not player_name or player_name == self.player_name:
            return
        image = QImage.fromData(image_data)
        if image_data and (image.isNull() or image.width() > 512 or image.height() > 512):
            return
        if self._lobby_remote_avatars.get(str(player_name), b'') == image_data:
            return
        if image_data:
            self._lobby_remote_avatars[str(player_name)] = bytes(image_data)
        else:
            self._lobby_remote_avatars.pop(str(player_name), None)
        self._lobby_avatar_cache.clear()
        logging.info('[MultiPlayerWindow] received lobby avatar: %s (%d bytes)',
                     player_name, len(image_data))
        room_list = getattr(self, '_room_list_widget', None)
        if room_list is not None:
            for index in range(room_list.count()):
                item = room_list.item(index)
                if item.data(Qt.UserRole + 4) == str(player_name):
                    item.setIcon(self._lobby_avatar_icon(str(player_name)))
            room_list.viewport().update()
        room_item = room_list.currentItem() if room_list else None
        player_list = getattr(self, '_lobby_player_list', None)
        if player_list is not None:
            player_list.clear()
        selected = room_item.data(Qt.UserRole) if room_item is not None else None
        self._refresh_lobby_player_list(None if selected == LOBBY_ROOM_ITEM_ID else selected)
        if getattr(self, '_is_in_room', False):
            self._refresh_player_grid()

    def _start_room_discovery(self):
        """启动大厅发现（UDP 双通道）

        - GameLobbyDiscovery: UDP 19852 玩家发现
          （捕获 lan_packets offset-24 方式，被动接收 + 主动发送 PLAYER_HERE）
        - RoomDiscovery: UDP 19850 房间发现
          （被动监听其他玩家的 RoomBroadcaster JSON 广播）
        """
        # 玩家发现（UDP 19852）
        if self._game_lobby_discovery is not None or getattr(self, '_room_discovery', None) is not None:
            return
        broadcast_addr = self._get_broadcast_addr()
        logging.info(f'[MultiPlayerWindow] 启动大厅玩家发现: UDP19852, '
                     f'my_name={self.player_name}, my_ip={self._my_n2n_ip}, '
                     f'broadcast={broadcast_addr}')
        if not self._my_n2n_ip:
            logging.warning('[MultiPlayerWindow] 未连接虚拟网络，跳过大厅发现服务启动')
            return
        self._game_lobby_discovery = GameLobbyDiscovery(
            my_name=self.player_name,
            my_ip=self._my_n2n_ip,
            broadcast_addr=broadcast_addr,
            parent=self,
            avatar_data=self._get_lobby_avatar_data(),
        )
        self._game_lobby_discovery.lobby_players_updated.connect(self._on_lobby_players_updated)
        self._game_lobby_discovery.lobby_chat_received.connect(self._on_lobby_chat_received)
        self._game_lobby_discovery.lobby_avatar_received.connect(self._on_lobby_avatar_received)
        self._game_lobby_discovery.start()

        # 房间发现（UDP 19850）
        logging.info('[MultiPlayerWindow] 启动房间发现: UDP19850')
        self._room_discovery = RoomDiscovery(parent=self)
        self._room_discovery.rooms_updated.connect(self._on_rooms_updated)
        self._room_discovery.start()

        logging.info('[MultiPlayerWindow] 大厅发现已启动 (玩家:UDP19852 + 房间:UDP19850)')

    @staticmethod
    def _display_room_version(version):
        version = str(version or '').strip()
        if version.lower().endswith('_test'):
            version = version[:-5]
        return version

    def _on_rooms_updated(self, rooms_dict):
        """更新房间列表显示

        接收 RoomDiscovery 的房间数据，格式为：
        {host_ip: {'room_name', 'host_name', 'map_name', 'current_players',
                    'max_players', 'host_ip', 'host_port', 'game_status', ...}}
        """
        state = (bool(self._lobby_connected), len(rooms_dict or {}))
        if state != getattr(self, '_last_room_list_log_state', None):
            logging.info('[MultiPlayerWindow] 房间列表状态变化: connected=%s count=%d', *state)
            self._last_room_list_log_state = state
        if not self._lobby_connected:
            self._available_rooms.clear()
            self._room_list_widget.clear()
            self._lobby_player_list.clear()
            self._btn_join_room.setEnabled(False)
            return
        self._available_rooms = rooms_dict
        # logging.info(f'[MultiPlayerWindow] 房间列表更新: 发现 {len(rooms_dict)} 个房间')

        # Room discovery emits unchanged beacons too. Keep the existing Qt
        # items when every user-visible field remains identical.
        room_rows = []
        for host_ip, info in rooms_dict.items():
            room_name = info.get('room_name', '未命名')
            occupied = info.get('current_players', 1) + info.get('ai_count', 0)
            is_full = occupied >= info.get('max_players', 8)
            is_gaming = info.get('game_status', 'waiting') == 'gaming'
            status = 'gaming' if is_gaming else ('full' if is_full else 'waiting')
            foreground = '#666666' if is_gaming else ('#888888' if is_full else '#FFD400')
            status_text = '进行中' if is_gaming else '空闲'
            version = str(info.get('game_version', '') or '').strip()
            if version.lower().endswith('_test'):
                version = version[:-5]
            room_rows.append((host_ip, f'{room_name}  {status_text}', version,
                              is_full or is_gaming, status, foreground))
        room_list = self._room_list_widget
        unchanged = room_list.count() == len(room_rows) + 1
        if unchanged:
            lobby_item = room_list.item(0)
            unchanged = (lobby_item.text() == '大厅'
                         and lobby_item.data(Qt.UserRole) == LOBBY_ROOM_ITEM_ID
                         and lobby_item.foreground().color().name() == '#ffd400')
        if unchanged:
            for index, (host_ip, text, version, not_joinable, status, foreground) in enumerate(room_rows, 1):
                item = room_list.item(index)
                if (item.data(Qt.UserRole) != host_ip
                        or item.text() != text
                        or item.data(Qt.UserRole + 1) != not_joinable
                        or item.data(Qt.UserRole + 2) != status
                        or item.data(Qt.UserRole + 3) != version
                        or item.foreground().color().name() != foreground.lower()):
                    unchanged = False
                    break
        expected_status = ('正在搜索... 当前发现 0 个房间' if not room_rows
                           else f'发现 {len(room_rows)} 个房间')
        if unchanged and self._lobby_status.text() == expected_status:
            return

        # ---- 刷新前记住当前选中的 host_ip，刷新后恢复选中，避免选中状态丢失 ----
        prev_selected_ip = LOBBY_ROOM_ITEM_ID
        cur_row = self._room_list_widget.currentRow()
        if cur_row >= 0:
            cur_item = self._room_list_widget.item(cur_row)
            if cur_item:
                prev_selected_ip = cur_item.data(Qt.UserRole)

        # blockSignals 避免 clear()/setCurrentRow() 触发 currentRowChanged → 音效/按钮抖动
        self._room_list_widget.blockSignals(True)
        self._room_list_widget.clear()
        lobby_item = QListWidgetItem("大厅")
        lobby_item.setData(Qt.UserRole, LOBBY_ROOM_ITEM_ID)
        lobby_item.setForeground(QColor('#FFD400'))
        self._room_list_widget.addItem(lobby_item)
        if not rooms_dict:
            self._lobby_status.setText(f"正在搜索... 当前发现 0 个房间")
        else:
            for host_ip, info in rooms_dict.items():
                host_name = info.get('host_name', '未知')
                room_name = info.get('room_name', '未命名')
                cur = info.get('current_players', 1)
                max_p = info.get('max_players', 8)
                ai_cnt = info.get('ai_count', 0)
                game_status = info.get('game_status', 'waiting')

                # 判断是否满员
                occupied = cur + ai_cnt
                is_full = occupied >= max_p
                # 游戏中的房间不可进入
                is_gaming = (game_status == 'gaming')
                # 不可进入 = 满员 或 游戏中
                not_joinable = is_full or is_gaming

                status_text = "进行中" if is_gaming else "空闲"
                text = f"{room_name}  {status_text}"
                item = QListWidgetItem(text)
                item.setData(Qt.UserRole, host_ip)
                item.setData(Qt.UserRole + 4, host_name)
                item.setIcon(self._lobby_avatar_icon(host_name))
                item.setData(Qt.UserRole + 3,
                             self._display_room_version(info.get('game_version', ''))
                             if hasattr(self, '_display_room_version') else
                             str(info.get('game_version', '') or '').removesuffix('_test'))
                item.setData(Qt.UserRole + 1, not_joinable)
                item.setData(Qt.UserRole + 2,
                             'gaming' if is_gaming else ('full' if is_full else 'waiting'))

                if is_gaming:
                    # 游戏中：灰色，允许选中以显示无法加入的原因
                    item.setForeground(QColor('#666666'))
                elif is_full:
                    # 满员：暗色，允许选中以显示无法加入的原因
                    item.setForeground(QColor('#888888'))
                else:
                    # 等待中：正常金色
                    item.setForeground(QColor('#FFD400'))

                self._room_list_widget.addItem(item)
            self._lobby_status.setText(f"发现 {len(rooms_dict)} 个房间")

        # 尝试恢复之前选中的行
        restored_row = 0
        for i in range(self._room_list_widget.count()):
            it = self._room_list_widget.item(i)
            if it and it.data(Qt.UserRole) == prev_selected_ip:
                restored_row = i
                break
        self._room_list_widget.setCurrentRow(restored_row)

        self._room_list_widget.blockSignals(False)
        self._on_lobby_room_selected(restored_row)

    def sync_local_profile(self):
        parent = self.parentWidget()
        config = getattr(parent, 'user_config', None)
        if config is None:
            return
        name = (config.get('display_name', '') or '').strip() or self.player_name
        old_default = f"{self.display_name or self.player_name}的房间"
        room_input = getattr(self, '_room_name_input', None)
        if room_input is not None and (not room_input.text().strip()
                                       or room_input.text() == old_default):
            room_input.setText(f"{name}的房间")
        self.player_name = name
        self.display_name = name
        self._lobby_avatar_cache.clear()
        player_list = getattr(self, '_lobby_player_list', None)
        if player_list is not None:
            player_list.clear()
        discovery = getattr(self, '_game_lobby_discovery', None)
        if discovery is not None:
            discovery.update_profile(name, self._get_lobby_avatar_data())
        if getattr(self, '_is_in_room', False):
            if self._my_player_id in self._room_players:
                self._room_players[self._my_player_id]['name'] = name
            if self._is_host:
                self._broadcast_player_list()
                self._update_broadcaster_info()
            elif self._room_client:
                self._room_client._send({'type': 'profile_update', 'name': name})
            self._refresh_player_grid()
        self._refresh_lobby_player_list(None)

    def _on_refresh_rooms(self):
        """Refresh rooms and request current peer profiles without reconnecting."""
        self.sync_local_profile()
        discovery = getattr(self, '_game_lobby_discovery', None)
        if discovery is not None:
            discovery.refresh_profiles()
        self._lobby_status.setText("正在刷新...")
        if hasattr(self, '_available_rooms'):
            self._on_rooms_updated(self._available_rooms)

    @slow_stage('launcher.room_create')
    def _on_create_room(self):
        """创建房间"""
        if getattr(self, '_room_create_validation_active', False):
            return
        if self._is_in_room:
            if self._is_host:
                _msg_information(self, "提示", "您已经创建了房间，请先返回当前房间。")
            else:
                _msg_information(self, "提示", "您当前已在房间中，不能创建新房间。")
            return
        if self._room_page is None:
            if not self._room_name_input.text().strip():
                _msg_warning(self, '提示', '请输入房间名称')
                return
            self.prepare_room_page(lambda: self._resume_room_action(self._on_create_room))
            return
        parent = self.parent()
        selected_adapter = getattr(parent, '_edge_adapter_name', None) if parent else None
        if selected_adapter:
            self._room_create_validation_active = True
            try:
                adapter_valid, adapter_ip = _run_operation_responsively(
                    _validate_selected_adapter, selected_adapter, self._my_n2n_ip)
            finally:
                self._room_create_validation_active = False
            if not adapter_valid:
                logging.error(
                    '[MultiPlayerWindow] 拒绝创建房间：虚拟IP未绑定到所选网卡 '
                    'adapter=%s adapter_ip=%s n2n_ip=%s',
                    selected_adapter, adapter_ip, self._my_n2n_ip,
                )
                _msg_warning(
                    self, '创建房间失败',
                    '当前虚拟网络 IP 未正确配置到启动器所选网卡。\n\n'
                    '请断开后重新连接服务器，再创建房间。'
                )
                return
        room_name = self._room_name_input.text().strip()
        if not room_name:
            _msg_warning(self, "提示", "请输入房间名称")
            return
        self._ensure_room_page()
        room_password = self._room_password_input.text()
        self._room_password = room_password
        create_button = getattr(self, '_btn_create_room', None)
        if create_button is not None:
            create_button.setEnabled(False)
            create_button.setText('正在创建...')
        if hasattr(self, '_lobby_status'):
            self._lobby_status.setText('正在创建房间，请稍候...')

        self._begin_cpu_benchmark_session()
        self._is_host = True
        self._is_in_room = True
        self._my_player_id = 'host_' + uuid.uuid4().hex
        self._current_room_maxplayers = 8  # 创建房间时默认8，地图选择后更新
        self._ai_slot_configs = []  # 初始化AI槽位配置（兼容旧广播格式）
        self._my_ready = True  # 房主默认准备
        self._preferred_identity_applied = False
        self._preferred_identity = self._load_last_multiplayer_identity()

        logging.info(f'[MultiPlayerWindow] 创建房间: name={room_name}, '
                     f'player_id={self._my_player_id}, n2n_ip={self._my_n2n_ip}')

        # 初始化房间玩家列表（房主自己）
        self._room_players = {
            self._my_player_id: {
                'name': self.player_name,
                'ip': self._my_n2n_ip or '127.0.0.1',
            'ready': True,
            'cpu_score': self._cpu_score,
                'config': {'country': '随机', 'color': '随机', 'team': 'A', 'position': '随机'},
            }
        }
        # 初始化槽位分配：房主占据第0行
        self._slot_assignments = [None] * 8
        self._slot_assignments[0] = self._my_player_id

        # 启动 TCP 服务端（绑定到本实例的 n2n 虚拟 IP，同机多实例不冲突）
        # 注意：必须绑定虚拟IP而非 0.0.0.0，否则同机双开时两个实例会绑定同一端口冲突
        self._room_server = RoomServer(
            host_ip=(self._my_n2n_ip or '127.0.0.1'),
            max_players=getattr(self, '_current_room_maxplayers', 8),
            password=room_password,
            game_version=self._local_game_version(),
            parent=self,
            evidence_root=os.path.join(self.realpath, 'doc', 're-captures', 'received'),
        )
        self._room_server.player_joined.connect(self._on_player_joined)
        self._room_server.player_left.connect(self._on_player_left)
        self._room_server.player_config_updated.connect(self._on_player_config_updated)
        self._room_server.player_ready_changed.connect(self._on_player_ready_changed)
        self._room_server.chat_received.connect(self._on_chat_received)
        self._room_server.re_evidence_ready.connect(self._on_re_evidence_ready)
        self._room_server.re_evidence_received.connect(self._on_re_evidence_received)
        self._room_server.re_evidence_rejected.connect(self._on_re_evidence_rejected)
        self._room_server.game_ready.connect(self._on_client_game_ready)
        self._room_server.game_prepare_failed.connect(self._on_client_game_prepare_failed)
        self._room_server.server_failed.connect(self._on_room_server_failed)
        self._room_server.start()
        logging.info(f'[MultiPlayerWindow] RoomServer 已启动，'
                     f'绑定 {self._my_n2n_ip or "127.0.0.1"}:{TCP_ROOM_PORT}')

        # 获取本机虚拟 IP（用于广播）
        my_ip = self._my_n2n_ip or '127.0.0.1'

        # 启动 UDP 广播（使用子网广播地址，同机双开时确保 n2n 网络可达）
        broadcast_addr = self._get_broadcast_addr()
        room_info = {
            'room_id': f'{my_ip}-{time.time_ns()}-{uuid.uuid4().hex[:8]}',
            'room_name': room_name,
            'host_name': self.player_name,
            'game_version': self._local_game_version(),
            'map_name': '未选择',
            'mode_name': '标准',
            'current_players': 1,
            'max_players': 8,
            'host_ip': my_ip,
            'host_port': TCP_ROOM_PORT,
            'game_status': 'waiting',  # 等待中 / gaming 游戏中
            'password_protected': bool(room_password),
            'players': [{'name': self.player_name, 'ip': my_ip}],
        }
        self._room_broadcaster = RoomBroadcaster(room_info,
                                                  broadcast_addr=broadcast_addr,
                                                  my_ip=self._my_n2n_ip,
                                                  parent=self)
        self._room_broadcaster.start()
        logging.info(f'[MultiPlayerWindow] RoomBroadcaster 已启动，'
                     f'广播房间: {room_name}, host_ip={my_ip}, '
                     f'broadcast={broadcast_addr}')

        # 切换到房间页面
        self._room_title_label.setText(f"房间: {room_name} (房主)")
        self._room_password_input.setReadOnly(True)
        self._btn_ready.setVisible(False)  # 房主不需要准备按钮
        self._btn_load_game.setVisible(True)
        self._btn_start_game.setVisible(True)
        self._room_record_re_cb.setVisible(True)
        self._btn_start_game.setEnabled(False)

        # 房主可以操作所有控件
        self._set_room_controls_readonly(False)

        # 填充地图列表（会触发 _on_room_map_selected，自动更新 _current_room_maxplayers）
        self._populate_room_map_list()
        self._restore_last_room_settings()
        # 初始化玩家行（在 populate 之后，此时 _current_room_maxplayers 已正确设置）
        self._refresh_player_grid()
        self._apply_last_multiplayer_identity()

        # 设置选项变更时通知客户端（先连接信号再切换页面）
        self._connect_settings_signals()

        self._show_room_page()
        self._add_chat_system_msg("您创建了房间，等待其他玩家加入...")

    def _local_game_version(self):
        widget = self
        while widget is not None:
            version = str(getattr(widget, 'current_version', '') or '').strip()
            if version:
                return version
            widget = widget.parentWidget()
        return ''

    def _on_join_room(self, _item=None):
        """加入选中的房间"""
        if getattr(self, '_join_process_check_running', False):
            return
        current_item = self._room_list_widget.currentItem()
        if not current_item:
            _msg_warning(self, "提示", "请先选择一个房间")
            return
        host_ip = current_item.data(Qt.UserRole)
        if host_ip == LOBBY_ROOM_ITEM_ID:
            return
        room_info = self._find_room_by_ip(host_ip)
        if not host_ip:
            _msg_warning(self, "提示", "请选择一个有效房间")
            return
        if self._is_current_room(host_ip):
            self._show_room_page()
            return
        if self._is_in_room:
            _msg_information(self, "提示", "您当前已在其他房间，请先离开当前房间。")
            return
        room_state = current_item.data(Qt.UserRole + 2)
        if room_state == 'gaming':
            _msg_information(self, "提示", "该房间正在进行中，无法加入")
            return
        if room_state == 'full':
            _msg_information(self, "提示", "该房间已满，无法加入")
            return

        local_version = self._local_game_version()
        host_version = str(room_info.get('game_version', '') or '').strip()
        if not local_version or not host_version or local_version != host_version:
            logging.warning('[MP][JOIN_VERSION] local=%r host=%r host_ip=%s',
                            local_version, host_version, host_ip)
            _msg_warning(self, '游戏版本不一致',
                         '无法加入房间。您的版本：%s；房主版本：%s。请切换到相同游戏版本后重试。'
                         % (local_version or '未知', host_version or '未知'))
            return

        from launcher_lib.utils.game_process import prepare_game_processes_for_room_join
        self._join_process_check_running = True
        try:
            _run_operation_responsively(prepare_game_processes_for_room_join, self.realpath)
        except Exception as exc:
            logging.warning('[MP][JOIN_PROCESS] room join blocked: %s', exc)
            _msg_warning(self, '暂时无法加入房间', str(exc))
            return
        finally:
            self._join_process_check_running = False

        if self._room_page is None:
            self.prepare_room_page(lambda: self._resume_room_action(self._on_join_room, host_ip))
            return

        room_password = ''
        if room_info.get('password_protected'):
            password_dialog = QInputDialog(self)
            password_dialog.setWindowTitle('输入房间密码')
            password_dialog.setLabelText('该房间需要密码：')
            password_dialog.setTextEchoMode(QLineEdit.Password)
            password_dialog.setStyleSheet(
                'QInputDialog, QLabel, QLineEdit, QPushButton { color: #000000; }'
                ' QLineEdit { background-color: #ffffff; }'
            )
            ok = password_dialog.exec_() == QInputDialog.Accepted
            room_password = password_dialog.textValue()
            if not ok:
                return

        self._ensure_room_page()
        self._begin_cpu_benchmark_session()
        self._is_host = False
        self._is_in_room = True
        self._my_player_id = f'client_{uuid.uuid4().hex}'
        self._my_ready = False
        self._preferred_identity_applied = False
        self._preferred_identity = self._load_last_multiplayer_identity()
        # 客户端加入时重置槽位状态，等待房主同步
        self._slot_assignments = [None] * 8
        self._ai_slot_configs = []
        self._room_players = {}

        logging.info(f'[MultiPlayerWindow] 加入房间: host_ip={host_ip}, '
                     f'player_id={self._my_player_id}')

        # 连接到房主
        self._room_client = RoomClient(
            host_ip=host_ip,
            host_port=int(room_info.get('host_port', TCP_ROOM_PORT)),
            player_id=self._my_player_id,
            player_name=self.player_name,
            my_ip=self._my_n2n_ip or '',
            room_password=room_password,
            parent=self,
            game_version=local_version,
        )
        self._room_client.cpu_score = self._cpu_score
        self._room_client.connected.connect(self._on_client_connected)
        self._room_client.connection_failed.connect(self._on_client_connection_failed)
        self._room_client.disconnected.connect(self._on_client_disconnected)
        self._room_client.settings_received.connect(self._on_settings_received)
        self._room_client.player_list_updated.connect(self._on_player_list_received)
        self._room_client.game_preparing.connect(self._on_game_starting)
        self._room_client.game_countdown.connect(self._on_game_countdown)
        self._room_client.game_launching.connect(self._on_game_launching)
        self._room_client.game_cancelled.connect(self._on_game_cancelled)
        self._room_client.room_waiting.connect(self._on_room_waiting)
        self._room_client.chat_received.connect(self._on_chat_received)
        self._room_client.kicked.connect(self._on_kicked)
        self._room_client.ready_state_updated.connect(self._on_remote_ready_changed)
        self._room_client.ready_prompt_received.connect(self._on_ready_prompt_received)
        self._room_client.network_warning_received.connect(self._on_network_warning_received)
        self._room_client.re_evidence_requested.connect(self._on_re_evidence_requested)
        self._room_client.re_evidence_upload_finished.connect(
            self._on_re_evidence_upload_finished)
        self._room_client.start()

        # 切换到房间页面
        room_name = room_info.get('room_name', '未知房间')
        self._room_title_label.setText(f"房间: {room_name}")
        self._btn_ready.setEnabled(False)  # Wait for the server to register our player.
        self._btn_ready.setVisible(True)
        self._btn_load_game.setVisible(False)
        self._btn_start_game.setVisible(False)  # 客户端没有开始按钮
        self._room_record_re_cb.setVisible(False)

        # 客户端的地图/选项区域设为只读
        self._set_room_controls_readonly(True)

        self._room_settings = {}
        self._room_map_sync_retries = 0
        self._room_map_sync_warning_shown = False
        self._update_room_map_preview(-1)
        self._show_room_page()
        self._add_chat_system_msg("正在连接到房间...")

    def _on_leave_room(self):
        """离开房间"""
        logging.info('[MultiPlayerWindow] 离开房间')
        self._cleanup_room()
        self._return_to_lobby()

    def _return_to_lobby(self):
        """同步切回内部大厅页和启动器宿主中的大厅页。"""
        # Keep room ownership while viewing the lobby, but prevent creating a
        # second room from the same client.
        if hasattr(self, '_btn_create_room'):
            self._btn_create_room.setEnabled(not self._is_in_room)
        current_item = self._room_list_widget.currentItem()
        if current_item is not None:
            self._update_join_room_button(current_item.data(Qt.UserRole))
        self._stacked.setCurrentIndex(0)
        if callable(self._show_lobby_callback):
            self._show_lobby_callback()

    # ============================================================
    # 房间逻辑 - 房主
    # ============================================================

    def _on_player_joined(self, player_info):
        """新玩家加入房间（房主收到）"""
        pid = player_info['player_id']
        name = player_info['player_name']
        logging.info(f'[MultiPlayerWindow] 玩家加入房间: {name} (id={pid}, ip={player_info["ip"]})')
        self._room_players[pid] = {
            'name': player_info['player_name'],
            'ip': player_info['ip'],
            'ready': False,
            'cpu_score': player_info.get('cpu_score', 0),
            'config': {'country': '随机', 'color': '随机', 'team': 'A', 'position': '随机'},
        }
        # 找第一个真正空的槽位（None 且 slot_combo 为"无"）分配给新玩家
        # 注意：None 同时代表"空行"和"AI行"，必须额外检查 slot_combo 排除 AI 行
        assigned = False
        for i in range(len(self._slot_assignments)):
            if self._slot_assignments[i] is None:
                # 检查该行的 slot_combo 是否为"无"（真正空位），跳过 AI 行
                if i < len(self._slot_rows):
                    slot_text = self._slot_rows[i]['slot_combo'].currentText()
                    if slot_text != '无':
                        continue  # 是 AI 行，跳过
                self._slot_assignments[i] = pid
                assigned = True
                break
        if not assigned:
            logging.warning(f'[MultiPlayerWindow] 无空槽位可分配给玩家 {name}')
        self._refresh_player_grid()
        self._add_chat_system_msg(f"{player_info['player_name']} 加入了房间")
        self._broadcast_player_list()
        self._broadcast_settings()
        self._update_start_button_state()
        self._update_broadcaster_info()
        self._update_voice_targets()

    def _on_player_left(self, player_id):
        """玩家离开房间（房主收到）"""
        info = self._room_players.pop(player_id, None)
        name = info['name'] if info else player_id
        # 清除该玩家的槽位分配
        for i in range(len(self._slot_assignments)):
            if self._slot_assignments[i] == player_id:
                self._slot_assignments[i] = None
                break
        logging.info(f'[MultiPlayerWindow] 玩家离开房间: {name} (id={player_id}, '
                     f'剩余 {len(self._room_players)} 人)')
        self._refresh_player_grid()
        self._add_chat_system_msg(f"{name} 离开了房间")
        self._broadcast_player_list()
        self._update_start_button_state()
        self._update_broadcaster_info()
        self._update_voice_targets()
        if player_id in getattr(self, '_pending_game_players', set()):
            self._restore_waiting_after_start_failure()
            _msg_warning(self, "启动取消", f"{name} 在游戏准备期间离开了房间。")

    def _on_player_config_updated(self, player_id, config):
        """玩家配置更新（房主收到）"""
        if player_id in self._room_players:
            if isinstance(config, dict) and '_profile_name' in config:
                self._room_players[player_id]['name'] = config['_profile_name']
                self._refresh_player_grid()
                self._broadcast_player_list()
                self._update_broadcaster_info()
                return
            if isinstance(config, dict) and 'cpu_score' in config:
                try:
                    self._room_players[player_id]['cpu_score'] = max(0, int(config['cpu_score']))
                except (TypeError, ValueError):
                    return
                self._refresh_cpu_labels()
                self._broadcast_player_list()
                return
            config = self._sanitize_player_config(config)
            if config is None:
                logging.warning('[MultiPlayerWindow] 忽略无效玩家配置: player_id=%s', player_id)
                return
            name = self._room_players[player_id]['name']
            logging.info(f'[MultiPlayerWindow] 玩家配置更新: {name} (id={player_id}) '
                         f'config={config}')
            if self._room_players[player_id].get('config') == config:
                return
            self._room_players[player_id]['config'] = config
            self._update_observer_slot_assignment(
                player_id, config.get('is_spectator', False))
            self._refresh_player_grid()
            # 广播给其他玩家
            self._broadcast_player_list()

    def _sanitize_player_config(self, config):
        country = config.get('country', '随机')
        color = config.get('color', '随机')
        team = config.get('team', '无')
        position = config.get('position', '随机')
        if country not in self.country_list:
            return None
        if color not in {'随机', *color_mapping.keys(), *color_list}:
            return None
        if team not in {'无', '随机', 'A', 'B', 'C', 'D'}:
            return None
        if position != '随机' and position not in {str(value) for value in range(1, 9)}:
            return None
        # A delayed client update may still refer to the previous, larger map.
        if position != '随机' and int(position) > self._current_room_maxplayers:
            position = '随机'
        return {'country': country, 'color': color, 'team': team, 'position': position,
                'is_spectator': bool(config.get('is_spectator', False))}

    def _on_player_ready_changed(self, player_id, ready):
        """玩家准备状态变更（房主收到）"""
        if player_id in self._room_players:
            name = self._room_players[player_id]['name']
            logging.info(f'[MultiPlayerWindow] 玩家准备状态变更: {name} '
                         f'(id={player_id}) ready={ready}')
            self._room_players[player_id]['ready'] = ready
            self._refresh_ready_status(player_id)
            self._update_start_button_state()
            logging.info('[MP][READY][HOST_UI] player_id=%s ready=%s all_ready=%s start_enabled=%s',
                         player_id, ready,
                         all(info.get('ready', False) for pid, info in self._room_players.items()
                             if pid != self._my_player_id),
                         self._btn_start_game.isEnabled())
            # 广播准备状态
            if self._room_server:
                self._room_server.broadcast_to_all({
                    'type': 'ready_broadcast',
                    'player_id': player_id,
                    'ready': ready,
                })
            name = self._room_players[player_id]['name']
            status = "已准备" if ready else "取消准备"
            self._add_chat_system_msg(f"{name} {status}")

    def _update_start_button_state(self):
        """更新开始游戏按钮状态（所有非房主玩家都准备才可点击）"""
        if not self._is_host:
            return
        if self._room_game_status != 'waiting':
            self._btn_start_game.setEnabled(False)
            self._btn_start_game.setToolTip("游戏正在启动或进行中")
            return
        # 允许房主独自启动，方便测试；空房间仍不可启动。
        if not self._room_players:
            self._btn_start_game.setEnabled(False)
            self._btn_start_game.setToolTip("房间内没有玩家")
            return
        # 房主始终可以点击；真正启动前再检查未准备玩家并提醒他们。
        all_ready = all(info['ready'] for pid, info in self._room_players.items()
                        if pid != self._my_player_id)
        self._btn_start_game.setEnabled(True)
        logging.info(f'[MultiPlayerWindow] 开始按钮状态更新: '
                     f'{len(self._room_players)} 人, all_ready={all_ready}')
        if all_ready:
            self._btn_start_game.setToolTip("所有玩家已准备，可以开始游戏")
        else:
            self._btn_start_game.setToolTip("等待所有玩家准备...")

    def _broadcast_player_list(self):
        """广播玩家列表给所有客户端"""
        if not self._room_server:
            return
        players = []
        for pid, info in self._room_players.items():
            # 找到该玩家在 _slot_assignments 中的槽位索引
            slot_index = -1
            for i, assigned_pid in enumerate(self._slot_assignments):
                if assigned_pid == pid:
                    slot_index = i
                    break
            players.append({
                'player_id': pid,
                'name': info['name'],
                'ready': info['ready'],
                'config': info.get('config', {}),
                'slot_index': slot_index,  # 携带槽位索引，客户端按此还原位置
                'ip': info.get('ip', ''),  # spawn.ini 直连和语音目标需要虚拟 IP
                'cpu_score': int(info.get('cpu_score', 0) or 0),
            })
        # player_list is the authoritative room snapshot.  Carry the current
        # slot configuration as well so a client cannot render an older/local
        # AI layout when settings_sync and player_list arrive in either order.
        self._room_server.broadcast_to_all({
            'type': 'player_list',
            'players': players,
            'maxplayers': getattr(self, '_current_room_maxplayers', 8),
            'ai_slots': self._collect_ai_slot_configs(),
        })
        logging.info(
            '[MultiPlayerWindow] 广播玩家列表: %s 人, maxplayers=%s, ai_slots=%s',
            len(players), getattr(self, '_current_room_maxplayers', 8),
            len(self._collect_ai_slot_configs()),
        )

    def _on_options_changed(self):
        """房主修改游戏选项（复选框/slider）时广播设置"""
        if not self._is_host:
            return
        self._broadcast_settings()

    def _broadcast_settings(self):
        """广播游戏设置给所有客户端"""
        if not self._room_server:
            return
        settings = self._collect_room_settings()
        row = self._room_map_list.currentRow()
        if 0 <= row < len(self._filtered_room_maps):
            settings['map_section'] = self._filtered_room_maps[row].get('section', '')
            settings['map_name'] = self._filtered_room_maps[row].get('name', '')
        else:
            settings['map_section'] = getattr(self, '_authoritative_map_section', '')
            settings['map_name'] = getattr(self, '_authoritative_map_name', '')
        self._room_server.broadcast_to_all({'type': 'settings_sync', 'settings': settings})
        logging.info('[MultiPlayerWindow] 广播游戏设置同步')

    def _collect_room_settings(self):
        """收集当前房间的游戏设置"""
        settings = {
            'random_map_enabled': bool(self._room_map_random_cb.isChecked()),
            'mode_id': self._room_mode_combo.currentData(),
            'player_filter': self._room_player_filter.currentData(),
            'map_row': self._room_map_list.currentRow(),
            'options': {},
            'speed': self._speed_slider.value(),
            'funds': self._funds_slider.value(),
            'troops': self._troops_slider.value(),
            'maxplayers': getattr(self, '_current_room_maxplayers', 8),
            'ai_slots': self._collect_ai_slot_configs(),
        }
        for name, cb in self._option_checks.items():
            if name != '观察者':
                settings['options'][name] = cb.isChecked()
        return settings

    def _restore_last_room_settings(self):
        """恢复上次多人对局的房间规则，不恢复玩家或 AI 槽位。"""
        parent = self.parent()
        user_config = getattr(parent, 'user_config', None) if parent else None
        saved = user_config.get('multiplayer_last_room_settings', {}) if user_config else {}
        if not isinstance(saved, dict) or not saved:
            return

        mode_id = saved.get('mode_id')
        if mode_id:
            index = self._room_mode_combo.findData(mode_id)
            if index >= 0:
                self._room_mode_combo.setCurrentIndex(index)
        player_filter = saved.get('player_filter')
        if player_filter:
            index = self._room_player_filter.findData(player_filter)
            if index >= 0:
                self._room_player_filter.setCurrentIndex(index)

        self._populate_room_map_list()
        # 恢复上次房间的随机地图开关；设置页本身只编辑筛选条件，不能
        # 在打开/关闭时隐式改变当前地图。
        if hasattr(self, '_room_map_random_cb') and 'random_map_enabled' in saved:
            self._room_map_random_cb.blockSignals(True)
            self._room_map_random_cb.setChecked(bool(saved.get('random_map_enabled')))
            self._room_map_random_cb.blockSignals(False)
        map_section = saved.get('map_section', '')
        if map_section:
            map_row = next((i for i, entry in enumerate(self._filtered_room_maps)
                            if entry.get('section') == map_section), -1)
        else:
            map_row = saved.get('map_row', -1)
        if isinstance(map_row, int) and 0 <= map_row < self._room_map_list.count():
            self._room_map_list.setCurrentRow(map_row)

        options = saved.get('options', {})
        if isinstance(options, dict):
            for name, checked in options.items():
                checkbox = self._option_checks.get(name)
                if checkbox is not None and name != '观察者':
                    checkbox.setChecked(bool(checked))
        for key, slider_name, label_name in (
                ('speed', '_speed_slider', '_speed_label'),
                ('funds', '_funds_slider', '_funds_label'),
                ('troops', '_troops_slider', '_troops_label')):
            value = saved.get(key)
            slider = getattr(self, slider_name)
            if isinstance(value, int):
                slider.setValue(value)
                if key == 'funds':
                    text = str(10000 + slider.value() * 5000)
                else:
                    text = str(slider.value())
                getattr(self, label_name).setText(text)

    def _save_last_room_settings(self, settings=None):
        """保存会影响下一局的房间设置，刻意排除玩家和 AI 槽位。"""
        parent = self.parent()
        user_config = getattr(parent, 'user_config', None) if parent else None
        if not user_config:
            return
        settings = settings or self._collect_room_settings()
        row = self._room_map_list.currentRow()
        map_section = ''
        if 0 <= row < len(self._filtered_room_maps):
            map_section = self._filtered_room_maps[row].get('section', '')
        saved = {key: settings.get(key) for key in
                 ('mode_id', 'player_filter', 'map_row', 'speed', 'funds', 'troops',
                  'random_map_enabled')}
        saved['map_section'] = map_section
        saved['options'] = dict(settings.get('options', {}))
        saved.pop('ai_slots', None)
        saved.pop('maxplayers', None)
        user_config.set('multiplayer_last_room_settings', saved)
        user_config.save_if_dirty()

    def _update_broadcaster_info(self):
        """更新广播的房间信息"""
        if not self._room_broadcaster:
            return
        map_name = '未选择'
        map_section = ''
        row = self._room_map_list.currentRow()
        if row >= 0 and row < len(self._filtered_room_maps):
            map_name = self._filtered_room_maps[row]['name']
            map_section = self._filtered_room_maps[row].get('section', '')
        # 必须使用 n2n 虚拟 IP，与 RoomServer 绑定的 IP 保持一致
        my_ip = self._my_n2n_ip or '127.0.0.1'
        maxplayers = getattr(self, '_current_room_maxplayers', 8)
        # 统计AI占位数（非'无'的AI槽位）
        ai_count = self._count_active_ai_slots()
        if self._room_server:
            self._room_server.set_ai_count(ai_count)
        # 保留当前游戏状态（不因地图/人数变更而重置）
        _cur_status = getattr(self, '_room_game_status', 'waiting')
        self._room_broadcaster.update_room_info({
            'room_name': self._room_name_input.text().strip(),
            'host_name': self.player_name,
            'game_version': self._local_game_version(),
            'map_name': map_name,
            'map_section': map_section,
            'current_players': len(self._room_players),
            'max_players': maxplayers,
            'ai_count': ai_count,
            'host_ip': my_ip,
            'host_port': TCP_ROOM_PORT,
            'game_status': _cur_status,
            'password_protected': bool(getattr(self, '_room_password', '')),
            'players': [
                {'name': info.get('name', ''), 'ip': info.get('ip', '')}
                for info in self._room_players.values()
            ],
        })
        logging.info(f'[MultiPlayerWindow] 更新广播信息: '
                     f'players={len(self._room_players)}, ai={ai_count}, map={map_name}')

    # ============================================================
    # 房间逻辑 - 客户端
    # ============================================================

    def _on_client_connected(self, player_id):
        """连接成功"""
        if self.sender() is not self._room_client:
            return
        self._my_player_id = player_id
        logging.info(f'[MultiPlayerWindow] 客户端连接成功: player_id={player_id}')
        self._add_chat_system_msg("已成功加入房间！")

    def _on_local_re_bundle_ready(self, match_id, bundle_path, metadata):
        """Notify this player only; diagnostic data never uploads automatically."""
        status = metadata.get('status')
        if status not in ('mismatch-frozen', 'detached-incomplete', 'failed'):
            return
        capture = metadata.get('capture', os.path.dirname(bundle_path))
        label = '检测到 RE（联机失步）' if status == 'mismatch-frozen' else '游戏或 RE 记录异常结束（不一定是 RE）'
        message = (f'{label}，本机诊断资料已打包。\n'
                   f'详细数据目录：{capture}\n'
                   f'压缩包：{bundle_path}\n\n'
                   '请将此压缩包发送给 CC。资料不会自动上传给房主。')
        self._add_chat_system_msg(message)
        _msg_info(self, 'RE 记录已保存', message)

    def _archive_re_player_bundle(self, match_id, player_id, bundle_path):
        case = self._re_evidence_pending[match_id]
        player_name = case.get('player_names', {}).get(player_id, player_id)
        root = os.path.join(self.realpath, 'doc', 're-records')
        def archive():
            try:
                from launcher_lib.utils.re_records import archive_player_record
                output = archive_player_record(root, match_id, player_name, player_id, bundle_path)
                logging.info('[MP][RE_ARCHIVED] player=%s path=%s', player_id, output)
            except Exception:
                logging.exception('[MP][RE_ARCHIVE_FAILED] match=%s player=%s', match_id, player_id)
        threading.Thread(target=archive, name='REArchive', daemon=True).start()

    def _re_collection_is_current(self, case):
        connection = self._room_server if self._is_host else self._room_client
        return (self._is_in_room and connection is not None and
                case.get('connection') is connection and
                case.get('local_player_id') == self._my_player_id)

    def _note_re_mismatch(self, match_id, metadata):
        case = self._re_evidence_pending[match_id]
        if metadata.get('status') not in ('mismatch-frozen','detached-incomplete','failed') or case.get('mismatch_observed'):
            return
        case['mismatch_observed'] = True
        self._add_chat_system_msg('检测到失步或采集异常结束，正在收集本局记录；异常结束不一定是 RE。')
        QTimer.singleShot(30000, lambda: self._on_re_collection_deadline(match_id, case))

    def _on_re_collection_deadline(self, match_id, case):
        if (self._re_evidence_pending.get(match_id) is not case or
                not self._re_collection_is_current(case)):
            return
        case['collection_closed'] = True
        self._merge_received_re_evidence(match_id)

    def _request_available_re_evidence(self, match_id):
        """Automatic RE transfer and analysis are disabled; keep records local."""
        return

    def _announce_completed_re_evidence(self, match_id=None):
        """Automatic RE transfer and analysis are disabled; keep records local."""
        return

    def _on_re_evidence_ready(self, player_id, metadata):
        """Automatic RE transfer and analysis are disabled; keep records local."""
        return

    def _on_re_evidence_requested(self, request):
        """Automatic RE transfer and analysis are disabled; keep records local."""
        return

    def _on_re_evidence_received(self, player_id, metadata, bundle_path):
        """Automatic RE transfer and analysis are disabled; keep records local."""
        return

    def _on_re_evidence_rejected(self, player_id, reason):
        logging.warning('[MP][RE_EVIDENCE_REJECTED] player=%s reason=%s', player_id, reason)
        if self._is_host:
            for case in self._re_evidence_pending.values():
                case.get('requested', set()).discard(player_id)
            self._add_chat_system_msg('玩家 %s 的 RE 记录未通过完整性校验。' % player_id)

    def _on_re_evidence_upload_finished(self, match_id, success, detail):
        logging.info('[MP][RE_EVIDENCE_UPLOAD] match=%s success=%s detail=%s',
                     match_id, success, detail)

    def _merge_received_re_evidence(self, match_id):
        """Automatic RE transfer and analysis are disabled; keep records local."""
        return

    def _on_room_server_failed(self, reason):
        """房间 TCP 端口绑定失败时撤销房间，避免继续广播假房间。"""
        logging.error(f'[MultiPlayerWindow] 房间服务启动失败: {reason}')
        _msg_warning(self, "创建房间失败", f"房间服务无法启动：{reason}")
        self._cleanup_room()
        self._return_to_lobby()

    def _on_client_connection_failed(self, reason):
        """连接失败"""
        if self.sender() is not self._room_client:
            return
        logging.error(f'[MultiPlayerWindow] 客户端连接失败: {reason}')
        _msg_warning(self, "连接失败", f"无法加入房间: {reason}")
        self._cleanup_room()
        self._return_to_lobby()

    def _on_client_disconnected(self):
        """断开连接"""
        if self.sender() is not self._room_client or self._room_client is None:
            return
        if self._is_in_room:
            logging.warning('[MultiPlayerWindow] 房间 TCP 连接已断开')
            if getattr(self, '_game_proc_timer', None) is not None:
                self._room_transport_lost = True
                return
            self._cleanup_room()
            self._return_to_lobby()
            _msg_warning(self, "房间连接中断", "与房主的连接已断开，请检查网络后重新加入。")

    def _on_settings_received(self, settings):
        """收到房主的设置同步"""
        settings_signature = json.dumps(settings, sort_keys=True, ensure_ascii=False)
        if settings_signature != getattr(self, '_logged_room_settings', None):
            logging.info(f'[MultiPlayerWindow] 收到房间设置同步: mode_id={settings.get("mode_id")}')
            self._logged_room_settings = settings_signature
        if isinstance(self.sender(), RoomClient) and self.sender() is not self._room_client:
            return
        if self._room_settings == settings and settings:
            return
        self._room_map_sync_retries = 0
        self._room_settings = settings
        self._room_map_random_cb.blockSignals(True)
        self._room_map_random_cb.setChecked(bool(settings.get('random_map_enabled', False)))
        self._room_map_random_cb.blockSignals(False)
        # 更新本地 UI（只读模式下仅显示）
        self._apply_received_settings(settings)

    def _on_player_list_received(self, players):
        """收到玩家列表更新"""
        if isinstance(self.sender(), RoomClient) and self.sender() is not self._room_client:
            return
        snapshot = players if isinstance(players, dict) else {}
        if snapshot:
            players = snapshot.get('players', [])
            if snapshot.get('maxplayers') is not None:
                self._current_room_maxplayers = int(snapshot['maxplayers'])
            if 'ai_slots' in snapshot:
                self._ai_slot_configs = snapshot.get('ai_slots') or []
        # Periodic CPU scores change without any actual room/player action.
        player_signature = json.dumps([
            {key: value for key, value in player.items() if key != 'cpu_score'}
            for player in players
        ], sort_keys=True, ensure_ascii=False)
        signature = (player_signature, self._current_room_maxplayers,
                     json.dumps(self._ai_slot_configs, sort_keys=True))
        if signature == getattr(self, '_room_roster_signature', None) and all(
                p['player_id'] in self._room_players and
                self._room_players[p['player_id']]['ready'] == p['ready'] for p in players):
            for p in players:
                self._room_players[p['player_id']]['cpu_score'] = int(p.get('cpu_score', 0) or 0)
            self._refresh_cpu_labels()
            return
        self._room_roster_signature = signature
        if player_signature != getattr(self, '_logged_room_players', None):
            logging.info(f'[MultiPlayerWindow] 收到玩家列表: {len(players)} 人（玩家或准备/配置状态变化）')
            self._logged_room_players = player_signature
        self._room_players = {}
        for p in players:
            self._room_players[p['player_id']] = {
                'name': p['name'],
                'ip': p.get('ip', ''),  # spawn.ini 直连和语音目标需要虚拟 IP
                'ready': p['ready'],
                'config': p.get('config', {}),
                'cpu_score': int(p.get('cpu_score', 0) or 0),
            }
        if self._my_player_id in self._room_players:
            self._btn_ready.setEnabled(self._room_game_status == 'waiting')
            self._my_ready = bool(self._room_players[self._my_player_id].get('ready', False))
            observer_box = self._option_checks.get('观察者')
            if observer_box is not None:
                observer_box.blockSignals(True)
                observer_box.setChecked(bool(self._room_players[self._my_player_id].get('config', {}).get('is_spectator', False)))
                observer_box.blockSignals(False)
            self._btn_ready.setText("取消准备" if self._my_ready else "准备")
            self._set_ready_button_style(self._my_ready)
            self._set_room_controls_readonly(not self._is_host)
        # 按广播中携带的 slot_index 还原槽位分配，保持与房主一致
        self._slot_assignments = [None] * 8
        for p in players:
            si = p.get('slot_index', -1)
            if not p.get('config', {}).get('is_spectator', False) and 0 <= si < 8:
                self._slot_assignments[si] = p['player_id']
            # 兼容旧版本（没有 slot_index 字段时按顺序填）
        if all(self._slot_assignments[i] is None for i in range(len(players))):
            next_slot = 0
            for p in players:
                if p.get('config', {}).get('is_spectator', False):
                    continue
                if next_slot >= 8:
                    break
                self._slot_assignments[next_slot] = p['player_id']
                next_slot += 1
        # 确保 _current_room_maxplayers 与最新 settings 同步，
        # 避免 settings 尚未到达时用默认值 8 计算 active_ai_slots 导致行数错误
        if hasattr(self, '_room_settings') and self._room_settings:
            synced_maxp = self._room_settings.get('maxplayers', None)
            if synced_maxp is not None:
                self._current_room_maxplayers = synced_maxp
        self._refresh_player_grid()
        self._apply_last_multiplayer_identity()
        # A complete player snapshot may supersede an earlier ready delta.
        # Recompute here so the host button always reflects authoritative state.
        self._update_start_button_state()
        self._update_voice_targets()

    def _on_game_starting(self, game_id, spawn_ini_content, map_directives=None):
        """收到游戏准备指令；此阶段不启动游戏进程。"""
        self._room_record_re_for_game = bool((map_directives or {}).get('record_re', False))
        logging.info(f'[MultiPlayerWindow] 收到游戏准备指令! '
                     f'spawn.ini 大小: {len(spawn_ini_content)} bytes')
        endpoints = log_spawn_endpoints(spawn_ini_content)
        routes = validate_peer_routes(endpoints, self._my_n2n_ip)
        if routes and any(not item.get('ok') for item in routes):
            logging.error('[MP][UDP_ROUTE] n2n route check failed; refusing to launch')
            self._add_chat_system_msg('启动取消：n2n 虚拟网卡路由不可用，请检查联机连接')
            if self._room_client:
                self._room_client.send_game_prepare_failed(
                    game_id, 'n2n 虚拟网卡路由不可用')
            self._room_game_status = 'waiting'
            self._btn_ready.setEnabled(True)
            self._refresh_player_grid()
            return
        self._add_chat_system_msg("游戏即将开始！")
        self._room_game_status = 'gaming'
        self._set_game_ui_locked(True)
        self._refresh_player_grid()
        # 写入 spawn.ini
        try:
            from launcher_lib.core.mp_spawn_config import check_received_save
            save_name = check_received_save(self.realpath, spawn_ini_content)
            if save_name:
                self._add_chat_system_msg(f"正在读取本地联机存档 {save_name}")
            out_path = os.path.join(self.realpath, 'spawn.ini')
            with open(out_path, 'w', encoding='utf-8') as f:
                f.write(spawn_ini_content)
            if not validate_multiplayer_port(MULTIPLAYER_GAME_PORT, '0.0.0.0'):
                raise ValueError(f'多人 UDP 端口 {MULTIPLAYER_GAME_PORT} 已被占用，请关闭残留游戏后重试')

            if map_directives:
                local_payload = map_directives.get('local_map_b64')
                if local_payload:
                    self._add_chat_system_msg(
                        f"正在接收房主自制地图 {map_directives.get('local_map_name', '')} …")
                    raw = base64.b64decode(local_payload.encode('ascii'), validate=True)
                    expected = map_directives.get('local_map_sha256', '')
                    if expected and hashlib.sha256(raw).hexdigest() != expected:
                        raise ValueError('自制地图传输校验失败')
                    mode_bytes = None
                    mode_file = map_directives.get('mode_ini_file')
                    if mode_file and self.mix99:
                        try:
                            mode_bytes = self.mix99.extract_raw(mode_file)
                        except (KeyError, AttributeError):
                            logging.warning('本地缺少联机模式配置 %s', mode_file)
                    output = apply_map_directives(
                        raw, bool(map_directives.get('auto_repair', False)), mode_ini_bytes=mode_bytes)
                    map_path = os.path.join(self.realpath, 'spawnmap.ini')
                    with open(map_path, 'wb') as stream:
                        stream.write(output)
                    self._add_chat_system_msg(
                        f"自制地图 {map_directives.get('local_map_name', '')} 传输完成")
                else:
                    map_path = self._write_multiplayer_spawn_map(
                        map_directives.get('map_section', ''),
                        bool(map_directives.get('auto_repair', False)),
                        map_directives.get('mode_ini_file'),
                    )
                with open(map_path, 'rb') as stream:
                    local_hash = hashlib.sha256(stream.read()).hexdigest()
                expected_hash = map_directives.get('spawnmap_sha256', '')
                if expected_hash and local_hash != expected_hash:
                    raise ValueError('本地地图版本与房主不一致')
            self._btn_ready.setEnabled(False)
            self._prepared_client_game_id = game_id
            if self._room_client:
                self._room_client.send_game_ready(game_id)
        except Exception as e:
            logging.exception(
                '[MP][PREPARE_FAILED][CLIENT] game_id=%s player_id=%s path=%s reason=%s',
                game_id, self._my_player_id, self.realpath, e)
            self._prepared_client_game_id = None
            self._set_game_ui_locked(False)
            self._room_game_status = 'waiting'
            self._btn_ready.setEnabled(True)
            self._refresh_player_grid()
            if self._room_client:
                self._room_client.send_game_prepare_failed(game_id, str(e))
            _msg_critical(self, "错误", f"启动游戏失败: {e}")

    def _on_game_launching(self, game_id):
        """房主收齐准备确认后，统一启动客户端游戏。"""
        if game_id != getattr(self, '_prepared_client_game_id', None):
            logging.warning('[MultiPlayerWindow] 忽略未准备的启动指令: %s', game_id)
            return
        # Do not restart an active local countdown when the host sends game_launch.
        if game_id == getattr(self, '_launch_countdown_game_id', None):
            return
        self._begin_launch_countdown(game_id, 0.1, host=False)

    def _on_game_cancelled(self, game_id, reason):
        if game_id == getattr(self, '_launch_countdown_game_id', None):
            self._cancel_launch_countdown()
        if game_id != getattr(self, '_prepared_client_game_id', None):
            return
        self._set_game_ui_locked(False)
        self._prepared_client_game_id = None
        self._room_game_status = 'waiting'
        self._btn_ready.setEnabled(True)
        self._refresh_player_grid()
        self._add_chat_system_msg(f"游戏启动已取消：{reason}")

    def _on_room_waiting(self):
        """房主确认本局已结束，恢复客户端房间操作。"""
        if not self._is_in_room or self._is_host:
            return
        if getattr(self, '_game_proc_timer', None) is not None:
            return
        self._cancel_launch_countdown()
        self._prepared_client_game_id = None
        self._set_game_ui_locked(False)
        self._announce_completed_re_evidence()
        self._room_game_status = 'waiting'
        self._my_ready = False
        self._btn_ready.setText('准备')
        self._set_ready_button_style(False)
        self._btn_ready.setEnabled(True)
        self._refresh_player_grid()

    def _on_kicked(self, reason):
        """被踢出"""
        logging.warning(f'[MultiPlayerWindow] 被踢出房间: {reason}')
        _msg_warning(self, "被踢出", f"您被房主踢出了房间: {reason}")
        self._cleanup_room()
        self._return_to_lobby()

    def _refresh_ready_status(self, player_id):
        if player_id not in self._slot_assignments:
            self._refresh_observer_statuses()
            return
        row = self._slot_rows[self._slot_assignments.index(player_id)]
        ready = self._room_players[player_id]['ready']
        self._set_status_icon(row['status'], 'ok' if ready else 'in_progress')
        if player_id != self._my_player_id or self._is_host:
            return
        for key in ('country_combo', 'color_combo'):
            combo = row[key]
            _set_combo_readonly(combo, ready)
            base = self._room_country_combo_style if key == 'country_combo' else self._room_combo_style
            combo.setStyleSheet(base + (' QComboBox { color: #808080; }' if ready else ''))
        for key in ('team', 'position'):
            row[key].setEnabled(not ready)

    def _on_remote_ready_changed(self, player_id, ready):
        """其他玩家准备状态变更（客户端收到）"""
        if player_id in self._room_players:
            name = self._room_players[player_id]['name']
            logging.info(f'[MultiPlayerWindow] 远程玩家准备状态: {name} ready={ready}')
            self._room_players[player_id]['ready'] = ready
            if player_id == self._my_player_id:
                self._my_ready = bool(ready)
                self._btn_ready.setText("取消准备" if ready else "准备")
                self._set_ready_button_style(ready)
                self._option_checks['观察者'].setEnabled(not ready)
            self._refresh_ready_status(player_id)

    def _on_ready_prompt_received(self, message):
        """房主尝试开始但仍有人未准备时，提醒当前客户端。"""
        if (self._is_host or self._my_ready or not self._is_in_room
                or self._room_game_status != 'waiting'):
            return
        self._btn_ready.setToolTip(message or '房主提醒您准备')
        self._add_chat_system_msg(message or '房主提醒您准备')
        timer = getattr(self, '_ready_prompt_timer', None)
        if timer is None:
            timer = self._ready_prompt_timer = QTimer(self)
            timer.setInterval(450)
            timer.timeout.connect(self._tick_ready_prompt)
        self._ready_prompt_bright = False
        self._tick_ready_prompt()
        timer.start()

    def _tick_ready_prompt(self):
        """Keep reminding the unready player until they ready up or leave."""
        if (not self._is_in_room or self._is_host or self._my_ready
                or self._room_game_status != 'waiting'):
            self._stop_ready_prompt()
            return
        self._ready_prompt_bright = not self._ready_prompt_bright
        self._set_ready_button_style(False)
        if self._ready_prompt_bright:
            button = self._btn_ready
            button.setStyleSheet(button.styleSheet() +
                '\nQPushButton { background: #FFD400; color: #210000; '
                'border-color: #FFFFFF; }')

    def _stop_ready_prompt(self):
        timer = getattr(self, '_ready_prompt_timer', None)
        if timer is None or not timer.isActive():
            return
        timer.stop()
        self._ready_prompt_bright = False
        self._btn_ready.setToolTip('')
        self._set_ready_button_style(False)

    def _on_network_warning_received(self, message):
        if not self._is_in_room or not message:
            return
        self._add_chat_system_msg(message)
        _msg_warning(self, '网络连接提醒', message)

    # ============================================================
    # 房间 UI 操作
    # ============================================================

    @slow_stage('launcher.room_map_list_populate')
    def _populate_room_map_list(self):
        """填充房间内的地图列表"""
        old_row = self._room_map_list.currentRow()
        old_maps = getattr(self, '_filtered_room_maps', [])
        previous_section = (old_maps[old_row].get('section', '')
                            if 0 <= old_row < len(old_maps) else '')
        # blockSignals 避免 clear()/addItem() 触发 currentRowChanged → 意外音效2
        self._room_map_list.blockSignals(True)
        self._room_map_list.clear()
        mode_data = self._room_mode_combo.currentData()
        player_data = self._room_player_filter.currentData()

        self._filtered_room_maps = []
        for entry in self.map_list:
            # 模式过滤
            if mode_data:
                mode_info = self.battle_modes.get(mode_data, {})
                map_mode = mode_info.get('map_mode', '')
                if map_mode and not entry.get('is_local') and map_mode not in entry.get('gamemodes', []):
                    continue
            # 人数过滤
            if player_data and entry.get('maxplayers', 8) != player_data:
                continue
            self._filtered_room_maps.append(entry)

        # 客户端视角下地图列表不可操作，item文字显示为灰色
        _map_item_color = QColor('#888888') if not self._is_host else QColor('#FFD400')
        for entry in self._filtered_room_maps:
            name = entry['name']
            item = QListWidgetItem(name)
            item.setForeground(_map_item_color)
            self._room_map_list.addItem(item)
        self._room_map_list.blockSignals(False)

        if self._is_host and self._room_map_list.count() > 0:
            # 重置 _current_room_maxplayers 为 -1，确保首次选中时必然触发刷新
            self._current_room_maxplayers = -1
            # blockSignals 避免 setCurrentRow 触发 currentRowChanged → 意外音效2
            self._room_map_list.blockSignals(True)
            target_row = next((i for i, entry in enumerate(self._filtered_room_maps)
                               if previous_section and entry.get('section') == previous_section), 0)
            self._room_map_list.setCurrentRow(target_row)
            self._room_map_list.blockSignals(False)
            # 手动触发地图选中逻辑（信号被阻断，需手动调用）
            self._on_room_map_selected(target_row)

    def _on_room_filter_changed(self):
        """房间内地图筛选变更"""
        self._populate_room_map_list()
        if self._is_host:
            self._broadcast_settings()
            self._update_broadcaster_info()
            # 房主修改设置时，重置所有客户端的准备状态
            self._reset_all_ready_states()

    def _reset_out_of_range_room_positions(self, capacity):
        """Keep authoritative positions consistent with the selected map UI."""
        allowed = {'随机', *(str(value) for value in range(1, int(capacity) + 1))}
        changed = False
        for player_id, info in self._room_players.items():
            config = info.get('config', {})
            position = config.get('position', '随机')
            if str(position) not in allowed:
                info['config'] = dict(config, position='随机')
                logging.info('[MP][MAP_POSITION_RESET] player=%s old=%s capacity=%s',
                             player_id, position, capacity)
                changed = True
        for config in getattr(self, '_ai_slot_configs', []):
            if config and str(config.get('position', '随机')) not in allowed:
                config['position'] = '随机'
                changed = True
        return changed

    @slow_stage('launcher.room_map_select')
    def _on_room_map_selected(self, row):
        """房间内地图选中变更"""
        # 更新地图预览
        self._update_room_map_preview(row)
        # 根据地图 maxplayers 更新槽位数（始终执行，不再判断是否变化）
        if row >= 0 and hasattr(self, '_filtered_room_maps') and row < len(self._filtered_room_maps):
            entry = self._filtered_room_maps[row]
            if self._is_host:
                self._authoritative_map_section = entry.get('section', '')
                self._authoritative_map_name = entry.get('name', '')
            try:
                new_maxp = int(entry.get('maxplayers', 8))
            except Exception:
                new_maxp = 8
            self._current_room_maxplayers = new_maxp
            # 同步更新 RoomServer 的 max_players
            if self._room_server:
                self._room_server.max_players = new_maxp
            # 只有房主才重建 _ai_slot_configs；客户端完全依赖房主广播的配置，不自行重建
            if self._is_host:
                # 切换地图时：保留可用槽位内的已有配置，只清空超出部分
                current_configs = self._collect_ai_slot_configs() if self._slot_rows else getattr(self, '_ai_slot_configs', [])
                active_ai_slots = max(0, new_maxp - len(self._room_players))
                new_configs = []
                for i in range(active_ai_slots):
                    if i < len(current_configs) and current_configs[i] is not None:
                        new_configs.append(current_configs[i])
                    else:
                        new_configs.append({})  # 用空字典代替 None，表示默认"无"
                self._ai_slot_configs = new_configs
                self._reset_out_of_range_room_positions(new_maxp)
            self._refresh_player_grid()
        if self._is_host and row >= 0:
            self._broadcast_settings()
            self._update_broadcaster_info()
            # 房主修改地图时，重置所有客户端的准备状态
            self._reset_all_ready_states()

    def _update_room_map_preview(self, row):
        """更新房间内的地图预览图"""
        if row < 0 or not hasattr(self, '_filtered_room_maps') or row >= len(self._filtered_room_maps):
            self._room_preview_source_pixmap = None
            self._room_map_preview_label.set_preview(QPixmap())
            self._room_map_preview_label.setPixmap(QPixmap())
            self._room_map_preview_label.setText("选择地图后显示预览")
            self._room_map_preview_label.setStyleSheet(ROOM_MAP_PREVIEW_STYLE)
            return

        entry = self._filtered_room_maps[row]
        section_name = entry.get('section', '')
        map_name = entry.get('name', '')

        # 尝试从 SinglePlayerWindow 的预览加载逻辑获取预览图
        preview_pixmap = self._get_map_preview(section_name)
        if preview_pixmap:
            self._room_preview_source_pixmap = preview_pixmap
            info = self._preview_info_cache.get(section_name) if hasattr(self, '_preview_info_cache') else None
            self._room_map_preview_label.set_preview(preview_pixmap, info)
            # 延迟一帧执行，确保布局已完成渲染，size() 返回真实尺寸
            QTimer.singleShot(0, self._rescale_room_preview)
        else:
            self._room_preview_source_pixmap = None
            self._room_map_preview_label.set_preview(QPixmap())
            if section_name in getattr(self, '_pending_preview_sections', set()):
                self._room_map_preview_label.setText(f"正在加载预览…\n{map_name}")
                return
            self._room_map_preview_label.setPixmap(QPixmap())
            self._room_map_preview_label.setText(f"暂无预览\n{map_name}")
            self._room_map_preview_label.setStyleSheet(ROOM_MAP_PREVIEW_STYLE)

    def _rescale_room_preview(self):
        """Fit the cached map image to the preview pane's current size."""
        label = getattr(self, '_room_map_preview_label', None)
        pixmap = getattr(self, '_room_preview_source_pixmap', None)
        if label is None or pixmap is None or pixmap.isNull():
            return
        target_size = label.contentsRect().size()
        if target_size.width() < 1 or target_size.height() < 1:
            return
        label.update()
        label.setStyleSheet(ROOM_MAP_PREVIEW_IMAGE_STYLE)

    @slow_stage('launcher.map_preview_load')
    def _get_map_preview(self, section_name):
        """
        从 expandmd96.mix 中读取地图文件，提取预览图并绘制位置标记。
        使用公共模块 launcher_lib.utils.map_preview 实现。
        返回 QPixmap，失败时返回 None。
        """
        # 检查缓存
        if not hasattr(self, '_preview_cache'):
            self._preview_cache = {}
        if section_name in self._preview_cache:
            if hasattr(self, '_preview_info_cache'):
                self._room_map_preview_label.set_preview(
                    self._preview_cache[section_name],
                    self._preview_info_cache.get(section_name))
            return self._preview_cache[section_name]

        if QApplication.instance() is not None:
            if not hasattr(self, '_pending_preview_sections'):
                self._pending_preview_sections = set()
            if section_name not in self._pending_preview_sections:
                self._pending_preview_sections.add(section_name)
                future = _MAP_PREVIEW_EXECUTOR.submit(
                    _load_map_preview_from_mix, section_name, self.realpath)
                future.add_done_callback(
                    lambda completed, name=section_name:
                    self._map_preview_notifier.completed.emit(name, completed))
            return None

        return None

    def _finish_map_preview(self, section_name, future):
        """Cache a background preview and update it only if still selected."""
        self._pending_preview_sections.discard(section_name)
        try:
            result = future.result()
        except Exception:
            logging.exception('[MultiPlayerWindow] 地图预览后台加载失败: %s', section_name)
            result = None
        image, info = result if result is not None else (None, None)
        if image is not None and not image.isNull():
            # Worker threads return QImage; create GUI resources on the GUI thread.
            pixmap = QPixmap.fromImage(image)
            self._preview_cache[section_name] = pixmap
            if not hasattr(self, '_preview_info_cache'):
                self._preview_info_cache = {}
            self._preview_info_cache[section_name] = info
        row = self._room_map_list.currentRow() if hasattr(self, '_room_map_list') else -1
        if 0 <= row < len(getattr(self, '_filtered_room_maps', [])):
            selected = self._filtered_room_maps[row].get('section', '')
            if selected == section_name:
                if image is None or image.isNull():
                    self._room_map_preview_label.set_preview(QPixmap())
                    self._room_map_preview_label.setText(f"暂无预览\n{section_name}")
                else:
                    self._update_room_map_preview(row)

    def _get_mix_maps(self):
        if self._mix_maps is not None:
            return self._mix_maps
        try:
            from launcher_lib.utils.basereader import MixReader
            readers = []
            for mix_path in ('expandmd96.mix', 'expandmd94.mix'):
                if not os.path.exists(mix_path):
                    continue
                with open(mix_path, 'rb') as stream:
                    readers.append(MixReader(stream.read()))
            self._mix_maps = _CompositeMixReader(readers) if readers else False
        except Exception as exc:
            logging.error('[MultiPlayerWindow] 加载地图 MIX 失败: %s', exc)
            self._mix_maps = False
        return self._mix_maps

    def _on_room_preview_mouse_press(self, event):
        """预览图鼠标按下：左键无反应，右键弹出菜单"""
        if event.button() == Qt.RightButton:
            self._show_room_preview_context_menu(event.globalPos())

    def _show_room_preview_context_menu(self, global_pos):
        """弹出右键菜单，提供查看细节图选项"""
        if not hasattr(self, '_filtered_room_maps') or not self._filtered_room_maps:
            return
        if not hasattr(self, '_room_map_list'):
            return
        current_row = self._room_map_list.currentRow()
        if current_row < 0 or current_row >= len(self._filtered_room_maps):
            return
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
        action = QAction("查看细节图", self)
        action.triggered.connect(self._open_room_full_map_dialog)
        menu.addAction(action)
        menu.exec_(global_pos)

    def _open_room_full_map_dialog(self):
        """在后台下载/渲染房间地图细节图，并显示与单人模式一致的提示框。"""
        if not hasattr(self, '_filtered_room_maps') or not self._filtered_room_maps:
            return
        worker = getattr(self, '_room_full_map_thread', None)
        if worker is not None and worker.isRunning():
            loading = getattr(self, '_room_full_map_loading_dialog', None)
            if loading is not None:
                loading.raise_()
                loading.activateWindow()
            return
        current_row = self._room_map_list.currentRow()
        if current_row < 0 or current_row >= len(self._filtered_room_maps):
            return
        entry = self._filtered_room_maps[current_row]
        section_name = entry.get('section', '')
        map_name = entry.get('name', section_name)
        map_data, map_ext = self._read_room_map_data(section_name)
        if not map_data:
            _msg_warning(self, '地图预览', '无法从地图包中读取该地图。')
            return

        loading = QDialog(self)
        loading.setWindowTitle('提示框')
        loading.setWindowModality(Qt.NonModal)
        loading.setModal(False)
        loading.setFixedSize(420, 130)
        loading.setWindowFlags(Qt.Dialog | Qt.CustomizeWindowHint | Qt.WindowTitleHint)
        loading.setStyleSheet(f'background-color: {MAIN_BG};')
        loading_layout = QVBoxLayout(loading)
        loading_label = QLabel('正在准备地图渲染器，请稍候…')
        loading_label.setAlignment(Qt.AlignCenter)
        loading_label.setWordWrap(True)
        loading_label.setStyleSheet('color: #FFD400; font-size: 12pt;')
        loading_layout.addWidget(loading_label)

        worker = FullMapRenderThread(map_data, map_ext, section_name, self)
        self._room_full_map_thread = worker
        self._room_full_map_loading_dialog = loading
        worker.status_changed.connect(loading_label.setText)
        worker.render_finished.connect(
            lambda image_data, name=map_name, section=section_name:
            self._on_room_full_map_rendered(image_data, name, section))
        worker.render_failed.connect(
            lambda error, name=map_name, section=section_name:
            self._on_room_full_map_render_failed(error, name, section))
        worker.finished.connect(self._cleanup_room_full_map_worker)
        loading.show()
        worker.start()

    def _read_room_map_data(self, section_name):
        local_entry = next((item for item in self.map_list
                            if item.get('section') == section_name and item.get('is_local')), None)
        if local_entry:
            return read_local_map(local_entry), local_entry.get('map_ext', '.yrm')
        mix_maps = self._get_mix_maps()
        if not mix_maps:
            return None, ''
        for extension in ('.map', '.mpr'):
            try:
                key = mix_maps.filename_to_key(section_name + extension)
                if key in mix_maps.hash_map:
                    return mix_maps.read(mix_maps.hash_map[key]), extension
            except Exception:
                continue
        return None, ''

    def _on_room_full_map_rendered(self, image_data, map_name, section_name):
        self._close_room_full_map_loading_dialog()
        pixmap = QPixmap()
        if image_data and pixmap.loadFromData(image_data, 'PNG'):
            self._show_room_full_map_dialog(pixmap, map_name, section_name)
        else:
            self._on_room_full_map_render_failed('无法读取渲染器生成的 PNG', map_name, section_name)

    def _on_room_full_map_render_failed(self, error, map_name, section_name):
        self._close_room_full_map_loading_dialog()
        logging.warning('[MultiPlayerWindow] 地图细节图渲染失败: %s', error)
        pixmap = self._get_map_preview(section_name)
        if pixmap:
            self._show_room_full_map_dialog(pixmap, map_name, section_name)
        else:
            _msg_warning(self, '地图细节图', f'地图细节图生成失败：\n{error}')

    def _close_room_full_map_loading_dialog(self):
        loading = getattr(self, '_room_full_map_loading_dialog', None)
        if loading is not None:
            loading.close()

    def _cleanup_room_full_map_worker(self):
        loading = getattr(self, '_room_full_map_loading_dialog', None)
        if loading is not None:
            loading.close()
            loading.deleteLater()
        worker = getattr(self, '_room_full_map_thread', None)
        if worker is not None:
            worker.deleteLater()
        self._room_full_map_loading_dialog = None
        self._room_full_map_thread = None

    def _show_room_full_map_dialog(self, pixmap, map_name, section_name):
        """显示后台渲染完成的房间地图细节图。"""
        # 在细节大图上叠加路径点标记
        if hasattr(self, '_mix_maps') and self._mix_maps and self._mix_maps is not False:
            pixmap = draw_waypoints_on_full_map(pixmap, self._mix_maps, section_name)

        # 创建可最大化的预览窗口
        preview_dialog = QDialog(self)
        preview_dialog.setWindowTitle(f"地图预览 - {map_name}")
        preview_dialog.setMinimumSize(800, 600)
        preview_dialog.resize(min(pixmap.width() + 40, 1400), min(pixmap.height() + 100, 1000))
        preview_dialog.setWindowFlags(
            Qt.Window | Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint
        )
        preview_dialog.setStyleSheet(f"background-color: {MAIN_BG};")

        layout = QVBoxLayout(preview_dialog)
        layout.setContentsMargins(10, 10, 10, 10)

        # 标题
        title_label = QLabel(f"{map_name}")
        title_label.setStyleSheet("color: #FFD400; font-size: 14pt; font-weight: bold;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        # 操作提示
        hint_label = QLabel("滚轮缩放 | 左键拖拽平移 | 双击/中键重置 | 右键菜单可复制/保存")
        hint_label.setStyleSheet("color: #888888; font-size: 9pt;")
        hint_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(hint_label)

        # 可缩放图片控件
        zoom_widget = ZoomableImageWidget(pixmap)
        zoom_widget.setCursor(Qt.OpenHandCursor)
        layout.addWidget(zoom_widget, stretch=1)

        # 底部按钮栏
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        _btn_style = """
            QPushButton {
                background-color: #1a1a2e;
                color: #FFD400;
                border: 1px solid #555555;
                border-radius: 4px;
                font-size: 11pt;
            }
            QPushButton:hover { background-color: #2a2a4e; }
        """
        _close_style = """
            QPushButton {
                background-color: #5a0f0f;
                color: #FFD400;
                border: 1px solid #800000;
                border-radius: 4px;
                font-size: 11pt;
            }
            QPushButton:hover { background-color: #7a1f1f; }
        """

        fit_btn = QPushButton("适应窗口")
        fit_btn.setFixedSize(100, 35)
        fit_btn.setStyleSheet(_btn_style)
        fit_btn.clicked.connect(lambda: (zoom_widget._fit_to_view(), zoom_widget.update()))
        btn_layout.addWidget(fit_btn)

        actual_btn = QPushButton("1:1")
        actual_btn.setFixedSize(60, 35)
        actual_btn.setStyleSheet(_btn_style)
        def _set_actual_size():
            zoom_widget._scale = 1.0
            zoom_widget._offset = QtCore.QPointF(0, 0)
            zoom_widget.update()
        actual_btn.clicked.connect(_set_actual_size)
        btn_layout.addWidget(actual_btn)

        copy_btn = QPushButton("复制图片")
        copy_btn.setFixedSize(100, 35)
        copy_btn.setStyleSheet(_btn_style)
        copy_btn.clicked.connect(zoom_widget._copy_image)
        btn_layout.addWidget(copy_btn)

        save_btn = QPushButton("保存图片")
        save_btn.setFixedSize(100, 35)
        save_btn.setStyleSheet(_btn_style)
        save_btn.clicked.connect(zoom_widget._save_image)
        btn_layout.addWidget(save_btn)

        close_btn = QPushButton("关闭")
        close_btn.setFixedSize(100, 35)
        close_btn.setStyleSheet(_close_style)
        close_btn.clicked.connect(preview_dialog.close)
        btn_layout.addWidget(close_btn)

        layout.addLayout(btn_layout)
        preview_dialog.exec_()

    def _render_full_map(self, section_name):
        """
        渲染完整的详细地图。
        优先尝试调用外部 CNCMaps.Renderer.exe 渲染器生成高质量渲染图；
        如果渲染器不可用，则后备使用缩略图。
        返回 QPixmap，失败时返回 None。
        """
        import tempfile

        # 确保 _mix_maps 已加载（_get_map_preview 会按需加载）
        if not hasattr(self, '_mix_maps') or self._mix_maps is None:
            self._get_map_preview(section_name)  # 触发加载
        # 注意：用 `is False` 而非 `not self._mix_maps`，避免 MixReader.__bool__ 误判
        if not hasattr(self, '_mix_maps') or self._mix_maps is False or self._mix_maps is None:
            return None

        mix_maps = self._mix_maps

        # 从 mix 中提取地图文件
        map_data = None
        map_ext = '.yrm'
        for ext in ('.yrm', '.map'):
            filename = section_name + ext
            try:
                key = mix_maps.filename_to_key(filename)
                if key in mix_maps.hash_map:
                    entry = mix_maps.hash_map[key]
                    map_data = mix_maps.read(entry)
                    map_ext = ext
                    break
            except Exception:
                continue

        if not map_data:
            return None

        # 尝试使用外部渲染器
        renderer_paths = [
            os.path.join("D:\GAME\\redalert_tools\地图\FinalAlert2SP_1.4.0.1\工具教程\地图全息截图器", 'CNCMaps.Renderer.exe'),
            'CNCMaps.Renderer.exe',
            os.path.join('Tools', 'CNCMaps.Renderer.exe'),
        ]
        renderer_exe = None
        for rp in renderer_paths:
            if os.path.exists(rp):
                renderer_exe = rp
                break

        if renderer_exe:
            try:
                tmp_dir = tempfile.mkdtemp(prefix='waw_map_')
                tmp_map = os.path.join(tmp_dir, section_name + map_ext)
                tmp_out = os.path.join(tmp_dir, section_name + '.png')
                with open(tmp_map, 'wb') as f:
                    f.write(map_data)
                cmd = [
                    renderer_exe,
                    '-i', tmp_map,
                    '-o', section_name,
                    '-d', tmp_dir,
                    '-p', '-Y',
                    '-m', os.path.abspath('.'),
                    '-n',
                ]
                subprocess.run(cmd, capture_output=True, timeout=60)
                if os.path.exists(tmp_out):
                    pixmap = QPixmap(tmp_out)
                    try:
                        import shutil
                        shutil.rmtree(tmp_dir, ignore_errors=True)
                    except Exception:
                        pass
                    return pixmap
            except Exception as e:
                logging.warning(f'[MultiPlayerWindow] 外部渲染器调用失败: {e}')
            finally:
                try:
                    import shutil
                    shutil.rmtree(tmp_dir, ignore_errors=True)
                except Exception:
                    pass

        # 渲染器不可用，返回 None（由调用方后备到缩略图）
        return None

    def _reset_all_ready_states(self):
        """房主修改设置时，重置所有非房主玩家的准备状态
        """
        if not self._is_host:
            return
        changed = False
        for pid, info in self._room_players.items():
            if pid != self._my_player_id and info.get('ready', False):
                info['ready'] = False
                changed = True
        if changed:
            if self._room_server:
                self._room_server.reset_ready_states()
            # 普通玩家和观察者共用同一份 ready 状态，统一刷新以避免
            # 错误清除房主图标或遗漏观察者的状态图标。
            self._refresh_player_grid()
        self._update_start_button_state()
        if changed:
            self._broadcast_player_list()
        # 注意：不在此处重复广播 settings_sync，
        # _on_host_settings_changed 已经调用了 _broadcast_settings()，避免客户端收到两次推送

    def _begin_cpu_benchmark_session(self):
        """Each create/join has its own score; invalidate workers from old rooms."""
        if getattr(self, "_cpu_cancel_event", None) is not None:
            self._cpu_cancel_event.set()
        self._ping_inflight = False
        self._room_ping_results = {}
        self._cpu_session_id += 1
        self._cpu_score = 0
        self._cpu_test_started = False

    def _run_cpu_benchmark(self):
        """Schedule periodic CPU work outside the GUI thread."""
        if (not self._is_in_room or self._room_game_status != 'waiting'
                or self._cpu_test_started or self._cpu_score > 0):
            return
        self._cpu_test_started = True
        session_id = self._cpu_session_id
        cancel_event = threading.Event()
        self._cpu_cancel_event = cancel_event
        def measure():
            from launcher_lib.utils.cpu_benchmark import measure_cpu0_score, CpuBenchmarkDeferred
            try:
                score = measure_cpu0_score(cancel_event=cancel_event)
            except CpuBenchmarkDeferred:
                score = -1  # Internal retry sentinel; never displayed or sent.
            except Exception:
                logging.exception('CPU0 benchmark failed; no unpinned score reported')
                score = 0
            try:
                self._cpu_result_signal.emit(session_id, score)
            except RuntimeError:
                # The room may be destroyed while the native worker finishes.
                pass
        threading.Thread(target=measure, daemon=True).start()

    def _on_cpu_score(self, session_id, score):
        if not self._is_in_room or session_id != self._cpu_session_id:
            return
        self._cpu_test_started = False
        if self._room_game_status != 'waiting' or score <= 0:
            return
        self._cpu_score = int(score)
        if self._my_player_id in self._room_players:
            self._room_players[self._my_player_id]['cpu_score'] = self._cpu_score
        if self._room_client:
            self._room_client.cpu_score = self._cpu_score
            self._room_client.send_cpu_score(self._cpu_score)
        self._refresh_cpu_labels()
        if self._is_host:
            self._broadcast_player_list()

    def _refresh_cpu_labels(self):
        for row, pid in zip(self._slot_rows, self._slot_assignments):
            if pid in self._room_players:
                row['cpu'].setText(str(self._room_players[pid].get('cpu_score', 0)))

    def _retry_cpu_benchmark(self, session_id):
        if self._is_in_room and session_id == self._cpu_session_id:
            self._run_cpu_benchmark()

    def _ping_ip(self, ip):
        try:
            if not ip:
                return -1
            import platform
            is_windows = platform.system() == 'Windows'
            cmd = (['ping', '-n', '1', '-w', '1000', ip] if is_windows
                   else ['ping', '-c', '1', '-W', '1', ip])
            run_kwargs = {
                'stdout': subprocess.PIPE,
                'stderr': subprocess.PIPE,
                'timeout': 3,
            }
            if is_windows:
                # The ping timer runs while the room is open. Without this
                # flag each probe briefly creates a visible black console
                # window on Windows.
                run_kwargs['creationflags'] = getattr(
                    subprocess, 'CREATE_NO_WINDOW', 0x08000000)
            result = subprocess.run(cmd, **run_kwargs)
            if result.returncode != 0:
                return -1
            output = result.stdout.decode('gbk' if platform.system() == 'Windows' else 'utf-8', errors='replace')
            match = re.search(r'(?:Average|平均)\s*[=：]\s*(\d+)\s*ms', output, re.I)
            if not match:
                match = re.search(r'min/avg/max/[\w/]+\s*=\s*[\d.]+/([\d.]+)/', output)
            if match:
                return int(float(match.group(1)))
            return -1
        except (subprocess.TimeoutExpired, OSError):
            return -1

    def _apply_ping_result(self, player_id, ms):
        for index, assigned_pid in enumerate(self._slot_assignments):
            if assigned_pid == player_id and index < len(self._slot_rows):
                self._slot_rows[index]['ping'].set_ping(ms)
                return

    def _on_ping_result(self, session_id, results):
        if session_id != self._cpu_session_id:
            return
        self._ping_inflight = False
        if self._is_in_room and self._room_game_status == 'waiting':
            self._room_ping_results = dict(results)
            for player_id, ms in results.items():
                self._apply_ping_result(player_id, ms)

    def _update_all_pings(self):
        if (not self._is_in_room or self._room_game_status != 'waiting'
                or self._ping_inflight):
            return
        session_id = self._cpu_session_id
        peers = [(pid, info.get('ip')) for pid, info in self._room_players.items()
                 if pid != self._my_player_id and info.get('ip')]
        my_id = self._my_player_id
        self._ping_inflight = True
        def probe():
            results = {}
            try:
                if not is_game_process_running():
                    results[my_id] = 0
                    with ThreadPoolExecutor(max_workers=8) as pool:
                        values = pool.map(self._ping_ip, [ip for _, ip in peers])
                        results.update((pid, ms) for (pid, _), ms in zip(peers, values))
            except Exception:
                logging.exception('Room ping probe failed')
            try:
                self._ping_result_signal.emit(session_id, results)
            except RuntimeError:
                pass
        threading.Thread(target=probe, name='RoomPing', daemon=True).start()

    def _pause_room_metrics(self):
        self._stop_ping_timer()
        self._stop_cpu_timer()
        if not getattr(self, '_metrics_paused', True):
            self._metrics_paused = True
            if self._cpu_cancel_event is not None:
                self._cpu_cancel_event.set()
            self._cpu_session_id += 1
            self._cpu_test_started = False
            self._ping_inflight = False

    def _sync_room_metric_timers(self):
        if self._is_in_room and self._room_game_status == 'waiting':
            self._metrics_paused = False
            self._start_ping_timer()
            self._start_cpu_timer()
        else:
            self._pause_room_metrics()

    def _start_ping_timer(self):
        if self._room_game_status != 'waiting':
            return
        if not self._ping_timer.isActive():
            self._ping_timer.start()
            QTimer.singleShot(0, self._update_all_pings)

    def _stop_ping_timer(self):
        if getattr(self, '_ping_timer', None) is not None and self._ping_timer.isActive():
            self._ping_timer.stop()

    def _start_cpu_timer(self):
        if self._room_game_status == 'waiting' and not self._cpu_timer.isActive():
            self._cpu_timer.start()
            QTimer.singleShot(0, self._run_cpu_benchmark)

    def _stop_cpu_timer(self):
        if getattr(self, '_cpu_timer', None) is not None and self._cpu_timer.isActive():
            self._cpu_timer.stop()

    MAX_SLOT_COUNT = 8  # 统一槽位数（最多8人图）

    def _init_player_grid_rows(self):
        for _step in self._iter_player_grid_rows():
            pass

    def _iter_player_grid_rows(self):
        """一次性创建所有固定行（8行统一槽位），每行可为空/真人/AI，后续只更新值，不重建控件。"""
        _p = self._player_grid_container

        for row_idx in range(1, self.MAX_SLOT_COUNT + 1):
            widgets = {}
            # Hidden alternatives in a grid cell can make Qt under-report the
            # table height, so reserve one full combo-height slot per row.
            self._player_grid.setRowMinimumHeight(row_idx, COMBO_HEIGHT - 5)

            # ---- 第0列：名字label（真人/空用）或 slot_combo（AI难度，房主专用） ----
            # 名字 label（真人/空时显示）
            name_label = QLabel('', _p)
            name_label.setStyleSheet('color: #ffffff; font-size: 11pt;')
            self._player_grid.addWidget(name_label, row_idx, 0)
            widgets['name'] = name_label

            # AI难度 combo（AI槽位时显示，房主专用）
            slot_combo = SoundComboBox(_p)
            slot_combo.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            slot_combo.set_sound_func(self._play_sound)
            slot_combo.setStyleSheet(self._room_combo_style)
            slot_combo.addItems(['无', '士官：初出茅庐', '中校：久经沙场', '上将：冷酷凶残'])
            slot_combo.activated.connect(lambda: self._play_sound(1))
            slot_combo.currentIndexChanged.connect(
                lambda _index, combo=slot_combo: self._on_slot_type_changed(combo))
            self._player_grid.addWidget(slot_combo, row_idx, 0)
            widgets['slot_combo'] = slot_combo

            # ---- 第1列：国家 combo（自己用）+ label（他人/AI用） ----
            country_combo = SoundComboBox(_p)
            country_combo.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            country_combo.set_sound_func(self._play_sound)
            country_combo.setStyleSheet(self._room_country_combo_style)
            country_combo.setIconSize(QSize(48, 30))
            country_combo.addItem('随机')
            for c in self.country_list[1:]:
                country_combo.addItem(c)
            self._setup_country_combo_flags(country_combo)
            country_combo.activated.connect(lambda: self._play_sound(1))
            country_combo.currentIndexChanged.connect(lambda: self._on_my_config_changed())
            country_combo.currentIndexChanged.connect(lambda: self._on_ai_slot_changed())
            self._player_grid.addWidget(country_combo, row_idx, 1)
            widgets['country_combo'] = country_combo

            country_label = QLabel(_p)
            country_label.setFixedHeight(36)
            country_label.setAlignment(Qt.AlignCenter)
            country_label.setStyleSheet('background: transparent;')
            self._player_grid.addWidget(country_label, row_idx, 1)
            widgets['country_label'] = country_label

            # ---- 第2列：颜色 combo（自己用）+ label（他人/AI用） ----
            color_combo = SoundComboBox(_p)
            color_combo.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            color_combo.set_sound_func(self._play_sound)
            color_combo.setStyleSheet(self._room_combo_style)
            try:
                color_combo.setIconSize(QSize(60, 36))
            except Exception:
                pass

            color_combo.addItem('随机')
            color_combo.setItemData(color_combo.count() - 1, '随机', Qt.UserRole)
            for color_hex in color_list:
                pixmap = QPixmap(60, 36)
                pixmap.fill(QColor(color_hex))
                color_combo.addItem(QIcon(pixmap), '')
                color_combo.setItemData(color_combo.count() - 1, color_hex, Qt.UserRole)
            color_combo.activated.connect(lambda: self._play_sound(1))
            color_combo.currentIndexChanged.connect(lambda: self._on_my_config_changed())
            color_combo.currentIndexChanged.connect(lambda: self._on_ai_slot_changed())
            color_combo.currentIndexChanged.connect(lambda: self._recompute_uniques())
            self._player_grid.addWidget(color_combo, row_idx, 2)
            widgets['color_combo'] = color_combo

            color_label = QLabel(_p)
            color_label.setFixedHeight(36)
            color_label.setFixedWidth(64)
            color_label.setAlignment(Qt.AlignCenter)
            color_label._color_val = '随机'
            self._player_grid.addWidget(color_label, row_idx, 2)
            widgets['color_label'] = color_label

            # ---- 第4列：小队 ----
            team_combo = SoundComboBox(_p)
            team_combo.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            team_combo.set_sound_func(self._play_sound)
            team_combo.setStyleSheet(self._room_combo_style)
            team_combo.addItems(['无', 'A', 'B', 'C', 'D'])
            team_combo.activated.connect(lambda: self._play_sound(1))
            team_combo.currentIndexChanged.connect(lambda: self._on_my_config_changed())
            team_combo.currentIndexChanged.connect(lambda: self._on_ai_slot_changed())
            self._player_grid.addWidget(team_combo, row_idx, 4)
            widgets['team'] = team_combo

            # ---- 第3列：位置 ----
            pos_combo = SoundComboBox(_p)
            pos_combo.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            pos_combo.set_sound_func(self._play_sound)
            pos_combo.setStyleSheet(self._room_combo_style)
            pos_combo.addItem('随机')
            for i in range(1, 9):
                pos_combo.addItem(str(i))
            pos_combo.activated.connect(lambda: self._play_sound(1))
            pos_combo.currentIndexChanged.connect(lambda: self._on_my_config_changed())
            pos_combo.currentIndexChanged.connect(lambda: self._on_ai_slot_changed())
            pos_combo.currentIndexChanged.connect(lambda: self._recompute_uniques())
            self._player_grid.addWidget(pos_combo, row_idx, 3)
            widgets['position'] = pos_combo

            # ---- 第5列：状态 ----
            status_label = QLabel('', _p)
            status_label.setAlignment(Qt.AlignCenter)
            status_label.setFixedWidth(30)
            self._player_grid.addWidget(status_label, row_idx, 5)
            widgets['status'] = status_label
            self._room_status_labels.append(status_label)

            cpu_label = QLabel('0', _p)
            cpu_label.setAlignment(Qt.AlignCenter)
            cpu_label.setStyleSheet('color: #ffffff; font-size: 10pt;')
            cpu_label.setFixedWidth(44)
            self._player_grid.addWidget(cpu_label, row_idx, 6)
            widgets['cpu'] = cpu_label

            ping_widget = PingWidget(_p)
            ping_widget.setFixedWidth(56)
            self._player_grid.addWidget(ping_widget, row_idx, 7)
            widgets['ping'] = ping_widget
            self._room_ping_widgets.append(ping_widget)

            # 初始隐藏整行（_refresh_player_grid 会按需显示）
            for w in widgets.values():
                if hasattr(w, 'hide'):
                    w.hide()

            self._slot_rows.append(widgets)
            yield

    def _sync_player_area_height(self):
        """Match the player-area container to its visible post-polish content."""
        area = getattr(self, '_player_area_widget', None)
        checks = getattr(self, '_room_checks_widget', None)
        grid = getattr(self, '_player_grid_container', None)
        if area is None or checks is None or grid is None:
            return
        for row in getattr(self, '_slot_rows', ()):
            for widget in row.values():
                if hasattr(widget, 'ensurePolished'):
                    widget.ensurePolished()
        self._player_grid.invalidate()
        self._player_grid.activate()
        required_height = max(
            grid.minimumSizeHint().height(),
            checks.minimumSizeHint().height(),
            sum(self._player_grid.rowMinimumHeight(r)
                for r in range(len(getattr(self, '_slot_rows', ())) + 1))
            + self._player_grid.verticalSpacing() * len(getattr(self, '_slot_rows', ())),
        )
        sections = getattr(self, '_room_player_sections', None)
        if sections is not None:
            required_height += sections._tabs.tabBar().sizeHint().height()
        if required_height > 0 and area.height() != required_height:
            area.setFixedHeight(required_height)
            area.updateGeometry()
        parent = area.parentWidget()
        parent_layout = parent.layout() if parent is not None else None
        if parent_layout is not None:
            parent_layout.invalidate()
            parent_layout.activate()
        if parent is not None:
            header = getattr(self, '_room_config_header_widget', None)
            observer = getattr(self, '_room_observer_row', None)
            sliders = getattr(self, '_room_sliders_widget', None)
            if header is not None and observer is not None and sliders is not None:
                parent.setMinimumHeight(0)
                parent.setMaximumHeight(16777215)
            parent.updateGeometry()

    def _set_status_icon(self, label: 'QLabel', state: str):
        """设置状态列图标（纯文字对勾，无边框）。

        state:
          'ok'          → 绿色对勾（房主/AI/已准备）
          'in_progress' → 灰色对勾（未准备）
          'none'        → 清空（空槽位/超出行）

        对勾字符与字号由 config 控制：
          MULTIPLAYER_ROOM_STATUS_CHECK_CHAR / MULTIPLAYER_ROOM_STATUS_CHECK_FONT_SIZE
        """
        if state == 'none':
            label.clear()
            label.setToolTip('')
            return
        char = launcher_config.MULTIPLAYER_ROOM_STATUS_CHECK_CHAR
        font_size = launcher_config.MULTIPLAYER_ROOM_STATUS_CHECK_FONT_SIZE
        color = '#00e634' if state == 'ok' else '#6a6a6a'
        label.setFont(QFont(LAUNCHER_LABEL_FONT, font_size))
        label.setStyleSheet(
            'color: %s; background: transparent; font-size: %dpt;' % (color, font_size))
        label.setText(char)
        label.setToolTip('')

    @slow_stage('launcher.room_player_grid_refresh')
    def _refresh_player_grid(self):
        """刷新玩家配置表格（只更新控件的値/显示/enabled，不重建控件）。
        
        统一槽位行，每行根据当前状态显示为：空槽位 / 真人玩家 / AI。
        槽位分配规则：
          - _slot_assignments[i] 不为 None：真人行，显示玩家名字
          - _slot_assignments[i] 为 None 且 row_idx_0 < maxplayers：空/AI 行
          - row_idx_0 >= maxplayers：超出地图人数，显示但禁用
        """
        players_list = list(self._room_players.items())  # [(pid, info), ...]
        maxplayers = getattr(self, '_current_room_maxplayers', 8)
        num_players = len(players_list)
        ai_configs = getattr(self, '_ai_slot_configs', [])

        # 构建行索引 → ai_configs 的映射
        # 优先使用 cfg 中携带的 row_index（新格式），兜底按顺序跳过真人行映射（旧格式兼容）
        ai_cfg_by_row = {}
        # 过滤掉 None，防止后续 cfg.get() 崩溃
        valid_ai_configs = [cfg for cfg in ai_configs if cfg is not None]
        has_row_index = any('row_index' in cfg for cfg in valid_ai_configs)
        if has_row_index:
            # 新格式：直接按 row_index 建立映射
            for cfg in valid_ai_configs:
                ri = cfg.get('row_index')
                if ri is not None:
                    ai_cfg_by_row[ri] = cfg
        else:
            # 旧格式兼容：按顺序跳过真人行，只存入有效配置（不存 None，避免 saved_cfg.get() 崩溃）
            ai_cfg_idx = 0
            for r in range(maxplayers):
                r_assigned = self._slot_assignments[r] if r < len(self._slot_assignments) else None
                if r_assigned is None:
                    if ai_cfg_idx < len(valid_ai_configs):
                        ai_cfg_by_row[r] = valid_ai_configs[ai_cfg_idx]
                    ai_cfg_idx += 1

        for row_idx_0, row_widgets in enumerate(self._slot_rows):
            # 判断该行是否分配给了真人玩家（统一使用 _slot_assignments，客户端已通过 slot_index 正确还原）
            assigned_pid = self._slot_assignments[row_idx_0] if row_idx_0 < len(self._slot_assignments) else None
            if (assigned_pid is not None and assigned_pid in self._room_players
                    and not self._room_players[assigned_pid].get('config', {}).get('is_spectator', False)):
                # ---- 真人行 ----
                pid = assigned_pid
                info = self._room_players[pid]
                is_me = (pid == self._my_player_id)
                config = info.get('config', {})
                ready = info.get('ready', False)
                row_widgets['cpu'].setText(str(int(info.get('cpu_score', 0) or 0)))

                # 显示整行，name_label 显示玩家名字，slot_combo 隐藏
                for key, w in row_widgets.items():
                    if hasattr(w, 'show'):
                        w.show()

                name_label = row_widgets['name']
                slot_combo = row_widgets['slot_combo']
                # 房主在等待阶段可选择“无”踢出其他真人。
                display_name = info['name']
                can_kick = self._is_host and not is_me and self._room_game_status == 'waiting'
                name_label.hide()
                slot_combo.blockSignals(True)
                slot_combo.clear()
                if can_kick:
                    slot_combo.addItem('无')
                avatar = self._lobby_avatar_pixmap(display_name, 40)
                slot_combo.addItem(QIcon(avatar), display_name)
                slot_combo.setCurrentIndex(slot_combo.count() - 1)
                old_side = max(24, round(slot_combo.fontMetrics().height() * 1.2))
                side = max(1, round(old_side * 0.98))
                slot_combo.setIconSize(QSize(side, side))
                slot_combo.set_room_avatar_display(avatar)
                slot_combo.setEnabled(True)
                _set_combo_readonly(slot_combo, not can_kick)
                slot_combo.blockSignals(False)
                slot_combo.show()
                if is_me:
                    slot_combo.setStyleSheet(
                        self._room_combo_style +
                        ' QComboBox::drop-down { width: 0px; border: 0px; }'
                        ' QComboBox::down-arrow { image: none; width: 0px; height: 0px; }'
                        ' QComboBox { color: #FFD400; font-weight: bold; }')
                elif can_kick:
                    slot_combo.setStyleSheet(self._room_combo_style)
                else:
                    slot_combo.setStyleSheet(
                        self._room_combo_style +
                        ' QComboBox::drop-down { width: 0px; border: 0px; }'
                        ' QComboBox::down-arrow { image: none; width: 0px; height: 0px; }')

                # 国家：自己用可操作combo，他人用禁用combo（保持外框显示，彩色国旗）
                current_country = config.get('country', '随机')
                country_combo = row_widgets['country_combo']
                country_label = row_widgets['country_label']
                country_label.hide()
                country_combo.show()
                country_combo.blockSignals(True)
                idx = country_combo.findText(current_country)
                country_combo.setCurrentIndex(idx if idx >= 0 else 0)
                country_combo.blockSignals(False)
                can_edit = (
                    is_me
                    and self._room_game_status == 'waiting'
                    and (self._is_host or not self._my_ready)
                )
                country_combo.setEnabled(True)
                _set_combo_readonly(country_combo, not can_edit)
                if not can_edit:
                    country_combo.setStyleSheet(
                        self._room_country_combo_style + ' QComboBox { color: #808080; }')
                else:
                    country_combo.setStyleSheet(self._room_country_combo_style)

                # 颜色：自己用可操作combo，他人用禁用combo（保持外框显示，彩色色块）
                current_color = config.get('color', '随机')
                color_combo = row_widgets['color_combo']
                color_label = row_widgets['color_label']
                color_label.hide()
                color_combo.show()
                color_combo.blockSignals(True)
                found_idx = 0
                for ci in range(color_combo.count()):
                    if color_combo.itemData(ci, Qt.UserRole) == current_color:
                        found_idx = ci
                        break
                color_combo.setCurrentIndex(found_idx)
                color_combo.blockSignals(False)
                color_combo.setEnabled(True)
                _set_combo_readonly(color_combo, not can_edit)
                if not can_edit:
                    color_combo.setStyleSheet(self._room_combo_style + ' QComboBox { color: #808080; }')
                else:
                    color_combo.setStyleSheet(self._room_combo_style)
                # 供互斥计算使用
                color_label._color_val = current_color if current_color else '随机'

                # 小队
                team_combo = row_widgets['team']
                team_combo.blockSignals(True)
                idx = team_combo.findText(config.get('team', '无'))
                team_combo.setCurrentIndex(idx if idx >= 0 else 0)
                team_combo.setEnabled(can_edit)
                team_combo.blockSignals(False)

                # 位置：根据 maxplayers 更新选项范围
                pos_combo = row_widgets['position']
                pos_combo.blockSignals(True)
                cur_pos = config.get('position', '随机')
                expected_count = maxplayers + 1  # 随机 + 1..maxplayers
                if pos_combo.count() != expected_count:
                    pos_combo.clear()
                    pos_combo.addItem('随机')
                    for pi in range(1, maxplayers + 1):
                        pos_combo.addItem(str(pi))
                idx = pos_combo.findText(str(cur_pos))
                pos_combo.setCurrentIndex(idx if idx >= 0 else 0)
                pos_combo.setEnabled(can_edit)
                pos_combo.blockSignals(False)

                # 状态
                status_label = row_widgets['status']
                self._set_status_icon(status_label, 'ok' if ready else 'in_progress')

            elif row_idx_0 < maxplayers:
                # ---- 空/AI 槽位行 ----
                saved_cfg = ai_cfg_by_row.get(row_idx_0)

                # 显示整行，隐藏 name_label，显示 slot_combo
                for key, w in row_widgets.items():
                    if hasattr(w, 'show'):
                        w.show()
                row_widgets['name'].hide()

                # slot_combo：房主可编辑，客户端只读
                slot_combo = row_widgets['slot_combo']
                slot_combo.blockSignals(True)
                slot_combo.clear()
                slot_combo.addItems(['无', '士官：初出茅庐', '中校：久经沙场', '上将：冷酷凶残'])
                host_can_edit = self._is_host and self._room_game_status == 'waiting'
                slot_combo.clear_room_avatar_display()
                _set_combo_readonly(slot_combo, not host_can_edit)
                slot_combo.setEnabled(host_can_edit)
                slot_val = saved_cfg.get('slot', '无') if saved_cfg else '无'
                slot_val = {
                    '中等：久经沙场': '中校：久经沙场',
                    '困难：冷酷凶残': '上将：冷酷凶残',
                    '冷酷：困难上将': '上将：冷酷凶残',
                }.get(slot_val, slot_val)
                idx = slot_combo.findText(slot_val)
                slot_combo.setCurrentIndex(idx if idx >= 0 else 0)  # 找不到则默认"无"(index=0)
                slot_combo.blockSignals(False)
                slot_combo.setStyleSheet(self._room_combo_style)

                has_ai = (slot_combo.currentText() != '无')
                can_edit_ai = has_ai and host_can_edit

                # 国家（AI用label显示，房主可通过combo编辑）
                country_combo = row_widgets['country_combo']
                country_label = row_widgets['country_label']
                if self._is_host:
                    country_combo.show()
                    country_label.hide()
                    country_combo.blockSignals(True)
                    country_combo.setEnabled(can_edit_ai)
                    _set_combo_readonly(country_combo, not can_edit_ai)
                    if has_ai and saved_cfg:
                        idx = country_combo.findText(saved_cfg.get('country', '随机'))
                        country_combo.setCurrentIndex(idx if idx >= 0 else 0)
                    else:
                        country_combo.setCurrentIndex(0)
                    country_combo.blockSignals(False)
                    country_combo.setStyleSheet(self._room_country_combo_style)
                else:
                    # 客户端视角：用禁用的 combo 显示（缩小图标尺寸以同时显示国旗+国家名）
                    country_label.hide()
                    country_combo.show()
                    country_combo.setIconSize(QSize(48, 30))  # 适中图标，同时显示国旗+国家名
                    country_combo.blockSignals(True)
                    if has_ai and saved_cfg:
                        c_name = saved_cfg.get('country', '随机')
                        idx = country_combo.findText(c_name)
                        country_combo.setCurrentIndex(idx if idx >= 0 else 0)
                    else:
                        country_combo.setCurrentIndex(0)
                    country_combo.setEnabled(True)
                    _set_combo_readonly(country_combo, True)
                    country_combo.blockSignals(False)
                    country_combo.setStyleSheet(
                        self._room_country_combo_style + ' QComboBox { color: #808080; }')
                # 颜色（AI用label显示，房主可通过combo编辑）
                color_combo = row_widgets['color_combo']
                color_label = row_widgets['color_label']
                if self._is_host:
                    color_combo.show()
                    color_label.hide()
                    color_combo.blockSignals(True)
                    color_combo.setEnabled(can_edit_ai)
                    _set_combo_readonly(color_combo, not can_edit_ai)
                    if has_ai and saved_cfg:
                        target_color = saved_cfg.get('color', '随机')
                        found_idx = 0
                        for ci in range(color_combo.count()):
                            if color_combo.itemData(ci, Qt.UserRole) == target_color:
                                found_idx = ci
                                break
                        color_combo.setCurrentIndex(found_idx)
                    else:
                        color_combo.setCurrentIndex(0)
                    color_combo.blockSignals(False)
                    color_combo.setStyleSheet(self._room_combo_style)
                else:
                    # 客户端视角：AI行和空行都用禁用的 combo 显示，保持 UI 一致
                    color_label.hide()
                    color_combo.show()
                    color_combo.blockSignals(True)
                    if has_ai and saved_cfg:
                        target_color = saved_cfg.get('color', '随机')
                        found_idx = 0
                        for ci in range(color_combo.count()):
                            if color_combo.itemData(ci, Qt.UserRole) == target_color:
                                found_idx = ci
                                break
                        color_combo.setCurrentIndex(found_idx)
                        color_label._color_val = target_color
                    else:
                        color_combo.setCurrentIndex(0)
                    color_combo.setEnabled(True)
                    _set_combo_readonly(color_combo, True)
                    color_combo.blockSignals(False)
                    color_combo.setStyleSheet(self._room_combo_style + ' QComboBox { color: #808080; }')

                # 小队
                team_combo = row_widgets['team']
                team_combo.blockSignals(True)
                team_combo.setEnabled(can_edit_ai)
                if has_ai and saved_cfg:
                    idx = team_combo.findText(saved_cfg.get('team', '无'))
                    team_combo.setCurrentIndex(idx if idx >= 0 else 0)
                else:
                    team_combo.setCurrentIndex(0)
                team_combo.blockSignals(False)
                team_combo.setStyleSheet(self._room_combo_style)

                # 位置
                pos_combo = row_widgets['position']
                pos_combo.blockSignals(True)
                pos_combo.setEnabled(can_edit_ai)
                expected_count = maxplayers + 1
                if pos_combo.count() != expected_count:
                    pos_combo.clear()
                    pos_combo.addItem('随机')
                    for pi in range(1, maxplayers + 1):
                        pos_combo.addItem(str(pi))
                if has_ai and saved_cfg:
                    idx = pos_combo.findText(str(saved_cfg.get('position', '随机')))
                    pos_combo.setCurrentIndex(idx if idx >= 0 else 0)
                else:
                    pos_combo.setCurrentIndex(0)
                pos_combo.blockSignals(False)
                pos_combo.setStyleSheet(self._room_combo_style)

                # 状态列：显示"🤖 AI"或"空"
                status_label = row_widgets['status']
                if has_ai:
                    self._set_status_icon(status_label, 'ok')
                    row_widgets['cpu'].setText('0')
                    row_widgets['ping'].set_ping(0)
                else:
                    self._set_status_icon(status_label, 'none')
                    row_widgets['cpu'].clear()
                    row_widgets['ping'].clear()
                    row_widgets['ping'].setToolTip('')

            else:
                # ---- 超出 maxplayers 的行：显示但全部禁用（保持8行固定，UI不跳动）----
                # 超出行 combo 使用暗灰色边框，与可操作行区分
                DISABLED_ROW_COMBO_STYLE = self._room_combo_style + ' QComboBox { border-color: #3a3a3a; }'
                row_widgets['name'].hide()
                row_widgets['name'].hide()
                row_widgets['slot_combo'].show()
                row_widgets['slot_combo'].blockSignals(True)
                row_widgets['slot_combo'].clear_room_avatar_display()
                _set_combo_readonly(row_widgets['slot_combo'], True)
                row_widgets['slot_combo'].clear()
                row_widgets['slot_combo'].addItems(['无', '士官：初出茅庐', '中校：久经沙场', '上将：冷酷凶残'])
                row_widgets['slot_combo'].setCurrentIndex(0)  # 显示"无"
                row_widgets['slot_combo'].setEnabled(False)
                row_widgets['slot_combo'].blockSignals(False)
                row_widgets['slot_combo'].setStyleSheet(DISABLED_ROW_COMBO_STYLE)

                row_widgets['country_label'].hide()
                row_widgets['country_combo'].show()
                row_widgets['country_combo'].blockSignals(True)
                row_widgets['country_combo'].setCurrentIndex(0)
                row_widgets['country_combo'].setEnabled(False)
                row_widgets['country_combo'].blockSignals(False)
                row_widgets['country_combo'].setStyleSheet(DISABLED_ROW_COMBO_STYLE)

                row_widgets['color_label'].hide()
                row_widgets['color_combo'].show()
                row_widgets['color_combo'].blockSignals(True)
                row_widgets['color_combo'].setCurrentIndex(0)
                row_widgets['color_combo'].setEnabled(False)
                row_widgets['color_combo'].blockSignals(False)
                row_widgets['color_combo'].setStyleSheet(DISABLED_ROW_COMBO_STYLE)

                row_widgets['team'].blockSignals(True)
                row_widgets['team'].setCurrentIndex(0)
                row_widgets['team'].setEnabled(False)
                row_widgets['team'].blockSignals(False)
                row_widgets['team'].setStyleSheet(DISABLED_ROW_COMBO_STYLE)
                row_widgets['team'].show()

                row_widgets['position'].blockSignals(True)
                row_widgets['position'].setCurrentIndex(0)
                row_widgets['position'].setEnabled(False)
                row_widgets['position'].blockSignals(False)
                row_widgets['position'].setStyleSheet(DISABLED_ROW_COMBO_STYLE)
                row_widgets['position'].show()

                row_widgets['status'].setText('—')
                row_widgets['status'].setStyleSheet('color: #333333; font-size: 10pt;')
                row_widgets['status'].show()
                row_widgets['cpu'].clear()
                row_widgets['ping'].clear()
                row_widgets['ping'].setToolTip('')

        # 重新计算颜色/位置唯一性
        try:
            self._recompute_uniques()
        except Exception:
            pass
        self._refresh_observer_statuses()
        metrics = getattr(self, '_theme_metrics', None)
        if metrics is not None:
            # A selection refresh must use the allocated configuration height;
            # the baseline row height would enlarge the entire configuration.
            self.relayout_for_size(self._room_page.size())
        # Visibility and style changes alter the grid's true minimum height.
        # Measure on the next event-loop turn, after embedding/repolishing.
        QTimer.singleShot(0, self._sync_player_area_height)
        self._sync_room_metric_timers()

    def _refresh_observer_statuses(self):
        """Render each observer's name together with their ready-state icon."""
        layout = self._observer_names_layout
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        observers = [
            (pid, info) for pid, info in self._room_players.items()
            if info.get('config', {}).get('is_spectator', False)
        ]
        for pid, info in observers:
            name_label = QLabel(info.get('name', pid))
            name_label.setStyleSheet('QLabel { color: #FFD400; border: none; }')
            name_label.setFont(QFont(LAUNCHER_LABEL_FONT, 11))
            layout.addWidget(name_label)

            status_label = QLabel()
            status_label.setFixedSize(24, 24)
            status_label.setAlignment(Qt.AlignCenter)
            self._set_status_icon(
                status_label,
                'ok' if info.get('ready', False) else 'in_progress',
            )
            layout.addWidget(status_label)
        layout.addStretch()

    def _recompute_uniques(self):
        """重新计算颜色和位置的唯一性约束（移植自单人游戏 _recompute_uniques）
        
        - 颜色：已被某行选中的颜色，从其他行的可选项中移除
        - 位置：已被某行选中的数字位置，从其他行的可选项中移除
        """
        # ---- 颜色唯一性 ----
        try:
            all_colors = ['随机'] + list(color_list)
        except Exception:
            all_colors = ['随机']

        # 统计所有参与互斥的行中已选颜色的计数
        # 统一遍历 _slot_rows：可见行（真人/AI）都参与统计，隐藏行跳过
        color_counts = {}

        def _get_color_val(widget):
            # 支持 QComboBox（自己的行/AI房主编辑）和 QLabel（他人/AI客户端显示）
            if hasattr(widget, 'currentData'):
                val = widget.currentData(Qt.UserRole)
                if val is None:
                    val = widget.currentText()
                return val
            elif hasattr(widget, '_color_val'):
                return widget._color_val
            return '随机'

        for row_widgets in self._slot_rows:
            # 只统计可见行
            name_w = row_widgets.get('name')
            slot_c = row_widgets.get('slot_combo')
            # 行是否可见：name可见（真人行）或slot_combo可见（空/AI行）
            row_visible = (name_w and name_w.isVisible()) or (slot_c and slot_c.isVisible())
            if not row_visible:
                continue
            # AI/空行：slot为'无'时跳过颜色统计
            if slot_c and slot_c.isVisible() and slot_c.currentText() == '无':
                continue
            # 取颜色控件：优先可见的combo，否则取label
            c = row_widgets.get('color_combo') if row_widgets.get('color_combo') and row_widgets['color_combo'].isVisible() \
                else row_widgets.get('color_label')
            if c:
                t = _get_color_val(c)
                if t and t != '随机':
                    color_counts[t] = color_counts.get(t, 0) + 1

        def _reserved_for_color(cur):
            """返回其他行已占用的颜色集合（当前行自己的颜色不算在内）"""
            res = set()
            for val, cnt in color_counts.items():
                # 当前行自己占用的颜色：从计数中减去 1，剩余 > 0 才算被其他行占用
                effective_cnt = cnt - 1 if val == cur else cnt
                if effective_cnt > 0:
                    res.add(val)
            return res

        def _update_color_combo(widget):
            # QLabel（其他玩家）：不重建，直接跳过
            if not hasattr(widget, 'currentData'):
                return
            # 其他玩家的 combo 已改为 QLabel，此处只处理自己的 combo
            cur = _get_color_val(widget)
            reserved = _reserved_for_color(cur)
            allowed = [col for col in all_colors if col not in reserved]
            widget.blockSignals(True)
            widget.clear()
            for name in allowed:
                if name == '随机':
                    widget.addItem('随机')
                    widget.setItemData(widget.count() - 1, '随机', Qt.UserRole)
                else:
                    pixmap = QPixmap(60, 36)
                    pixmap.fill(QColor(name))
                    icon = QIcon(pixmap)
                    widget.addItem(icon, '')
                    widget.setItemData(widget.count() - 1, name, Qt.UserRole)
            # 恢复选中
            restored = False
            for i in range(widget.count()):
                if widget.itemData(i, Qt.UserRole) == cur:
                    widget.setCurrentIndex(i)
                    restored = True
                    break
            if not restored:
                widget.setCurrentIndex(0)
            widget.blockSignals(False)

        for row_widgets in self._slot_rows:
            name_w = row_widgets.get('name')
            slot_c = row_widgets.get('slot_combo')
            row_visible = (name_w and name_w.isVisible()) or (slot_c and slot_c.isVisible())
            if not row_visible:
                continue
            c = row_widgets.get('color_combo') if row_widgets.get('color_combo') and row_widgets['color_combo'].isVisible() \
                else row_widgets.get('color_label')
            if c:
                _update_color_combo(c)

        # ---- 位置唯一性 ----
        maxp = getattr(self, '_current_room_maxplayers', 8)
        items_all = ['随机'] + [str(i) for i in range(1, maxp + 1)]

        pos_counts = {}
        for row_widgets in self._slot_rows:
            name_w = row_widgets.get('name')
            slot_c = row_widgets.get('slot_combo')
            row_visible = (name_w and name_w.isVisible()) or (slot_c and slot_c.isVisible())
            if not row_visible:
                continue
            if slot_c and slot_c.isVisible() and slot_c.currentText() == '无':
                continue
            p = row_widgets.get('position')
            if p:
                t = p.currentText()
                if t and t != '随机':
                    pos_counts[t] = pos_counts.get(t, 0) + 1

        def _reserved_for_pos(cur):
            """返回其他行已占用的位置集合（当前行自己的位置不算在内）"""
            res = set()
            for val, cnt in pos_counts.items():
                effective_cnt = cnt - 1 if val == cur else cnt
                if effective_cnt > 0:
                    res.add(val)
            return res

        def _update_pos_combo(combo):
            # 禁用行（其他玩家）：不重建，不改变，直接跳过
            if not combo.isEnabled():
                return
            cur = combo.currentText()
            reserved = _reserved_for_pos(cur)
            allowed = ['随机'] + [s for s in items_all[1:] if s not in reserved]
            combo.blockSignals(True)
            combo.clear()
            combo.addItems(allowed)
            if cur in allowed:
                combo.setCurrentText(cur)
            else:
                combo.setCurrentIndex(0)
            combo.blockSignals(False)

        for row_widgets in self._slot_rows:
            p = row_widgets.get('position')
            if p:
                _update_pos_combo(p)

    def _setup_country_combo_flags(self, combo):
        """为国家下拉框设置旗帜图标（复用单人窗口的逻辑）"""
        try:
            icon_size = QSize(48, 30)
            combo.setIconSize(icon_size)
            view = combo.view()
            model = combo.model()
            delegate = CountryDelegate(view, icon_size=icon_size)
            try:
                view.setItemDelegate(delegate)
            except Exception:
                pass

            cache = getattr(self, '_country_combo_flag_cache', None)
            if cache is None:
                cache = self._country_combo_flag_cache = {}
            for i, name in enumerate(self.country_list):
                if name not in cache:
                    asset_name = name
                    path = str(artwork_path('flag', f'{asset_name}_large.png'))
                    pixmap = QPixmap(path) if os.path.isfile(path) else QPixmap()
                    icon = (QIcon(pixmap.scaled(icon_size, Qt.KeepAspectRatio,
                                               Qt.SmoothTransformation))
                            if not pixmap.isNull() else None)
                    cache[name] = (path, icon)
                path, icon = cache[name]
                if icon is not None:
                    model.setData(model.index(i, 0), path, Qt.UserRole + 1)
                    combo.setItemIcon(i, icon)
        except Exception as e:
            logging.warning(f'[MultiPlayerWindow] 设置国旗图标失败: {e}')

    def _get_country_flag_pixmap(self, country_name):
        """获取指定国家的国旗 QPixmap，用于在 QLabel 中展示彩色国旗"""
        if not country_name or country_name == '随机':
            return None
        try:
            asset_name = country_name
            img_path = str(artwork_path('flag', f'{asset_name}_large.png'))
            if os.path.exists(img_path):
                pm = QPixmap(img_path)
                if not pm.isNull():
                    return pm
        except Exception:
            pass
        return None

    def _on_my_config_changed(self):
        """自己的配置变更时，发送给房主"""
        if self._is_host and self._is_ai_slot_control(self.sender()):
            # AI controls share the same combo widgets as player controls.  Do
            # not refresh the host player's row here: that would restore the
            # old AI values before the separately connected AI handler
            # collects and broadcasts them.
            return
        if not self._is_host and self._my_ready:
            logging.warning('[MultiPlayerWindow] 忽略已准备玩家的配置变更')
            self._refresh_player_grid()
            return
        config = self._get_my_config()
        self._save_last_multiplayer_identity(config)
        # 更新本地
        if self._my_player_id in self._room_players:
            self._room_players[self._my_player_id]['config'] = config
        self._update_observer_slot_assignment(self._my_player_id, config.get('is_spectator', False))
        self._refresh_player_grid()
        # 发送给房主（如果是客户端）
        if not self._is_host and self._room_client:
            self._room_client.send_config_update(config)
        elif self._is_host:
            # 房主直接广播
            self._broadcast_player_list()
            self._reset_all_ready_states()

    def _multiplayer_identity_path(self):
        root = getattr(self, 'realpath', os.getcwd())
        return os.path.join(root, '.temp', 'multiplayer_last_identity.json')

    def _multiplayer_user_config(self):
        owner = self.parentWidget()
        return getattr(owner, 'user_config', None) if owner is not None else None

    def _load_last_multiplayer_identity(self):
        config = self._multiplayer_user_config()
        legacy_path = self._multiplayer_identity_path()
        if config is not None and not os.path.isfile(legacy_path):
            saved = config.get('multiplayer_last_identity', {})
            if isinstance(saved, dict):
                identity = {key: saved.get(key, '随机') if isinstance(saved.get(key, '随机'), str)
                            else '随机' for key in ('country', 'color')}
                # Remove the legacy sidecar after a successful migration.
                try:
                    os.remove(self._multiplayer_identity_path())
                except OSError:
                    pass
                return identity
        try:
            with open(self._multiplayer_identity_path(), 'r', encoding='utf-8') as stream:
                data = json.load(stream)
            if isinstance(data, dict):
                identity = {key: data[key] if isinstance(data.get(key), str) else '随机'
                            for key in ('country', 'color')}
                if config is not None:
                    config.set('multiplayer_last_identity', identity)
                    config.save_if_dirty()
                return identity
        except (OSError, ValueError, TypeError):
            pass
        return {'country': '随机', 'color': '随机'}

    def _save_last_multiplayer_identity(self, config):
        user_config = self._multiplayer_user_config()
        if user_config is not None:
            user_config.set('multiplayer_last_identity', {
                'country': config.get('country', '随机'),
                'color': config.get('color', '随机')})
            user_config.save_if_dirty()
        try:
            os.remove(self._multiplayer_identity_path())
        except OSError:
            pass

    def _apply_last_multiplayer_identity(self):
        if (getattr(self, '_preferred_identity_applied', False)
                or not getattr(self, '_preferred_identity', None)):
            return
        row_index = next((i for i, pid in enumerate(self._slot_assignments)
                          if pid == self._my_player_id), -1)
        if row_index < 0 or row_index >= len(self._slot_rows):
            return
        row = self._slot_rows[row_index]
        occupied = {info.get('config', {}).get('color')
                    for pid, info in self._room_players.items()
                    if pid != self._my_player_id}
        preferred = self._preferred_identity
        country = preferred.get('country', '随机')
        color = preferred.get('color', '随机')
        country_combo = row['country_combo']
        color_combo = row['color_combo']
        country_combo.blockSignals(True)
        country_combo.setCurrentText(country if country in self.country_list else '随机')
        color_combo.blockSignals(True)
        # Persisted values are combo item data (hex colors), while older
        # sidecars could contain the display name. Accept both forms.
        if color in color_mapping:
            color = color_list[color_mapping[color]]
        chosen = ('随机' if color == '随机' else
                  color if color not in occupied and color in color_list else None)
        if chosen is None:
            chosen = next((color_hex for color_hex in color_list if color_hex not in occupied), '闅忔満')
        for index in range(color_combo.count()):
            if color_combo.itemData(index, Qt.UserRole) == chosen:
                color_combo.setCurrentIndex(index)
                break
        color_combo.blockSignals(False)
        country_combo.blockSignals(False)
        self._preferred_identity_applied = True
        self._on_my_config_changed()

    def _is_ai_slot_control(self, widget):
        """Return whether a signal sender belongs to an unassigned AI row."""
        if widget is None:
            return False
        for row_index, row_widgets in enumerate(self._slot_rows):
            if widget not in (
                row_widgets['country_combo'],
                row_widgets['color_combo'],
                row_widgets['team'],
                row_widgets['position'],
            ):
                continue
            assigned = (
                self._slot_assignments[row_index]
                if row_index < len(self._slot_assignments) else None
            )
            return assigned is None
        return False

    def _update_observer_slot_assignment(self, player_id, is_observer):
        if not player_id:
            return
        if is_observer:
            for index, assigned in enumerate(self._slot_assignments):
                if assigned == player_id:
                    self._slot_assignments[index] = None
                    break
        elif player_id in self._room_players and player_id not in self._slot_assignments:
            for index, assigned in enumerate(self._slot_assignments):
                if assigned is None:
                    self._slot_assignments[index] = player_id
                    break

    def _get_my_config(self):
        """获取自己当前的配置"""
        # 通过 _slot_assignments 找到自己所在的行索引（不依赖 name_label 可见性）
        my_row = -1
        for i, pid in enumerate(self._slot_assignments):
            if pid == self._my_player_id and i < len(self._slot_rows):
                my_row = i
                break
        if my_row >= 0:
            row_widgets = self._slot_rows[my_row]
            color_combo = row_widgets['color_combo']
            color_val = color_combo.itemData(color_combo.currentIndex(), Qt.UserRole)
            if not color_val:
                color_val = '随机'
            return {
                'country': row_widgets['country_combo'].currentText(),
                'color': color_val,
                'team': row_widgets['team'].currentText(),
                'position': row_widgets['position'].currentText(),
                'is_spectator': bool(self._option_checks.get('观察者') and self._option_checks['观察者'].isChecked()),
            }
        return {'country': '随机', 'color': '随机', 'team': 'A', 'position': '随机',
                'is_spectator': bool(self._option_checks.get('观察者') and self._option_checks['观察者'].isChecked())}

    def _on_toggle_ready(self):
        """切换准备状态"""
        if self._room_game_status != 'waiting':
            return
        self._my_ready = not self._my_ready
        logging.info(f'[MultiPlayerWindow] 切换准备状态: ready={self._my_ready}')
        if self._my_ready:
            self._btn_ready.setText("取消准备")
            self._set_ready_button_style(True)
        else:
            self._btn_ready.setText("准备")
            self._set_ready_button_style(False)

        # 更新本地状态
        if self._my_player_id in self._room_players:
            self._room_players[self._my_player_id]['ready'] = self._my_ready
        if self._my_ready and not self._is_host and self._room_client:
            self._room_client.send_config_update(self._get_my_config())
        self._option_checks['观察者'].setEnabled(not self._my_ready)
        if self._my_player_id in self._room_players:
            self._refresh_ready_status(self._my_player_id)

        # 发送给房主
        if self._room_client:
            logging.info('[MP][READY][CLIENT_SEND] player_id=%s ready=%s connected=%s',
                         self._my_player_id, self._my_ready,
                         self._room_client.isRunning())
            if not self._room_client.send_ready_state(self._my_ready):
                self._my_ready = not self._my_ready
                if self._my_player_id in self._room_players:
                    self._on_remote_ready_changed(self._my_player_id, self._my_ready)
                self._add_chat_system_msg('准备状态发送失败，请检查房间连接。')

    def _open_room_random_settings(self):
        """打开房间随机设置，保留当前网络连接。"""
        from launcher_lib.ui.singleplayer_settings import SinglePlayerSettings, country_side_for_id
        page = getattr(self, '_room_random_settings', None)
        if page is None:
            sides, ids = {}, {}
            for name, info in self.country_mapping.items():
                try:
                    cid = int(info.get('id', -1))
                except (TypeError, ValueError):
                    continue
                ids[cid] = name
                side = country_side_for_id(cid)
                sides.setdefault(side, []).append(name)
            self._room_country_sides = sides
            page = SinglePlayerSettings(self.country_mapping, sides, ids,
                                        max(ids, default=0), parent=self._room_page, game_root=self.realpath)
            self._room_random_settings = page
            page.close_requested.connect(self._close_room_random_settings)
            self._configure_room_settings_page(page)
        page.game_preferences.reload()
        page.apply_visual_metrics(getattr(self, '_theme_metrics', None) or _default_metrics(self))
        self._play_sound(5)
        # The launcher reparents _room_page out of _stacked when embedding it.
        # Navigate inside that visible page instead of switching the hidden stack.
        layout = self._room_page.layout()
        if layout.indexOf(page) < 0:
            self._room_settings_hidden_widgets = []
            for index in range(layout.count()):
                widget = layout.itemAt(index).widget()
                if widget is not None and not widget.isHidden():
                    self._room_settings_hidden_widgets.append(widget)
                    widget.hide()
            layout.addWidget(page)
        page.show()

    def _update_room_shortcut_hints(self):
        """Keep room help text synchronized with the configured hotkeys."""
        owner = self.window()
        config = getattr(owner, 'user_config', None)
        speaker = (config.get('ingame_speaker_hotkey', 'Shift+O')
                   if config else getattr(self, '_speaker_hotkey', 'Shift+O'))
        if hasattr(self, '_room_speaker_hint_label'):
            self._room_speaker_hint_label.setText(f'局内 {speaker} 屏蔽/恢复麦克风')

    def _configure_room_settings_page(self, page):
        from PyQt5.QtWidgets import QKeySequenceEdit
        from PyQt5.QtGui import QKeySequence
        from launcher_lib.ui.ingame_speaker_hotkey import parse_hotkey
        page._title_label.setText('设置')
        page._title_label.setStyleSheet('color: #FFD400; font-size: 22pt; font-weight: 600; background: transparent;')
        scroll = page.findChild(QScrollArea)
        content = scroll.widget().layout()
        heading = QLabel('随机设置')
        heading.setStyleSheet('color: #FFD400; font-size: 14pt; font-weight: 600; background: transparent;')
        content.insertWidget(0, heading)
        for group in page.findChildren(QGroupBox):
            group.setEnabled(self._is_host and self._room_game_status == 'waiting')
        shortcut_heading = QLabel('快捷键设置')
        shortcut_heading.setStyleSheet(heading.styleSheet())
        shortcut_heading.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        heading.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        content.insertWidget(content.count() - 1, shortcut_heading)
        group = QWidget()
        group.setObjectName('roomShortcutSettings')
        group.setStyleSheet(
            'QWidget#roomShortcutSettings { background: transparent; }'
            'QWidget#roomShortcutSettings QLabel { color: #e0e0e0; font-size: 13pt; background: transparent; }'
            'QWidget#roomShortcutSettings QKeySequenceEdit { color: #FFD400; font-size: 13pt;'
            ' background: #241414; border: 1px solid #996040; padding: 6px; }'
            'QWidget#roomShortcutSettings QKeySequenceEdit QLineEdit { color: #FFD400;'
            ' font-size: 13pt; background: #241414; border: none; selection-color: #ffffff;'
            ' selection-background-color: #805020; }'
            'QWidget#roomShortcutSettings QKeySequenceEdit QLineEdit { color: #FFD400;'
            ' font-size: 13pt; background: #241414; border: none; }'
            'QWidget#roomShortcutSettings QPushButton { color: #FFD400; font-size: 12pt;'
            ' background: #501414; border: 1px solid #996040; padding: 6px 12px; }'
            'QWidget#roomShortcutSettings QPushButton:hover { background: #782020; }')
        layout = QVBoxLayout(group)
        layout.setContentsMargins(0, 0, 0, 0)
        owner = self.window()
        config = getattr(owner, 'user_config', None)
        self._speaker_hotkey = config.get('ingame_speaker_hotkey', 'Shift+O') if config else 'Shift+O'
        speaker_row = QHBoxLayout()
        speaker_description = QLabel('屏蔽/恢复所有队友麦克风（游戏中切换）')
        speaker_description.setStyleSheet('color: #e0e0e0; font-size: 12pt; background: transparent;')
        speaker_description.setWordWrap(True)
        speaker_row.addWidget(speaker_description, 1)
        speaker_editor = QKeySequenceEdit(QKeySequence(self._speaker_hotkey))
        speaker_editor.setMinimumWidth(180)
        speaker_editor.setMaximumWidth(280)
        self._speaker_hotkey_editor = speaker_editor
        speaker_row.addWidget(speaker_editor)
        layout.addLayout(speaker_row)
        def save_speaker_hotkey():
            value = speaker_editor.keySequence().toString(QKeySequence.PortableText)
            try:
                parse_hotkey(value)
            except ValueError:
                return
            self._speaker_hotkey = value
            if config:
                config.set('ingame_speaker_hotkey', value)
                config.save_if_dirty()
            hotkey = getattr(self, '_ingame_speaker_shortcut', None)
            if hotkey is not None:
                hotkey.set_speaker_hotkey(value)
            self._update_room_shortcut_hints()
        speaker_editor.editingFinished.connect(save_speaker_hotkey)
        content.insertWidget(content.count() - 1, group)

    def _close_room_random_settings(self):
        page = self._room_random_settings
        self._room_page.layout().removeWidget(page)
        page.hide()
        for widget in getattr(self, '_room_settings_hidden_widgets', ()):
            widget.show()
        self._room_settings_hidden_widgets = []

    def _room_random_country_pool(self):
        page = getattr(self, '_room_random_settings', None)
        if page is None or page.country_random_mode == 'all':
            return self._random_country_names
        mode = page.country_random_mode
        if mode == 'custom':
            pool = page.country_random_custom_pool
        else:
            sides = {'allies_yuri': ('allies', 'yuri'),
                     'soviet_yuri': ('soviet', 'yuri')}.get(mode, (mode,))
            pool = [name for side in sides
                    for name in self._room_country_sides.get(side, [])]
        return [name for name in pool if name in self.country_mapping] or self._random_country_names

    def _on_room_random_map_toggled(self, enabled):
        """切换房间随机地图；设置按钮本身不应改变当前地图。"""
        if not self._is_host:
            return
        self._broadcast_settings()
        self._reset_all_ready_states()

    def _pick_room_random_map(self):
        page = getattr(self, '_room_random_settings', None)
        if page is None:
            return True
        from launcher_lib.ui.singleplayer_window import _map_supports_player_count
        required = sum(not info.get('config', {}).get('is_spectator', False)
                       for info in self._room_players.values())
        required += sum(cfg.get('slot', '无') != '无'
                        for cfg in self._collect_ai_slot_configs())
        target = None if page.map_random_mode == 'all' else int(page.map_random_mode)
        candidates = [i for i, entry in enumerate(self._filtered_room_maps)
                      if int(entry.get('maxplayers', 8)) >= required
                      and _map_supports_player_count(entry, target, player_offset=0)]
        if not candidates:
            _msg_warning(self, '提示', '没有符合人数要求的随机地图，请调整筛选或随机设置。')
            return False
        self._room_map_list.setCurrentRow(random.choice(candidates))
        self._broadcast_settings()
        return True

    def _choose_multiplayer_save(self):
        from pathlib import Path
        from launcher_lib.core.mp_spawn_config import multiplayer_save_name
        if not self._is_host or self._room_game_status != 'waiting':
            return
        directory = Path(self.realpath) / 'Saved Games'
        try:
            files = sorted((p for p in directory.glob('*')
                            if multiplayer_save_name(p.name) and p.is_file()),
                           key=lambda p: p.stat().st_mtime, reverse=True)
            labels = [time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(p.stat().st_mtime))
                      + '  ' + p.name for p in files]
        except OSError as exc:
            _msg_warning(self, '联机读档', str(exc))
            return
        if not files:
            _msg_warning(self, '联机读档', 'Saved Games 中没有联机存档（SAVEGAME.NET）。')
            return
        label, ok = QInputDialog.getItem(
            self, '联机读档', '请使用原来的玩家昵称、地图和模式。\n'
            '各端需保留同一局、同一进度的同名存档。确认后开始读档。',
            labels, 0, False)
        if ok:
            self._on_start_game(save_name=files[labels.index(label)].name)

    @protect_start('_btn_start_game')
    def _on_start_game(self, checked=False, save_name=None):
        """房主点击开始游戏"""
        if not self._is_host or self._room_game_status != 'waiting':
            return

        logging.info(f'[MultiPlayerWindow] 房主点击开始游戏: '
                     f'共 {len(self._room_players)} 名玩家')

        ping_results = getattr(self, '_room_ping_results', {})
        waiting = [info['name'] for pid, info in self._room_players.items()
                   if pid != self._my_player_id and ping_results.get(pid, -1) < 0]
        if waiting:
            message = ('、'.join(waiting) + ' 玩家网络较差，处于等待中，请退出房间重连服务器。')
            if self._room_server:
                self._room_server.broadcast_to_all({
                    'type': 'network_warning', 'message': message})
            self._on_network_warning_received(message)
            return

        unready = [info['name'] for pid, info in self._room_players.items()
                   if pid != self._my_player_id and not info.get('ready', False)]
        if unready:
            message = '房主提醒：请先准备后才能开始游戏'
            if self._room_server:
                for pid, info in self._room_players.items():
                    if pid != self._my_player_id and not info.get('ready', False):
                        self._room_server.send_to_player(pid, {
                            'type': 'ready_prompt', 'message': message})
            self._add_chat_system_msg(f"等待准备：{', '.join(unready)}")
            logging.info('[MP][READY][HOST_PROMPT] unready=%s', unready)
            return

        if save_name is not None:
            from launcher_lib.core.mp_spawn_config import check_multiplayer_save
            try:
                check_multiplayer_save(self.realpath, save_name)
                names = [info['name'] for info in self._room_players.values()]
                if len(names) < 2 or len(set(names)) != len(names):
                    raise ValueError('联机读档需要至少两名玩家，请使用原来的不同昵称')
            except (OSError, ValueError) as exc:
                _msg_warning(self, '联机读档', str(exc))
                return
        elif self._room_map_random_cb.isChecked() and not self._pick_room_random_map():
            return

        # 检查地图
        row = self._room_map_list.currentRow()
        if row < 0 or row >= len(self._filtered_room_maps):
            _msg_warning(self, "提示", "请先选择一张地图！")
            return

        map_entry = self._filtered_room_maps[row]

        # 为每个玩家生成 spawn.ini
        spawn_contents = self._generate_multiplayer_spawn_ini(map_entry, save_name=save_name)
        if not spawn_contents:
            return
        # 配置生成成功后立即关闭新玩家入口，避免发送启动指令期间仍有人加入。
        self._room_game_status = 'gaming'
        if self._room_server:
            self._room_server.set_game_status('gaming')
        self._update_broadcaster_info()
        self._set_room_controls_readonly(True)
        self._refresh_player_grid()
        self._btn_ready.setEnabled(False)
        self._update_start_button_state()

        game_id = f'{self._my_player_id}-{time.time_ns()}'
        self._pending_game_id = game_id
        self._pending_game_players = {
            pid for pid in spawn_contents if pid != self._my_player_id
        }
        map_directives = {
            'map_section': map_entry.get('section', ''),
            'auto_repair': bool(self._option_checks.get('自动维修建筑') and self._option_checks['自动维修建筑'].isChecked()),
            'mode_ini_file': self.battle_modes.get(self._room_mode_combo.currentData(), {}).get('ini_file', ''),
            'record_re': bool(self._room_record_re_cb.isChecked()),
        }
        self._room_record_re_for_game = map_directives['record_re']
        if map_entry.get('is_local'):
            local_bytes = read_local_map(map_entry)
            if not local_bytes:
                self._restore_waiting_after_start_failure()
                _msg_critical(self, '启动失败', '无法读取房主选择的自制地图文件')
                return
            map_directives.update({
                'local_map_name': os.path.basename(map_entry.get('local_path', '')),
                'local_map_b64': base64.b64encode(local_bytes).decode('ascii'),
                'local_map_sha256': hashlib.sha256(local_bytes).hexdigest(),
            })
        try:
            with open(os.path.join(self.realpath, 'spawnmap.ini'), 'rb') as stream:
                map_directives['spawnmap_sha256'] = hashlib.sha256(stream.read()).hexdigest()
        except OSError as exc:
            self._restore_waiting_after_start_failure()
            _msg_critical(self, "错误", f"无法校验本地地图：{exc}")
            return
        try:
            if map_directives.get('local_map_b64'):
                self._add_chat_system_msg('正在传输自制地图给房间玩家（100%）')
            # 发送给每个客户端各自的 spawn.ini。
            for pid, content in spawn_contents.items():
                if pid == self._my_player_id:
                    out_path = os.path.join(self.realpath, 'spawn.ini')
                    with open(out_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                    host_endpoints = log_spawn_endpoints(content)
                    host_routes = validate_peer_routes(host_endpoints, self._my_n2n_ip)
                    if host_routes and any(not item.get('ok') for item in host_routes):
                        raise ConnectionError('n2n 虚拟网卡路由不可用，未启动本局游戏')
                elif not self._room_server or not self._room_server.send_to_player(pid, {
                    'type': 'game_prepare',
                    'game_id': game_id,
                    'spawn_ini': content,
                    'map_directives': map_directives,
                }):
                    raise ConnectionError(f'无法向玩家 {pid} 发送游戏配置')
        except Exception as exc:
            self._restore_waiting_after_start_failure()
            _msg_critical(self, "启动失败", str(exc))
            return

        self._add_chat_system_msg("游戏启动中...")

        if self._pending_game_players:
            QTimer.singleShot(120000, lambda gid=game_id: self._on_game_ready_timeout(gid))
        else:
            self._launch_host_game(game_id)

    def _on_client_game_ready(self, player_id, game_id):
        if game_id != getattr(self, '_pending_game_id', None):
            return
        if player_id not in self._pending_game_players:
            return
        self._pending_game_players.remove(player_id)
        if not self._pending_game_players:
            self._launch_host_game(game_id)

    def _on_client_game_prepare_failed(self, player_id, game_id, reason):
        if game_id != getattr(self, '_pending_game_id', None):
            return
        name = self._room_players.get(player_id, {}).get('name', player_id)
        # Log before restoring state or opening the modal warning. The root
        # logger writes and flushes each record to 报错文档.txt.
        logging.error(
            '[MP][PREPARE_FAILED][HOST] game_id=%s player_id=%s player_name=%r reason=%s',
            game_id, player_id, name, reason)
        self._restore_waiting_after_start_failure()
        _msg_warning(self, "启动失败", f"{name} 未能完成游戏准备：{reason}")

    def _restore_waiting_after_start_failure(self):
        cancelled_game_id = getattr(self, '_pending_game_id', None)
        if cancelled_game_id and self._room_server:
            self._room_server.broadcast_to_all({
                'type': 'game_cancel',
                'game_id': cancelled_game_id,
                'reason': '有玩家未能完成游戏准备',
            })
        self._pending_game_id = None
        self._pending_game_players = set()
        self._cancel_launch_countdown()
        self._set_game_ui_locked(False)
        self._room_game_status = 'waiting'
        if self._room_server:
            self._room_server.set_game_status('waiting')
        self._update_broadcaster_info()
        self._set_room_controls_readonly(not self._is_host)
        self._refresh_player_grid()
        self._btn_ready.setEnabled(True)
        self._reset_all_ready_states()

    def _on_game_ready_timeout(self, game_id):
        if game_id != getattr(self, '_pending_game_id', None):
            return
        if self._pending_game_players:
            waiting = ', '.join(sorted(self._pending_game_players))
            _msg_warning(self, "启动超时", f"以下玩家尚未完成游戏准备：{waiting}")
            self._restore_waiting_after_start_failure()

    def _launch_host_game(self, game_id):
        if game_id != getattr(self, '_pending_game_id', None):
            return
        # Give every prepared player the same visible three-second warning.
        # Keep start_at only for older clients. Each new client uses a local clock.
        start_at = time.time() + 3.0
        if self._room_server:
            self._room_server.broadcast_to_all({
                'type': 'game_countdown', 'game_id': game_id, 'start_at': start_at,
            })
        self._begin_launch_countdown(game_id, 3.0, host=True)

    def _on_game_countdown(self, game_id, start_at):
        if game_id != getattr(self, '_prepared_client_game_id', None):
            return
        self._begin_launch_countdown(game_id, 3.0, host=False)

    def _begin_launch_countdown(self, game_id, seconds, host):
        self._cancel_launch_countdown()
        self._launch_countdown_game_id = game_id
        self._launch_countdown_end = time.monotonic() + seconds
        overlay = QLabel(self.window())
        overlay.setAttribute(Qt.WA_TransparentForMouseEvents)
        overlay.setAlignment(Qt.AlignCenter)
        overlay.setStyleSheet(
            'QLabel { background-color: rgba(0, 0, 0, 175); color: #FFD400; '
            'font-family: Microsoft YaHei; font-size: 150pt; font-weight: bold; '
            'border: 3px solid #FFD400; border-radius: 24px; }')
        overlay.setText('3')
        overlay.resize(300, 260)
        overlay.show()
        overlay.raise_()
        self._launch_countdown_overlay = overlay
        self._set_launch_countdown_geometry()
        self._room_game_status = 'gaming'
        self._set_game_ui_locked(True)
        timer = QTimer(self)
        timer.setInterval(50)
        timer.timeout.connect(lambda gid=game_id, is_host=host: self._tick_launch_countdown(gid, is_host))
        self._launch_countdown_timer = timer
        self._tick_launch_countdown(game_id, host)
        timer.start()

    def _set_launch_countdown_geometry(self):
        overlay = getattr(self, '_launch_countdown_overlay', None)
        if overlay is None:
            return
        target = self.window()
        overlay.setGeometry(target.width() // 2 - 150, target.height() // 2 - 130, 300, 260)

    def _tick_launch_countdown(self, game_id, host):
        if game_id != self._launch_countdown_game_id:
            return
        remaining = self._launch_countdown_end - time.monotonic()
        if remaining <= 0:
            self._cancel_launch_countdown()
            if host:
                self._perform_host_game_launch(game_id)
            else:
                self._perform_client_game_launch(game_id)
            return
        number = max(1, int(remaining) + (1 if remaining % 1 > 0 else 0))
        overlay = self._launch_countdown_overlay
        if overlay is not None and overlay.text() != str(number):
            overlay.setText(str(number))
            self._play_countdown_sound()

    def _play_countdown_sound(self):
        """Play a short clock-like tick without depending on external assets."""
        try:
            import math
            import struct
            from PyQt5.QtCore import QBuffer, QByteArray, QIODevice
            from PyQt5.QtMultimedia import QAudioFormat, QSoundEffect
            effect = getattr(self, '_countdown_sound_effect', None)
            if effect is None:
                effect = self._countdown_sound_effect = QSoundEffect(self)
                sample_rate = 22050
                samples = []
                for i in range(int(sample_rate * 0.075)):
                    envelope = max(0.0, 1.0 - i / (sample_rate * 0.075))
                    value = int(10000 * envelope * math.sin(2 * math.pi * 1500 * i / sample_rate))
                    samples.append(struct.pack('<h', value))
                pcm = b''.join(samples)
                wav = (b'RIFF' + struct.pack('<I', 36 + len(pcm)) + b'WAVEfmt ' +
                       struct.pack('<IHHIIHH', 16, 1, 1, sample_rate, sample_rate * 2, 2, 16) +
                       b'data' + struct.pack('<I', len(pcm)) + pcm)
                audio_format = QAudioFormat()
                audio_format.setCodec('audio/pcm')
                audio_format.setSampleRate(sample_rate)
                audio_format.setChannelCount(1)
                audio_format.setSampleSize(16)
                audio_format.setSampleType(QAudioFormat.SignedInt)
                audio_format.setByteOrder(QAudioFormat.LittleEndian)
                buffer = QBuffer(self)
                buffer.setData(QByteArray(wav))
                buffer.open(QIODevice.ReadOnly)
                effect.setSourceDevice(buffer, QtCore.QUrl('audio:countdown-tick'), audio_format)
                effect.setVolume(0.65)
                self._countdown_sound_buffer = buffer
            effect.play()
        except Exception:
            QApplication.beep()

    def _cancel_launch_countdown(self):
        timer = getattr(self, '_launch_countdown_timer', None)
        if timer is not None:
            timer.stop()
            timer.deleteLater()
        self._launch_countdown_timer = None
        overlay = getattr(self, '_launch_countdown_overlay', None)
        if overlay is not None:
            overlay.deleteLater()
        self._launch_countdown_overlay = None
        self._launch_countdown_game_id = None

    def _perform_host_game_launch(self, game_id):
        try:
            self._log_multiplayer_runtime_files(game_id)
            config = dict(self._collect_room_settings())
            self._save_last_room_settings(config)
            self.game_start_requested.emit(config)
            self._log_multiplayer_key_report(game_id)
            self._launch_syringe_with_diagnostics(game_id)
        except Exception as exc:
            self._restore_waiting_after_start_failure()
            _msg_critical(self, "错误", f"启动游戏失败: {exc}")
            return
        if self._room_server:
            self._room_server.broadcast_to_all({
                'type': 'game_launch',
                'game_id': game_id,
            })
        self._pending_game_id = None
        self._start_game_process_monitor()

    def _perform_client_game_launch(self, game_id):
        if game_id != getattr(self, '_prepared_client_game_id', None):
            return
        self._prepared_client_game_id = None
        try:
            self._log_multiplayer_runtime_files(game_id)
            config = dict(self._room_settings or {})
            self.game_start_requested.emit(config)
            self._log_multiplayer_key_report(game_id)
            self._launch_syringe_with_diagnostics(game_id)
            self._start_game_process_monitor()
        except Exception as exc:
            self._on_room_waiting()
            _msg_critical(self, '错误', f'启动游戏失败: {exc}')

    def _log_multiplayer_key_report(self, game_id):
        try:
            report, rules_bytes, rules_sha256 = calculate_np2_key_report(self.realpath)
            doc_dir = os.path.join(self.realpath, 'doc')
            os.makedirs(doc_dir, exist_ok=True)
            token = re.sub(r'[^A-Za-z0-9_-]', '_', str(game_id))
            stamp = time.strftime('%Y%m%d_%H%M%S')
            rules_path = os.path.join(
                doc_dir, f'RULESMD_{token}_{stamp}_{time.time_ns()}.ini')
            with open(rules_path, 'xb') as stream:
                stream.write(rules_bytes)
            logging.info('[MP][KEY_CALCULATION]\n%s', report)
            logging.info('[MP][RULESMD_EXTRACTED] path=%s size=%s sha256=%s',
                         rules_path, len(rules_bytes), rules_sha256)
        except Exception:
            logging.exception('[MP][KEY_CALCULATION] failed before game launch')

    def _log_multiplayer_runtime_files(self, game_id):
        """Log the exact files Syringe will see for post-mortem comparison."""
        paths = [
            os.path.join(self.realpath, 'gamemd.exe'),
            os.path.join(self.realpath, 'CnCNet-Spawner-NP2.dll'),
            os.path.join(self.realpath, 'spawn.ini'),
            os.path.join(self.realpath, 'spawnmap.ini'),
            os.path.join(self.realpath, 'DEBUG.txt'),
        ]
        records = []
        for path in paths:
            try:
                with open(path, 'rb') as stream:
                    digest = hashlib.sha256(stream.read()).hexdigest()
                records.append({'path': path, 'sha256': digest,
                                'size': os.path.getsize(path)})
            except OSError as exc:
                records.append({'path': path, 'error': str(exc)})
        logging.info('[MP][RUNTIME_FILES] game_id=%s files=%s', game_id, records)

    def _launch_syringe_with_diagnostics(self, game_id):
        """Launch Syringe with a real PID and durable evidence path."""
        syringe = os.path.join(self.realpath, 'Syringe.exe')
        # Keep the target argument relative to cwd: this is the exact form
        # used by the historical launcher and avoids changing Syringe's
        # executable-relative DLL/config lookup rules.
        target = 'gamemd.exe'
        # -LOG is diagnostic only and matches the official CnCNet launch;
        # keep the current NP2-compatible argument set otherwise.
        command = f'Syringe.exe "{target}" -SPAWN -LOG'
        try:
            connection = self._room_server if self._is_host else self._room_client
            if connection is not None:
                self._re_evidence_pending[str(game_id)] = {
                    'expected': set(self._room_players) - {self._my_player_id},
                    'local_player_id': self._my_player_id,
                    'connection': connection,
                    'participants': len(self._room_players),
                    'player_names': {pid: info.get('name', pid) for pid, info in self._room_players.items()},
                    'ready': {}, 'requested': set(),
                    'mismatch_observed': False,
                    'collection_closed': False,
                }
                self._re_evidence_received.setdefault(
                    str(game_id), {'bundles': {}, 'metadata': {}})
            syringe_env = os.environ.copy()
            record_re_enabled = bool(getattr(self, '_room_record_re_for_game', False))
            syringe_env['WAW_ENABLE_FUCK_RE'] = '1' if record_re_enabled else '0'
            proc = launch_syringe(self.realpath, command, env=syringe_env)
        except Exception:
            logging.exception('[MP][LAUNCH] failed command=%s cwd=%s', command, self.realpath)
            raise
        self._syringe_process = proc
        self._mp_runtime_game_id = str(game_id)
        stamp = time.strftime('%Y%m%d_%H%M%S')
        self._mp_runtime_log = os.path.join(
            self.realpath, 'doc', f'mp_runtime_{game_id}_{stamp}.jsonl')
        self._mp_key_input_evidence = None
        logging.info('[MP][LAUNCH] pid=%s command=%s cwd=%s runtime_log=%s',
                     proc.pid, command, self.realpath, self._mp_runtime_log)
        append_snapshot(self._mp_runtime_log, {
            'event': 'launch', 'timestamp': time.time(), 'game_id': str(game_id),
            'syringe_pid': proc.pid, 'command': command, 'cwd': self.realpath,
            'record_re_enabled': record_re_enabled,
        })
        try:
            network = {}
            for name, command_line in (
                    ('ipconfig', ['ipconfig', '/all']),
                    ('routes', ['route', 'print']),
                    ('udp1234', ['netstat', '-ano', '-p', 'udp'])):
                try:
                    result = subprocess.run(
                        command_line, capture_output=True, text=True,
                        errors='replace', timeout=5, cwd=self.realpath,
                        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                    network[name] = {'returncode': result.returncode,
                                     'stdout': result.stdout[-20000:],
                                     'stderr': result.stderr[-4000:]}
                except subprocess.TimeoutExpired as exc:
                    network[name] = {
                        'timeout': True, 'timeout_seconds': 5,
                        'stdout': str(exc.stdout or '')[-20000:],
                        'stderr': str(exc.stderr or '')[-4000:],
                    }
                    logging.warning(
                        '[MP][DIAGNOSTIC] network context command timed out '
                        'name=%s command=%s timeout_seconds=5', name,
                        command_line)
                except OSError as exc:
                    network[name] = {'error': str(exc), 'errno': exc.errno}
                    logging.warning(
                        '[MP][DIAGNOSTIC] network context command failed '
                        'name=%s command=%s error=%s', name, command_line, exc)
            append_snapshot(self._mp_runtime_log, {
                'event': 'network-context', 'timestamp': time.time(),
                'game_id': str(game_id), 'network': network,
            })
        except Exception as exc:
            logging.warning('[MP][DIAGNOSTIC] network context collection failed: %s', exc)
        runtime_log = self._mp_runtime_log
        game_root = self.realpath

        def record_key_inputs():
            try:
                evidence = key_input_evidence(game_root)
                append_snapshot(runtime_log, {
                    'event': 'key-inputs', 'timestamp': time.time(),
                    'game_id': str(game_id), 'evidence': evidence,
                })
                logging.info('[MP][KEY_INPUTS] game_id=%s scenario_sha256=%s '
                             'scenario_crc32=%s candidates=%s containers=%s '
                             'input_error=%s', game_id,
                             evidence.get('scenario_sha256'),
                             evidence.get('scenario_crc32'),
                             evidence.get('candidates'), evidence.get('containers'),
                             evidence.get('input_error'))
                if self._mp_runtime_log == runtime_log:
                    self._mp_key_input_evidence = evidence
            except Exception:
                logging.exception('[MP][KEY_INPUTS] collection failed')

        threading.Thread(target=record_key_inputs, daemon=True).start()

    def _write_multiplayer_spawn_map(self, map_section, auto_repair=False, mode_ini_file=None):
        """Build the local spawnmap.ini from the installed map package."""
        if not map_section:
            raise ValueError('缺少地图标识')
        try:
            local_entry = next((item for item in self.map_list
                                if item.get('section') == map_section and item.get('is_local')), None)
            if local_entry:
                raw = read_local_map(local_entry)
                if not raw:
                    raise FileNotFoundError(f'无法读取自制地图: {map_section}.yrm')
                mode_ini_bytes = None
                if mode_ini_file and self.mix99:
                    try:
                        mode_ini_bytes = self.mix99.extract_raw(mode_ini_file)
                    except (KeyError, AttributeError):
                        logging.warning('[MultiPlayerWindow] mode INI not found in mix99: %s', mode_ini_file)
                out_path = os.path.join(self.realpath, 'spawnmap.ini')
                with open(out_path, 'wb') as stream:
                    stream.write(apply_map_directives(raw, auto_repair, mode_ini_bytes=mode_ini_bytes))
                return out_path
            mix_maps = self._get_mix_maps()
            if not mix_maps or not hasattr(mix_maps, 'hash_map'):
                raise FileNotFoundError('地图包不可用')
            entry = None
            for filename in (f'{map_section}.map', f'{map_section}.yrm'):
                key = mix_maps.filename_to_key(filename)
                if key in mix_maps.hash_map:
                    entry = mix_maps.hash_map[key]
                    break
            if entry is None:
                raise FileNotFoundError(f'未找到地图文件: {map_section}.map/.yrm')
            raw = mix_maps.read(entry)
            out_path = os.path.join(self.realpath, 'spawnmap.ini')
            mode_ini_bytes = None
            if mode_ini_file and self.mix99:
                try:
                    mode_ini_bytes = self.mix99.extract_raw(mode_ini_file)
                except (KeyError, AttributeError):
                    logging.warning('[MultiPlayerWindow] mode INI not found in mix99: %s', mode_ini_file)
            output = apply_map_directives(raw, auto_repair, mode_ini_bytes=mode_ini_bytes)
            with open(out_path, 'wb') as stream:
                stream.write(output)
            return out_path
        except Exception as exc:
            logging.warning('[MultiPlayerWindow] 生成多人 spawnmap.ini 失败: %s', exc)
            raise

    def _generate_multiplayer_spawn_ini_legacy(self, map_entry):
        """
        为多人游戏生成所有玩家的 spawn.ini
        返回 {player_id: spawn_ini_content_str}
        """
        try:
            players_ordered = list(self._room_players.items())
            total_players = len(players_ordered)
            active_ai = [cfg for cfg in self._collect_ai_slot_configs()
                         if cfg.get('slot', '无') != '无']
            total_participants = total_players + len(active_ai)

            if not players_ordered:
                _msg_warning(self, "错误", "房间内没有玩家")
                return None

            # 收集选项
            cb = self._option_checks
            short_game = 'True' if cb.get('快速游戏') and cb['快速游戏'].isChecked() else 'False'
            mcv_redeploy = 'True' if cb.get('基地重新部署') and cb['基地重新部署'].isChecked() else 'False'
            multi_engineer = 'True' if cb.get('多位工程师') and cb['多位工程师'].isChecked() else 'False'
            superweapons = 'True' if cb.get('超级武器') and cb['超级武器'].isChecked() else 'False'
            build_off_ally = 'True' if cb.get('于盟友基地建设') and cb['于盟友基地建设'].isChecked() else 'False'
            crates = 'True' if cb.get('升级工具箱') and cb['升级工具箱'].isChecked() else 'False'
            game_speed = self._speed_slider.value()
            credits_val = 10000 + self._funds_slider.value() * 5000
            unit_count = self._troops_slider.value()

            mode_id = self._room_mode_combo.currentData()
            game_mode_val = int(mode_id) if mode_id else 3
            mode_ini_file = ''
            if mode_id and mode_id in self.battle_modes:
                mode_ini_file = self.battle_modes[mode_id].get('ini_file', '')

            seed = random.randint(0, 2**31 - 1)
            shared_game_id = random.randint(10000, 99999)
            map_section = map_entry['section']
            map_name = map_entry['name']

            # Multiplayer normally loads the map directly from MIX. Create a
            # local override containing the selected mode rules.
            auto_repair = bool(cb.get('自动维修建筑') and cb['自动维修建筑'].isChecked())
            self._write_multiplayer_spawn_map(map_section, auto_repair, mode_ini_file)

            participant_configs = [info.get('config', {}) for _, info in players_ordered] + active_ai

            # 解析颜色分配
            all_color_indices = set(color_mapping.values())
            used_color_indices = set()
            player_colors = {}  # {player_idx: color_index}

            # 先处理明确颜色
            for idx, config in enumerate(participant_configs):
                color_val = config.get('color', '随机')
                if color_val in color_list:
                    color_val = color_list_to_text.get(color_val, '随机')
                if color_val and color_val != '随机':
                    if color_val in color_mapping:
                        cidx = color_mapping[color_val]
                        player_colors[idx] = cidx
                        used_color_indices.add(cidx)

            # 再处理随机颜色
            available = list(all_color_indices - used_color_indices)
            random.shuffle(available)
            for idx in range(total_participants):
                if idx not in player_colors:
                    if available:
                        player_colors[idx] = available.pop()
                    else:
                        player_colors[idx] = random.choice(list(all_color_indices))

            # 解析位置分配
            map_capacity = int(map_entry.get('maxplayers', total_participants))
            if total_participants > map_capacity:
                raise ValueError(
                    f'当前共有 {total_participants} 名参与者，地图最多支持 {map_capacity} 名')
            requested_positions = [cfg.get('position', '随机') for cfg in participant_configs]
            explicit_positions = [value for value in requested_positions if value != '随机']
            duplicate_positions = sorted({
                value for value in explicit_positions if explicit_positions.count(value) > 1
            })
            if duplicate_positions:
                raise ValueError(f'出生点重复：{", ".join(duplicate_positions)}')
            resolved_positions = _resolve_spawn_locations(requested_positions, map_capacity)
            player_positions = dict(enumerate(resolved_positions))

            # 解析国家
            player_countries = {}
            for idx, config in enumerate(participant_configs):
                country_name = config.get('country', '随机')
                if country_name == '随机':
                    random_name = random.choice(self._room_random_country_pool())
                    cid = int(self.country_mapping.get(random_name, {}).get('id', 0))
                else:
                    try:
                        cid = int(self.country_mapping.get(country_name, {}).get('id', 0))
                    except Exception:
                        cid = 0
                player_countries[idx] = cid

            # 解析小队/联盟
            player_teams = {}
            for idx, config in enumerate(participant_configs):
                team = config.get('team', '无')
                player_teams[idx] = team

            # 获取房主虚拟 IP
            host_ip = self._my_n2n_ip or '127.0.0.1'

            # 为每个玩家生成各自的 spawn.ini
            result = {}
            for my_idx, (pid, info) in enumerate(players_ordered):
                is_this_host = (pid == self._my_player_id and self._is_host)
                lines = []
                lines.append('[Settings]')
                lines.append(f'Name={info["name"]}')
                lines.append('Scenario=spawnmap.ini')

                mode_display = '标准'
                if mode_id and mode_id in self.battle_modes:
                    mode_display = self.battle_modes[mode_id].get('display_name', '标准')
                lines.append(f'UIGameMode={mode_display}')
                lines.append(f'UIMapName={map_name}')
                lines.append(f'MapID={map_section}')
                lines.append(f'PlayerCount={total_players}')
                lines.append(f'Side={player_countries[my_idx]}')
                lines.append('IsSpectator=False')
                lines.append(f'Color={player_colors[my_idx]}')
                lines.append('CustomLoadScreen=Resources/l600s11.pcx')
                lines.append(f'AIPlayers={len(active_ai)}')
                lines.append(f'Seed={seed}')
                lines.append('DeterministicRNG=No')
                lines.append(f'DeterministicRNGSeed={seed}')
                lines.append('FrameSendRate=2')
                lines.append('Protocol=0')
                lines.append(f'GameID={shared_game_id}')
                lines.append(f'Host={"True" if is_this_host else "False"}')
                lines.append(f'Port={MULTIPLAYER_GAME_PORT}')
                lines.append(f'ShortGame={short_game}')
                lines.append(f'MCVRedeploy={mcv_redeploy}')
                lines.append(f'MultiEngineer={multi_engineer}')
                lines.append('AlliesAllowed=True')
                lines.append('BridgeDestroy=True')
                lines.append(f'BuildOffAlly={build_off_ally}')
                lines.append('Ra2Mode=False')
                lines.append('DisableGameSpeed=False')
                lines.append(f'Crates={crates}')
                lines.append('AutoSaveInterval=0')
                lines.append(f'Credits={credits_val}')
                lines.append(f'UnitCount={unit_count}')
                lines.append(f'GameSpeed={6 - game_speed}')
                lines.append('Bases=Yes')
                lines.append('FogOfWar=No')
                lines.append('SidebarHack=Yes')
                lines.append('ReconnectTimeout=2800')
                lines.append(f'Superweapons={superweapons}')
                lines.append('AINamesByDifficulty=Yes')
                lines.append('Observer.ShowAIOnSidebar=Yes')
                lines.append('SpecialHouseIsAlly=No')
                lines.append('DefeatedBecomesObserver=Yes')
                lines.append(f'GameMode={game_mode_val}')
                if mode_ini_file:
                    lines.append(f'MPModeIni={mode_ini_file}')
                lines.append('')

                # Tunnel.Port=0 关闭 CnCNet 中继；Settings.Port 是本机 UDP 监听端口。
                lines.append('[Tunnel]')
                lines.append('Ip=0.0.0.0')
                lines.append('Port=0')
                lines.append('')

                # 每份配置都把本机放在 Multi1，其余真人随后，AI 最后。
                perspective_order = ([my_idx]
                                     + [idx for idx in range(total_players) if idx != my_idx]
                                     + list(range(total_players, total_participants)))

                # HouseHandicaps
                lines.append('[HouseHandicaps]')
                difficulty_values = {
                    '上将：冷酷凶残': 0,
                    '中校：久经沙场': 1,
                    '士官：初出茅庐': 2,
                    # Compatibility with room data created before the labels
                    # were corrected.
                    '冷酷：困难上将': 0,
                    '困难：冷酷凶残': 0,
                    '中等：久经沙场': 1,
                }
                for house_idx, participant_idx in enumerate(perspective_order[1:], start=2):
                    # 只对 AI 写难度，真人玩家不写（写了会导致引擎把真人 House 当 AI 初始化，进游戏崩溃）
                    if participant_idx >= total_players:
                        handicap = difficulty_values.get(
                            active_ai[participant_idx - total_players].get('slot'), 1)
                        lines.append(f'Multi{house_idx}={handicap}')
                lines.append('')

                # HouseCountries
                lines.append('[HouseCountries]')
                for house_idx, participant_idx in enumerate(perspective_order[1:], start=2):
                    if participant_idx >= total_players:
                        lines.append(f'Multi{house_idx}={player_countries[participant_idx]}')
                lines.append('')

                # HouseColors
                lines.append('[HouseColors]')
                for house_idx, participant_idx in enumerate(perspective_order[1:], start=2):
                    if participant_idx >= total_players:
                        lines.append(f'Multi{house_idx}={player_colors[participant_idx]}')
                lines.append('')

                team_groups = {}
                for house_idx, participant_idx in enumerate(perspective_order, start=1):
                    team = player_teams.get(participant_idx, '无')
                    if team not in ('', '无', '随机'):
                        team_groups.setdefault(team, []).append(house_idx)
                number_words = ('One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven')
                for members in team_groups.values():
                    if len(members) < 2:
                        continue
                    for member in members:
                        lines.append(f'[Multi{member}_Alliances]')
                        allies = [other - 1 for other in members if other != member]
                        for word, ally in zip(number_words, allies):
                            lines.append(f'HouseAlly{word}={ally}')
                        lines.append('')

                # SpawnLocations
                lines.append('[SpawnLocations]')
                for house_idx, participant_idx in enumerate(perspective_order, start=1):
                    lines.append(f'Multi{house_idx}={player_positions[participant_idx]}')
                lines.append('')

                # [OtherN] 段：每个其他玩家独立一个段（真实 YR 引擎格式，来自 CnCNet spawn.ini 实测）
                # n2n 直连：每个对方的虚拟 IP + 与其 Settings.Port 一致的 UDP 端口。
                other_idx = 1
                for participant_idx in perspective_order[1:total_players]:
                    other_pid, other_info = players_ordered[participant_idx]
                    if participant_idx == my_idx:
                        continue
                    other_ip = other_info.get('ip', host_ip)
                    other_name = other_info.get('name', f'Player{other_idx}')
                    other_side = player_countries[participant_idx]
                    other_color = player_colors[participant_idx]
                    lines.append(f'[Other{other_idx}]')
                    lines.append(f'Name={other_name}')
                    lines.append(f'Side={other_side}')
                    lines.append('IsSpectator=False')
                    lines.append(f'Color={other_color}')
                    lines.append(f'Ip={other_ip}')
                    lines.append(f'Port={MULTIPLAYER_GAME_PORT}')
                    lines.append('')
                    other_idx += 1

                result[pid] = '\n'.join(lines)

            return result

        except Exception as e:
            logging.error(f'[MultiPlayerWindow] 生成多人 spawn.ini 失败: {e}')
            _msg_warning(self, "错误", f"生成游戏配置失败: {e}")
            return None

    def _generate_multiplayer_spawn_ini(self, map_entry, save_name=None):
        """Generate the authoritative per-player spawn.ini set."""
        try:
            capacity = int(map_entry.get('maxplayers', self._current_room_maxplayers))
            if self._reset_out_of_range_room_positions(capacity):
                self._refresh_player_grid()
            players = [
                {
                    'player_id': pid,
                    'name': info.get('name', pid),
                    'ip': info.get('ip', ''),
                    'config': self._normalize_spawn_config(info.get('config', {})),
                }
                for pid, info in self._room_players.items()
            ]
            active_ai = [
                self._normalize_spawn_config(config, include_slot=True)
                for config in self._collect_ai_slot_configs()
                if config.get('slot', '无') != '无'
            ]
            for player in players:
                player['config']['is_spectator'] = bool(player['config'].get('is_spectator', False))
            if not players:
                raise ValueError('房间内没有玩家')

            mode_id = self._room_mode_combo.currentData()
            mode_info = self.battle_modes.get(mode_id, {}) if mode_id else {}
            options = self._option_checks
            spawn_settings = {
                'scenario': 'spawnmap.ini',
                'save_game_name': save_name,
                'map_name': map_entry.get('name', ''),
                'map_section': map_entry.get('section', ''),
                'map_maxplayers': int(map_entry.get('maxplayers', len(players) + len(active_ai))),
                'game_mode': int(mode_id) if mode_id else 3,
                'mode_display': mode_info.get('display_name', '标准'),
                'mode_ini_file': mode_info.get('ini_file', ''),
                'host_ip': self._my_n2n_ip or '127.0.0.1',
                'host_player_id': self._my_player_id,
                'short_game': self._checked_option(options, '快速游戏'),
                'mcv_redeploy': self._checked_option(options, '基地重新部署'),
                'multi_engineer': self._checked_option(options, '多位工程师'),
                'superweapons': self._checked_option(options, '超级武器'),
                'build_off_ally': self._checked_option(options, '于盟友基地建设'),
                'crates': self._checked_option(options, '升级工具箱'),
                'game_speed': 6 - self._speed_slider.value(),
                'credits': 10000 + self._funds_slider.value() * 5000,
                'unit_count': self._troops_slider.value(),
            }
            self._write_multiplayer_spawn_map(
                spawn_settings['map_section'],
                self._checked_option(options, '自动维修建筑') == 'True',
                spawn_settings['mode_ini_file'],
            )
            country_ids = {
                name: int(info.get('id', 0))
                for name, info in self.country_mapping.items()
            }
            if not validate_multiplayer_port(MULTIPLAYER_GAME_PORT, '0.0.0.0'):
                _msg_warning(self, '启动失败', f'UDP 端口 {MULTIPLAYER_GAME_PORT} 已被占用，请关闭残留游戏后重试')
                return None
            return build_spawn_ini_contents(
                players,
                active_ai,
                country_ids,
                color_mapping,
                spawn_settings,
            )
        except Exception as exc:
            logging.error('[MultiPlayerWindow] 生成多人 spawn.ini 失败: %s', exc)
            _msg_warning(self, "错误", f"生成游戏配置失败: {exc}")
            return None

    @staticmethod
    def _checked_option(options, name):
        checkbox = options.get(name)
        return 'True' if checkbox and checkbox.isChecked() else 'False'

    @staticmethod
    def _normalize_spawn_config(config, include_slot=False):
        normalized = dict(config)
        color = normalized.get('color', '随机')
        if color in color_list:
            normalized['color'] = color_list_to_text.get(color, '随机')
        if include_slot:
            normalized['slot'] = config.get('slot', '中校：久经沙场')
        return normalized

    # ============================================================
    # 大厅聊天
    # ============================================================

    def _on_send_lobby_chat(self):
        """发送大厅聊天消息（广播给所有大厅玩家）"""
        text = self._lobby_chat_input.text().strip()
        if not text:
            return
        from launcher_lib.core.moderation import moderation_error
        text = text[:1000]
        error = moderation_error(self.player_name, nickname=True) or moderation_error(text)
        if error:
            self._add_lobby_chat_system_msg(error)
            return
        self._lobby_chat_input.clear()
        # 本地回显
        self._add_lobby_chat_msg(self.player_name, text)
        # 通过 GameLobbyDiscovery 广播
        if hasattr(self, '_game_lobby_discovery') and self._game_lobby_discovery:
            self._game_lobby_discovery.send_lobby_chat(text)

    def _on_lobby_chat_received(self, player_name, text):
        """收到大厅聊天消息"""
        # 过滤自己发的（已本地回显）
        if player_name == self.player_name:
            return
        self._add_lobby_chat_msg(player_name, text)

    def _add_lobby_chat_msg(self, name, text):
        """添加消息到大厅聊天显示区"""
        import time as _time
        timestamp = _time.strftime('%H:%M:%S')
        avatar_uri = self._lobby_avatar_data_uri(name)
        self._lobby_chat_display.append(
            '<table cellspacing="0" cellpadding="0"><tr>'
            '<td valign="middle" style="padding-right:6px;">'
            f'<img src="{avatar_uri}" width="24" height="24">'
            '</td><td valign="middle">'
            f'<span style="color:#FFD400;">[{timestamp}] {html.escape(str(name))}:</span> '
            f'{html.escape(text)}'
            '</td></tr></table>')

    def _add_lobby_chat_system_msg(self, text):
        """添加系统消息到大厅聊天显示区"""
        import time as _time
        timestamp = _time.strftime('%H:%M:%S')
        self._lobby_chat_display.append(
            f'<span style="color:#888888;">[{timestamp}] [系统] {html.escape(text)}</span>')

    # ============================================================
    # 聊天
    # ============================================================

    def _on_send_chat(self):
        """发送聊天消息"""
        text = self._chat_input.text().strip()
        if not text:
            return
        text = text[:1000]
        self._chat_input.clear()

        # 显示自己的消息
        self._add_chat_msg(self.player_name, text)

        # 发送
        if self._is_host and self._room_server:
            # 房主广播
            self._room_server.broadcast_to_all({
                'type': 'chat_broadcast',
                'player_name': self.player_name,
                'text': text,
            })
        elif self._room_client:
            self._room_client.send_chat(text)

    def _on_chat_received(self, player_name, text):
        """收到聊天消息"""
        logging.info(f'[MultiPlayerWindow] 聊天: {player_name}: {text}')
        # 客户端不发本地回显（已在 _on_send_chat 中显示），避免重复
        if not self._is_host and player_name == self.player_name:
            return
        self._add_chat_msg(player_name, text)
        # 房主需要转发给其他客户端
        if self._is_host and self._room_server:
            self._room_server.broadcast_to_all({
                'type': 'chat_broadcast',
                'player_name': player_name,
                'text': text,
            })

    def _add_chat_msg(self, name, text):
        """添加聊天消息到显示区"""
        timestamp = time.strftime('%H:%M:%S')
        self._chat_display.append(
            f'<span style="color:#FFD400;">[{timestamp}] {html.escape(str(name))}:</span> {html.escape(text)}')

    def _add_chat_system_msg(self, text):
        """添加系统消息"""
        timestamp = time.strftime('%H:%M:%S')
        self._chat_display.append(
            f'<span style="color:#888888;">[{timestamp}] [系统] {html.escape(text)}</span>')

    # ============================================================
    # 辅助方法
    # ============================================================

    def _find_room_by_ip(self, host_ip):
        """根据房主 IP 在 _available_rooms 中查找房间信息

        _available_rooms 的 key 格式为 host_ip（来自 RoomDiscovery），
        直接通过 key 查找即可。
        """
        return self._available_rooms.get(host_ip, {})

    def _get_my_ip(self):
        """获取本机虚拟 IP（n2n 虚拟 IP）"""
        return self._my_n2n_ip or '127.0.0.1'

    def _get_broadcast_addr(self):
        """根据当前 n2n 虚拟 IP 计算子网广播地址。

        例如 10.140.162.5 → 10.140.162.255
        如果 _my_n2n_ip 为 None，回退到全局广播 255.255.255.255。
        """
        if self._my_n2n_ip:
            parts = self._my_n2n_ip.rsplit('.', 1)
            if len(parts) == 2:
                return parts[0] + '.255'
        return '255.255.255.255'


    def _start_game_process_monitor(self):
        """启动 gamemd.exe 进程监控定时器，每2秒检查一次"""
        if hasattr(self, '_game_proc_timer') and self._game_proc_timer is not None:
            self._game_proc_timer.stop()
        self._game_proc_timer = QTimer(self)
        self._game_proc_timer.setInterval(2000)
        self._game_proc_timer.timeout.connect(self._check_game_process)
        self._game_process_seen = False
        self._next_snapshot_at = 0
        self._game_monitor_started_at = time.monotonic()
        self._game_proc_timer.start()
        logging.info('[MultiPlayerWindow] 游戏进程监控已启动')

    def _check_game_process(self):
        """Schedule scanning and diagnostics outside the GUI thread."""
        if getattr(self, '_game_probe_inflight', False):
            return
        from launcher_lib.core.background_assets import BackgroundAssets
        self._game_probe_inflight = True
        epoch = self._game_monitor_started_at
        def finished(alive, error):
            self._game_probe_inflight = False
            if (error is not None or epoch != self._game_monitor_started_at
                    or getattr(self, '_game_proc_timer', None) is None):
                return
            self._apply_game_process_state(alive)
        BackgroundAssets(self, self._probe_game_process, finished, 'GameProcessProbe')

    def _probe_game_process(self):
        from launcher_lib.utils.game_process import iter_game_processes
        alive = is_game_process_running(game_root=self.realpath)
        runtime_log = getattr(self, '_mp_runtime_log', None)
        if alive and runtime_log and time.monotonic() >= getattr(self, '_next_snapshot_at', 0):
            # Keep frequent process-exit checks cheap. Full diagnostics hash several large files.
            self._next_snapshot_at = time.monotonic() + (10 if self._room_record_re_for_game else 60)
            try:
                import psutil
                root = os.path.normcase(os.path.abspath(self.realpath))
                files = [os.path.join(self.realpath, name) for name in
                         ('gamemd.exe', 'CnCNet-Spawner-NP2.dll', 'spawn.ini', 'spawnmap.ini', 'DEBUG.txt')]
                for proc in iter_game_processes(game_root=self.realpath):
                    exe = proc.exe()
                    if os.path.normcase(os.path.abspath(exe)).startswith(root):
                        snapshot = runtime_snapshot(
                            proc.pid, self.realpath,
                            getattr(self, '_mp_runtime_game_id', ''), files)
                        np2 = snapshot.get('np2', {})
                        key_inputs = getattr(self, '_mp_key_input_evidence', None)
                        if key_inputs and np2.get('available'):
                            snapshot['key_input_matches'] = [
                                item['source'] for item in key_inputs['candidates']
                                if item.get('predicted_key') == np2.get('key')]
                        append_snapshot(runtime_log, snapshot)
                        logging.info('[MP][RUNTIME_SNAPSHOT] pid=%s np2_available=%s '
                                     'np2_reason=%s np2_error=%s raw_game_id=%s '
                                     'rotated_game_id=%s key=%s session=%s frame=%s '
                                     'peers=%s tunnel=%s:%s tunnel_id=%s '
                                     'ignore_source_port=%s key_input_matches=%s '
                                     'connections=%s process_error=%s',
                                     proc.pid, np2.get('available'),
                                     np2.get('reason'), np2.get('error'),
                                     np2.get('raw_game_id'), np2.get('rotated_game_id'),
                                     np2.get('key'), np2.get('session'), np2.get('frame'),
                                     np2.get('peers'), np2.get('tunnel_ip'),
                                     np2.get('tunnel_port'), np2.get('tunnel_id'),
                                     np2.get('ignore_source_port'),
                                     snapshot.get('key_input_matches'), snapshot.get('connections'),
                                     snapshot.get('process_error'))
                        try:
                            syringe_log = os.path.join(self.realpath, 'syringe.log')
                            with open(syringe_log, 'r', encoding='utf-8', errors='replace') as stream:
                                stream.seek(max(0, os.path.getsize(syringe_log) - 12000))
                                append_snapshot(runtime_log, {
                                    'event': 'syringe-log-tail', 'timestamp': time.time(),
                                    'game_id': getattr(self, '_mp_runtime_game_id', ''),
                                    'tail': stream.read(),
                                })
                        except OSError:
                            pass
            except Exception:
                logging.exception('[MP][DIAGNOSTIC] process snapshot failed')

        return alive

    def _apply_game_process_state(self, alive):
        state = process_monitor_state(
            alive,
            getattr(self, '_game_process_seen', False),
            time.monotonic() - getattr(self, '_game_monitor_started_at', time.monotonic()),
        )
        if state == 'running':
            self._game_process_seen = True
            return
        if state == 'waiting':
            return
        if state in ('ended', 'failed'):
            # 进程消失，游戏结束
            if hasattr(self, '_game_proc_timer') and self._game_proc_timer is not None:
                self._game_proc_timer.stop()
                self._game_proc_timer.deleteLater()
                self._game_proc_timer = None
            if state == 'failed':
                logging.warning('[MultiPlayerWindow] 启动后未检测到当前目录的 gamemd.exe')
                self._add_chat_system_msg("未检测到游戏进程，请检查启动日志。")
            self._on_game_process_ended()

    def _reset_start_positions_after_match(self):
        """Reset the authoritative room snapshot before reopening room controls."""
        if not self._is_host:
            return
        for info in self._room_players.values():
            info['config'] = dict(info.get('config', {}), position='随机')
        # Reset only human rows. AI positions remain as configured for the last
        # match and continue to come from _ai_slot_configs.
        for row_index, row in enumerate(self._slot_rows):
            assigned = (self._slot_assignments[row_index]
                        if row_index < len(self._slot_assignments) else None)
            if assigned is None or assigned not in self._room_players:
                continue
            combo = row['position']
            blocked = combo.blockSignals(True)
            try:
                combo.setCurrentIndex(0)
            finally:
                combo.blockSignals(blocked)
        self._refresh_player_grid()
        # player_list includes both human configs and the complete AI snapshot.
        self._broadcast_player_list()

    def _archive_multiplayer_runtime_artifacts(self, game_id):
        """Copy per-match diagnostics before the next launch can overwrite them."""
        if not game_id:
            return
        token = re.sub(r'[^A-Za-z0-9_.-]', '_', str(game_id))
        archive_dir = os.path.join(self.realpath, 'doc', 'mp_evidence', token)
        try:
            os.makedirs(archive_dir, exist_ok=True)
            copied = []
            missing = []
            for name in ('DEBUG.txt', 'syringe.log', 'except.txt', 'spawn.ini', 'spawnmap.ini'):
                source = os.path.join(self.realpath, name)
                destination = os.path.join(archive_dir, name)
                if os.path.isfile(source):
                    shutil.copy2(source, destination)
                    copied.append(name)
                else:
                    missing.append(name)
            logging.info('[MP][EVIDENCE_ARCHIVE] game_id=%s dir=%s copied=%s missing=%s',
                         game_id, archive_dir, copied, missing)
        except Exception:
            logging.exception('[MP][EVIDENCE_ARCHIVE] failed game_id=%s dir=%s',
                              game_id, archive_dir)

    def _on_game_process_ended(self):
        """游戏进程结束后的处理"""
        logging.info('[MultiPlayerWindow] gamemd.exe 进程已结束，游戏结束')
        ended_match_id = str(getattr(self, '_mp_runtime_game_id', ''))
        pending = getattr(self, '_re_evidence_pending', {})
        if ended_match_id in pending:
            self._announce_completed_re_evidence(ended_match_id)
        runtime_log = getattr(self, '_mp_runtime_log', None)
        syringe = getattr(self, '_syringe_process', None)
        self._archive_multiplayer_runtime_artifacts(ended_match_id)
        if runtime_log:
            try:
                syringe_log = os.path.join(self.realpath, 'syringe.log')
                syringe_tail = ''
                syringe_archive = None
                syringe_sha256 = None
                syringe_size = None
                try:
                    with open(syringe_log, 'r', encoding='utf-8', errors='replace') as stream:
                        stream.seek(0, os.SEEK_END)
                        syringe_size = stream.tell()
                        stream.seek(max(0, syringe_size - 30000), os.SEEK_SET)
                        syringe_tail = stream.read()
                    with open(syringe_log, 'rb') as stream:
                        syringe_sha256 = hashlib.sha256(stream.read()).hexdigest()
                    token = re.sub(r'[^A-Za-z0-9_.-]', '_', str(ended_match_id))
                    candidate = os.path.join(self.realpath, 'doc', 'mp_evidence', token, 'syringe.log')
                    if os.path.isfile(candidate):
                        syringe_archive = candidate
                except OSError as exc:
                    syringe_tail = f'<unavailable: {exc}>'
                append_snapshot(runtime_log, {
                    'event': 'game-ended', 'timestamp': time.time(),
                    'game_id': getattr(self, '_mp_runtime_game_id', ''),
                    'syringe_pid': getattr(syringe, 'pid', None),
                    'syringe_returncode': syringe.poll() if syringe else None,
                    'syringe_log_tail': syringe_tail,
                    'syringe_log_archive': syringe_archive,
                    'syringe_log_size': syringe_size,
                    'syringe_log_sha256': syringe_sha256,
                })
            except Exception:
                logging.exception('[MP][DIAGNOSTIC] final snapshot failed')
        self._set_game_ui_locked(False)
        if getattr(self, '_room_transport_lost', False):
            self._cleanup_room()
            self._return_to_lobby()
            _msg_warning(self, '房间连接中断', '对局期间与房间断开连接，请重新加入。')
            return
        # A match ending must not tear down the persistent room connection.
        # Keep players and settings, but release last match's starting positions.
        if not self._is_in_room:
            return
        if self._is_host:
            self._reset_start_positions_after_match()
            # 房主：将房间状态改回「等待中」，重新广播
            self._room_game_status = 'waiting'
            if self._room_server:
                self._room_server.set_game_status('waiting')
                self._room_server.reset_ready_states()
            self._update_broadcaster_info()
            if self._room_server:
                self._room_server.broadcast_to_all({'type': 'room_waiting'})
            self._set_room_controls_readonly(False)
            self._refresh_player_grid()
            self._btn_ready.setEnabled(True)
            self._add_chat_system_msg("游戏已结束，已保留房间和玩家，请重新准备下一局。")
            # 重置所有玩家准备状态
            self._reset_all_ready_states()
        else:
            # 客户端：游戏结束，仍留在房间页面
            self._room_game_status = 'waiting'
            self._my_ready = False
            self._btn_ready.setText('准备')
            if hasattr(self, '_set_ready_button_style'):
                self._set_ready_button_style(False)
            self._refresh_player_grid()
            self._btn_ready.setEnabled(True)
            self._add_chat_system_msg("游戏已结束，已返回房间")
        self._sync_room_metric_timers()

    def _set_game_ui_locked(self, locked):
        """Visually and functionally lock the launcher while a match runs."""
        if locked:
            self._stop_ready_prompt()
        from launcher_lib.ui.ingame_speaker_hotkey import InGameSpeakerHotkey
        shortcut = getattr(self, '_ingame_speaker_shortcut', None)
        if locked and shortcut is None:
            config = getattr(self.window(), 'user_config', None)
            speaker_hotkey = config.get('ingame_speaker_hotkey', 'Shift+O') if config else 'Shift+O'
            shortcut = self._ingame_speaker_shortcut = InGameSpeakerHotkey(self, speaker_hotkey)
        if shortcut is not None:
            shortcut.set_active(locked)
        if locked:
            self._pause_room_metrics()
            from PyQt5.QtWidgets import QGraphicsOpacityEffect
            effect = QGraphicsOpacityEffect(self)
            effect.setOpacity(0.42)
            self._game_ui_opacity_effect = effect
            self.setGraphicsEffect(effect)
            self.setEnabled(False)
        else:
            self.setEnabled(True)
            self.setGraphicsEffect(None)
            self._game_ui_opacity_effect = None

    def _on_ai_slot_changed(self):
        """AI槽位配置变更时，保存配置并广播"""
        if not self._is_host:
            return
        self._ai_slot_configs = self._collect_ai_slot_configs()
        self._broadcast_settings()
        self._update_broadcaster_info()
        self._update_start_button_state()
        self._reset_all_ready_states()

    def _on_slot_type_changed(self, changed_combo=None):
        """When the host selects “无” on a player row, kick that player."""
        if not self._is_host or self._room_game_status != 'waiting':
            return
        if changed_combo is not None:
            for row_index, row_widgets in enumerate(self._slot_rows):
                if row_widgets.get('slot_combo') is not changed_combo:
                    continue
                player_id = self._slot_assignments[row_index] if row_index < len(self._slot_assignments) else None
                if player_id is not None and (player_id == self._my_player_id or changed_combo.currentText() != '无'):
                    return
                break
        if changed_combo is not None and changed_combo.currentText() == '\u65e0':
            for row_index, row_widgets in enumerate(self._slot_rows):
                if row_widgets.get('slot_combo') is not changed_combo:
                    continue
                if row_index < len(self._slot_assignments):
                    player_id = self._slot_assignments[row_index]
                    if player_id and player_id != self._my_player_id:
                        server = getattr(self, '_room_server', None)
                        if server is not None:
                            logging.info('[MultiPlayerWindow] Host kicked player from slot: %s', player_id)
                            server.kick_player(player_id)
                        else:
                            logging.warning('[MultiPlayerWindow] Cannot kick player %s: room server unavailable', player_id)
                        return
                break
        if changed_combo is not None and changed_combo.currentText() != '无':
            for row_index, row_widgets in enumerate(self._slot_rows):
                if row_widgets.get('slot_combo') is not changed_combo:
                    continue
                previous = next((cfg for cfg in self._ai_slot_configs
                                 if cfg and cfg.get('row_index') == row_index), None)
                if previous is None or previous.get('slot', '无') == '无':
                    team_combo = row_widgets['team']
                    blocked = team_combo.blockSignals(True)
                    team_combo.setCurrentText('D')
                    team_combo.blockSignals(blocked)
                break
        self._ai_slot_configs = self._collect_ai_slot_configs()
        self._refresh_player_grid()
        self._broadcast_settings()
        self._update_broadcaster_info()
        self._update_start_button_state()
        self._reset_all_ready_states()

    def _collect_ai_slot_configs(self):
        """收集当前所有AI槽位的配置（从统一 _slot_rows 中筛选出空/AI行），携带行索引"""
        configs = []
        maxplayers = getattr(self, '_current_room_maxplayers', 8)
        # 遍历 maxplayers 范围内的所有行，跳过真人行
        for row_idx_0 in range(maxplayers):
            if row_idx_0 >= len(self._slot_rows):
                break
            # 跳过真人行
            if row_idx_0 < len(self._slot_assignments) and self._slot_assignments[row_idx_0] is not None:
                continue
            row_widgets = self._slot_rows[row_idx_0]
            slot_combo = row_widgets['slot_combo']
            color_combo = row_widgets['color_combo']
            color_val = color_combo.itemData(color_combo.currentIndex(), Qt.UserRole)
            if not color_val:
                color_val = '随机'
            cfg = {
                'row_index': row_idx_0,  # 携带行索引，客户端按此还原AI位置
                'slot': slot_combo.currentText(),
                'country': row_widgets['country_combo'].currentText(),
                'color': color_val,
                'team': row_widgets['team'].currentText(),
                'position': row_widgets['position'].currentText(),
            }
            configs.append(cfg)
        return configs

    def _count_active_ai_slots(self):
        """统计当前非'无'的AI槽位数量"""
        count = 0
        maxplayers = getattr(self, '_current_room_maxplayers', 8)
        for row_idx_0 in range(maxplayers):
            if row_idx_0 >= len(self._slot_rows):
                break
            # 跳过真人行
            if row_idx_0 < len(self._slot_assignments) and self._slot_assignments[row_idx_0] is not None:
                continue
            slot_combo = self._slot_rows[row_idx_0]['slot_combo']
            if slot_combo.currentText() != '无':
                count += 1
        return count

    def _set_room_controls_readonly(self, readonly):
        """设置房间内控件为只读（客户端模式）"""
        self._btn_load_game.setEnabled(self._is_host and not readonly)
        self._room_map_random_cb.setEnabled(self._is_host and not readonly)
        self._room_record_re_cb.setEnabled(self._is_host and not readonly)
        self._room_mode_combo.setEnabled(not readonly)
        self._room_player_filter.setEnabled(not readonly)
        self._room_map_list.setEnabled(not readonly)
        for name, cb in self._option_checks.items():
            if name == '观察者':
                cb.setEnabled(self._is_host or not self._my_ready)
            else:
                cb.setEnabled(not readonly)
        self._speed_slider.setEnabled(not readonly)
        self._funds_slider.setEnabled(not readonly)
        self._troops_slider.setEnabled(not readonly)

        # 客户端未准备时，“观察者”是唯一可编辑的房间选项，保持亮色；
        # 准备后它也随所有配置一起冻结并变灰。
        text_color = '#888888' if readonly else '#FFD400'
        for name, cb in self._option_checks.items():
            option_color = (
                '#FFD400' if name == '观察者' and cb.isEnabled()
                else text_color
            )
            cb.setStyleSheet(self._checkbox_style.replace('color: #FFD400', f'color: {option_color}'))
            cb.setFont(QFont(LAUNCHER_LABEL_FONT,
                             launcher_config.MULTIPLAYER_ROOM_OPTION_CHECK_FONT_SIZE))
        title_color = '#888888' if readonly else LAUNCHER_LABEL_COLOR
        for lbl in (self._speed_title_lbl, self._funds_title_lbl, self._troops_title_lbl):
            lbl.setStyleSheet(f'color: {title_color};')
        # 数值标签只改文字颜色，用 replace 替换颜色值，保留其余样式
        val_color = '#888888' if readonly else '#FFD400'
        for val_lbl in (self._speed_label, self._funds_label, self._troops_label):
            val_lbl.setStyleSheet(self._track_value_style.replace('color: #FFD400', f'color: {val_color}'))
        metrics = getattr(self, '_theme_metrics', None)
        if metrics is not None:
            self.apply_visual_metrics(metrics)

    def _retry_received_map_sync(self, settings):
        """Rebuild the local map index and reapply the host snapshot."""
        if not getattr(self, '_is_in_room', False) or getattr(self, '_is_host', False):
            return
        if settings is not self._room_settings:
            return
        try:
            self._client_map_filters = None
            self.map_list = self._build_map_list()
        except Exception:
            logging.exception('[MultiPlayerWindow] failed to rebuild local map index')
        self._apply_received_settings(settings)

    def _apply_received_settings(self, settings):
        """应用从房主收到的设置（客户端）"""
        # Readiness is owned by player_list / ready_broadcast. A joining peer
        # also triggers settings_sync and must not silently unready this player.
        # 更新 UI 显示（阻塞信号避免触发回调）
        self._room_mode_combo.blockSignals(True)
        mode_id = settings.get('mode_id')
        if mode_id:
            idx = self._room_mode_combo.findData(mode_id)
            if idx >= 0:
                self._room_mode_combo.setCurrentIndex(idx)
        self._room_mode_combo.blockSignals(False)

        self._room_player_filter.blockSignals(True)
        pf = settings.get('player_filter')
        if 'player_filter' in settings:
            idx = self._room_player_filter.findData(pf)
            if idx >= 0:
                self._room_player_filter.setCurrentIndex(idx)
        self._room_player_filter.blockSignals(False)

        # Client selection comes only from the host, never the previous room.
        filters = (self._room_mode_combo.currentData(), self._room_player_filter.currentData(),
                   id(self.map_list))
        if filters != getattr(self, '_client_map_filters', None):
            self._populate_room_map_list()
            self._client_map_filters = filters

        new_maxp = settings.get('maxplayers', 8)
        self._current_room_maxplayers = new_maxp
        self._ai_slot_configs = settings.get('ai_slots', [])

        map_row = settings.get('map_row', 0)
        map_section = settings.get('map_section', '')
        map_name = settings.get('map_name', '')
        self._authoritative_map_section = str(map_section or '')
        self._authoritative_map_name = str(map_name or '')
        if not map_section:
            self._room_map_list.clearSelection()
            self._update_room_map_preview(-1)
            self._room_map_preview_label.setText(
                '未收到房主地图信息，请检查网络后重新连接房间')
            if not self._room_map_sync_warning_shown:
                self._room_map_sync_warning_shown = True
                self._add_chat_system_msg(
                    '未收到房主地图同步信息，请检查网络后重新连接房间。')
            logging.error(
                '[MultiPlayerWindow] settings_sync missing authoritative map: '
                'map_section=%r map_name=%r map_row=%r', map_section, map_name, map_row)
            return
        if map_section:
            map_row = next((idx for idx, entry in enumerate(self._filtered_room_maps)
                            if entry.get('section') == map_section), -1)
            if map_row < 0:
                host_map = next((entry for entry in self.map_list
                                 if entry.get('section') == map_section), None)
                if host_map is None:
                    self._update_room_map_preview(-1)
                    retries = int(getattr(self, '_room_map_sync_retries', 0))
                    if retries < 3:
                        self._room_map_sync_retries = retries + 1
                        logging.warning(
                            '[MultiPlayerWindow] host map missing locally; rebuilding map index '
                            'and retrying (%s/3): section=%s', retries + 1, map_section)
                        QTimer.singleShot(
                            300, lambda snapshot=settings:
                            self._retry_received_map_sync(snapshot))
                        return
                    logging.error(
                        '[MultiPlayerWindow] host map still missing after retries: section=%s name=%s',
                        map_section, settings.get('map_name'))
                else:
                    logging.warning(
                        '[MultiPlayerWindow] host map excluded by local filter; '
                        'showing it anyway: %s', map_section)
                    self._filtered_room_maps.append(host_map)
                    map_row = len(self._filtered_room_maps) - 1
                    map_item = QListWidgetItem(host_map.get('name', map_section))
                    map_item.setForeground(QColor('#888888'))
                    self._room_map_list.addItem(map_item)
        if 0 <= map_row < self._room_map_list.count():
            self._room_map_sync_retries = 0
            self._room_map_sync_warning_shown = False
            self._room_map_list.blockSignals(True)
            self._room_map_list.setCurrentRow(map_row)
            self._room_map_list.blockSignals(False)
        elif map_section:
            self._room_map_list.blockSignals(True)
            self._room_map_list.setCurrentRow(-1)
            self._room_map_list.blockSignals(False)
            logging.warning('[MultiPlayerWindow] local host map not found: %s', map_section)
        # 手动触发地图预览更新（信号被阻断，需手动调用）
        self._update_room_map_preview(self._room_map_list.currentRow())
        if map_section and map_row < 0:
            self._room_map_preview_label.setText(
                '本地未找到房主地图\n' + str(settings.get('map_name') or map_section))

        # 选项（阻塞信号，避免触发 _on_host_settings_changed 导致循环广播和 UI 跳动）
        options = settings.get('options', {})
        for name, checked in options.items():
            if name in self._option_checks and name != '观察者':
                self._option_checks[name].blockSignals(True)
                self._option_checks[name].setChecked(checked)
                self._option_checks[name].blockSignals(False)

        speed_val = settings.get('speed', 4)
        self._speed_slider.blockSignals(True)
        self._speed_slider.setValue(speed_val)
        self._speed_slider.blockSignals(False)
        self._speed_label.setText(str(speed_val))

        funds_val = settings.get('funds', 4)
        self._funds_slider.blockSignals(True)
        self._funds_slider.setValue(funds_val)
        self._funds_slider.blockSignals(False)
        self._funds_label.setText(str(10000 + funds_val * 5000))

        troops_val = settings.get('troops', 10)
        self._troops_slider.blockSignals(True)
        self._troops_slider.setValue(troops_val)
        self._troops_slider.blockSignals(False)
        self._troops_label.setText(str(troops_val))

        # 刷新玩家格（含AI槽位），只调用一次
        self._refresh_player_grid()

    def _connect_settings_signals(self):
        """连接设置变更信号（房主用，变更时广播给客户端）"""
        if self._settings_signals_connected:
            return
        self._settings_signals_connected = True
        # 注意：单选框的音效已在 UI 构建时连接（_play_sound(3)），此处只连接广播逻辑，
        # 不再重复连接音效，避免每次点击触发多次音效
        for name, cb in self._option_checks.items():
            cb.stateChanged.connect(lambda: self._on_host_settings_changed())
        # slider 广播使用防抖：拖动过程中只更新本地显示，停止拖动 300ms 后才广播
        # 避免拖动时每格都发一条网络包，导致 XX 侧频繁执行重操作而卡顿
        self._slider_broadcast_timer = QTimer(self)
        self._slider_broadcast_timer.setSingleShot(True)
        self._slider_broadcast_timer.setInterval(300)  # 300ms 防抖
        self._slider_broadcast_timer.timeout.connect(self._on_host_settings_changed)
        self._speed_slider.valueChanged.connect(self._on_slider_changed_debounced)
        self._funds_slider.valueChanged.connect(self._on_slider_changed_debounced)
        self._troops_slider.valueChanged.connect(self._on_slider_changed_debounced)

    def _on_slider_changed_debounced(self):
        """slider 值变化时的防抖处理：重置计时器，停止拖动 300ms 后才真正广播"""
        if not self._is_host:
            return
        # 重置计时器（若已在计时则重新开始，实现防抖效果）
        self._slider_broadcast_timer.start()

    def _on_host_settings_changed(self):
        """房主设置变更时广播"""
        if self._is_host:
            self._broadcast_settings()
            self._reset_all_ready_states()

    def _cleanup_room(self):
        self._stop_ready_prompt()
        shortcut = getattr(self, '_ingame_speaker_shortcut', None)
        if shortcut is not None:
            shortcut.set_active(False)
        """清理房间资源"""
        cleanup_started_at = time.perf_counter()

        def log_cleanup_timing(step, started_at):
            elapsed_ms = (time.perf_counter() - started_at) * 1000
            logging.info(
                '[ShutdownTiming] component=multiplayer step=%s elapsed_ms=%.1f',
                step,
                elapsed_ms,
            )

        logging.info('[MultiPlayerWindow] 清理房间资源...')
        step_started_at = time.perf_counter()
        self._is_in_room = False
        self._begin_cpu_benchmark_session()
        self._pause_room_metrics()
        self._my_ready = False
        if hasattr(self, '_btn_create_room'):
            self._btn_create_room.setEnabled(True)
            self._btn_create_room.setText('创建房间')
        self._room_players.clear()
        self._voice_volumes = {}
        self._room_password = ''
        if hasattr(self, '_room_password_input'):
            self._room_password_input.clear()
            self._room_password_input.setReadOnly(False)
            self._room_password_input.show()
        log_cleanup_timing('prepare_room_cleanup', step_started_at)

        # 停止语音
        step_started_at = time.perf_counter()
        self._stop_voice_chat()
        log_cleanup_timing('voice_stop', step_started_at)

        if self._room_broadcaster:
            step_started_at = time.perf_counter()
            self._room_broadcaster.stop()
            self._room_broadcaster.wait(250)
            self._room_broadcaster = None
            log_cleanup_timing('room_broadcaster_stop_wait', step_started_at)

        if self._room_server:
            step_started_at = time.perf_counter()
            self._room_server.stop()
            self._room_server.wait(250)
            self._room_server = None
            log_cleanup_timing('room_server_stop_wait', step_started_at)

        if self._room_client:
            step_started_at = time.perf_counter()
            self._room_client.stop()
            self._room_client.wait(250)
            self._room_client = None
            log_cleanup_timing('room_client_stop_wait', step_started_at)

        # 停止游戏进程监控定时器
        if hasattr(self, '_game_proc_timer') and self._game_proc_timer is not None:
            self._game_proc_timer.stop()
            self._game_proc_timer.deleteLater()
            self._game_proc_timer = None
        self._room_game_status = 'waiting'
        self._pending_game_id = None
        self._pending_game_players = set()
        self._prepared_client_game_id = None
        self._cancel_launch_countdown()

        self._client_map_filters = None
        self._room_roster_signature = None
        self._room_transport_lost = False
        self._set_game_ui_locked(False)
        # 重置 UI
        if self._room_page is not None:
            self._btn_ready.setEnabled(True)
            self._btn_ready.setText("准备")
            self._set_ready_button_style(False)
            self._update_mic_button_icon(muted=self._voice_mic_muted)
            self._update_speaker_button_icon(muted=self._voice_speaker_muted)
            self._chat_display.clear()
        # 清理AI槽位状态
        self._ai_slot_configs = []
        self._current_room_maxplayers = 8
        # 离开房间后恢复控件为可用状态（防止下次创建房间时仍处于只读）
        if self._room_page is not None:
            self._set_room_controls_readonly(False)
        log_cleanup_timing('room_cleanup_total', cleanup_started_at)

    # ============================================================
    # 语音功能
    # ============================================================

    def _check_audio_allow(self):
        """从 info.json (extra_info) 中检查 audio_allow 字段"""
        try:
            parent = self.parent()
            if parent and hasattr(parent, 'extra_info'):
                extra_info = parent.extra_info
                if isinstance(extra_info, dict):
                    audio_allow = extra_info.get('audio_allow', True)
                    if audio_allow is False or str(audio_allow).lower() == 'false':
                        logging.info('[MultiPlayerWindow] 语音功能已被云端禁用 (audio_allow=false)')
                        return False
        except Exception as e:
            logging.warning(f'[MultiPlayerWindow] 检查 audio_allow 失败: {e}')
        return True

    def _on_toggle_mic(self):
        """切换麦克风开关"""
        if not self._audio_allow:
            _msg_information(self, "提示", "语音功能已被管理员禁用")
            return

        if not PYAUDIO_AVAILABLE:
            _msg_warning(self, "提示", "语音功能不可用：缺少 PyAudio 库。\n请安装: pip install pyaudio")
            return

        if not self._is_in_room:
            _msg_information(self, "提示", "请先加入或创建房间")
            return

        # 如果语音管理器未启动，先启动
        if self._voice_manager is None or not self._voice_manager.is_active:
            self._start_voice_chat()

        if self._voice_manager and self._voice_manager.is_active:
            new_muted = self._voice_manager.toggle_mute()
            self._voice_mic_muted = new_muted
            self._update_mic_button_icon(muted=new_muted)
            status = "已关麦" if new_muted else "已开麦"
            self._add_chat_system_msg(f"语音: {status}")

    def _on_toggle_speaker(self):
        """切换是否播放其他玩家的语音。"""
        if not self._audio_allow:
            _msg_information(self, "提示", "语音功能已被管理员禁用")
            return
        if not PYAUDIO_AVAILABLE:
            _msg_warning(self, "提示", "语音功能不可用：缺少 PyAudio 库。\n请安装: pip install pyaudio")
            return
        if not self._is_in_room:
            _msg_information(self, "提示", "请先加入或创建房间")
            return
        if self._voice_manager is None or not self._voice_manager.is_active:
            self._start_voice_chat()
        if self._voice_manager and self._voice_manager.is_active:
            muted = self._voice_manager.toggle_speaker()
            self._voice_speaker_muted = muted
            self._update_speaker_button_icon(muted=muted)
            self._add_chat_system_msg(f"听筒: {'已关闭' if muted else '已开启'}")

    def _toggle_all_teammates_audio(self):
        """局内快捷键切换所有队友语音播放，不修改本机麦克风发送状态。"""
        muted = not self._voice_speaker_muted
        self._set_all_teammates_audio_muted(muted)

    def _set_all_teammates_audio_muted(self, muted):
        if not self._audio_allow or not PYAUDIO_AVAILABLE or not self._is_in_room:
            return
        if self._voice_manager is None or not self._voice_manager.is_active:
            self._start_voice_chat()
        if not self._voice_manager or not self._voice_manager.is_active:
            return
        self._voice_manager.set_speaker_muted(bool(muted))
        self._voice_speaker_muted = bool(muted)
        self._update_speaker_button_icon(muted=muted)
        self._add_chat_system_msg(
            f"快捷键：{'已屏蔽所有队友语音' if muted else '已恢复所有队友语音'}")

    def _show_voice_volumes(self, pos):
        dialog = QDialog(self)
        dialog.setWindowTitle('玩家语音音量（仅自己听到）')
        layout = QGridLayout(dialog)
        for pid, info in self._room_players.items():
            if pid == self._my_player_id:
                continue
            row = layout.rowCount()
            name = info['name']
            label = QLabel(name)
            label.setTextFormat(Qt.PlainText)
            slider = QSlider(Qt.Horizontal)
            slider.setRange(0, 200)
            slider.setMinimumWidth(200)
            slider.setValue(self._voice_volumes.get(pid, 100))
            value = QLabel(f'{slider.value()}%')
            def changed(percent, player=pid, output=value):
                output.setText(f'{percent}%')
                self._voice_volumes[player] = percent
                if self._voice_manager:
                    self._voice_manager.set_player_volume(player, percent)
            slider.valueChanged.connect(changed)
            layout.addWidget(label, row, 0)
            layout.addWidget(slider, row, 1)
            layout.addWidget(value, row, 2)
        if not layout.count():
            layout.addWidget(QLabel('等待其他玩家加入房间'), 0, 0)
        dialog.exec_()
        dialog.deleteLater()

    def _start_voice_chat(self):
        """启动语音通信"""
        if not self._audio_allow or not PYAUDIO_AVAILABLE:
            return
        if self._voice_manager and self._voice_manager.is_active:
            return

        # 收集房间内其他玩家的 IP
        targets = self._get_voice_targets()

        self._voice_manager = VoiceChatManager(
            player_id=self._my_player_id,
            bind_ip=self._my_n2n_ip or '',
            parent=self,
        )
        self._voice_manager.set_muted(self._voice_mic_muted)
        self._voice_manager.set_speaker_muted(self._voice_speaker_muted)
        success = self._voice_manager.start(targets=targets)
        if success:
            for pid, percent in getattr(self, '_voice_volumes', {}).items():
                self._voice_manager.set_player_volume(pid, percent)
            logging.info('[MultiPlayerWindow] 语音通信已启动')
        else:
            self._add_chat_system_msg("语音启动失败，请检查麦克风设备")

    def _stop_voice_chat(self):
        """停止语音通信"""
        if self._voice_manager:
            self._voice_manager.stop()
            self._voice_manager = None

    def _on_voice_error(self, reason):
        logging.warning('[MultiPlayerWindow] 语音错误: %s', reason)
        self._add_chat_system_msg(f"语音不可用: {reason}")
        self._update_mic_button_icon(muted=True)

    def _update_speaker_button_icon(self, muted=True):
        """更新喇叭按钮图标。"""
        if not hasattr(self, '_btn_speaker'):
            return
        icon = self.style().standardIcon(
            QStyle.SP_MediaVolumeMuted if muted else QStyle.SP_MediaVolume)
        self._btn_speaker.setIcon(icon)
        self._btn_speaker.setIconSize(QSize(launcher_config.MULTIPLAYER_ROOM_MIC_ICON_SIZE,
                                            launcher_config.MULTIPLAYER_ROOM_MIC_ICON_SIZE))
        self._btn_speaker.setStyleSheet(
            "QPushButton { background-color: %s; border: 2px solid %s; border-radius: 20px; }"
            "QPushButton:hover { background-color: %s; }" % (
                '#2a2a2a' if muted else '#1a3a1a',
                '#555555' if muted else '#00cc00',
                '#3a3a3a' if muted else '#254d25'))

    def _get_voice_targets(self):
        """获取语音发送目标列表 [(ip, port), ...]"""
        targets = []
        for pid, info in self._room_players.items():
            if pid == self._my_player_id:
                continue
            ip = info.get('ip', '')
            if ip and ip != 'localhost' and ip != '127.0.0.1':
                targets.append((ip, VOICE_UDP_PORT))
        # 如果是客户端，还需要加上房主的 IP
        if not self._is_host and self._room_client:
            host_ip = self._room_client.host_ip
            if host_ip and (host_ip, VOICE_UDP_PORT) not in targets:
                targets.append((host_ip, VOICE_UDP_PORT))
        return targets

    def _update_voice_targets(self):
        """当玩家列表变化时更新语音目标"""
        if self._voice_manager and self._voice_manager.is_active:
            targets = self._get_voice_targets()
            logging.info(f'[MultiPlayerWindow] 更新语音目标: {len(targets)} 个')
            self._voice_manager.update_targets(targets)

    def _update_mic_button_icon(self, muted=True):
        """更新麦克风按钮图标（使用 QPainter 绘制）"""
        size = launcher_config.MULTIPLAYER_ROOM_MIC_ICON_SIZE
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        glyph_scale = 0.75
        painter.translate(size / 2, size / 2)
        painter.scale(glyph_scale, glyph_scale)
        painter.translate(-size / 2, -16)

        if muted:
            # 关麦状态：灰色麦克风 + 红色斜线
            pen = QPen(QColor('#888888'), 2)
            painter.setPen(pen)
            painter.setBrush(QBrush(QColor('#555555')))
        else:
            # 开麦状态：绿色麦克风
            pen = QPen(QColor('#00cc00'), 2)
            painter.setPen(pen)
            painter.setBrush(QBrush(QColor('#00aa00')))

        # 绘制麦克风主体（圆角矩形）
        mic_x = size // 2 - 4
        mic_y = 4
        mic_w = 8
        mic_h = 14
        painter.drawRoundedRect(mic_x, mic_y, mic_w, mic_h, 3, 3)

        # 绘制麦克风底座弧线
        painter.setBrush(Qt.NoBrush)
        arc_rect = QtCore.QRectF(size // 2 - 8, 8, 16, 16)
        painter.drawArc(arc_rect, -30 * 16, -120 * 16)

        # 绘制支架竖线
        painter.drawLine(size // 2, 24, size // 2, 28)
        # 绘制底座横线
        painter.drawLine(size // 2 - 4, 28, size // 2 + 4, 28)

        if muted:
            # 绘制红色斜线表示静音
            painter.setPen(QPen(QColor('#ff3333'), 2.5))
            painter.drawLine(4, 4, size - 4, size - 4)

        painter.end()

        self._btn_mic.setIcon(QIcon(pixmap))
        self._btn_mic.setIconSize(QSize(size, size))

        # 设置按钮样式
        if muted:
            self._btn_mic.setStyleSheet("""
                QPushButton {
                    background-color: #2a2a2a;
                    border: 2px solid #555555;
                    border-radius: 20px;
                }
                QPushButton:hover {
                    background-color: #3a3a3a;
                    border-color: #777777;
                }
                QPushButton:disabled {
                    background-color: #1a1a1a;
                    border-color: #333333;
                }
            """)
        else:
            self._btn_mic.setStyleSheet("""
                QPushButton {
                    background-color: #1a3a1a;
                    border: 2px solid #00cc00;
                    border-radius: 20px;
                }
                QPushButton:hover {
                    background-color: #2a4a2a;
                    border-color: #00ff00;
                }
            """)

    def showEvent(self, event):
        """窗口显示时，若已关闭过则重置到大厅初始状态"""
        super().showEvent(event)
        start_map_cache(self.realpath, self.map_list)
        # 如果网络资源已被清理（关闭后重新打开），重新初始化
        if self._game_lobby_discovery is None:
            logging.info('[MultiPlayerWindow] 窗口重新打开，重置到大厅初始状态')
            # 确保回到大厅页面
            self._stacked.setCurrentIndex(0)
            # 清空残留数据
            self._lobby_players = {}
            self._lobby_remote_avatars.clear()
            self._lobby_avatar_cache.clear()
            self._available_rooms = {}
            self._room_list_widget.clear()
            self._lobby_player_list.clear()
            self._lobby_status.setText("正在搜索房间...")
            # 重启网络发现
            self._start_room_discovery()
            # 重启网络监控定时器
            if not hasattr(self, '_net_check_timer') or self._net_check_timer is None:
                self._net_check_timer = QTimer(self)
                self._net_check_timer.setInterval(5000)
                self._net_check_timer.timeout.connect(self._check_n2n_connection)
                self._net_check_timer.start()

    def closeEvent(self, event):
        """窗口关闭时清理"""
        shutdown_started_at = time.perf_counter()

        def log_shutdown_timing(step, started_at):
            elapsed_ms = (time.perf_counter() - started_at) * 1000
            logging.info(
                '[ShutdownTiming] component=multiplayer step=%s elapsed_ms=%.1f',
                step,
                elapsed_ms,
            )

        logging.info('[MultiPlayerWindow] 窗口关闭，清理所有网络资源...')
        self._cancel_launch_countdown()
        # 停止网络状态监控定时器
        step_started_at = time.perf_counter()
        if hasattr(self, '_net_check_timer') and self._net_check_timer is not None:
            self._net_check_timer.stop()
            self._net_check_timer = None
        log_shutdown_timing('network_monitor_stop', step_started_at)

        step_started_at = time.perf_counter()
        if hasattr(self, '_room_players'):
            self._cleanup_room()
        log_shutdown_timing('room_cleanup', step_started_at)

        if getattr(self, '_game_lobby_discovery', None):
            step_started_at = time.perf_counter()
            self._game_lobby_discovery.stop()
            self._game_lobby_discovery.wait(2000)
            self._game_lobby_discovery = None
            log_shutdown_timing('game_lobby_discovery_stop_wait', step_started_at)
        if hasattr(self, '_room_discovery') and self._room_discovery:
            step_started_at = time.perf_counter()
            self._room_discovery.stop()
            self._room_discovery.wait(2000)
            self._room_discovery = None
            log_shutdown_timing('room_discovery_stop_wait', step_started_at)
        log_shutdown_timing('total', shutdown_started_at)
        super().closeEvent(event)
