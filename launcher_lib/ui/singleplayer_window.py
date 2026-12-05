# -*- coding: utf-8 -*-
"""
单人游戏（遭遇战）配置窗口
- 左侧：地图选择列表
- 右上：玩家和AI配置（国家、位置、颜色、小队、AI难度、模式）
- 右下：地图预览图
- 右下角：开始游戏按钮
"""
from launcher_lib.utils.bundled_assets import artwork_path
import os
from launcher_lib.core.game_launch import (
    DEFERRED_START, finish_deferred_start, game_launch_active, protect_start, launch_syringe,
)
from launcher_lib.core.patch.patch_worker import PagePatchPreparation
from launcher_lib.core.game_start_diagnostics import set_start_stage
import time
import threading
from types import SimpleNamespace, MethodType
import logging
import base64
import configparser
import json
import re
import tempfile
import zipfile
from collections import OrderedDict
from urllib.request import urlretrieve

from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import Qt, pyqtSignal, QSize, QThread, QTimer
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QSplitter, QListWidget,
    QLabel, QComboBox, QPushButton, QGroupBox, QGridLayout,
    QWidget, QScrollArea, QFrame, QSpacerItem, QSizePolicy,
    QListWidgetItem, QMessageBox, QCheckBox, QSlider,
    QStyledItemDelegate, QStyle, QApplication,
    QToolTip, QMenu, QAction, QRadioButton, QStackedWidget, QLineEdit
)
from PyQt5.QtGui import QPixmap, QImage, QFont, QColor, QPainter, QIcon, QPen, QBrush
import subprocess

from launcher_lib.utils.map_preview import (get_map_preview_with_positions, decode_format5,
    draw_waypoints_on_full_map, parse_map_data, render_map_thumbnail, MapPreviewWidget)
from launcher_lib.utils.local_maps import discover_local_yrm_maps, read_local_map
from launcher_lib.utils.map_cache import read_cached_preview, start_map_cache
from launcher_lib.ui.map_search import MapSearchEdit
from launcher_lib.utils.mix_resources import (
    create_qt_sound_pools,
    load_mix_wav_bytes,
    get_custom_match_lobby_background_path,
    get_mix_image_path,
)
from launcher_lib.core.background_assets import BackgroundAssets
from launcher_lib.core.logger import log_info
from launcher_lib.core.config import (
    MIX_UI_CHECKBOX_CHECKED_PCX,
    MIX_UI_CHECKBOX_CLEAR_PCX,
    MIX_UI_COMBO_ARROW_PCX,
    MIX_UI_DIFFICULTY_SLIDER_GRIP_PCX,
    MIX_UI_SLIDER_GRIP_PCX,
    MIX_UI_SOUND_FALLBACK_FILES,
    MIX_UI_SOUND_NAMES,
    SINGLEPLAYER_COMBO_LIST_WIDTH_FACTOR,
    SINGLEPLAYER_PARTICIPANT_OPTIONS_WIDTH_FACTOR,
    SINGLEPLAYER_OPTIONS_CONTENT_MARGINS,
    SINGLEPLAYER_SLIDERS_CONTENT_MARGINS,
    SINGLEPLAYER_SLIDER_VALUE_LABEL_WIDTH,
    SINGLEPLAYER_ACTION_BUTTON_WIDTH,
    SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN,
    SINGLEPLAYER_ACTION_BUTTON_SPACING,
    SINGLEPLAYER_ACTION_BUTTON_RIGHT_MARGIN,
    MAP_SECTION_TITLE_FONT_SIZE,
    CONFIG_SECTION_TITLE_FONT_SIZE,
)
from launcher_lib.core.singleplayer_slots import (
    _ai_house_numbers,
    _singleplayer_ai_capacity,
)
from launcher_lib.ui.singleplayer_settings import SinglePlayerSettings, read_random_settings
from launcher_lib.ui.singleplayer_layout import layout_singleplayer
from launcher_lib.utils.spawn_history import load_spawn_cache, parse_spawn_cache, save_spawn_cache

_translate = QtCore.QCoreApplication.translate

MAIN_BG = "#2b0b0b"

def _map_supports_player_count(entry, player_count, player_offset=0):
    """Return whether a map supports the requested player count.

    Most skirmish maps have ``MinPlayers == MaxPlayers``.  PVE maps use a
    range (for example ``2..3`` or ``2..5``), so comparing only MaxPlayers
    incorrectly hides them from the 2-player filter.
    """
    if player_count is None:
        return True
    try:
        requested = int(player_count)
        maximum = int(entry.get('maxplayers', 8))
        minimum = int(entry.get('minplayers', maximum))
    except (TypeError, ValueError):
        return False
    if minimum > maximum:
        minimum, maximum = maximum, minimum
    try:
        offset = int(player_offset)
    except (TypeError, ValueError):
        offset = 0
    minimum = max(1, minimum - offset)
    maximum = max(minimum, maximum - offset)
    # The selector denotes the map capacity ("2-player map"), not merely a
    # player count that happens to fit inside a larger PVE range.  A 2-3 map
    # therefore belongs to the 3-player result, while competition maps still
    # use the adjusted maximum after removing the referee slot.
    return minimum <= requested and maximum == requested


class _CompositeMixReader:
    """Read map files from the MIX packages used by the map catalog.

    The stock maps are split between expandmd96.mix and expandmd94.mix.  Keep
    the existing MixReader-like interface so preview/rendering code can look
    up a map without knowing which package contains it.
    """

    def __init__(self, readers):
        self._readers = tuple(readers)
        self.hash_map = {}
        for reader in self._readers:
            for key, entry in reader.hash_map.items():
                # Prefer the first package when a key is present in both.
                self.hash_map.setdefault(key, (reader, entry))

    def filename_to_key(self, name):
        if not self._readers:
            raise KeyError(name)
        return self._readers[0].filename_to_key(name)

    def read(self, entry):
        if isinstance(entry, tuple) and len(entry) == 2:
            reader, real_entry = entry
            return reader.read(real_entry)
        raise TypeError('invalid composite MIX entry')


def _resolve_spawn_locations(position_values, map_maxplayers, rng=None):
    """Resolve UI position values to zero-based spawn.ini locations."""
    import random

    participant_count = len(position_values)
    try:
        map_capacity = int(map_maxplayers)
    except (TypeError, ValueError):
        map_capacity = participant_count
    map_capacity = max(participant_count, map_capacity)

    available = list(range(map_capacity))
    assigned = {}
    for house_index, raw_position in enumerate(position_values):
        try:
            position = int(raw_position) - 1
        except (TypeError, ValueError):
            continue
        if position in available:
            assigned[house_index] = position
            available.remove(position)

    (rng or random).shuffle(available)
    for house_index in range(participant_count):
        if house_index not in assigned:
            assigned[house_index] = available.pop()

    return [assigned[index] for index in range(participant_count)]


def _decode_ini_bytes(data):
    """Decode map ini bytes while preserving a practical write-back encoding."""
    for encoding in ('utf-8-sig', 'utf-8', 'gbk', 'latin-1'):
        try:
            return data.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    return data.decode('utf-8', errors='ignore'), 'utf-8'


def _set_ini_value(text, section_name, key, value):
    """Set key=value in an INI section, creating the section/key if needed."""
    import re

    newline = '\r\n' if '\r\n' in text else '\n'
    section_re = re.compile(
        r'(?ms)^(\[' + re.escape(section_name) + r'\]\s*)(.*?)(?=^\[|\Z)')
    match = section_re.search(text)
    line = f'{key}={value}'

    if match:
        body = match.group(2)
        key_re = re.compile(
            r'(?m)^(' + re.escape(key) + r'\s*=\s*)[^;\r\n]*?'
            r'([^\S\r\n]*(?:;[^\r\n]*)?)(\r?)$'
        )
        key_match = key_re.search(body)
        if key_match:
            body = (
                body[:key_match.start()]
                + key_match.group(1)
                + str(value)
                + key_match.group(2)
                + key_match.group(3)
                + body[key_match.end():]
            )
        else:
            if body and not body.endswith(('\n', '\r')):
                body += newline
            body += line + newline
        return text[:match.start(2)] + body + text[match.end(2):]

    separator = '' if not text or text.endswith(('\n', '\r')) else newline
    return f'{text}{separator}[{section_name}]{newline}{line}{newline}'


class FullMapRenderThread(QThread):
    """后台下载/解压渲染器并生成地图细节图，避免阻塞 Qt 主线程。"""

    status_changed = pyqtSignal(str)
    render_finished = pyqtSignal(object)  # PNG bytes，失败时为 None
    render_failed = pyqtSignal(str)

    RENDERER_URL_DEFAULT = (
        'https://gitee.com/ccworld/maprander/releases/download/cc/CNCMaps.Renderer.zip'
    )

    def __init__(self, map_data, map_ext, section_name, parent=None, renderer_url=None):
        super().__init__(parent)
        self.map_data = map_data
        self.map_ext = map_ext
        self.section_name = section_name
        self.renderer_url = renderer_url or self.RENDERER_URL_DEFAULT

    @staticmethod
    def _find_renderer(renderer_dir):
        direct = os.path.join(renderer_dir, 'CNCMaps.Renderer.exe')
        if os.path.isfile(direct):
            return direct
        for root, _, files in os.walk(renderer_dir):
            if 'CNCMaps.Renderer.exe' in files:
                return os.path.join(root, 'CNCMaps.Renderer.exe')
        return None

    def _get_renderer(self):
        renderer_dir = os.path.abspath(os.path.join('.temp', 'renderer'))
        os.makedirs(renderer_dir, exist_ok=True)
        renderer_exe = self._find_renderer(renderer_dir)
        if renderer_exe:
            return renderer_exe

        archive_path = os.path.join(renderer_dir, 'CNCMaps.Renderer.zip.part')
        self.status_changed.emit('正在下载地图渲染器，请稍候…')
        try:
            urlretrieve(self.renderer_url, archive_path)
            if not zipfile.is_zipfile(archive_path):
                raise zipfile.BadZipFile('下载的文件不是有效的 ZIP 压缩包')

            self.status_changed.emit('正在解压地图渲染器，请稍候…')
            with zipfile.ZipFile(archive_path, 'r') as archive:
                for member in archive.infolist():
                    target = os.path.abspath(os.path.join(renderer_dir, member.filename))
                    if os.path.commonpath([renderer_dir, target]) != renderer_dir:
                        raise zipfile.BadZipFile(f'压缩包包含不安全路径: {member.filename}')
                archive.extractall(renderer_dir)
        finally:
            try:
                if os.path.exists(archive_path):
                    os.remove(archive_path)
            except OSError:
                pass

        renderer_exe = self._find_renderer(renderer_dir)
        if not renderer_exe:
            raise FileNotFoundError('压缩包中未找到 CNCMaps.Renderer.exe')
        return renderer_exe

    def run(self):
        tmp_dir = None
        try:
            renderer_exe = self._get_renderer()
            self.status_changed.emit('正在渲染地图细节，请稍候…')
            tmp_dir = tempfile.mkdtemp(prefix='waw_map_')
            tmp_map = os.path.join(tmp_dir, self.section_name + self.map_ext)
            tmp_out = os.path.join(tmp_dir, self.section_name + '.png')
            with open(tmp_map, 'wb') as stream:
                stream.write(self.map_data)

            cmd = [
                renderer_exe, '-i', tmp_map, '-o', self.section_name,
                '-d', tmp_dir, '-p', '-Y', '-m', os.path.abspath('.'), '-n',
            ]
            result = subprocess.run(
                cmd, capture_output=True, timeout=60,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            )
            if result.returncode != 0:
                stderr = result.stderr.decode(errors='ignore').strip()
                raise RuntimeError(stderr or f'渲染器退出码: {result.returncode}')
            if not os.path.isfile(tmp_out):
                raise FileNotFoundError('渲染器未生成 PNG 文件')
            with open(tmp_out, 'rb') as stream:
                self.render_finished.emit(stream.read())
        except Exception as exc:
            logging.warning(f'[SinglePlayerWindow] 后台地图渲染失败: {exc}')
            self.render_failed.emit(str(exc))
        finally:
            if tmp_dir:
                import shutil
                shutil.rmtree(tmp_dir, ignore_errors=True)

# 从公共样式模块导入遭遇战样式和数据
from launcher_lib.styles.style import (
    SKIRMISH_COLOR_MAPPING as color_mapping,
    SKIRMISH_COLOR_LIST as color_list,
    SKIRMISH_COLOR_LIST_TO_TEXT as color_list_to_text,
    SKIRMISH_COMBO_STYLE_TEMPLATE as RA_COMBO_STYLE_TEMPLATE,
    get_skirmish_combo_style,
    get_skirmish_checkbox_style,
    get_skirmish_slider_style,
    get_skirmish_track_value_style,
    SKIRMISH_SLIDER_BOX_STYLE as SLIDER_BOX_STYLE,
)


class ZoomableImageWidget(QWidget):
    """支持鼠标滚轮缩放（以鼠标位置为中心）和拖拽平移的图片显示控件"""

    def __init__(self, pixmap, parent=None):
        super().__init__(parent)
        self._pixmap = pixmap
        self._scale = 1.0
        self._min_scale = 0.1
        self._max_scale = 10.0
        self._offset = QtCore.QPointF(0, 0)  # 图片左上角相对于控件中心的偏移
        self._dragging = False
        self._drag_start = QtCore.QPointF()
        self._drag_offset_start = QtCore.QPointF()
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        # 初始缩放：让图片适应控件大小
        self._fit_scale = 1.0

    def set_pixmap(self, pixmap):
        self._pixmap = pixmap
        self._fit_to_view()
        self.update()

    def _fit_to_view(self):
        """计算适应视图的缩放比例"""
        if not self._pixmap or self._pixmap.isNull():
            return
        w_ratio = self.width() / self._pixmap.width() if self._pixmap.width() > 0 else 1.0
        h_ratio = self.height() / self._pixmap.height() if self._pixmap.height() > 0 else 1.0
        self._fit_scale = min(w_ratio, h_ratio) * 0.95
        self._scale = self._fit_scale
        self._offset = QtCore.QPointF(0, 0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # 首次显示或窗口大小变化时重新适应
        if self._scale == self._fit_scale or self._fit_scale == 1.0:
            self._fit_to_view()
            self.update()

    def paintEvent(self, event):
        if not self._pixmap or self._pixmap.isNull():
            return
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
        painter.fillRect(self.rect(), QColor(26, 26, 46))  # 深色背景

        # 计算绘制位置：控件中心 + 偏移
        img_w = self._pixmap.width() * self._scale
        img_h = self._pixmap.height() * self._scale
        center = QtCore.QPointF(self.width() / 2, self.height() / 2)
        top_left = center + self._offset - QtCore.QPointF(img_w / 2, img_h / 2)

        target_rect = QtCore.QRectF(top_left.x(), top_left.y(), img_w, img_h)
        source_rect = QtCore.QRectF(0, 0, self._pixmap.width(), self._pixmap.height())
        painter.drawPixmap(target_rect, self._pixmap, source_rect)
        painter.end()

    def wheelEvent(self, event):
        """鼠标滚轮缩放，以鼠标位置为中心"""
        if not self._pixmap or self._pixmap.isNull():
            return

        # 鼠标在控件中的位置
        mouse_pos = QtCore.QPointF(event.pos())
        center = QtCore.QPointF(self.width() / 2, self.height() / 2)

        # 鼠标相对于图片中心的位置（考虑当前偏移）
        mouse_rel_center = mouse_pos - center - self._offset

        # 计算缩放因子
        delta = event.angleDelta().y()
        if delta > 0:
            factor = 1.15
        else:
            factor = 1.0 / 1.15

        new_scale = self._scale * factor
        new_scale = max(self._min_scale, min(self._max_scale, new_scale))
        actual_factor = new_scale / self._scale
        self._scale = new_scale

        # 调整偏移使鼠标位置下的图片内容不变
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
            # 中键点击：重置缩放
            self._fit_to_view()
            self.update()
            event.accept()
        elif event.button() == Qt.RightButton:
            self._show_context_menu(event.globalPos())
            event.accept()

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
        from PyQt5.QtWidgets import QApplication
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
        """双击重置缩放"""
        self._fit_to_view()
        self.update()
        event.accept()


class ReadOnlyCombo(QComboBox):
    """A ComboBox that displays a single value and does not open a popup."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setEditable(False)
        self.setFocusPolicy(Qt.NoFocus)

    def showPopup(self):
        # override to prevent dropdown
        return


class SoundComboBox(QComboBox):
    """下拉框：弹出列表时播放音效1，选中选项时再播放音效1（共两次）。
    通过 set_sound_func(fn) 注入音效回调。
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._sound_func = None

    def set_sound_func(self, fn):
        self._sound_func = fn

    def _play_popup_sound(self):
        if self._sound_func:
            self._sound_func(1)

    def showPopup(self):
        self.setProperty('_popup_open', True)
        if self._sound_func:
            # Start the sound before creating the native popup.  Starting it
            # from a delayed timer can process events while a long custom
            # delegate popup is still being resized, which may close and
            # reopen the popup on Windows.
            self._play_popup_sound()
        super().showPopup()

    def hidePopup(self):
        super().hidePopup()
        self.setProperty('_popup_open', False)
        owner = self.window()
        flush = getattr(owner, '_flush_deferred_layout', None)
        if callable(flush):
            QtCore.QTimer.singleShot(0, flush)


class CountryDelegate(QStyledItemDelegate):
    """Delegate that paints a flag thumbnail (scaled) and country name, with full-row
    hover/selection highlighting handled by the view.
    """
    def __init__(self, parent=None, icon_size=QSize(48, 30)):
        super().__init__(parent)
        self.icon_size = icon_size
        self._pixmap_cache = {}

    def paint(self, painter, option, index):
        painter.save()
        painter.setFont(option.font)
        rect = option.rect
        # background: use highlight for selected/hover states
        try:
            if option.state & QStyle.State_Selected:
                painter.fillRect(rect, option.palette.highlight())
            elif option.state & QStyle.State_MouseOver:
                # slightly lighter hover using highlight color
                hover_color = option.palette.highlight().color().lighter(120)
                painter.fillRect(rect, hover_color)
            else:
                painter.fillRect(rect, option.palette.base())
        except Exception:
            painter.fillRect(rect, option.palette.base())

        # icon (flag)
        margin = max(1, self.icon_size.height() // 5)
        icon_w = self.icon_size.width()
        icon_h = self.icon_size.height()
        icon_x = rect.left() + margin
        icon_y = rect.top() + (rect.height() - icon_h) // 2
        icon_rect = QtCore.QRect(icon_x, icon_y, icon_w, icon_h)

        pm = None
        # prefer custom UserRole+1 storing image path
        img_path = index.data(Qt.UserRole + 1)
        if img_path:
            try:
                cache_key = (str(img_path), self.icon_size.width(), self.icon_size.height())
                pm = self._pixmap_cache.get(cache_key)
                if pm is None:
                    pm = QPixmap(img_path)
                    if not pm.isNull():
                        pm = pm.scaled(self.icon_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                        self._pixmap_cache[cache_key] = pm
            except Exception:
                pm = None
        if pm is None:
            # fallback to DecorationRole icon
            deco = index.data(Qt.DecorationRole)
            try:
                if isinstance(deco, QIcon):
                    pm = deco.pixmap(self.icon_size)
            except Exception:
                pm = None

        if pm is not None and not pm.isNull():
            painter.drawPixmap(icon_rect, pm)

        # text
        text = index.data(Qt.DisplayRole) or ''
        text_x = icon_rect.right() + margin
        text_rect = QtCore.QRect(text_x, rect.top(), rect.width() - (text_x - rect.left()) - margin, rect.height())
        # choose text color depending on selection
        if option.state & QStyle.State_Selected:
            pen_color = option.palette.highlightedText().color()
        else:
            pen_color = option.palette.text().color()
        painter.setPen(pen_color)
        painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, text)

        painter.restore()

    def sizeHint(self, option, index):
        fm = option.fontMetrics
        margin = max(1, self.icon_size.height() // 5)
        height = max(self.icon_size.height(), fm.height()) + 2 * margin
        width = self.icon_size.width() + fm.horizontalAdvance(str(index.data() or '')) + 4 * margin
        return QSize(width, height)


class StretchBackgroundLabel(QLabel):
    """A label that scales a decorative background without taking over its frame."""

    def __init__(self, background_path=None, parent=None):
        super().__init__(parent)
        self._background_pixmap = QPixmap(background_path) if background_path else QPixmap()
        # Keep this decorative/value label away from Qt's unlimited-size
        # sentinel (16777215), which the legacy scaler may feed back into
        # setMaximumSize and turn into repeated Qt warnings.
        self.setMaximumSize(1000000, 1000000)
        self.setAutoFillBackground(False)

    def paintEvent(self, event):
        if not self._background_pixmap.isNull():
            # Keep the original 2px frame unobscured by drawing only inside it.
            target = self.rect().adjusted(2, 2, -2, -2)
            if target.width() > 0 and target.height() > 0:
                painter = QPainter(self)
                painter.setRenderHint(QPainter.SmoothPixmapTransform)
                painter.drawPixmap(target, self._background_pixmap)
                painter.end()
        super().paintEvent(event)


class ClickableSlider(QSlider):
    """QSlider variant that sets value based on click/drag position on the groove.

    This avoids platform/style-dependent behavior where clicking the groove
    performs page-step jumps or cannot reach exact ends due to margins.
    """
    clicked = pyqtSignal()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            try:
                from PyQt5.QtWidgets import QStyleOptionSlider, QStyle
                opt = QStyleOptionSlider()
                opt.initFrom(self)
                opt.orientation = self.orientation()
                opt.subControls = QStyle.SC_SliderGroove | QStyle.SC_SliderHandle
                groove = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderGroove, self)
                handle = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderHandle, self)
                pos = event.pos().x()
                gx = groove.x(); gw = groove.width()
                hw = handle.width()
                effective = max(1, gw - hw)
                relative = pos - gx - hw / 2
                ratio = min(max(0.0, float(relative) / effective), 1.0)
            except Exception:
                # fallback to simple width-based mapping
                x = event.pos().x()
                w = max(1, self.width())
                ratio = min(max(0.0, x / w), 1.0)
            minv = self.minimum(); maxv = self.maximum()
            val = int(round(minv + ratio * (maxv - minv)))
            self.setValue(val)
            # QSlider does not consistently emit sliderReleased for a groove
            # click (as opposed to a real handle drag).  Expose the user
            # action explicitly so click sounds are reliable on every style.
            self.clicked.emit()
            event.accept()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            try:
                from PyQt5.QtWidgets import QStyleOptionSlider, QStyle
                opt = QStyleOptionSlider()
                opt.initFrom(self)
                opt.orientation = self.orientation()
                opt.subControls = QStyle.SC_SliderGroove | QStyle.SC_SliderHandle
                groove = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderGroove, self)
                handle = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderHandle, self)
                pos = event.pos().x()
                gx = groove.x(); gw = groove.width()
                hw = handle.width()
                effective = max(1, gw - hw)
                relative = pos - gx - hw / 2
                ratio = min(max(0.0, float(relative) / effective), 1.0)
            except Exception:
                x = event.pos().x()
                w = max(1, self.width())
                ratio = min(max(0.0, x / w), 1.0)
            minv = self.minimum(); maxv = self.maximum()
            val = int(round(minv + ratio * (maxv - minv)))
            self.setValue(val)
            event.accept()
        super().mouseMoveEvent(event)

class SinglePlayerWindow(QWidget):
    """单人遭遇战配置窗口"""

    # 信号：用户点击"开始游戏"时发射，携带配置字典
    game_start_requested = pyqtSignal(dict)
    content_ready = pyqtSignal()
    map_editor_requested = pyqtSignal(dict)

    def set_embedded_mode(self, enabled=True):
        self._embedded_mode = bool(enabled)
        if self._embedded_mode:
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            for child in (getattr(self, '_root_stack', None),
                          getattr(self, '_configuration_scroll', None),
                          getattr(self, '_configuration_page', None)):
                if child is not None:
                    child.setMinimumSize(0, 0)
                    child.setSizePolicy(QSizePolicy.Expanding,
                                        QSizePolicy.Expanding)

    def apply_visual_metrics(self, metrics):
        self._theme_metrics = metrics
        layout_singleplayer(self, self.size())
        for page in (getattr(self, '_random_settings', None),
                     getattr(self, '_save_load_page', None)):
            hook = getattr(page, 'apply_visual_metrics', None)
            if callable(hook):
                hook(metrics)

    def relayout_for_size(self, size):
        self.setMinimumSize(0, 0)
        layout_singleplayer(self, size)
        for page in (getattr(self, '_random_settings', None),
                     getattr(self, '_save_load_page', None)):
            hook = getattr(page, 'relayout_for_size', None)
            if callable(hook):
                hook(size)

    def _background_pixmap(self):
        """Load the MIX lobby background once, retaining the local fallback."""
        if not hasattr(self, '_options_bg_pixmap'):
            project_root = os.path.abspath(
                os.path.join(os.path.dirname(__file__), '..', '..')
            )
            image_path = (get_custom_match_lobby_background_path()
                          or os.path.join(project_root, 'image', 'optionsbg.png'))
            self._options_bg_pixmap = QPixmap(image_path)
            self._debug_log(
                f'背景资源={"MIX" if image_path.endswith(".png") and "wawlauncher-mix-resources" in image_path else "本地回退"}: {image_path}')
        return self._options_bg_pixmap

    def paint_shared_background(self, painter, top_offset=0, canvas_size=None):
        """Paint this page's background in a shared embedded-page coordinate system."""
        pixmap = self._background_pixmap()
        if pixmap.isNull():
            painter.fillRect(self.rect(), QColor(MAIN_BG))
            return

        if canvas_size is None:
            canvas_size = self.size()
        width, height = canvas_size.width(), canvas_size.height()
        from launcher_lib.ui.shared_background import cached_scaled_pixmap
        scaled = cached_scaled_pixmap(self, pixmap, width, height)
        if not scaled.isNull():
            painter.drawPixmap(0, -int(top_offset), scaled)
        else:
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            painter.drawPixmap(
                QtCore.QRect(0, -int(top_offset), width, height), pixmap)

    def paintEvent(self, event):
        """只在窗口根层绘制一张共享背景图，不影响任何子控件样式。"""
        painter = QPainter(self)
        embedded_offset = getattr(self, '_embedded_background_top_offset', 0)
        canvas_size = None
        if embedded_offset and self.parentWidget() is not None:
            canvas_size = self.parentWidget().size()
        self.paint_shared_background(painter, embedded_offset, canvas_size)
        painter.end()

    def _debug_log(self, message):
        """使用项目统一日志处理器记录窗口构造、显示和首图刷新时序。"""
        log_info(f'[SinglePlayerTrace] {message}', force=True)

    def _show_message_box(self, icon, title, text):
        """使用遭遇战窗口统一样式显示消息框。"""
        message_box = QMessageBox(self)
        message_box.setIcon(icon)
        message_box.setWindowTitle(title)
        message_box.setText(text)
        message_box.setStandardButtons(QMessageBox.Ok)
        message_box.setStyleSheet("""
            QMessageBox { background-color: #2b0b0b; }
            QMessageBox QLabel {
                color: #FFD400;
                font-family: "Microsoft YaHei";
                font-size: 13pt;
                min-width: 320px;
            }
            QMessageBox QPushButton {
                color: #2b0b0b;
                background-color: #FFFFFF;
                border: 1px solid #800000;
                border-radius: 4px;
                font-family: "Microsoft YaHei";
                font-size: 11pt;
                min-width: 90px;
                min-height: 32px;
            }
            QMessageBox QPushButton:hover { background-color: #FFF4CC; }
            QMessageBox QPushButton:pressed { background-color: #E6E6E6; }
        """)
        # 单独设置实际的 OK 按钮，避免主窗口/全局 QSS 覆盖 QMessageBox 的子控件规则。
        ok_button = message_box.button(QMessageBox.Ok)
        if ok_button is not None:
            ok_button.setAutoFillBackground(True)
            ok_button.setStyleSheet("""
                QPushButton {
                    color: #2b0b0b;
                    background-color: #FFFFFF;
                    border: 1px solid #800000;
                    border-radius: 4px;
                    font-family: "Microsoft YaHei";
                    font-size: 11pt;
                    min-width: 90px;
                    min-height: 32px;
                }
                QPushButton:hover { background-color: #FFF4CC; }
                QPushButton:pressed { background-color: #E6E6E6; }
            """)
        return message_box.exec_()

    # AI难度选项
    AI_DIFFICULTY = {
        '初出茅庐': '6',
        '久经沙场': '5',
        '冷酷凶残': '4',
    }

    # 颜色选项
    COLORS = [
        '随机', '黄色', '红色', '蓝色', '绿色',
        '橙色', '紫色', '青色', '粉色',
    ]

    # 对应 color_mapping 索引的颜色十六进制代码（用于在下拉中显示色块）
    

    # 小队选项
    TEAMS = ['无', 'A', 'B', 'C', 'D']

    # 最大AI数量
    MAX_AI_COUNT = 7

    def __init__(self, parent=None, map_value=None, csf_value=None, country_mapping=None, mix_lang=None, mix99=None,
                 mix_localmd=None, preloading=False, deferred=False, resource_paths=None):
        super().__init__(parent)
        self.setProperty('responsivePageManaged', True)
        self._debug_log(f'开始构造 SinglePlayerWindow，preloading={preloading}')
        self._content_loading = deferred
        self._content_ready = False
        self.realpath = getattr(parent, 'realpath', os.getcwd())
        self._game_menu_timer = QTimer(self)
        self._game_menu_timer.setInterval(500)
        self._game_menu_timer.timeout.connect(self._sync_game_menu)
        self._patch_on_game_exit = False
        QApplication.instance().applicationStateChanged.connect(self._on_app_state_changed)
        self._preloading = preloading
        self._user_config = getattr(parent, 'user_config', None)
        self._has_been_shown = False  # 用于区分首次 show 和重新打开，重新打开时需重置 UI
        self._sound_enabled = not preloading
        self.map_value = map_value or {}
        self.csf_value = csf_value or {}
        self.country_mapping = country_mapping or {}
        self.color_mapping = color_mapping or {}
        self.color_list = color_list or []
        self.color_list_to_text = color_list_to_text or {}
        self.mix_lang = mix_lang  # langmd.mix 的 MixReader 实例（保留兼容）
        self.mix99 = mix99  # expandmd99.mix 的 MixReader 实例，用于读取 mpmodesmd.ini
        self.mix_localmd = mix_localmd
        image_path = (resource_paths.get if resource_paths is not None else
                      lambda name: get_mix_image_path(self.mix_localmd, name))
        background = resource_paths.get('_singleplayer_background_image') if resource_paths else None
        if background is not None:
            self._options_bg_pixmap = QPixmap.fromImage(background)
        self._combo_style = get_skirmish_combo_style(
            image_path(MIX_UI_COMBO_ARROW_PCX))
        self._checkbox_style = get_skirmish_checkbox_style(
            image_path(MIX_UI_CHECKBOX_CHECKED_PCX),
            image_path(MIX_UI_CHECKBOX_CLEAR_PCX))
        self._slider_style = get_skirmish_slider_style(
            image_path(MIX_UI_SLIDER_GRIP_PCX))
        self._track_value_background_path = image_path(
            MIX_UI_DIFFICULTY_SLIDER_GRIP_PCX)
        self._track_value_style = get_skirmish_track_value_style(
            self._track_value_background_path)
        self._mix_maps = None  # 地图 MIX 读取器（expandmd96/94.mix），按需加载
        self._preview_cache = OrderedDict()  # LRU 缓存（maxlen=30），避免无限增长
        self._preview_cache_maxlen = 30
        self._recomputing = False  # _recompute_uniques 防重入标志，阻断信号风暴
        self._observer_mode_active = False
        self._human_row_snapshot = None

        # 从 mix99 (expandmd99.mix) 中读取 mpmodesmd.ini，获取游戏模式配置
        self.modeini_info = {}
        self.battle_modes = {}  # {GameMode数值(str): {'gui_key', 'stt_key', 'ini_file', 'map_mode', 'is_default', 'display_name'}}
        if self.mix99:
            try:
                raw_modeini = self.mix99.findini('mpmodesmd.ini')
                if raw_modeini and 'battle' in raw_modeini:
                    self.modeini_info = raw_modeini
                    for mode_id, value_str in raw_modeini['battle'].items():
                        parts = [p.strip() for p in value_str.split(',')]
                        if len(parts) >= 4:
                            gui_key = parts[0]  # 如 'gui:battlee'
                            stt_key = parts[1]  # 如 'stt:modebattle'
                            ini_file = parts[2]  # 如 'mpbattleemd.ini'
                            map_mode = parts[3]  # 如 'standard'
                            is_default = parts[4].strip().lower() == 'true' if len(parts) > 4 else False
                            # 从 csf 中查找中文显示名
                            display_name = gui_key  # 默认显示原始key
                            csf_key = gui_key.lower()
                            if csf_key in self.csf_value:
                                display_name = self.csf_value[csf_key].get('text', gui_key)
                            self.battle_modes[mode_id] = {
                                'gui_key': gui_key,
                                'stt_key': stt_key,
                                'ini_file': ini_file,
                                'map_mode': map_mode,
                                'is_default': is_default,
                                'display_name': display_name,
                            }
            except Exception as e:
                logging.error(f'[SinglePlayerWindow] 读取 mpmodesmd.ini 失败: {e}')

        # Standalone window geometry belongs to PageDialogShell. Keeping this
        # root size-neutral prevents an embedded page from expanding its host.
        self.setWindowTitle("单人游戏 - 遭遇战配置")
        self.setMinimumSize(0, 0)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # 音效播放器池（每个音效4个播放器轮换，避免mp3解码延迟导致音效丢失）
        # 音效1=下拉框, 2=地图列表, 3=单选框, 4=slider, 5=按钮
        self._sound_pools = []   # list of list: [[p0,p1,p2,p3], [p0,p1,p2,p3], ...]
        self._sound_buffers = []  # QMediaPlayer 异步读取期间必须保持 QBuffer 存活
        self._sound_pool_idx = [0, 0, 0, 0, 0]  # 每个音效当前轮到哪个播放器
        self._sound_players = []  # 兼容旧代码（不再使用）
        self._current_preview_pixmap = None

        # 构建地图列表数据
        self.map_list = self._build_map_list()

        # 构建国家列表
        self.country_list = self._build_country_list()

        # ── 随机设置 ──
        # 地图随机
        self._map_random_enabled = False        # 开启地图随机
        # 国家随机
        self._country_random_enabled = True     # 默认开启
        # 阵营分组（基于注册 ID）
        self._country_side_map = {}
        from launcher_lib.ui.singleplayer_settings import country_side_for_id
        for cname, cinfo in self.country_mapping.items():
            try:
                cid = int(cinfo.get('id', -1))
            except Exception:
                cid = -1
            side = country_side_for_id(cid)
            if cname not in self._country_side_map:
                self._country_side_map.setdefault(side, []).append(cname)

        self._preview_pending = set()
        self._preview_data_lock = threading.Lock()
        context = SimpleNamespace(realpath=self.realpath, _mix_maps=None,
                                  map_list=self.map_list)
        for name in ('_get_mix_maps', '_read_map_data', '_render_full_map', '_render_terrain_map'):
            setattr(context, name, MethodType(getattr(type(self), name), context))
        context._get_tile_color = self._get_tile_color
        renderer_url = self._get_maprender_url()
        context._get_maprender_url = lambda: renderer_url
        self._preview_data_context = context
        if deferred:
            layout = QVBoxLayout(self)
            self._loading_label = QLabel('正在准备单人游戏…', self)
            self._loading_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(self._loading_label)
            self._build_steps = self._iter_init_ui()
            self._build_timer = QTimer(self)
            self._build_timer.setInterval(8)
            self._build_timer.timeout.connect(self._advance_content_build)
            QTimer.singleShot(50, self._start_content_build)
        else:
            self._init_ui()
            self._finish_content_build()

    def _advance_content_build(self):
        # Returning to the menu pauses work instead of moving the startup freeze there.
        if not self.isVisible() and not getattr(self, '_build_for_challenge', False):
            return
        started = time.perf_counter()
        try:
            message = next(self._build_steps)
            if message:
                self._loading_label.setText(message)
        except StopIteration:
            if not getattr(self, '_finishing_content', False):
                self._finishing_content = True
                self._build_steps = self._iter_finish_content()
            else:
                self._build_timer.stop()
        except Exception:
            self._build_timer.stop()
            self._content_loading = False
            self._content_error = True
            self._root_stack.hide()
            self._loading_label.setText('单人游戏加载失败，请返回后重试')
            self._loading_label.show()
            logging.exception('[SinglePlayerWindow] 页面分步构建失败')
        finally:
            log_info('[performance] stage=singleplayer.build_slice elapsed=%.1fms' %
                     ((time.perf_counter() - started) * 1000), force=True)

    def _finish_content_build(self):
        for _step in self._iter_finish_content():
            pass

    def _iter_finish_content(self):
        self._content_loading = False
        label = getattr(self, '_loading_label', None)
        if label is not None:
            label.hide()
        self._root_stack.setEnabled(False)
        self._root_stack.show()
        self._sound_enabled = False
        yield
        layout_singleplayer(self, self.size())
        yield
        self.update_player_name(getattr(self.parent(), 'player_id', ''))
        self._select_initial_map()
        yield
        self._restore_saved_spawn_config()
        yield
        self._content_ready = True
        self._build_for_challenge = False
        self._root_stack.setEnabled(True)
        self._sound_enabled = True
        self.content_ready.emit()
        # WAV extraction runs in a worker; create a single player per GUI tick.
        BackgroundAssets(self, lambda: load_mix_wav_bytes(self.mix_lang, MIX_UI_SOUND_NAMES),
                         self._prepare_sound_players, name='WAWSinglePlayerSounds')

    def _prepare_sound_players(self, wavs, error):
        self._prepared_sound_wavs = wavs or {}
        self._sound_pools = [[] for _ in MIX_UI_SOUND_NAMES]
        self._sound_build_index = 0
        self._sound_build_timer = QTimer(self)
        self._sound_build_timer.setInterval(16)
        self._sound_build_timer.timeout.connect(self._build_sound_player)
        if self.isVisible():
            self._sound_build_timer.start()

    def _start_content_build(self):
        if (self.isVisible() or getattr(self, '_build_for_challenge', False)) and not self._content_ready:
            self._build_timer.start()

    def prepare_today_challenge(self):
        """Build the hidden page for a direct daily-challenge launch."""
        if not self._content_ready:
            self._build_for_challenge = True
            self._start_content_build()

    def hideEvent(self, event):
        for name in ('_build_timer', '_sound_build_timer'):
            timer = getattr(self, name, None)
            if timer is not None:
                timer.stop()
        super().hideEvent(event)

    def _build_sound_player(self):
        if not self.isVisible():
            return
        index = self._sound_build_index
        if index >= len(MIX_UI_SOUND_NAMES) * 4:
            self._sound_build_timer.stop()
            self._prepared_sound_wavs = None
            return
        sound = index // 4
        try:
            pools, buffers = create_qt_sound_pools(
                self, self.mix_lang, [MIX_UI_SOUND_NAMES[sound]],
                fallback_paths=[MIX_UI_SOUND_FALLBACK_FILES[sound]], pool_size=1,
                prepared_wavs=self._prepared_sound_wavs)
        except Exception:
            self._sound_build_timer.stop()
            self._sound_build_index = len(MIX_UI_SOUND_NAMES) * 4
            self._prepared_sound_wavs = None
            logging.exception('[SinglePlayerWindow] 音效播放器准备失败')
            return
        self._sound_pools[sound].extend(pools[0])
        self._sound_buffers.extend(buffers)
        self._sound_build_index += 1

    def _select_initial_map(self):
        """在布局完成后选择首张地图，避免初始化信号触发用户音效。"""
        if not self.map_list_widget.count():
            self._debug_log('首图选择跳过：地图列表为空')
            return
        self._debug_log('开始选择首张地图')
        self.map_list_widget.blockSignals(True)
        self.map_list_widget.setCurrentRow(0)
        self.map_list_widget.blockSignals(False)
        self._on_map_selected(0)
        self._refresh_initial_preview()
        self._debug_log('首张地图选择完成')

    def update_player_name(self, player_name):
        """Refresh the local player's displayed name after profile changes."""
        if not hasattr(self, 'player_name_combo'):
            return
        name = str(player_name or '').strip() or 'World at War'
        if self.player_name_combo.count():
            self.player_name_combo.setItemText(0, name)
        else:
            self.player_name_combo.addItem(name)
        self._sync_local_player_slot()

    def _sync_local_player_slot(self):
        """Show the local identity in exactly one slot, including on refresh."""
        observing = bool(getattr(self, '_observer_mode_active', False))
        if hasattr(self, 'first_slot_stack'):
            self.first_slot_stack.setCurrentWidget(
                self.first_ai_slot_combo if observing else self.player_name_combo)
        if hasattr(self, 'observer_name_label'):
            self.observer_name_label.setText(
                self.player_name_combo.currentText() if observing else '')

    def _refresh_initial_preview(self):
        """首张地图预览必须在实际控件尺寸可用后再缩放。"""
        if not self._content_ready:
            return
        if not hasattr(self, 'map_preview_label'):
            self._debug_log('首图刷新跳过：预览控件不存在')
            return
        self._debug_log(f'开始刷新首图，preview_label_size={self.map_preview_label.size().width()}x{self.map_preview_label.size().height()}')
        if self.layout() is not None:
            self.layout().activate()
        self.updateGeometry()
        self.map_preview_label.updateGeometry()
        if hasattr(self, 'filtered_maps') and self.filtered_maps:
            self._on_map_selected(self.map_list_widget.currentRow())
        self._debug_log(f'首图刷新完成，preview_label_size={self.map_preview_label.size().width()}x{self.map_preview_label.size().height()}')

    def show(self):
        """重写 show()：若是重新打开窗口（非首次），先重置 UI 到默认状态，避免上次配置残留。"""
        if self._has_been_shown and self._content_ready and not self._sync_game_menu():
            self._reset_ui_to_defaults()
            self._restore_saved_spawn_config()
        super().show()

    def _restore_saved_spawn_config(self):
        """Restore the last generated single-player spawn configuration."""
        content = load_spawn_cache('singleplayer')
        parser = parse_spawn_cache(content)
        if parser is None:
            return False
        self._restoring_spawn_config = True
        try:
            settings = parser['Settings']

            # Restore mode before map so the map list is filtered consistently.
            game_mode = settings.get('GameMode', '')
            mode_index = -1
            for i in range(self.mode_filter_combo.count()):
                if str(self.mode_filter_combo.itemData(i) or '') == str(game_mode):
                    mode_index = i
                    break
            self.mode_filter_combo.blockSignals(True)
            if mode_index >= 0:
                self.mode_filter_combo.setCurrentIndex(mode_index)
            self.mode_filter_combo.blockSignals(False)
            mode_data = self.mode_filter_combo.currentData()
            self._populate_map_list_widget(mode_data, self.player_filter_combo.currentData())

            map_id = settings.get('MapID', '')
            map_row = next(
                (i for i, entry in enumerate(self.filtered_maps)
                 if str(entry.get('section', '')) == str(map_id)),
                -1,
            )
            if map_row >= 0:
                self.map_list_widget.blockSignals(True)
                self.map_list_widget.setCurrentRow(map_row)
                self.map_list_widget.blockSignals(False)
                self._on_map_selected(map_row)
            saved_is_spectator = (
                settings.get('IsSpectator', '').strip().lower()
                in ('true', 'yes', '1')
            )
            spectator_checkbox = self.option_checkboxes.get('观察者')
            if spectator_checkbox is not None:
                spectator_checkbox.setChecked(saved_is_spectator)
            try:
                # Available rows follow map capacity; AIPlayers only controls
                # which of those rows receive restored participants below.
                self._set_ai_count(_singleplayer_ai_capacity(
                    self._current_map_capacity(), saved_is_spectator))
            except (ValueError, TypeError):
                pass

            def _int_value(section, key, default=None):
                try:
                    return int(parser.get(section, key))
                except (ValueError, TypeError, configparser.Error):
                    return default

            # Resolve the generated country/color IDs back to launcher values.
            country_by_id = {}
            for name, info in self.country_mapping.items():
                try:
                    country_by_id[int(info.get('id'))] = name
                except (TypeError, ValueError):
                    pass

            def _set_text(combo, value):
                if value is None:
                    return
                idx = combo.findText(str(value))
                if idx >= 0:
                    combo.setCurrentIndex(idx)

            if not saved_is_spectator:
                player_country = country_by_id.get(_int_value('Settings', 'Side'))
                _set_text(self.player_country_combo, player_country)

            def _color_value(section, key):
                value = _int_value(section, key)
                if value is None:
                    return None
                display_name = next((name for name, idx in self.color_mapping.items()
                                     if int(idx) == value), None)
                if display_name is None:
                    return None
                return next((hex_value for hex_value, text_value in self.color_list_to_text.items()
                             if text_value == display_name), display_name)

            if not saved_is_spectator:
                player_color = _color_value('Settings', 'Color') or _color_value('HouseColors', 'Multi1')
                if player_color is not None:
                    self._populate_color_combo(self.player_color_combo, player_color)

            spawn_section = parser['SpawnLocations'] if parser.has_section('SpawnLocations') else {}
            if not saved_is_spectator:
                _set_text(self.player_position_combo,
                          str(int(spawn_section.get('Multi1')) + 1) if spawn_section.get('Multi1') is not None else None)
                _set_text(self.player_team_combo, 'A')

            setting_to_option = {
                'ShortGame': '快速游戏', 'MCVRedeploy': '基地重新部署',
                'MultiEngineer': '多位工程师', 'Superweapons': '超级武器',
                'BuildOffAlly': '于盟友基地建设', 'Crates': '升级工具箱',
                'FogOfWar': '半透明迷雾',
            }
            for key, name in setting_to_option.items():
                if name in self.option_checkboxes and key in settings:
                    self.option_checkboxes[name].setChecked(
                        settings.get(key, '').strip().lower() in ('true', 'yes', '1')
                    )
            try:
                self.speed_slider.setValue(max(1, min(6, 6 - int(settings.get('GameSpeed', 1)))))
                self.funds_slider.setValue(max(0, min(8, (int(settings.get('Credits', 10000)) - 10000) // 5000)))
                self.troops_slider.setValue(max(0, min(20, int(settings.get('UnitCount', 20)))))
            except (ValueError, TypeError):
                pass

            handicaps = parser['HouseHandicaps'] if parser.has_section('HouseHandicaps') else {}
            countries = parser['HouseCountries'] if parser.has_section('HouseCountries') else {}
            colors = parser['HouseColors'] if parser.has_section('HouseColors') else {}
            ai_controls = []
            if saved_is_spectator:
                ai_controls.append({
                    'slot': self.first_ai_slot_combo,
                    'country': self.player_country_combo,
                    'color': self.player_color_combo,
                    'team': self.player_team_combo,
                    'position': self.player_position_combo,
                })
            ai_controls.extend(self.ai_rows)
            ai_count = max(0, int(settings.get('AIPlayers', 0)))
            house_numbers = _ai_house_numbers(ai_count, saved_is_spectator)
            saved_house_numbers = house_numbers
            if saved_is_spectator and 'Multi1' in countries:
                # Configs generated while observer AI started at Multi1 are
                # still readable after restoring the reserved Multi1 slot.
                saved_house_numbers = [index - 1 for index in house_numbers]
            for index, row in zip(saved_house_numbers, ai_controls):
                # _set_ai_count leaves active rows with an enabled slot combo,
                # while the other controls are disabled until a difficulty is
                # selected.  Do not use country.enabled as the active-row test.
                # The root stack is disabled while the initial cache loads.
                # Inspect row availability independently of that loading lock.
                if not row['slot'].isEnabledTo(self._root_stack):
                    continue
                slot_value = _int_value('HouseHandicaps', 'Multi%d' % index, 1)
                slot_index = ({2: 0, 1: 1, 0: 2}.get(slot_value, 1)
                              if row['slot'] is self.first_ai_slot_combo
                              else {2: 1, 1: 2, 0: 3}.get(slot_value, 2))
                row['slot'].setCurrentIndex(slot_index)
                country_id = _int_value('HouseCountries', 'Multi%d' % index)
                _set_text(row['country'], country_by_id.get(country_id))
                color_value = _color_value('HouseColors', 'Multi%d' % index)
                if color_value is not None:
                    self._populate_color_combo(row['color'], color_value)
                try:
                    position = int(spawn_section.get('Multi%d' % index)) + 1
                    _set_text(row['position'], str(position))
                except (ValueError, TypeError):
                    pass

            # Reconstruct the launcher team labels from the generated alliances.
            houses = {index: set() for index in saved_house_numbers}
            if not saved_is_spectator:
                houses.setdefault(1, set())
            for section_name in parser.sections():
                if not (section_name.startswith('Multi') and section_name.endswith('_Alliances')):
                    continue
                try:
                    house = int(section_name[5:-10])
                except ValueError:
                    continue
                houses.setdefault(house, set())
                for value in parser[section_name].values():
                    try:
                        other = int(value) + 1
                    except (ValueError, TypeError):
                        continue
                    houses[house].add(other)
                    houses.setdefault(other, set()).add(house)
            groups = []
            active_houses = set(saved_house_numbers)
            if not saved_is_spectator:
                active_houses.add(1)
            unseen = set(active_houses)
            while unseen:
                root = min(unseen)
                group = {root}
                pending = [root]
                unseen.remove(root)
                while pending:
                    current = pending.pop()
                    for other in houses.get(current, ()):
                        if other in unseen:
                            unseen.remove(other)
                            group.add(other)
                            pending.append(other)
                groups.append(group)
            labels = {}
            for label, group in zip(('A', 'B', 'C', 'D'), groups):
                for house in group:
                    labels[house] = label
            if not saved_is_spectator:
                _set_text(self.player_team_combo, labels.get(1, 'A'))
            for index, row in zip(saved_house_numbers, ai_controls):
                if row['team'].isEnabledTo(self._root_stack):
                    _set_text(row['team'], labels.get(index, '无' if saved_is_spectator else 'B'))

            self._recompute_uniques()
            logging.info('[SinglePlayerWindow] restored cached spawn.ini')
            return True
        except Exception:
            logging.exception('[SinglePlayerWindow] failed to restore cached spawn.ini')
            return False
        finally:
            self._restoring_spawn_config = False

    def _reset_ui_to_defaults(self):
        """将 UI 所有控件重置为初始默认值。

        调用时机：用户关闭单人窗口后再次打开时自动触发。
        窗口构造时的 _init_ui 已经设置好初始值，此方法将运行时被用户修改过的
        控件（筛选器、玩家配置、滑动条、复选框、AI 行等）恢复原状。
        """
        # 1. 筛选器归零 → 重建地图列表
        self.mode_filter_combo.blockSignals(True)
        self.player_filter_combo.blockSignals(True)
        default_mode_index = self.mode_filter_combo.findData('5')
        self.mode_filter_combo.setCurrentIndex(max(0, default_mode_index))
        self.player_filter_combo.setCurrentIndex(0)
        self.mode_filter_combo.blockSignals(False)
        self.player_filter_combo.blockSignals(False)
        self._populate_map_list_widget(self.mode_filter_combo.currentData(), None)

        # 1.5 关闭地图随机
        if hasattr(self, '_map_random_cb'):
            self._map_random_cb.blockSignals(True)
            self._map_random_cb.setChecked(False)
            self._map_random_cb.blockSignals(False)
        self._map_random_enabled = False
        if hasattr(self, 'map_list_widget'):
            self.map_list_widget.show()
            self.map_list_widget.setEnabled(True)
        if hasattr(self, '_random_map_label') and self._random_map_label:
            self._random_map_label.hide()
        if hasattr(self, 'map_preview_label'):
            self.map_preview_label.show()
        if hasattr(self, '_preview_hint_label'):
            self._preview_hint_label.show()

        # 1.6 重置随机设置状态
        # 2. 玩家配置。先退出观察者模式，再写默认值，避免模式切换
        # 恢复旧的真人行快照并覆盖下面的默认配置。
        observer_checkbox = self.option_checkboxes.get('观察者')
        if observer_checkbox is not None and observer_checkbox.isChecked():
            observer_checkbox.setChecked(False)
        if len(self.country_list) > 1:
            self.player_country_combo.setCurrentIndex(1)
        if len(self.color_list) > 0:
            self.player_color_combo.setCurrentIndex(1)
        self.player_team_combo.setCurrentText('A')
        self.player_position_combo.setCurrentIndex(0)

        # 3. 滑动条
        self.speed_slider.setValue(5)
        self.funds_slider.setValue(8)
        self.troops_slider.setValue(20)

        # 4. 复选框
        _check_defaults = {
            '快速游戏': True, '基地重新部署': True,
            '升级工具箱': False, '超级武器': False,
            '于盟友基地建设': True, '自动维修建筑': True,
            '多位工程师': False, '观察者': False,
            '半透明迷雾': False,
        }
        for name, cb in self.option_checkboxes.items():
            try:
                cb.setChecked(_check_defaults.get(name, False))
            except Exception:
                pass

        # 5. 所有 AI 行归零（_set_ai_count 只重置 inactive 行，这里覆盖 active 行）
        for row in self.ai_rows:
            for widget in row.values():
                try:
                    widget.blockSignals(True)
                    widget.setCurrentIndex(0)
                    widget.blockSignals(False)
                except Exception:
                    pass

        # 6. 选中首张地图（触发 _on_map_selected → _set_ai_count 修正行启用状态）
        if self.map_list_widget.count() > 0:
            self.map_list_widget.blockSignals(True)
            self.map_list_widget.setCurrentRow(0)
            self.map_list_widget.blockSignals(False)
            self._on_map_selected(0)
            self._refresh_initial_preview()

        self._debug_log('UI 已重置到默认状态')

    def _prepare_page_patch(self):
        from launcher_lib.core import helpers
        window = helpers.window
        if window is None:
            return
        preparation = getattr(self, '_page_patch_preparation', None)
        if preparation is None:
            exe_path = os.path.join(self.realpath, window.paths.gamemd_exe)
            preparation = PagePatchPreparation(exe_path, window.user_config)
            self._page_patch_preparation = preparation
        preparation.prepare()

    def _wait_for_page_patch(self, callback):
        preparation = getattr(self, '_page_patch_preparation', None)
        if preparation is None:
            QTimer.singleShot(0, lambda: callback(False, '请重新进入页面以准备游戏补丁'))
        else:
            preparation.when_ready(callback)

    def _on_app_state_changed(self, state):
        if state == Qt.ApplicationActive and self.isVisible():
            self._sync_game_menu()

    def _sync_game_menu(self):
        preparing = getattr(self, '_start_request_busy', False)
        running = not preparing and game_launch_active(self.realpath)
        # Disable the page, so map filters, AI slots and lazily-created
        # subpages retain their own enabled/disabled rules when it unlocks.
        self.setDisabled(preparing or running)
        if running:
            if hasattr(self, 'start_btn'):
                self.start_btn.setText('游戏启动中 / 运行中')
            if not self._game_menu_timer.isActive():
                self._game_menu_timer.start()
        elif self._game_menu_timer.isActive():
            self._game_menu_timer.stop()
            if hasattr(self, 'start_btn') and not preparing:
                self.start_btn.setText('开始游戏')
        if self._patch_on_game_exit and not (running or preparing) and self.isVisible():
            self._patch_on_game_exit = False
            self._prepare_page_patch()
        return preparing or running

    def showEvent(self, event):
        self._debug_log(f'showEvent 进入，size={self.size().width()}x{self.size().height()}，geometry={self.geometry().getRect()}')
        super().showEvent(event)
        self._patch_on_game_exit = False
        if self._sync_game_menu():
            self._patch_on_game_exit = True
        else:
            self._prepare_page_patch()
        # Let the selected map request the render slot before bulk cache warming
        # starts competing for disk and renderer time.
        QTimer.singleShot(
            1000, lambda: start_map_cache(
                self.realpath, self.map_list, self._get_maprender_url()))
        if hasattr(self, '_build_timer') and not self._content_ready:
            QTimer.singleShot(50, self._start_content_build)
        sounds = getattr(self, '_sound_build_timer', None)
        if sounds is not None and self._sound_build_index < len(MIX_UI_SOUND_NAMES) * 4:
            sounds.start()
        was_first_show = not self._has_been_shown
        self._has_been_shown = True
        self._preloading = False
        self._sound_enabled = True
        # Embedded pages are positioned by the host layout. Moving them to the
        # screen center here causes a visible geometry jump before the host
        # layout restores the correct position.
        if not getattr(self, '_embedded_mode', False):
            self._center_on_screen()
        if was_first_show and self._content_ready:
            # 首次 show 触发初始预览；重新打开时 _reset_ui_to_defaults 已处理预览
            QtCore.QTimer.singleShot(0, self._refresh_initial_preview)
        self._debug_log(f'showEvent 完成，geometry={self.geometry().getRect()}，visible={self.isVisible()}')

    def resizeEvent(self, event):
        """窗口尺寸变化时重新按预览控件尺寸缩放地图图片。"""
        super().resizeEvent(event)
        if getattr(self, '_content_loading', False):
            return
        if self._participant_popup_open():
            self._layout_deferred = True
            return
        layout_singleplayer(self, event.size())
        # Keep stacked subpages in sync as well; they do not participate in
        # the native page layout while hidden, so their buttons otherwise keep
        # their construction-time font and corner radius.
        for page in (getattr(self, '_random_settings', None),
                     getattr(self, '_save_load_page', None)):
            hook = getattr(page, 'relayout_for_size', None)
            if callable(hook):
                hook(event.size())
        self._rescale_current_preview()
        # 同步随机地图标签大小
        if (hasattr(self, '_random_map_label') and self._random_map_label
                and not self._random_map_label.isHidden()
                and hasattr(self, 'map_preview_label')):
            self._random_map_label.setGeometry(self.map_preview_label.geometry())

    def _participant_popup_open(self):
        """Return whether a participant Combo popup is being displayed."""
        container = getattr(self, 'participant_container', None)
        if container is None:
            return False
        return any(
            combo.property('_popup_open')
            for combo in container.findChildren(QComboBox)
        )

    def _flush_deferred_layout(self):
        if not getattr(self, '_layout_deferred', False):
            return
        if self._participant_popup_open():
            return
        self._layout_deferred = False
        layout_singleplayer(self, self.size())

    def _layout_after_combo_change(self):
        if self._participant_popup_open():
            self._layout_deferred = True
            return
        layout_singleplayer(self, self.size())

    def closeEvent(self, event):
        """关闭窗口时释放音效池中的 QMediaPlayer，避免资源累积。"""
        try:
            for pool in self._sound_pools:
                for p in pool:
                    try:
                        p.stop()
                        p.deleteLater()
                    except Exception:
                        pass
            self._sound_pools.clear()
        except Exception:
            pass
        super().closeEvent(event)

    def _rescale_current_preview(self):
        """使用未缩放的原图刷新右下角地图预览，避免预加载尺寸被永久保留。"""
        pixmap = self._current_preview_pixmap
        if pixmap is None or pixmap.isNull() or not hasattr(self, 'map_preview_label'):
            return
        if isinstance(self.map_preview_label, MapPreviewWidget):
            self.map_preview_label.update()
            return
        target_size = self.map_preview_label.size()
        if target_size.width() < 32 or target_size.height() < 32:
            target_size = self.map_preview_label.parentWidget().size()
        if target_size.width() < 32 or target_size.height() < 32:
            return
        self._debug_log(
            f'刷新预览实际尺寸：label={self.map_preview_label.size().width()}x'
            f'{self.map_preview_label.size().height()}，target={target_size.width()}x{target_size.height()}，'
            f'pixmap={pixmap.width()}x{pixmap.height()}')
        self.map_preview_label.update()

    def _center_on_screen(self):
        """显示前按当前窗口尺寸居中，避免预加载实例沿用异常的左上角位置。"""
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        frame = self.frameGeometry()
        frame.moveCenter(available.center())
        self.move(frame.topLeft())

    def _play_sound(self, idx=1):
        """播放指定编号的点击音效（1=下拉框, 2=地图列表, 3=单选框, 4=slider, 5=按钮）
        策略：立即停止该音效的所有播放器，然后用第一个播放器播放，
        确保用户快速点击时不会堆积延迟，始终播放最新一次操作的音效。
        """
        if (not self._sound_enabled
                or getattr(self, '_restoring_spawn_config', False)):
            return
        try:
            if not self._sound_pools:
                return
            i = max(0, min(idx - 1, len(self._sound_pools) - 1))
            pool = self._sound_pools[i]
            if not pool:
                return
            # 停止所有播放器（清除任何未完成的播放），然后用第一个立即播放
            player_index = self._sound_pool_idx[i] % len(pool)
            self._sound_pool_idx[i] = (player_index + 1) % len(pool)
            player = pool[player_index]
            player.stop()
            player.setPosition(0)
            player.play()
        except Exception:
            pass

    def _build_map_list(self):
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
                # 读取 gamemode 与 maxplayers（尽量容错）
                gamemode = section.get('gamemode', '').strip() or '默认'
                # 支持多个模式由逗号分隔（例如: 'standard, phone, pvpgame'）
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
                try:
                    # PVE maps expose a supported player range instead of a
                    # single fixed count (for example MinPlayers=2,
                    # MaxPlayers=3).  Keep the range with the map entry so
                    # the UI can filter it correctly.
                    minplayers = int(section.get('minplayers', maxplayers))
                except Exception:
                    minplayers = maxplayers
                result.append({
                    'name': map_name,
                    'section': section_name,
                    'gamemode': gamemode,
                    'gamemodes': gamemodes,  # 直接保留原始模式名，不再展开难度后缀
                    'minplayers': minplayers,
                    'maxplayers': maxplayers,
                })
            result.extend(discover_local_yrm_maps(
                getattr(self, 'realpath', None) or os.getcwd()))
        except Exception as e:
            logging.error(f'[SinglePlayerWindow] 构建地图列表失败: {e}')
        return result

    def _build_country_list(self):
        """构建国家名称列表（不含"隐藏"国家），同时构建 id→name 反向映射。

        country_mapping 中 id 最大的国家被视为"隐藏"国家，
        不出现在下拉框中，只能通过"随机"碰运气获取。
        """
        # 构建 id → name 反向映射（包含所有国家，包括隐藏的）
        self._country_id_to_name = {}
        for name, info in self.country_mapping.items():
            try:
                cid = int(info.get('id', 0))
                self._country_id_to_name[cid] = name
            except Exception:
                pass

        # 找出 id 最大的国家（隐藏国家）
        if self._country_id_to_name:
            self._max_country_id = max(self._country_id_to_name.keys())
        else:
            self._max_country_id = 0

        # 下拉框列表：排除隐藏国家
        hidden_name = self._country_id_to_name.get(self._max_country_id, None)
        visible_countries = [n for n in self.country_mapping.keys() if n != hidden_name]
        return ['随机'] + visible_countries

    def _load_mode_name_mapping(self):
        """Load mode_name_mapping from available info.json locations.

        Order:
        - If parent().extra_info exists and has 'mode_name_mapping', use it.
        - If parent().paths.temp_dir + parent().paths.info_json_filename exists, load it.
        - Try local './info.json'.
        - Otherwise return empty dict.
        """
        mapping = {}
        p = self.parent()
        try:
            if p is not None and hasattr(p, 'extra_info') and isinstance(p.extra_info, dict):
                mm = p.extra_info.get('mode_name_mapping')
                if isinstance(mm, dict):
                    return mm
        except Exception:
            pass

        # try parent's paths.temp_dir/info_json_filename
        try:
            if p is not None and hasattr(p, 'paths'):
                # info_path = os.path.join(p.paths.temp_dir, p.paths.info_json_filename)
                info_path = os.path.join(p.paths.temp_dir, 'info2.json')
                if os.path.exists(info_path):
                    with open(info_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        mm = data.get('mode_name_mapping')
                        if isinstance(mm, dict):
                            return mm
        except Exception:
            pass

        # try local info.json
        try:
            local = './' + getattr(p.paths, 'info_json_filename', 'info2.json') if p is not None and hasattr(p, 'paths') else './info2.json'
            if os.path.exists(local):
                with open(local, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    mm = data.get('mode_name_mapping')
                    if isinstance(mm, dict):
                        return mm
        except Exception:
            pass

        return mapping

    def _get_maprender_url(self):
        """从 parent 已加载的 extra_info2 中读取 maprender_url。

        extra_info2 由主窗口启动时从 info2.json 加载并缓存到内存，
        无需重复读取文件。
        """
        default_url = (
            'https://gitee.com/ccworld/maprander/releases/download/cc/CNCMaps.Renderer.zip'
        )
        p = self.parent()
        if p is not None and hasattr(p, 'extra_info2') and isinstance(p.extra_info2, dict):
            url = p.extra_info2.get('maprender_url')
            if url:
                return url
        return default_url

    def _init_ui(self):
        for _step in self._iter_init_ui():
            pass

    def _iter_init_ui(self):
        """初始化界面布局"""
        # ── QStackedWidget 根容器：page0=正常单人界面, page1=随机设置 ──
        self._root_stack = QStackedWidget(self)
        if self._content_loading:
            self._root_stack.hide()
        root_layout = self.layout() or QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        root_layout.addWidget(self._root_stack)

        # ====== Page 0: 正常单人游戏配置界面 ======
        page0 = QWidget(self._root_stack)
        page0.setObjectName('singlePlayerConfigurationPage')
        page0.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        page0.setMinimumSize(0, 0)
        main_layout = QHBoxLayout(page0)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # 背景由 SinglePlayerWindow.paintEvent 统一绘制一张图片。
        # 不在父控件设置背景 QSS，避免样式级联到所有子控件。

        # ========== 左侧：地图选择列表 ==========
        left_widget = QWidget()
        self._map_column = left_widget
        left_widget.setAttribute(Qt.WA_TranslucentBackground)
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)

        map_label = QLabel("选择地图")
        self.map_title_label = map_label
        map_label.setFont(QFont("SimSun", MAP_SECTION_TITLE_FONT_SIZE, QFont.Bold))
        map_label.setStyleSheet("color: #FFD400; margin-bottom: 5px;")
        # 模式筛选下拉（位于地图列表上方）
        self.mode_filter_combo = SoundComboBox()
        self.mode_filter_combo.set_sound_func(self._play_sound)
        self.mode_filter_combo.setStyleSheet(self._combo_style)
        # 从 battle_modes（mpmodesmd.ini 解析结果）构建模式筛选项
        # userData 存储 GameMode 数值（str），用于生成 spawn.ini 时直接写入
        if self.battle_modes:
            # 按 GameMode 数值排序
            for mode_id in sorted(self.battle_modes.keys(), key=lambda x: int(x)):
                mode_info = self.battle_modes[mode_id]
                display_name = mode_info['display_name']
                # userData 存储 mode_id（GameMode数值）和 map_mode（地图模式，用于过滤）
                self.mode_filter_combo.addItem(display_name, mode_id)
        else:
            # 兜底：如果 battle_modes 为空，从 map_list 中收集模式
            modes_set = set()
            for entry in self.map_list:
                for g in entry.get('gamemodes', [entry.get('gamemode', '默认')]):
                    modes_set.add(g)
            for m in sorted(modes_set):
                self.mode_filter_combo.addItem(m, m)
        default_mode_index = self.mode_filter_combo.findData('5')
        if default_mode_index >= 0:
            self.mode_filter_combo.setCurrentIndex(default_mode_index)
        # 先加入模式筛选，再加入地图标签与列表
        left_layout.addWidget(map_label)
        # 游戏模式：label + combo 并列一行
        mode_row = QWidget()
        mode_row_layout = QHBoxLayout(mode_row)
        mode_row_layout.setContentsMargins(0, 0, 0, 0)
        mode_row_layout.setSpacing(6)
        mode_label = QLabel("游戏模式")
        mode_label.setStyleSheet("color: #FFD400;")
        mode_row_layout.addWidget(mode_label)
        mode_row_layout.addWidget(self.mode_filter_combo, stretch=1)
        left_layout.addWidget(mode_row)

        self.map_list_widget = QListWidget()
        self.map_list_widget.setStyleSheet("""
            QListWidget {
                /* 半透明控件底色：透出根窗口唯一绘制的背景图 */
                background-color: rgba(43, 11, 11, 150);
                color: #FFD400;
                border: 1px solid #440000;
                border-radius: 4px;
                font-size: 12pt;
            }
            QListWidget::item {
                padding: 6px 10px;
            }
            QListWidget::item:selected {
                background-color: #5a0f0f;
                color: #ffffff;
            }
            QListWidget::item:hover {
                background-color: #441010;
            }
        """)
        # 人数筛选下拉（位于模式筛选下方、地图列表上方）：label + combo 并列一行
        self.player_filter_combo = SoundComboBox()
        self.player_filter_combo.set_sound_func(self._play_sound)
        self.player_filter_combo.setStyleSheet(self._combo_style)
        self.player_filter_combo.addItem('全部人数', None)
        for n in range(2, 9):
            self.player_filter_combo.addItem(f'{n}人图', n)
        player_row = QWidget()
        player_row_layout = QHBoxLayout(player_row)
        player_row_layout.setContentsMargins(0, 0, 0, 0)
        player_row_layout.setSpacing(6)
        player_filter_label = QLabel("地图人数")
        player_filter_label.setStyleSheet("color: #FFD400;")
        player_row_layout.addWidget(player_filter_label)
        player_row_layout.addWidget(self.player_filter_combo, stretch=1)
        left_layout.addWidget(player_row)

        random_map_row = QWidget()
        random_map_layout = QHBoxLayout(random_map_row)
        random_map_layout.setContentsMargins(0, 0, 0, 0)
        random_map_layout.setSpacing(6)
        self._map_random_cb = QCheckBox("开启地图随机")
        self._map_random_cb.setFont(QFont("SimSun", 11, QFont.Bold))
        self._map_random_cb.setStyleSheet(
            "QCheckBox { color: #FFD400; }"
            "QCheckBox::indicator { width: 16px; height: 16px; }"
        )
        self._map_random_cb.stateChanged.connect(self._on_map_random_toggled)
        random_map_layout.addWidget(self._map_random_cb)
        random_map_layout.addStretch()
        left_layout.addWidget(random_map_row)

        # 使用内部方法填充地图列表（支持按模式过滤）
        # fill initial map list (no filter)
        self._populate_map_list_widget(self.mode_filter_combo.currentData())
        self.map_list_widget.currentRowChanged.connect(lambda _: self._play_sound(2))
        self.map_list_widget.currentRowChanged.connect(self._on_map_selected)
        self.map_list_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.map_list_widget.customContextMenuRequested.connect(self._show_map_editor_menu)
        left_layout.addWidget(self.map_list_widget)
        self.map_search_input = MapSearchEdit(self.map_list_widget)
        self.map_search_input.setStyleSheet(
            'QLineEdit { color: #FFD400; background: rgba(43, 11, 11, 150); '
            'border: 1px solid #440000; border-radius: 4px; padding: 4px; }')
        left_layout.addWidget(self.map_search_input)

        # 现在 map_list_widget 已存在，连接筛选信号
        # 筛选下拉框：showPopup已有音效1，activated补充选中时音效1
        self.mode_filter_combo.activated.connect(lambda _: self._play_sound(1))
        self.player_filter_combo.activated.connect(lambda _: self._play_sound(1))
        self.mode_filter_combo.currentIndexChanged.connect(self._on_mode_filter_changed)
        self.player_filter_combo.currentIndexChanged.connect(self._on_player_filter_changed)

        yield
        # ========== 右侧：配置 + 预览 ==========
        right_widget = QWidget()
        right_widget.setAttribute(Qt.WA_TranslucentBackground)
        right_layout = QVBoxLayout(right_widget)
        self._right_layout = right_layout
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)

        self._settings_btn = QPushButton("⚙ 设置")
        self._settings_btn.setFont(QFont("SimSun", 11))
        self._settings_btn.setFixedSize(
            SINGLEPLAYER_ACTION_BUTTON_WIDTH,
            SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN,
        )
        self._settings_btn.setStyleSheet("""
            QPushButton {
                background: rgba(80,20,20,0.85);
                color: #FFD400;
                border: 1px solid #800000;
                border-radius: 0px;
                padding: 4px 16px;
            }
            QPushButton:hover {
                background: rgba(120,30,30,0.90);
                border: 1px solid #aa0000;
            }
            QPushButton:pressed {
                background: rgba(60,15,15,0.95);
            }
        """)
        self._settings_btn.clicked.connect(lambda: self._play_sound(5))
        self._settings_btn.clicked.connect(self._open_random_settings)

        # ------ 右上：玩家和AI配置 ------
        config_group = QGroupBox("玩家与AI配置")
        self._config_group = config_group
        config_group.setFont(QFont("SimSun", CONFIG_SECTION_TITLE_FONT_SIZE, QFont.Bold))
        config_group.setStyleSheet("""
            QGroupBox {
                border: 1px solid #550000;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 15px;
                background-color: transparent;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                color: #FFD400;
            }
        """)
        config_layout = QVBoxLayout(config_group)
        config_layout.setSpacing(8)

        # 参与者（玩家 + AI）表头与列表（合并）
        # ai_header_layout = QHBoxLayout()
        # ai_header_layout.addStretch()
        # lbl_ai_diff = QLabel("统一难度:")
        # lbl_ai_diff.setStyleSheet("color: #FFD400;")
        # ai_header_layout.addWidget(lbl_ai_diff)
        # self.ai_difficulty_combo = QComboBox()
        # self.ai_difficulty_combo.addItems(list(self.AI_DIFFICULTY.keys()))
        # self.ai_difficulty_combo.setCurrentIndex(1)  # 默认久经沙场
        # self.ai_difficulty_combo.currentIndexChanged.connect(self._on_global_difficulty_changed)
        # self.ai_difficulty_combo.setStyleSheet(RA_COMBO_STYLE)
        # ai_header_layout.addWidget(self.ai_difficulty_combo)

        # 先放参与者表格（玩家选择区）

        # 使用固定高度的容器，始终显示 8 行（1 玩家 + MAX_AI_COUNT AI），不使用滚动条
        self.participant_container = QWidget()
        self.participant_grid = QGridLayout(self.participant_container)
        self.participant_grid.setSpacing(2)
        # 增加列间距以防列太挤
        try:
            self.participant_grid.setHorizontalSpacing(12)
        except Exception:
            pass

        # 表头：合并玩家与难度为一列，列为：玩家, 国家, 颜色, 位置, 小队
        headers = ['玩家', '国家', '颜色', '位置', '小队']
        for col, h in enumerate(headers):
            lbl = QLabel(h)
            lbl.setFont(QFont("SimSun", 10, QFont.Bold))
            lbl.setStyleSheet("color: #FFD400;")
            self.participant_grid.addWidget(lbl, 0, col)
        # 玩家左侧：只读标签，显示玩家名（不可选择）

        def _resolve_player_name():
            p = self.parent()
            try:
                if p is not None and hasattr(p, 'player_id') and p.player_id:
                    return p.player_id
            except Exception:
                pass
            # 从个人中心获取；未注册则使用默认名 World at War
            try:
                if p is not None and hasattr(p, 'user_config'):
                    display_name = p.user_config.get('display_name', '')
                    if display_name and display_name.strip():
                        return display_name.strip()
            except Exception:
                pass
            return 'World at War'

        player_name = _resolve_player_name()
        # 使用只读 combo 保留框体外观，同时禁止下拉和隐藏箭头
        self.player_name_combo = ReadOnlyCombo()
        self.player_name_combo.addItem(player_name)
        combo_style = self._combo_style + "QComboBox::down-arrow{image: none; width:0; height:0;} QComboBox::drop-down{width:0; border:none;}"
        self.player_name_combo.setStyleSheet(combo_style)
        self.first_slot_stack = QStackedWidget()
        self.first_slot_stack.setFrameShape(QFrame.NoFrame)
        self.first_slot_stack.addWidget(self.player_name_combo)
        self.first_ai_slot_combo = SoundComboBox()
        self.first_ai_slot_combo.set_sound_func(self._play_sound)
        self.first_ai_slot_combo.addItems([
            '士官：初出茅庐', '中校：久经沙场', '上将：冷酷凶残'
        ])
        self.first_ai_slot_combo.setCurrentIndex(1)
        self.first_ai_slot_combo.setStyleSheet(self._combo_style)
        self.first_ai_slot_combo.activated.connect(lambda _: self._play_sound(1))
        self.first_slot_stack.addWidget(self.first_ai_slot_combo)
        self.participant_grid.addWidget(self.first_slot_stack, 1, 0)

        # 玩家国家列（索引 1）
        self.player_country_combo = SoundComboBox()
        self.player_country_combo.set_sound_func(self._play_sound)
        self._populate_country_combo(self.player_country_combo)
        self.player_country_combo.setStyleSheet(self._combo_style)
        self.player_country_combo.activated.connect(lambda _: self._play_sound(1))
        if len(self.country_list) > 1:
            self.player_country_combo.setCurrentIndex(1)
        self.participant_grid.addWidget(self.player_country_combo, 1, 1)

        # 玩家颜色列（索引 2）
        self.player_color_combo = SoundComboBox()
        self.player_color_combo.set_sound_func(self._play_sound)
        try:
            self.player_color_combo.setIconSize(QSize(60, 36))
        except Exception:
            pass
        self._populate_color_combo(self.player_color_combo)
        # 默认选中第二个（第一个是"随机"）
        if len(self.color_list) > 0:
            self.player_color_combo.setCurrentIndex(1)
        self.player_color_combo.setStyleSheet(self._combo_style)
        self.participant_grid.addWidget(self.player_color_combo, 1, 2)
        try:
            self.player_color_combo.activated.connect(lambda _: self._play_sound(1))
            self.player_color_combo.currentIndexChanged.connect(lambda _: self._recompute_uniques())
        except Exception:
            pass

        # 玩家小队列（索引 4）
        self.player_team_combo = SoundComboBox()
        self.player_team_combo.set_sound_func(self._play_sound)
        self.player_team_combo.addItems(self.TEAMS)
        self.player_team_combo.setCurrentText('A')
        self.player_team_combo.setStyleSheet(self._combo_style)
        self.participant_grid.addWidget(self.player_team_combo, 1, 4)
        try:
            self.player_team_combo.activated.connect(lambda _: self._play_sound(1))
        except Exception:
            pass

        # 玩家位置列（索引 3）
        self.player_position_combo = SoundComboBox()
        self.player_position_combo.set_sound_func(self._play_sound)
        self._populate_position_combo(self.player_position_combo, maxp=8)
        self.player_position_combo.setStyleSheet(self._combo_style)
        self.participant_grid.addWidget(self.player_position_combo, 1, 3)
        # 当玩家位置改变时，刷新其它行的可选项以避免重复
        try:
            self.player_position_combo.activated.connect(lambda _: self._play_sound(1))
            self.player_position_combo.currentIndexChanged.connect(lambda _: self._recompute_uniques())
        except Exception:
            pass

        # AI行（不包含序号列），始终创建 MAX_AI_COUNT 行用于显示
        self.ai_rows = []
        for i in range(self.MAX_AI_COUNT):
            row_widgets = self._create_ai_row(i)
            self.ai_rows.append(row_widgets)
            yield '正在准备玩家配置（%d/%d）…' % (i + 1, self.MAX_AI_COUNT)

        # 设置每列的伸缩比例（通过调整这些数字可以改变各列的宽度占比）
        # 默认示例：左侧玩家列较窄，国家列稍宽，其余列为默认
        try:
            # 列索引: 0=玩家,1=国家,2=颜色,3=位置,4=小队
            # QGridLayout.setColumnStretch 接受整数权重，浮点会被转换为 int 导致相等或为 0。
            # 把比例放大为整数权重来保持近似比例（例如原始 [1.0,1.4,0.7,0.7,0.7]）
            stretches = SINGLEPLAYER_COMBO_LIST_WIDTH_FACTOR
            if len(stretches) != self.participant_grid.columnCount():
                stretches = [10, 14, 4, 7, 7]
            for i, s in enumerate(stretches):
                self.participant_grid.setColumnStretch(i, s)
                self.participant_grid.setColumnMinimumWidth(i, 0)
        except Exception:
            pass
        # 将参与者区与右侧选项分为左右两部分
        options_widget = QWidget()
        options_layout = QVBoxLayout(options_widget)
        # 与左侧 combo 视觉对齐，减小上边距使整体高度降低
        options_layout.setContentsMargins(*SINGLEPLAYER_OPTIONS_CONTENT_MARGINS)

        # 选项：采用复选框（多选），默认按要求设置
        # 字体样式与左侧combo保持一致（Microsoft YaHei, 11pt, 黄色）
        self.option_checkboxes = {}
        # 固定随机种子仅对内测成员开放（对应 spawn.ini 的 DeterministicRNG=Yes）
        try:
            from launcher_lib.core import helpers as _helpers
            self._is_inner = bool(getattr(_helpers.window, 'is_inner', False))
        except Exception:
            self._is_inner = False
        opts = [
            ("快速游戏", True),
            ("基地重新部署", True),
            ("升级工具箱", False),
            ("超级武器", False),
            ("于盟友基地建设", True),
            ("自动维修建筑", True),
            ("多位工程师", False),
            ("半透明迷雾", False),
            ("观察者", False),
        ]
        if self._is_inner:
            opts.append(("固定随机种子", False))
        for name, default in opts:
            cb = QCheckBox(name)
            cb.setChecked(default)
            cb.setStyleSheet(self._checkbox_style)
            cb.setFont(QFont("SimSun", 13))
            cb.stateChanged.connect(lambda _: self._play_sound(3))
            if name == '固定随机种子':
                seed_row = QWidget()
                seed_layout = QHBoxLayout(seed_row)
                seed_layout.setContentsMargins(0, 0, 0, 0)
                seed_layout.setSpacing(6)
                seed_layout.addWidget(cb)
                self.random_seed_input = QLineEdit('42')
                self.random_seed_input.setPlaceholderText('种子值')
                self.random_seed_input.setFixedWidth(90)
                self.random_seed_input.setValidator(QtGui.QIntValidator(0, 2147483647, self))
                self.random_seed_input.setStyleSheet(
                    'QLineEdit { color: #FFD400; background: rgba(30, 10, 10, 0.8); '
                    'border: 1px solid #804040; padding: 2px 6px; }')
                self.random_seed_input.setVisible(False)
                seed_layout.addWidget(self.random_seed_input)
                seed_layout.addStretch()
                options_layout.addWidget(seed_row)
                cb.toggled.connect(self.random_seed_input.setVisible)
            else:
                options_layout.addWidget(cb)
            self.option_checkboxes[name] = cb
            if name == '观察者':
                cb.toggled.connect(self._apply_observer_mode)
        options_layout.addStretch()

        # 把左右两部分放入一个水平容器
        horiz = QWidget()
        hlayout = QHBoxLayout(horiz)
        hlayout.setContentsMargins(0, 0, 0, 0)
        hlayout.setSpacing(8)
        participant_scroll = QScrollArea()
        participant_scroll.setObjectName('participantTableScroll')
        participant_scroll.setWidgetResizable(True)
        participant_scroll.setFrameShape(QFrame.NoFrame)
        participant_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        participant_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        participant_scroll.setMinimumSize(0, 0)
        participant_scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.participant_container.setMinimumWidth(0)
        self.participant_container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        participant_scroll.setWidget(self.participant_container)
        self._participant_scroll = participant_scroll
        try:
            table_stretch, options_stretch = SINGLEPLAYER_PARTICIPANT_OPTIONS_WIDTH_FACTOR
            if int(table_stretch) <= 0 or int(options_stretch) <= 0:
                raise ValueError
        except (TypeError, ValueError):
            table_stretch, options_stretch = 2, 1
        hlayout.addWidget(participant_scroll, stretch=int(table_stretch))
        hlayout.addWidget(options_widget, stretch=int(options_stretch))
        self._participant_horiz = horiz
        self._participant_options_widget = options_widget

        observer_row = QWidget()
        observer_row.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        observer_layout = QHBoxLayout(observer_row)
        self._observer_layout = observer_layout
        observer_layout.setContentsMargins(0, 0, 0, 0)
        observer_layout.setSpacing(8)
        observer_title = QLabel('观察者:')
        observer_title.setStyleSheet('color: #FFD400;')
        observer_title.setFont(QFont('SimSun', 11))
        self.observer_name_label = QLabel('')
        self.observer_name_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.observer_name_label.setStyleSheet(
            'QLabel {color: #FFD400; border: 1px solid #FFFFFF; '
            'border-radius: 4px; padding: 0 0px; }'
        )
        self.observer_name_label.setFont(QFont('SimSun', 11))
        observer_layout.addWidget(observer_title)
        observer_layout.addWidget(self.observer_name_label, stretch=1)
        self._observer_row = observer_row

        # 左侧将玩家表格与观察者信息上下排列，右侧保留选项栏。
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)
        hlayout.removeWidget(participant_scroll)
        left_layout.addWidget(participant_scroll, 1)
        left_layout.addWidget(observer_row, 0)
        hlayout.insertWidget(0, left_panel, stretch=int(table_stretch))
        self._participant_left_panel = left_panel
        config_layout.addWidget(horiz)

        # 在配置区下方（但在统一难度上方）添加三个滑动条：游戏速度、资金、部队数（放在同一行）
        sliders_row = QWidget()
        row_layout = QHBoxLayout(sliders_row)
        self._singleplayer_sliders_layout = row_layout
        row_layout.setContentsMargins(*SINGLEPLAYER_SLIDERS_CONTENT_MARGINS)
        row_layout.setSpacing(12)

        def _make_slider_item(label_text, min_v, max_v, init_v, value_formatter=None):
            # 左侧 label（与 combo 字体一致，独立于框外）
            lbl = QLabel(label_text)
            lbl.setStyleSheet('color: #FFD400;')
            lbl.setFont(QFont('SimSun', 11))

            # slider 放在左侧白框中（右边界去掉，与 value label 共享边线）
            slider_box = QWidget()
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

            # Keep the original white frame and paint the MIX art inside it.
            val_lbl = StretchBackgroundLabel(self._track_value_background_path)
            val_lbl.setStyleSheet(self._track_value_style)
            val_lbl.setFont(QFont('SimSun', 11))
            # The value field is a column, not an auto-sized text label.  Lock
            # all width constraints so long values cannot change the row
            # geometry and short values cannot collapse it.
            value_width = int(SINGLEPLAYER_SLIDER_VALUE_LABEL_WIDTH)
            val_lbl.setStyleSheet(
                self._track_value_style
                + '\nQLabel { min-width: 0px; }'
            )
            val_lbl.setFixedWidth(value_width)
            val_lbl.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            val_lbl.setAlignment(Qt.AlignCenter)
            # 初始文本
            if value_formatter:
                val_lbl.setText(value_formatter(init_v))
            else:
                val_lbl.setText(str(init_v))

            # connect
            def _on_change(v, vf=value_formatter, vl=val_lbl):
                if vf:
                    vl.setText(vf(v))
                else:
                    vl.setText(str(v))

            slider.valueChanged.connect(_on_change)
            slider.clicked.connect(lambda: self._play_sound(4))

            # 组装：label + slider框 + value框（slider框和value框紧挨，无间距）
            item = QWidget()
            item_layout = QHBoxLayout(item)
            item_layout.setContentsMargins(0, 0, 0, 0)
            item_layout.setSpacing(0)
            item_layout.addWidget(lbl)
            # label 和 slider_box 之间留一点间距
            item_layout.addSpacing(8)
            item_layout.addWidget(slider_box, stretch=1)
            item_layout.addWidget(val_lbl)
            return item, slider, val_lbl

        speed_item, self.speed_slider, self.speed_value_label = _make_slider_item('游戏速度:', 1, 6, 5)
        funds_item, self.funds_slider, self.funds_value_label = _make_slider_item('资金:', 0, 8, 8, lambda v: str(10000 + v * 5000))
        troops_item, self.troops_slider, self.troops_value_label = _make_slider_item('部队数:', 0, 20, 20)

        row_layout.addWidget(speed_item, stretch=2)
        row_layout.addWidget(funds_item, stretch=2)
        row_layout.addWidget(troops_item, stretch=2)

        config_layout.addWidget(sliders_row)
        QTimer.singleShot(0, self._sync_participant_area_height)

        # 将统一难度下拉放在玩家选择区下方
        # config_layout.addLayout(ai_header_layout)

        # Height is assigned from the right-column budget during layout.
        config_group.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        right_layout.addWidget(config_group, 0)

        yield
        # ------ 右下：地图预览 ------
        preview_group = QGroupBox("地图预览")
        self._preview_group = preview_group
        preview_group.setFont(QFont("SimSun", 12, QFont.Bold))
        preview_group.setStyleSheet("""
            QGroupBox {
                border: 1px solid #550000;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 15px;
                background-color: transparent;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                color: #FFD400;
            }
        """)
        preview_layout = QVBoxLayout(preview_group)
        preview_layout.setContentsMargins(5, 5, 5, 5)

        # 用 QWidget 容器叠加 hint label 在地图左上角（不占额外行高）
        preview_container = QWidget()
        preview_container.setStyleSheet("background: transparent;")
        preview_container_layout = QVBoxLayout(preview_container)
        preview_container_layout.setContentsMargins(0, 0, 0, 0)

        self.map_preview_label = MapPreviewWidget(preview_container)
        self.map_preview_label.setAlignment(Qt.AlignCenter)
        self.map_preview_label.setMinimumSize(0, 0)
        # A pixmap changes QLabel.sizeHint().  Ignore that hint so a preview
        # rendered while preloading cannot dictate the embedded layout height.
        self.map_preview_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        # 预览控件不再使用不透明红色，空预览时也能透出根背景图。
        self.map_preview_label.setStyleSheet(
            "background-color: rgba(26, 26, 46, 0); border-radius: 4px;")
        self.map_preview_label.setCursor(Qt.ArrowCursor)
        self.map_preview_label.mousePressEvent = self._on_preview_mouse_press
        preview_container_layout.addWidget(self.map_preview_label)

        # 常驻左上角提示（叠加在地图上，不占行高）
        self._preview_hint_label = QLabel("右键点击查看细节图", self.map_preview_label)
        self._preview_hint_label.setStyleSheet(
            "color: #aaaaaa; font-size: 8pt; background: transparent; padding: 2px 4px;")
        self._preview_hint_label.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._preview_hint_label.adjustSize()
        self._preview_hint_label.move(4, 4)
        self._preview_hint_label.raise_()

        # 随机地图大字提示（默认隐藏，开启地图随机后显示）
        self._random_map_label = QLabel("随机地图", preview_container)
        self._random_map_label.setAlignment(Qt.AlignCenter)
        self._random_map_label.setFont(QFont("SimSun", 36, QFont.Bold))
        self._random_map_label.setStyleSheet(
            "color: #FFD400; background: transparent; font-size: 36pt;")
        self._random_map_label.hide()

        preview_layout.addWidget(preview_container, 1)

        # give the preview the remaining vertical space
        right_layout.addWidget(preview_group, stretch=1)
        preview_group.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        preview_container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        yield
        # ------ 右下角：开始游戏按钮 ------
        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(0, 0, SINGLEPLAYER_ACTION_BUTTON_RIGHT_MARGIN, 0)
        btn_layout.setSpacing(SINGLEPLAYER_ACTION_BUTTON_SPACING)
        self._singleplayer_button_layout = btn_layout
        btn_layout.addWidget(self._settings_btn)
        btn_layout.addStretch()

        self._load_save_btn = QPushButton("载入储存游戏")
        self._load_save_btn.setFixedSize(
            SINGLEPLAYER_ACTION_BUTTON_WIDTH,
            SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN,
        )
        self._load_save_btn.setFont(QFont("SimSun", 13, QFont.Bold))
        self._load_save_btn.setStyleSheet("""
            QPushButton {
                background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5,
                    fx:0.5, fy:0.5, stop:0 rgba(180, 140, 0, 255),
                    stop:0.5 rgba(120, 80, 0, 255), stop:1 rgba(60, 30, 0, 255));
                color: rgb(255, 255, 0);
                border-radius: 0px;
                border: 2px solid #806000;
            }
            QPushButton:hover {
                background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5,
                    fx:0.5, fy:0.5, stop:0 rgba(210, 160, 0, 255),
                    stop:0.5 rgba(140, 100, 0, 255), stop:1 rgba(80, 50, 0, 255));
            }
            QPushButton:pressed {
                background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5,
                    fx:0.5, fy:0.5, stop:0 rgba(230, 180, 50, 255),
                    stop:0.5 rgba(160, 120, 0, 255), stop:1 rgba(100, 60, 0, 255));
            }
        """)
        self._load_save_btn.clicked.connect(lambda: self._play_sound(5))
        self._load_save_btn.clicked.connect(self._show_save_load_page)
        btn_layout.addWidget(self._load_save_btn)

        self.start_btn = QPushButton("开始游戏")
        self.start_btn.setFixedSize(
            SINGLEPLAYER_ACTION_BUTTON_WIDTH,
            SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN,
        )
        self.start_btn.setFont(QFont("SimSun", 13, QFont.Bold))
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5,
                    fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255),
                    stop:0.5 rgba(150, 0, 0, 255), stop:1 rgba(80, 0, 0, 255));
                color: rgb(255, 255, 0);
                border-radius: 0px;
                border: 2px solid #800000;
            }
            QPushButton:hover {
                background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5,
                    fx:0.5, fy:0.5, stop:0 rgba(235, 0, 0, 255),
                    stop:0.5 rgba(130, 0, 0, 255), stop:1 rgba(60, 0, 0, 255));
            }
            QPushButton:pressed {
                background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5,
                    fx:0.5, fy:0.5, stop:0 rgba(255, 50, 50, 255),
                    stop:0.5 rgba(170, 0, 0, 255), stop:1 rgba(100, 0, 0, 255));
            }
        """)
        self.start_btn.clicked.connect(self._on_start_game)
        btn_layout.addWidget(self.start_btn)

        right_layout.addLayout(btn_layout, 0)
        right_layout.setStretch(0, 0)
        right_layout.setStretch(1, 1)
        right_layout.setStretch(2, 0)

        yield
        # ========== 组装左右布局 ==========
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.handle(1).setEnabled(False)
        # The configured ratio is applied on every resize.
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        left_widget.setMinimumWidth(0)
        left_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        right_widget.setMinimumWidth(0)
        right_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        splitter.setChildrenCollapsible(False)
        splitter.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        # Region budgets own geometry; content hints must not enlarge columns.
        left_widget.layout().setSizeConstraint(QtWidgets.QLayout.SetNoConstraint)
        right_layout.setSizeConstraint(QtWidgets.QLayout.SetNoConstraint)
        main_layout.setSizeConstraint(QtWidgets.QLayout.SetNoConstraint)

        main_layout.addWidget(splitter)

        # Keep the existing viewport wrapper; its content fits without scrolling.
        self._configuration_scroll = QScrollArea()
        self._configuration_scroll.setWidgetResizable(True)
        self._configuration_scroll.setFrameShape(QFrame.NoFrame)
        self._configuration_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._configuration_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._configuration_scroll.setMinimumSize(0, 0)
        self._configuration_scroll.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._configuration_scroll.setAutoFillBackground(False)
        self._configuration_scroll.viewport().setAutoFillBackground(False)
        self._configuration_scroll.viewport().setAttribute(Qt.WA_TranslucentBackground)
        self._configuration_scroll.setWidget(page0)
        self._configuration_page = page0
        self._configuration_splitter = splitter

        # Configuration is the default page.
        self._root_stack.addWidget(self._configuration_scroll)  # index 0

        yield
        # Keep preferences available without constructing the hidden settings/save pages.
        self._random_settings = read_random_settings(self._user_config, self.country_mapping)
        self._random_settings_placeholder = QWidget(self._root_stack)
        self._root_stack.addWidget(self._random_settings_placeholder)
        self._save_load_page = None
        self._save_load_placeholder = QWidget(self._root_stack)
        self._root_stack.addWidget(self._save_load_placeholder)
        self._root_stack.setCurrentIndex(0)
        self._layout_timer = QTimer(self)
        self._layout_timer.setSingleShot(True)
        self._layout_timer.timeout.connect(self._layout_after_combo_change)
        for combo in self.participant_container.findChildren(QComboBox):
            combo.currentTextChanged.connect(lambda _text: self._layout_timer.start(0))


    def _show_save_load_page(self):
        """点击"载入储存游戏"按钮：切换到存档读取页面并刷新列表"""
        if self._save_load_page is None:
            from launcher_lib.ui.singleplayer_save_load import SaveLoadPage
            page = self._save_load_page = SaveLoadPage()
            page.back_requested.connect(self._on_save_load_back)
            page.load_requested.connect(self._on_load_save)
            self._root_stack.removeWidget(self._save_load_placeholder)
            self._save_load_placeholder.deleteLater()
            self._root_stack.insertWidget(2, page)
            metrics = getattr(self, '_theme_metrics', None)
            if metrics is not None:
                page.apply_visual_metrics(metrics)
        self._root_stack.setCurrentIndex(2)
        host = self.window()
        back_btn = getattr(host, '_singleplayer_embed_back_btn', None)
        if back_btn is not None:
            back_btn.setText('← 返回单人游戏')
        self._save_load_page.populate_save_list()

    def _on_save_load_back(self):
        """从存档读取页面返回单人游戏配置界面"""
        self._root_stack.setCurrentIndex(0)
        host = self.window()
        back_btn = getattr(host, '_singleplayer_embed_back_btn', None)
        if back_btn is not None:
            back_btn.setText('← 返回主菜单')

    def _on_settings_close(self):
        """随机设置页面点击确定/取消后回到主界面。"""
        self._play_sound(5)
        if self._map_random_enabled:
            self._sync_random_map_scope()
        self._root_stack.setCurrentIndex(0)

    def _sync_random_map_scope(self):
        """Keep map filtering and participant capacity aligned with random mode."""
        random_mode = self._random_settings.map_random_mode
        target_players = None if random_mode == 'all' else int(random_mode)
        target_index = self.player_filter_combo.findData(target_players)
        if target_index < 0:
            target_index = 0

        self.player_filter_combo.blockSignals(True)
        self.player_filter_combo.setCurrentIndex(target_index)
        self.player_filter_combo.blockSignals(False)
        self._on_player_filter_changed(target_index)

        self._apply_random_map_capacity()

    def _apply_random_map_capacity(self):
        """Apply the participant capacity implied by the random map scope."""
        random_mode = self._random_settings.map_random_mode
        target_players = None if random_mode == 'all' else int(random_mode)

        capacity = 8 if target_players is None else target_players
        is_spectator = bool(getattr(self, '_observer_mode_active', False))
        self._set_ai_count(_singleplayer_ai_capacity(capacity, is_spectator))
        self._update_position_options(capacity)

    def _random_map_required_players(self):
        """Return the configured combatant count for unrestricted random maps."""
        is_spectator = bool(getattr(self, '_observer_mode_active', False))
        required = 0 if is_spectator else 1
        if is_spectator and self.first_ai_slot_combo.currentIndex() > 0:
            required += 1
        required += sum(
            1 for row in self.ai_rows
            if row['slot'].isEnabledTo(self) and row['slot'].currentIndex() > 0
        )
        return max(1, required)

    def _on_map_random_toggled(self, state):
        """开启/关闭地图随机：禁用/启用地图列表，切换预览文字。"""
        self._map_random_enabled = (state == Qt.Checked)
        if self._map_random_enabled:
            self._sync_random_map_scope()
            self.map_list_widget.setEnabled(False)
            self.player_filter_combo.setEnabled(False)
            if hasattr(self, 'map_preview_label'):
                self.map_preview_label.hide()
            if hasattr(self, '_preview_hint_label'):
                self._preview_hint_label.hide()
            if hasattr(self, '_random_map_label') and self._random_map_label:
                self._random_map_label.setGeometry(self.map_preview_label.geometry())
                self._random_map_label.show()
        else:
            self.map_list_widget.setEnabled(True)
            self.player_filter_combo.setEnabled(True)
            if hasattr(self, '_random_map_label') and self._random_map_label:
                self._random_map_label.hide()
            if hasattr(self, 'map_preview_label'):
                self.map_preview_label.show()
            if hasattr(self, '_preview_hint_label'):
                self._preview_hint_label.show()

    def _open_random_settings(self):
        """打开随机设置页面"""
        if not isinstance(self._random_settings, SinglePlayerSettings):
            page = self._random_settings = SinglePlayerSettings(
                self.country_mapping, self._country_side_map,
                self._country_id_to_name, self._max_country_id,
                user_config=self._user_config, parent=self._root_stack, game_root=self.realpath)
            page.close_requested.connect(self._on_settings_close)
            self._root_stack.removeWidget(self._random_settings_placeholder)
            self._random_settings_placeholder.deleteLater()
            self._root_stack.insertWidget(1, page)
            metrics = getattr(self, '_theme_metrics', None)
            if metrics is not None:
                page.apply_visual_metrics(metrics)
        self._random_settings.game_preferences.reload()
        self._root_stack.setCurrentIndex(1)

    def _create_ai_row(self, index):
        """创建一行AI配置控件"""
        # AI 行从网格的第 2 行开始（第 0 行为表头，第 1 行为玩家）
        row = index + 2

        # 左侧合并列（玩家/难度），默认 '无'，并提供难度选项
        slot_combo = SoundComboBox()
        slot_combo.set_sound_func(self._play_sound)
        slot_combo.addItems(['无', '士官：初出茅庐', '中校：久经沙场', '上将：冷酷凶残'])
        slot_combo.setCurrentIndex(0)
        slot_combo.setStyleSheet(self._combo_style)
        self.participant_grid.addWidget(slot_combo, row, 0)

        # 国家
        country_combo = SoundComboBox()
        country_combo.set_sound_func(self._play_sound)
        self._populate_country_combo(country_combo)
        country_combo.setStyleSheet(self._combo_style)
        self.participant_grid.addWidget(country_combo, row, 1)

        # 颜色
        color_combo = SoundComboBox()
        color_combo.set_sound_func(self._play_sound)
        try:
            color_combo.setIconSize(QSize(60, 36))
        except Exception:
            pass
        self._populate_color_combo(color_combo)
        # 默认每个AI不同颜色（跳过随机项）
        try:
            color_idx = 1 + ((index + 1) % len(self.color_list))
        except Exception:
            color_idx = (index + 1) % len(self.COLORS)
        color_combo.setCurrentIndex(color_idx)
        color_combo.setStyleSheet(self._combo_style)
        self.participant_grid.addWidget(color_combo, row, 2)
        try:
            color_combo.activated.connect(lambda _idx: self._play_sound(1))
            color_combo.currentIndexChanged.connect(lambda _idx: self._recompute_uniques())
        except Exception:
            pass

        # 小队
        team_combo = SoundComboBox()
        team_combo.set_sound_func(self._play_sound)
        team_combo.addItems(self.TEAMS)
        team_combo.setStyleSheet(self._combo_style)
        self.participant_grid.addWidget(team_combo, row, 4)

        # 位置
        pos_combo = SoundComboBox()
        pos_combo.set_sound_func(self._play_sound)
        self._populate_position_combo(pos_combo, maxp=8)
        pos_combo.setStyleSheet(self._combo_style)
        self.participant_grid.addWidget(pos_combo, row, 3)
        # 当该行位置变化时，刷新其他行的位置可选项
        try:
            pos_combo.activated.connect(lambda _idx, p=pos_combo: self._play_sound(1))
            pos_combo.currentIndexChanged.connect(lambda _idx, p=pos_combo: self._recompute_uniques())
        except Exception:
            pass

        widgets = {
            'slot': slot_combo,
            'country': country_combo,
            'color': color_combo,
            'team': team_combo,
            'position': pos_combo,
        }

        # 当 slot 为 '无' 时禁用本行其他选择控件
        def _on_slot_changed(idx, w=widgets):
            try:
                text = w['slot'].currentText()
                disabled = (text == '无')
                if not disabled and not w['team'].isEnabledTo(self):
                    w['team'].setCurrentText('D')
                for key in ('country', 'color', 'team', 'position'):
                    try:
                        w[key].setEnabled(not disabled)
                        if disabled:
                            # 重置为第一项（通常为 '随机' 或默认）
                            w[key].setCurrentIndex(0)
                    except Exception:
                        pass
            except Exception:
                pass
            # 任何启用/禁用动作后都需要重新计算唯一性（位置/颜色）
            try:
                self._recompute_uniques()
            except Exception:
                pass

        slot_combo.currentIndexChanged.connect(_on_slot_changed)
        slot_combo.activated.connect(lambda _: self._play_sound(1))
        try:
            country_combo.activated.connect(lambda _: self._play_sound(1))
            team_combo.activated.connect(lambda _: self._play_sound(1))
        except Exception:
            pass
        # 初始化状态（slot 初始为 '无'）
        try:
            _on_slot_changed(0)
        except Exception:
            pass

        return widgets

    def _populate_map_list_widget(self, mode_filter=None, player_filter=None):
        """Fill the map list widget according to optional mode_filter, player_filter and update filtered_maps.
        
        mode_filter: GameMode 数值(str)，如 '3'，来自 mode_filter_combo 的 userData；
                     或 None 表示全部。
        """
        # blockSignals 避免 clear()/addItem() 触发 currentRowChanged → 意外音效2
        self.map_list_widget.blockSignals(True)
        self.map_list_widget.clear()
        self.filtered_maps = []

        # 将 GameMode 数值转换为对应的 map_mode（地图模式），用于匹配地图的 gamemodes 字段
        map_mode_filter = None
        if mode_filter and self.battle_modes:
            mode_info = self.battle_modes.get(mode_filter)
            if mode_info:
                map_mode_filter = mode_info['map_mode']  # 如 'standard', 'freeforall' 等
        elif mode_filter and not self.battle_modes:
            # 兜底：直接使用 mode_filter 作为 map_mode
            map_mode_filter = mode_filter

        for entry in self.map_list:
            gamemodes = [g for g in entry.get('gamemodes', [])]
            # 按 map_mode 过滤：地图的 gamemodes 列表中需要包含该 map_mode（或其带难度后缀的变体）
            if map_mode_filter and not entry.get('is_local'):
                # 检查地图的 gamemodes 是否包含该 map_mode 或以该 map_mode 开头的变体
                matched = any(g == map_mode_filter or g.startswith(map_mode_filter + '_') for g in gamemodes)
                if not matched:
                    continue
            # player_filter: 按地图支持的人数范围筛选。PVE 地图的
            # MinPlayers/MaxPlayers 通常是一个区间，不能只比较 MaxPlayers。
            is_competition = str(mode_filter or '') == '23'
            if not _map_supports_player_count(
                    entry, player_filter, player_offset=1 if is_competition else 0):
                continue
            item = QListWidgetItem(entry.get('name', entry.get('section')))
            item.setData(Qt.UserRole, entry.get('section'))
            self.map_list_widget.addItem(item)
            self.filtered_maps.append(entry)
        self.map_list_widget.blockSignals(False)

    def _on_mode_filter_changed(self, index):
        """Mode filter changed: repopulate map list."""
        # 保存当前选中地图的 section 名，用于筛选后恢复选择
        current_section = None
        current_item = self.map_list_widget.currentItem()
        if current_item is not None:
            current_section = current_item.data(Qt.UserRole)

        # retrieve the raw mode key stored in userData; None means '全部'
        mode_key = self.mode_filter_combo.currentData()
        player_key = self.player_filter_combo.currentData() if hasattr(self, 'player_filter_combo') else None
        self._populate_map_list_widget(mode_key, player_key)

        # 在筛选后的列表中查找之前选中的地图，找不到则回退到第一项
        target_row = 0
        if current_section is not None and self.map_list_widget.count() > 0:
            for r in range(self.map_list_widget.count()):
                item = self.map_list_widget.item(r)
                if item is not None and item.data(Qt.UserRole) == current_section:
                    target_row = r
                    break

        if self.map_list_widget.count() > 0:
            self.map_list_widget.blockSignals(True)
            self.map_list_widget.setCurrentRow(target_row)
            self.map_list_widget.blockSignals(False)
            self._on_map_selected(target_row)

        if getattr(self, '_map_random_enabled', False):
            self._apply_random_map_capacity()

    def _on_player_filter_changed(self, index):
        """Player count filter changed: repopulate map list."""
        # 保存当前选中地图的 section 名，用于筛选后恢复选择
        current_section = None
        current_item = self.map_list_widget.currentItem()
        if current_item is not None:
            current_section = current_item.data(Qt.UserRole)

        player_key = self.player_filter_combo.currentData()
        mode_key = self.mode_filter_combo.currentData() if hasattr(self, 'mode_filter_combo') else None
        self._populate_map_list_widget(mode_key, player_key)

        # 在筛选后的列表中查找之前选中的地图，找不到则回退到第一项
        target_row = 0
        if current_section is not None and self.map_list_widget.count() > 0:
            for r in range(self.map_list_widget.count()):
                item = self.map_list_widget.item(r)
                if item is not None and item.data(Qt.UserRole) == current_section:
                    target_row = r
                    break

        if self.map_list_widget.count() > 0:
            self.map_list_widget.blockSignals(True)
            self.map_list_widget.setCurrentRow(target_row)
            self.map_list_widget.blockSignals(False)
            self._on_map_selected(target_row)

    def _log_participant_geometry(self, source):
        container = getattr(self, 'participant_container', None)
        area = getattr(self, '_participant_horiz', None)
        observer = getattr(self, '_observer_row', None)
        options = getattr(self, '_participant_options_widget', None)
        config = getattr(self, '_config_group', None)
        rows = getattr(self, 'ai_rows', ())
        if not all((container, area, observer, options, config)) or not rows:
            self._debug_log(f'layout source={source} unavailable')
            return
        last_widget = rows[-1].get('position')
        if last_widget is None:
            return
        last_top = last_widget.mapTo(config, QtCore.QPoint(0, 0)).y()
        last_bottom = last_top + last_widget.height()
        observer_top = observer.mapTo(config, QtCore.QPoint(0, 0)).y()
        observer_bottom = observer_top + observer.height()
        grid_min = self.participant_grid.minimumSize().height()
        grid_hint = self.participant_grid.sizeHint().height()
        preview_height = (self.map_preview_label.height()
                          if hasattr(self, 'map_preview_label') else -1)
        self._debug_log(
            'layout source=%s preloading=%s visible=%s window=%dx%d '
            'config=%s area=%s table=%s grid_min=%d grid_hint=%d '
            'options_hint=%d last=%d..%d observer=%d..%d overlap=%s '
            'preview_h=%d' % (
                source, self._preloading, self.isVisible(),
                self.width(), self.height(), config.geometry().getRect(),
                area.geometry().getRect(), container.geometry().getRect(),
                grid_min, grid_hint, options.minimumSizeHint().height(),
                last_top, last_bottom, observer_top, observer_bottom,
                last_bottom > observer_top, preview_height))

    def _sync_participant_area_height(self):
        """Reapply the region budget after participant state changes."""
        layout_singleplayer(self, self.size())
        self._log_participant_geometry('sync')

    def _set_ai_count(self, ai_count):
        """Enable/disable AI rows according to ai_count (number of active AIs).
        Always keep rows visible; disabled rows are cleared and disabled.
        """
        is_spectator = bool(getattr(self, '_observer_mode_active', False))
        maximum = self.MAX_AI_COUNT
        ai_count = max(0, min(ai_count, maximum))
        regular_ai_count = max(0, ai_count - (1 if is_spectator else 0))
        for i, row in enumerate(self.ai_rows):
            active = i < regular_ai_count
            for widget in row.values():
                widget.setEnabled(active)
                # 如果不激活，则重置为第一个选项（通常为 '随机' 等）
                if not active:
                    try:
                        widget.setCurrentIndex(0)
                    except Exception:
                        pass
            # 如果该行被激活，但 slot 为 '无'，其余控件仍应保持禁用
            if active:
                try:
                    slot_text = row['slot'].currentText()
                    if slot_text == '无':
                        for key in ('country', 'color', 'team', 'position'):
                            try:
                                row[key].setEnabled(False)
                            except Exception:
                                pass
                    else:
                        for key in ('country', 'color', 'team', 'position'):
                            try:
                                row[key].setEnabled(True)
                            except Exception:
                                pass
                except Exception:
                    pass

    def _current_map_capacity(self):
        try:
            row = self.map_list_widget.currentRow()
            return int(self.filtered_maps[row].get('maxplayers', 8))
        except (AttributeError, IndexError, TypeError, ValueError):
            return int(getattr(self, '_current_maxplayers', 8))

    def _apply_observer_mode(self, checked):
        """Move the local identity out of the combatant table when observing."""
        is_spectator = bool(checked)
        if is_spectator == self._observer_mode_active:
            self._sync_local_player_slot()
            return

        controls = (
            self.player_country_combo,
            self.player_color_combo,
            self.player_team_combo,
            self.player_position_combo,
        )
        if is_spectator:
            self._human_row_snapshot = [combo.currentText() for combo in controls]
            self.first_ai_slot_combo.setCurrentIndex(1)
            for combo in controls:
                combo.setCurrentIndex(0)
        else:
            for combo, value in zip(controls, self._human_row_snapshot or []):
                if combo is self.player_color_combo:
                    self._populate_color_combo(combo, value)
                else:
                    index = combo.findText(value)
                    combo.setCurrentIndex(index if index >= 0 else 0)
            self._human_row_snapshot = None

        self._observer_mode_active = is_spectator
        self._sync_local_player_slot()
        capacity = self._current_map_capacity()
        self._set_ai_count(_singleplayer_ai_capacity(capacity, is_spectator))
        self._update_position_options(capacity)
        self._recompute_uniques()

    def _update_position_options(self, maxplayers):
        """更新位置下拉框范围到 1..maxplayers，并重新计算位置互斥。"""
        try:
            maxp = max(1, int(maxplayers))
        except Exception:
            maxp = 8

        # 玩家位置
        try:
            cur = self.player_position_combo.currentText()
            self._populate_position_combo(self.player_position_combo, cur, maxp=maxp)
        except Exception:
            pass

        # AI 行位置
        for row in self.ai_rows:
            try:
                pos = row.get('position')
                if pos is None:
                    continue
                cur = pos.currentText()
                self._populate_position_combo(pos, cur, maxp=maxp)
            except Exception:
                pass
        self._current_maxplayers = maxp
        try:
            self._recompute_position_availability()
        except Exception:
            pass

    def _recompute_position_availability(self):
        """确保启用行之间的数字位置不重复（使用 helper 消除重复代码）。"""
        maxp = getattr(self, '_current_maxplayers', 8)

        # 统计各位置被选中的次数
        counts = {}
        try:
            if hasattr(self, 'player_position_combo') and self.player_position_combo.isEnabledTo(self):
                t = self.player_position_combo.currentText()
                if t and t != '随机':
                    counts[t] = counts.get(t, 0) + 1
        except Exception:
            pass
        for row in self.ai_rows:
            try:
                pos = row.get('position')
                if pos is None or not pos.isEnabledTo(self):
                    continue
                t = pos.currentText()
                if t and t != '随机':
                    counts[t] = counts.get(t, 0) + 1
            except Exception:
                pass

        def _reserved_for(cur):
            return {val for val, cnt in counts.items() if not (cur == val and cnt == 1)}

        # 玩家位置
        try:
            if hasattr(self, 'player_position_combo'):
                combo = self.player_position_combo
                cur = combo.currentText()
                self._populate_position_combo(combo, cur, _reserved_for(cur), maxp)
        except Exception:
            pass

        # AI 位置
        for row in self.ai_rows:
            try:
                combo = row.get('position')
                if combo is None:
                    continue
                cur = combo.currentText()
                excluded = _reserved_for(cur) if combo.isEnabledTo(self) else set()
                self._populate_position_combo(combo, cur, excluded, maxp)
            except Exception:
                pass

    def _on_global_difficulty_changed(self, index):
        """统一难度改变时，同步所有AI的难度（设置左侧合并列）"""
        # 将全局下拉的内部键映射到显示文本
        mapping = {
            '初出茅庐': '士官：初出茅庐',
            '久经沙场': '中校：久经沙场',
            '冷酷凶残': '上将：冷酷凶残',
        }
        key = self.ai_difficulty_combo.currentText()
        target_text = mapping.get(key, '中校：久经沙场')
        for row in self.ai_rows:
            try:
                idx = row['slot'].findText(target_text)
                if idx >= 0:
                    row['slot'].setCurrentIndex(idx)
            except Exception:
                pass

    def _show_map_editor_menu(self, position):
        item = self.map_list_widget.itemAt(position)
        if item is None:
            return
        row = self.map_list_widget.row(item)
        if not 0 <= row < len(self.filtered_maps):
            return
        entry = dict(self.filtered_maps[row])
        menu = QMenu(self.map_list_widget)
        menu.setStyleSheet(
            'QMenu { background: white; color: #222; border: 1px solid #bbb; padding: 4px; }'
            'QMenu::item { padding: 6px 18px; }'
            'QMenu::item:selected { background: #e5efff; color: #111; }')
        action = menu.addAction('用地图编辑器打开')
        action.triggered.connect(lambda: self.map_editor_requested.emit(entry))
        menu.exec_(self.map_list_widget.viewport().mapToGlobal(position))

    def _on_map_selected(self, row):
        """地图选中时，更新预览图"""
        if row < 0 or row >= len(self.map_list):
            return
        # 使用 filtered_maps（目前显示的列表）来定位实际的地图条目
        if not hasattr(self, 'filtered_maps') or row < 0 or row >= len(self.filtered_maps):
            return
        entry = self.filtered_maps[row]
        map_name, section_name = entry.get('name'), entry.get('section')
        preview_pixmap = self._get_map_preview(section_name)
        if preview_pixmap:
            self._current_preview_pixmap = preview_pixmap
            self.map_preview_label.set_preview(
                preview_pixmap, getattr(self, '_preview_info_cache', {}).get(section_name))
        else:
            self._current_preview_pixmap = None
            self.map_preview_label.set_preview(QPixmap())
            self.map_preview_label.setPixmap(QPixmap())
            pending = section_name in self._preview_pending
            self.map_preview_label.setText(
                ('正在加载地图预览…\n' if pending else '暂无预览\n') + str(map_name))
            self.map_preview_label.setStyleSheet(
                "background-color: rgba(26, 26, 46, 0); border-radius: 4px; "
                "color: #888; font-size: 14pt;")
        # 观察者不占参战槽；普通玩家占用一个槽位。
        try:
            maxplayers = int(entry.get('maxplayers', 8))
        except Exception:
            maxplayers = 8
        is_spectator = bool(getattr(self, '_observer_mode_active', False))
        ai_count = _singleplayer_ai_capacity(maxplayers, is_spectator)
        self._set_ai_count(ai_count)
        # 更新位置下拉以匹配地图的最大玩家数
        try:
            self._update_position_options(maxplayers)
        except Exception:
            pass
        # A map preview changes the right column's size hint.  Re-apply the
        # measured player-area height after that relayout has settled.
        QTimer.singleShot(0, self._sync_participant_area_height)

    def _get_mix_maps(self):
        """
        按需加载地图所在的 MIX 包。

        常规地图位于 expandmd96.mix，PVE 比赛地图位于 expandmd94.mix；
        首次调用时将两者合并为一个 MixReader-like 读取器。
        """
        if self._mix_maps is not None:
            return self._mix_maps

        try:
            from launcher_lib.utils.basereader import MixReader
            readers = []
            loaded_paths = []
            for filename in ('expandmd96.mix', 'expandmd94.mix'):
                mix_path = os.path.join(getattr(self, 'realpath', os.getcwd()), filename)
                if not os.path.exists(mix_path):
                    logging.warning(
                        f'[SinglePlayerWindow] {mix_path} 不存在: '
                        f'{os.path.abspath(mix_path)}')
                    continue
                readers.append(MixReader(open(mix_path, 'rb').read()))
                loaded_paths.append(mix_path)

            if readers:
                self._mix_maps = _CompositeMixReader(readers)
                logging.info(
                    '[SinglePlayerWindow] 成功加载地图预览包: %s',
                    ', '.join(loaded_paths))
            else:
                self._mix_maps = False  # 标记为加载失败，避免重复尝试
        except Exception as e:
            logging.error(f'[SinglePlayerWindow] 加载地图预览 MIX 失败: {e}')
            self._mix_maps = False

        return self._mix_maps

    def _read_map_data(self, section_name):
        """Return raw map bytes and extension for the selected map section."""
        entry = next((item for item in getattr(self, 'map_list', [])
                      if item.get('section') == section_name and item.get('is_local')), None)
        if entry:
            return read_local_map(entry), entry.get('map_ext', '.yrm')
        mix_maps = self._get_mix_maps()
        if not mix_maps:
            return None, None

        for ext in ('.yrm', '.map'):
            filename = section_name + ext
            try:
                key = mix_maps.filename_to_key(filename)
                if key in mix_maps.hash_map:
                    return mix_maps.read(mix_maps.hash_map[key]), ext
            except Exception:
                continue
        return None, None

    def _write_spawn_map(self, section_name, enable_auto_repair, mode_ini_file=None):
        """Copy the selected map and mode rules to spawnmap.ini."""
        map_data, map_ext = self._read_map_data(section_name)
        if not map_data:
            raise FileNotFoundError(f'未找到地图文件: {section_name}.yrm/.map')

        out_path = os.path.join(os.getcwd(), 'spawnmap.ini')
        mode_ini_bytes = None
        if mode_ini_file and self.mix99:
            try:
                mode_ini_bytes = self.mix99.extract_raw(mode_ini_file)
            except (KeyError, AttributeError):
                logging.warning('[SinglePlayerWindow] mode INI not found in mix99: %s', mode_ini_file)
        if enable_auto_repair or mode_ini_bytes is not None:
            text, encoding = _decode_ini_bytes(map_data)
            if enable_auto_repair:
                text = _set_ini_value(text, 'IQ', 'RepairSell', '0')
            if mode_ini_bytes is not None:
                mode_text, _ = _decode_ini_bytes(mode_ini_bytes)
                if mode_text.strip():
                    text = text.rstrip() + '\n\n' + mode_text.strip() + '\n'
            with open(out_path, 'w', encoding=encoding, newline='') as f:
                f.write(text)
        else:
            with open(out_path, 'wb') as f:
                f.write(map_data)

        logging.info(
            '[SinglePlayerWindow] 已生成 spawnmap.ini: section=%s, ext=%s, auto_repair=%s',
            section_name, map_ext, enable_auto_repair)
        return out_path

    def _get_map_preview(self, section_name):
        if section_name in self._preview_cache:
            self._preview_cache.move_to_end(section_name)
            return self._preview_cache[section_name]
        if section_name in self._preview_pending:
            return self._preview_cache.get(section_name)
        failures = getattr(self, '_preview_failures', set())
        if section_name in failures:
            return None
        # Display an existing disk image immediately. The worker below still
        # validates its signature and refreshes stale or missing previews.
        cached_image = read_cached_preview(self.realpath, section_name)
        if cached_image is not None and not cached_image.isNull():
            while len(self._preview_cache) >= self._preview_cache_maxlen:
                self._preview_cache.popitem(last=False)
            self._preview_cache[section_name] = QPixmap.fromImage(cached_image)
        self._preview_pending.add(section_name)
        context, lock = self._preview_data_context, self._preview_data_lock
        def load():
            with lock:
                map_data, map_ext = context._read_map_data(section_name)
                if not map_data:
                    readers = context._get_mix_maps()
                    image = get_map_preview_with_positions(readers, section_name, as_image=True)
                    return (image, None) if image is not None else None
                info = parse_map_data(map_data)
                if info.get('preview_size'):
                    try:
                        image, info = render_map_thumbnail(
                            map_data, map_ext, section_name, info['preview_size'],
                            context.realpath, context._get_maprender_url())
                        return image, info
                    except Exception:
                        logging.exception('[SinglePlayerWindow] 渲染地图小预览失败: %s', section_name)
                # Maps without Preview.Size retain the old embedded preview as fallback.
                readers = context._get_mix_maps()
                image = get_map_preview_with_positions(readers, section_name, as_image=True) if readers else None
                return (image, info) if image is not None else None

        def finished(result, error):
            self._preview_pending.discard(section_name)
            image, info = result if result is not None else (None, None)
            if image is not None and not image.isNull():
                while len(self._preview_cache) >= self._preview_cache_maxlen:
                    self._preview_cache.popitem(last=False)
                self._preview_cache[section_name] = QPixmap.fromImage(image)
                if not hasattr(self, '_preview_info_cache'):
                    self._preview_info_cache = {}
                self._preview_info_cache[section_name] = info
            else:
                if not hasattr(self, '_preview_failures'):
                    self._preview_failures = set()
                self._preview_failures.add(section_name)
            row = self.map_list_widget.currentRow()
            if 0 <= row < len(getattr(self, 'filtered_maps', [])):
                selected = self.filtered_maps[row]
                if selected.get('section') == section_name:
                    pixmap = self._preview_cache.get(section_name)
                    if pixmap is not None:
                        self._current_preview_pixmap = pixmap
                        self.map_preview_label.set_preview(
                            pixmap, getattr(self, '_preview_info_cache', {}).get(section_name))
                    else:
                        self.map_preview_label.setText('暂无预览\n' + selected.get('name', ''))
        BackgroundAssets(self, load, finished, name='WAWSinglePlayerPreview')
        return self._preview_cache.get(section_name)

    def _color_icon_for_name(self, name):
            """Return a QIcon showing a small rectangular color swatch for the given color name.

            - If name == '随机' return an empty icon.
            - If name maps via color_mapping to an index in color_list, use that hex color.
            - Otherwise, try to match by known name in color_mapping keys.
            """
            try:
                if name == '随机':
                    return QIcon()
                # if name is a hex code in color_list, use it directly
                idx = None
                if name in self.color_list:
                    hexc = name
                elif name in self.color_mapping:
                    idx = self.color_mapping.get(name)
                    hexc = self.color_list[idx % len(self.color_list)] if idx is not None else self.color_list[0]
                else:
                    # fallback: try to find name in COLORS and then map via color_mapping
                    try:
                        tidx = self.COLORS.index(name)
                        # try find a mapping for that textual name
                        hexc = None
                        for k, v in self.color_mapping.items():
                            if k == name:
                                hexc = self.color_list[v % len(self.color_list)]
                                break
                        if hexc is None:
                            hexc = self.color_list[0]
                    except Exception:
                        return QIcon()
                # create larger pixmap with safe painter handling
                w, h = 60, 33
                pm = QPixmap(w, h)
                pm.fill(Qt.transparent)
                painter = None
                drawn = False
                try:
                    painter = QPainter(pm)
                    painter.setRenderHint(QPainter.Antialiasing, True)
                    pen = QPen(QColor('#333333'))
                    pen.setWidth(2)
                    # painter.setPen(pen)
                    # painter.setBrush(QBrush(QColor('#333333')))
                    # painter.drawRoundedRect(0, 0, w - 1, h - 1, 3, 3)
                    inner_rect = (2, 2, w - 4, h - 4)
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QBrush(QColor(hexc)))
                    painter.drawRoundedRect(inner_rect[0], inner_rect[1], inner_rect[2], inner_rect[3], 0, 0)
                    drawn = True
                except Exception:
                    drawn = False
                finally:
                    try:
                        if painter is not None and painter.isActive():
                            painter.end()
                    except Exception:
                        pass
                # fallback: if rounded/antialiased drawing failed or produced null pixmap, use simple filled pixmap
                if not drawn or pm.isNull():
                    try:
                        pm2 = QPixmap(w, h)
                        pm2.fill(QColor(hexc))
                        # draw thin border if possible
                        try:
                            p2 = QPainter(pm2)
                            pen2 = QPen(QColor('#333333'))
                            pen2.setWidth(1)
                            p2.setPen(pen2)
                            p2.drawRect(0, 0, w - 1, h - 1)
                            p2.end()
                        except Exception:
                            try:
                                if p2 is not None and p2.isActive():
                                    p2.end()
                            except Exception:
                                pass
                        return QIcon(pm2)
                    except Exception:
                        return QIcon()
                return QIcon(pm)
            except Exception:
                return QIcon()

    def _populate_country_combo(self, combo, icon_size=QSize(48, 30)):
        """Populate a QComboBox with country names and render flag thumbnails in the dropdown

        - The dropdown list items are rendered as small widgets containing a flag QLabel
          which uses `border-image` in its stylesheet to scale the large flag images.
        - The closed combo display gets a small `QIcon` generated from the flag for visual
          alignment when possible.
        """
        try:
            combo.clear()
            # 设置combo关闭状态下的图标显示尺寸，使国旗能按指定大小显示
            combo.setIconSize(icon_size)
            # add textual items so display text remains available
            for name in self.country_list:
                combo.addItem(name)

            view = combo.view()
            model = combo.model()
            # Country rows all have the same flag/text layout.  Uniform item
            # sizing prevents the native popup from repeatedly recalculating
            # its height while it is opening.
            view.setUniformItemSizes(True)
            # 清理旧的 CountryDelegate 避免累积泄漏（QAbstractItemView.setItemDelegate 不会自动删除旧 delegate）
            old_delegate = view.itemDelegate()
            if isinstance(old_delegate, CountryDelegate):
                old_delegate.deleteLater()
            # Set a delegate on the popup view that will draw flag pixmaps + text and respect
            # hover/selection states. Store the image path in UserRole+1 for fast access in paint().
            delegate = CountryDelegate(view, icon_size=icon_size)
            try:
                view.setItemDelegate(delegate)
            except Exception:
                pass

            for i, name in enumerate(self.country_list):
                try:
                    asset_name = name
                    img_path = str(artwork_path('flag', f'{asset_name}_large.png'))
                    if os.path.exists(img_path):
                        # store image path in a role the delegate can read
                        model.setData(model.index(i, 0), img_path, Qt.UserRole + 1)
                        # also set a small icon for the closed display (scaled pixmap)
                        try:
                            pm = QPixmap(img_path)
                            if not pm.isNull():
                                pm = pm.scaled(icon_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                                combo.setItemIcon(i, QIcon(pm))
                        except Exception:
                            pass
                except Exception:
                    continue
        except Exception:
            # fallback to simple textual list
            try:
                combo.clear()
                combo.addItems(self.country_list)
            except Exception:
                pass

    
    def _render_full_map(self, section_name, as_image=False):
        """
        渲染完整的详细地图。
        优先尝试调用外部 CNCMaps.Renderer.exe 渲染器生成高质量渲染图；
        如果渲染器不可用，则基于 IsoMapPack5 地形数据生成简化的地形色块渲染图。
        返回 QPixmap，失败时返回 None。
        """
        import tempfile
        import subprocess

        # 从 mix 中提取地图文件到临时文件
        map_data, map_ext = self._read_map_data(section_name)

        if not map_data:
            return None

        # 尝试使用外部渲染器：优先从 .temp 目录查找，不存在则下载 ZIP 并解压
        renderer_dir = os.path.abspath('.temp/renderer')
        os.makedirs(renderer_dir, exist_ok=True)
        renderer_exe = os.path.join(renderer_dir, 'CNCMaps.Renderer.exe')

        if not os.path.isfile(renderer_exe):
            # 兼容压缩包将渲染器放在子目录中的情况，以及之前已经解压的目录结构
            for root, _, files in os.walk(renderer_dir):
                if 'CNCMaps.Renderer.exe' in files:
                    renderer_exe = os.path.join(root, 'CNCMaps.Renderer.exe')
                    break
            else:
                renderer_exe = None

        if renderer_exe is None:
            logging.info('[SinglePlayerWindow] CNCMaps.Renderer.exe 不存在，尝试下载并解压渲染器...')
            archive_path = os.path.join(renderer_dir, 'CNCMaps.Renderer.zip.part')
            try:
                import zipfile
                from urllib.request import urlretrieve

                os.makedirs(renderer_dir, exist_ok=True)
                renderer_url = self._get_maprender_url()
                urlretrieve(renderer_url, archive_path)

                if not zipfile.is_zipfile(archive_path):
                    raise zipfile.BadZipFile('下载的文件不是有效的 ZIP 压缩包')

                renderer_exe = None
                with zipfile.ZipFile(archive_path, 'r') as archive:
                    for member in archive.infolist():
                        # 防止恶意压缩包通过 ../ 或绝对路径写出 .temp 目录。
                        target_path = os.path.abspath(
                            os.path.join(renderer_dir, member.filename))
                        if os.path.commonpath([renderer_dir, target_path]) != renderer_dir:
                            raise zipfile.BadZipFile(
                                f'压缩包包含不安全路径: {member.filename}')
                    archive.extractall(renderer_dir)

                for root, _, files in os.walk(renderer_dir):
                    if 'CNCMaps.Renderer.exe' in files:
                        renderer_exe = os.path.join(root, 'CNCMaps.Renderer.exe')
                        break

                if renderer_exe is None:
                    raise FileNotFoundError('压缩包中未找到 CNCMaps.Renderer.exe')
                logging.info(f'[SinglePlayerWindow] CNCMaps.Renderer.exe 下载并解压成功: {renderer_exe}')
            except Exception as e:
                logging.warning(f'[SinglePlayerWindow] CNCMaps.Renderer.zip 下载或解压失败: {e}')
                renderer_exe = None
            finally:
                try:
                    if os.path.exists(archive_path):
                        os.remove(archive_path)
                except OSError as e:
                    logging.warning(f'[SinglePlayerWindow] 清理渲染器压缩包失败: {e}')

        if renderer_exe and os.path.exists(renderer_exe):
            # 使用外部渲染器生成高质量渲染图
            tmp_dir = None
            try:
                tmp_dir = tempfile.mkdtemp(prefix='waw_map_')
                tmp_map = os.path.join(tmp_dir, section_name + map_ext)
                tmp_out = os.path.join(tmp_dir, section_name + '.png')

                with open(tmp_map, 'wb') as f:
                    f.write(map_data)

                # 调用渲染器：输出 PNG，使用 YR 引擎，mix 目录为当前目录
                cmd = [
                    renderer_exe,
                    '-i', tmp_map,
                    '-o', section_name,
                    '-d', tmp_dir,
                    '-p',  # 输出 PNG
                    '-Y',  # 强制 YR 引擎
                    '-m', os.path.abspath('.'),  # mix 文件目录
                    '-n',  # 忽略光照
                ]
                result = subprocess.run(cmd, capture_output=True, timeout=60)

                if os.path.exists(tmp_out):
                    pixmap = QImage(tmp_out) if as_image else QPixmap(tmp_out)
                    # 清理临时文件
                    try:
                        os.remove(tmp_map)
                        os.remove(tmp_out)
                        os.rmdir(tmp_dir)
                    except Exception:
                        pass
                    return pixmap
            except Exception as e:
                logging.warning(f'[SinglePlayerWindow] 外部渲染器调用失败: {e}')
            finally:
                # 清理临时目录
                if tmp_dir is not None:
                    try:
                        import shutil
                        shutil.rmtree(tmp_dir, ignore_errors=True)
                    except Exception:
                        pass

        # 后备方案：基于 IsoMapPack5 生成简化地形色块渲染图
        return self._render_terrain_map(map_data, as_image=as_image)

    # ================================================================
    # 颜色/位置 combo 填充 helper（消除 _recompute_uniques 中的重复代码）
    # ================================================================

    def _populate_color_combo(self, combo, current_value=None, excluded=None):
        """一次性填充颜色下拉框，取代之前散落在各处的 clear()+addItem() 重复代码。

        Args:
            combo: 要填充的 QComboBox
            current_value: 之前的选择值（通过 UserRole 匹配恢复）；None 则保持第一项
            excluded: 要从选项中排除的颜色值集合（如 {'#FF0000'}）
        """
        excluded = excluded or set()
        try:
            combo.blockSignals(True)
            combo.clear()
            combo.addItem('随机')
            combo.setItemData(combo.count() - 1, '随机', Qt.UserRole)
            for hexc in self.color_list:
                if hexc in excluded and hexc != current_value:
                    continue
                icon = self._color_icon_for_name(hexc)
                try:
                    combo.addItem(icon, '')
                    combo.setItemData(combo.count() - 1, hexc, Qt.UserRole)
                except Exception:
                    combo.addItem('')
                    combo.setItemData(combo.count() - 1, hexc, Qt.UserRole)
            # 恢复之前的选择
            if current_value is not None:
                restored = False
                for i in range(combo.count()):
                    if combo.itemData(i, Qt.UserRole) == current_value:
                        combo.setCurrentIndex(i)
                        restored = True
                        break
                if not restored:
                    combo.setCurrentIndex(0)
        finally:
            combo.blockSignals(False)

    def _populate_position_combo(self, combo, current_value=None, excluded=None, maxp=None):
        """一次性填充位置下拉框。

        Args:
            combo: 要填充的 QComboBox
            current_value: 之前的选择文本（如 '3'）
            excluded: 要从选项中排除的位置字符串集合（如 {'1','5'}）
            maxp: 最大位置号，默认从 _current_maxplayers 读取
        """
        if maxp is None:
            maxp = getattr(self, '_current_maxplayers', 8)
        items = ['随机'] + [str(i) for i in range(1, maxp + 1)]
        excluded = excluded or set()
        try:
            combo.blockSignals(True)
            combo.clear()
            for s in items:
                if s in excluded and s != current_value:
                    continue
                combo.addItem(s)
            if current_value is not None:
                if current_value in items and current_value not in excluded:
                    combo.setCurrentText(current_value)
                else:
                    combo.setCurrentIndex(0)
        finally:
            combo.blockSignals(False)

    def _recompute_uniques(self):
        """位置和颜色唯一性计算（防重入，使用 helper 消除重复 clear/addItem 代码）。"""
        if self._recomputing:
            return
        self._recomputing = True
        try:
            self._recompute_position_availability()

            # ———— 颜色唯一性 ————
            all_colors = ['随机'] + list(self.color_list)

            # 统计各颜色被选中的次数（仅启用行）
            counts = {}
            try:
                if hasattr(self, 'player_color_combo') and self.player_color_combo.isEnabledTo(self):
                    t = self.player_color_combo.currentData(Qt.UserRole)
                    if t is None:
                        t = self.player_color_combo.currentText()
                    if t and t != '随机':
                        counts[t] = counts.get(t, 0) + 1
            except Exception:
                pass
            for row in self.ai_rows:
                try:
                    c = row.get('color')
                    if c is None or not c.isEnabledTo(self):
                        continue
                    t = c.currentData(Qt.UserRole)
                    if t is None:
                        t = c.currentText()
                    if t and t != '随机':
                        counts[t] = counts.get(t, 0) + 1
                except Exception:
                    pass

            def _reserved_for(cur):
                res = set()
                for val, cnt in counts.items():
                    if cur == val and cnt == 1:
                        continue
                    res.add(val)
                return res

            # 玩家颜色
            try:
                combo = self.player_color_combo
                cur = combo.currentData(Qt.UserRole)
                if cur is None:
                    cur = combo.currentText()
                self._populate_color_combo(combo, cur, _reserved_for(cur))
            except Exception:
                pass

            # AI 颜色
            for row in self.ai_rows:
                try:
                    combo = row.get('color')
                    if combo is None:
                        continue
                    cur = combo.currentData(Qt.UserRole)
                    if cur is None:
                        cur = combo.currentText()
                    excluded = _reserved_for(cur) if combo.isEnabledTo(self) else set()
                    self._populate_color_combo(combo, cur, excluded)
                except Exception:
                    pass
        finally:
            self._recomputing = False

        

    def _render_terrain_map(self, map_data, as_image=False):
        """
        基于 IsoMapPack5 地形数据生成简化的地形色块渲染图。
        解析地形 tile 数据，根据 tile 类型用不同颜色表示：
        - 水面 = 蓝色
        - 陆地 = 绿色/棕色
        - 矿石 = 黄色/橙色
        - 悬崖 = 深灰色
        返回 QPixmap。
        """
        try:
            text = map_data.decode('utf-8', errors='ignore')

            # 解析 [Map] section 获取地图尺寸
            map_width = 0
            map_height = 0
            iso_map_pack_lines = []
            overlay_pack_lines = []
            current_section = None

            for line in text.splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith(';'):
                    continue
                if stripped.startswith('[') and stripped.endswith(']'):
                    current_section = stripped[1:-1].strip()
                    continue
                if current_section == 'Map' and '=' in stripped:
                    k, v = stripped.split('=', 1)
                    k = k.strip().lower()
                    if k == 'size':
                        parts = v.strip().split(',')
                        if len(parts) >= 4:
                            map_width = int(parts[2])
                            map_height = int(parts[3])
                elif current_section == 'IsoMapPack5' and '=' in stripped:
                    k, v = stripped.split('=', 1)
                    iso_map_pack_lines.append(v.strip())
                elif current_section == 'OverlayPack' and '=' in stripped:
                    k, v = stripped.split('=', 1)
                    overlay_pack_lines.append(v.strip())

            if map_width <= 0 or map_height <= 0:
                return None

            # 解码 IsoMapPack5（Format5 压缩）
            if not iso_map_pack_lines:
                return None

            iso_b64 = ''.join(iso_map_pack_lines)
            iso_compressed = base64.b64decode(iso_b64)

            # IsoMapPack5 每个 tile 条目为 11 字节：
            # uint16 x, uint16 y, int32 tileIndex, byte subTile, byte level, byte iceGrowth
            total_cells = (map_width * 2) * (map_height + map_width)
            expected_size = total_cells * 11
            iso_data = decode_format5(iso_compressed, expected_size)

            if not iso_data or len(iso_data) < 11:
                return None

            # 解析 tile 条目
            num_entries = len(iso_data) // 11

            # 创建渲染图（使用等距投影的简化版本）
            # 渲染尺寸：宽度 = (map_width + map_height) * 2, 高度 = (map_width + map_height)
            render_w = (map_width + map_height) * 2
            render_h = map_width + map_height
            img = QImage(render_w, render_h, QImage.Format_RGB32)
            img.fill(QColor(20, 20, 40))  # 深色背景

            # 水面 tile 的常见索引范围（RA2/YR 通用）
            # TileSet 0 = clear land, TileSet 大于某值通常是水
            # 简化判断：tile index 为 0 或很小的是陆地，特定范围是水
            # 实际上需要根据 theater 的 tile set 来判断，这里用启发式方法

            for i in range(num_entries):
                offset = i * 11
                if offset + 11 > len(iso_data):
                    break

                rx = int.from_bytes(iso_data[offset:offset+2], 'little')
                ry = int.from_bytes(iso_data[offset+2:offset+4], 'little')
                tile_idx = int.from_bytes(iso_data[offset+4:offset+8], 'little', signed=True)
                sub_tile = iso_data[offset+8]
                level = iso_data[offset+9]

                # 跳过无效坐标
                if rx >= map_width * 2 or ry >= map_height + map_width:
                    continue
                if rx == 0 and ry == 0 and tile_idx == 0 and i > 0:
                    continue  # 可能是填充数据

                # 等距坐标转屏幕坐标（简化）
                screen_x = rx + (map_height - 1)
                screen_y = ry

                if screen_x < 0 or screen_x >= render_w or screen_y < 0 or screen_y >= render_h:
                    continue

                # 根据 tile_idx 和 level 确定颜色
                color = self._get_tile_color(tile_idx, level, sub_tile)
                img.setPixel(screen_x, screen_y, color)

            # 缩放到合理的显示尺寸
            return img if as_image else QPixmap.fromImage(img)

        except Exception as e:
            logging.error(f'[SinglePlayerWindow] 地形渲染失败: {e}')
            return None

    @staticmethod
    def _get_tile_color(tile_idx, level, sub_tile):
        """
        根据 tile 索引和高度确定渲染颜色。
        使用 RA2/YR 常见的 tile set 范围进行启发式判断。
        """
        # tile_idx 为 -1 或 0xFFFF 表示空/默认
        if tile_idx < 0 or tile_idx == 0xFFFF or tile_idx == 0xFFFFFFFF:
            tile_idx = 0

        # RA2/YR Temperate theater 的常见 tile set 范围（启发式）：
        # 0: Clear land (基础陆地)
        # 1-4: 各种陆地变体
        # 大约 tile_idx 在某些范围是水面
        # 实际的 tile set 编号需要从 theater 的 .ini 文件读取
        # 这里使用简化的启发式判断

        # 高度影响亮度
        brightness = min(255, 100 + level * 20)

        # 水面判断：RA2 temperate theater 中，水面 tile 通常在特定范围
        # 常见水面 tile set: 大约 tile_idx 在 [某些特定值]
        # 简化方案：根据 tile_idx 的范围来判断
        if tile_idx == 0:
            # 默认陆地 - 绿色/棕色
            r = min(255, 60 + level * 15)
            g = min(255, 100 + level * 10)
            b = min(255, 40 + level * 5)
            return QtGui.qRgb(r, g, b)

        # 水面 tile（RA2 temperate 中常见的水面 tile set 编号）
        # 通常 tile set 编号较大的是水面（如 >200 的某些范围）
        tile_set = tile_idx >> 8  # 粗略的 tile set 估算
        tile_in_set = tile_idx & 0xFF

        if tile_set == 0:
            # 低编号 tile：陆地变体
            if tile_in_set < 20:
                # 基础陆地
                r = min(255, 70 + level * 12)
                g = min(255, 110 + level * 8)
                b = min(255, 50 + level * 5)
            elif tile_in_set < 50:
                # 沙地/泥地
                r = min(255, 140 + level * 10)
                g = min(255, 120 + level * 8)
                b = min(255, 60 + level * 5)
            elif tile_in_set < 100:
                # 岩石/悬崖
                r = min(255, 90 + level * 15)
                g = min(255, 85 + level * 15)
                b = min(255, 80 + level * 15)
            else:
                # 其他
                r = min(255, 80 + level * 10)
                g = min(255, 100 + level * 10)
                b = min(255, 60 + level * 10)
            return QtGui.qRgb(r, g, b)
        elif tile_set >= 1 and tile_set <= 3:
            # 中等编号：可能是道路、铺装等
            r = min(255, 100 + level * 12)
            g = min(255, 95 + level * 12)
            b = min(255, 85 + level * 12)
            return QtGui.qRgb(r, g, b)
        else:
            # 高编号 tile set：可能是水面或特殊地形
            # 水面用蓝色
            r = min(255, 20 + level * 5)
            g = min(255, 50 + level * 8)
            b = min(255, 140 + level * 10)
            return QtGui.qRgb(r, g, b)

    def _on_preview_mouse_press(self, event):
        """预览图鼠标按下：左键无反应，右键弹出菜单"""
        if event.button() == Qt.RightButton:
            self._show_preview_context_menu(event.globalPos())

    def _show_preview_context_menu(self, global_pos):
        """弹出右键菜单，提供查看细节图选项"""
        if not hasattr(self, 'filtered_maps'):
            return
        current_row = self.map_list_widget.currentRow()
        if current_row < 0 or current_row >= len(self.filtered_maps):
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
        action.triggered.connect(self._open_full_map_dialog)
        menu.addAction(action)
        menu.exec_(global_pos)

    def _open_full_map_dialog(self):
        """在后台准备细节图；下载、解压及外部渲染均不阻塞界面。"""
        if not hasattr(self, 'filtered_maps'):
            return
        if getattr(self, '_full_map_thread', None) is not None:
            if self._full_map_thread.isRunning():
                if getattr(self, '_full_map_loading_dialog', None):
                    self._full_map_loading_dialog.raise_()
                    self._full_map_loading_dialog.activateWindow()
                return
        current_row = self.map_list_widget.currentRow()
        if current_row < 0 or current_row >= len(self.filtered_maps):
            return
        entry = self.filtered_maps[current_row]
        section_name = entry.get('section')
        map_name = entry.get('name', section_name)

        map_data, map_ext = self._read_map_data(section_name)
        if not map_data:
            self._show_message_box(QMessageBox.Warning, '地图预览', '无法从地图包中读取该地图。')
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

        worker = FullMapRenderThread(map_data, map_ext, section_name, self,
                                     renderer_url=self._get_maprender_url())
        self._full_map_thread = worker
        self._full_map_loading_dialog = loading
        worker.status_changed.connect(loading_label.setText)
        worker.render_finished.connect(
            lambda image_data, name=map_name, section=section_name:
            self._on_full_map_rendered(image_data, name, section))
        worker.render_failed.connect(
            lambda error, name=map_name, section=section_name:
            self._on_full_map_render_failed(error, name, section))
        worker.finished.connect(self._cleanup_full_map_worker)
        loading.show()
        worker.start()

    def _cleanup_full_map_worker(self):
        """释放后台线程和加载提示窗口。"""
        loading = getattr(self, '_full_map_loading_dialog', None)
        if loading is not None:
            loading.close()
            loading.deleteLater()
        worker = getattr(self, '_full_map_thread', None)
        if worker is not None:
            worker.deleteLater()
        self._full_map_loading_dialog = None
        self._full_map_thread = None

    def _on_full_map_rendered(self, image_data, map_name, section_name):
        """后台渲染成功：在 GUI 线程创建 QPixmap 并显示。"""
        self._close_full_map_loading_dialog()
        pixmap = QPixmap()
        if not image_data or not pixmap.loadFromData(image_data, 'PNG'):
            self._on_full_map_render_failed('无法读取渲染器生成的 PNG', map_name, section_name)
            return
        self._show_full_map_dialog(pixmap, map_name, section_name)

    def _on_full_map_render_failed(self, error, map_name, section_name):
        """后台渲染失败时提示用户，并使用已有缩略图作为后备。"""
        self._close_full_map_loading_dialog()
        pixmap = self._get_map_preview(section_name)
        if pixmap:
            self._show_message_box(
                QMessageBox.Information, '地图细节图',
                f'高清地图渲染失败，将显示地图预览图。\n\n原因：{error}')
            self._show_full_map_dialog(pixmap, map_name, section_name)
        else:
            self._show_message_box(
                QMessageBox.Warning, '地图细节图', f'地图细节图生成失败：\n{error}')

    def _close_full_map_loading_dialog(self):
        """结果到达时立即关闭加载提示，不等待细节图弹窗退出。"""
        loading = getattr(self, '_full_map_loading_dialog', None)
        if loading is not None:
            loading.close()

    def _show_full_map_dialog(self, pixmap, map_name, section_name):
        """显示已经准备完成的地图细节图。"""

        # 在细节大图上叠加路径点标记
        mix_maps = self._get_mix_maps()
        if mix_maps:
            pixmap = draw_waypoints_on_full_map(pixmap, mix_maps, section_name)

        # 创建可最大化的预览窗口
        preview_dialog = QDialog(self)
        preview_dialog.setWindowTitle(f"地图预览 - {map_name}")
        preview_dialog.setMinimumSize(800, 600)
        preview_dialog.resize(min(pixmap.width() + 40, 1400), min(pixmap.height() + 100, 1000))
        # 允许最大化和最小化按钮
        preview_dialog.setWindowFlags(
            Qt.Window | Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint
        )
        preview_dialog.setStyleSheet(f"background-color: {MAIN_BG};")

        layout = QVBoxLayout(preview_dialog)
        layout.setContentsMargins(10, 10, 10, 10)

        # 标题 + 操作提示
        title_label = QLabel(f"{map_name}")
        title_label.setStyleSheet("color: #FFD400; font-size: 14pt; font-weight: bold;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        hint_label = QLabel("滚轮缩放 | 左键拖拽平移 | 双击/中键重置 | 右键菜单可复制/保存")
        hint_label.setStyleSheet("color: #888888; font-size: 9pt;")
        hint_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(hint_label)

        # 使用可缩放的图片控件
        zoom_widget = ZoomableImageWidget(pixmap)
        zoom_widget.setCursor(Qt.OpenHandCursor)
        layout.addWidget(zoom_widget, stretch=1)

        # 底部按钮栏
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        # 适应窗口按钮
        fit_btn = QPushButton("适应窗口")
        fit_btn.setFixedSize(100, 35)
        fit_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a1a2e;
                color: #FFD400;
                border: 1px solid #555555;
                border-radius: 4px;
                font-size: 11pt;
            }
            QPushButton:hover {
                background-color: #2a2a4e;
            }
        """)
        fit_btn.clicked.connect(lambda: (zoom_widget._fit_to_view(), zoom_widget.update()))
        btn_layout.addWidget(fit_btn)

        # 1:1 原始大小按钮
        actual_btn = QPushButton("1:1")
        actual_btn.setFixedSize(60, 35)
        actual_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a1a2e;
                color: #FFD400;
                border: 1px solid #555555;
                border-radius: 4px;
                font-size: 11pt;
            }
            QPushButton:hover {
                background-color: #2a2a4e;
            }
        """)
        def _set_actual_size():
            zoom_widget._scale = 1.0
            zoom_widget._offset = QtCore.QPointF(0, 0)
            zoom_widget.update()
        actual_btn.clicked.connect(_set_actual_size)
        btn_layout.addWidget(actual_btn)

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

        # 复制图片按钮
        copy_btn = QPushButton("复制图片")
        copy_btn.setFixedSize(100, 35)
        copy_btn.setStyleSheet(_btn_style)
        copy_btn.clicked.connect(zoom_widget._copy_image)
        btn_layout.addWidget(copy_btn)

        # 保存图片按钮
        save_btn = QPushButton("保存图片")
        save_btn.setFixedSize(100, 35)
        save_btn.setStyleSheet(_btn_style)
        save_btn.clicked.connect(zoom_widget._save_image)
        btn_layout.addWidget(save_btn)

        # 关闭按钮
        close_btn = QPushButton("关闭")
        close_btn.setFixedSize(100, 35)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #5a0f0f;
                color: #FFD400;
                border: 1px solid #800000;
                border-radius: 4px;
                font-size: 11pt;
            }
            QPushButton:hover {
                background-color: #7a1f1f;
            }
        """)
        close_btn.clicked.connect(preview_dialog.close)
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

        preview_dialog.exec_()

    @protect_start('start_btn')
    def _on_start_game(self, checked=False):
        """点击开始游戏按钮"""
        import random

        set_start_stage(self, '播放开始按钮音效')
        self._play_sound(5)
        set_start_stage(self, '检查并选择地图')
        current_row = self.map_list_widget.currentRow()
        if not self._map_random_enabled and current_row < 0:
            self._show_message_box(QMessageBox.Warning, "提示", "请先选择一张地图！")
            return

        # 地图随机模式下自动选图
        if self._map_random_enabled:
            if not self._pick_random_map():
                self._show_message_box(
                    QMessageBox.Warning,
                    "提示",
                    "当前筛选条件下没有符合人数要求的地图，请调整地图模式或随机人数设置。",
                )
                return

        # 收集配置
        set_start_stage(self, '收集玩家、AI 和本局设置')
        config = self._collect_config()

        # 生成spawn.ini并启动游戏（仅在生成成功时继续）
        set_start_stage(self, '生成 spawn.ini 和 spawnmap.ini')
        ok = self._generate_spawn_ini(config)
        if not ok:
            return

        self._pending_singleplayer_config = config
        self.start_btn.setText('正在准备游戏…')
        trace = getattr(self, '_game_start_diagnostics', None)
        if trace is not None:
            trace.wait_for_patch(getattr(self, '_page_patch_preparation', None))
        self._wait_for_page_patch(self._on_singleplayer_patch_completed)
        return DEFERRED_START

    def _on_singleplayer_patch_completed(self, success, error):
        config = getattr(self, '_pending_singleplayer_config', None)
        self._pending_singleplayer_config = None
        if not success:
            trace = getattr(self, '_game_start_diagnostics', None)
            if trace is not None:
                trace.finish(f'补丁准备失败：{error}')
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, '补丁准备失败', error)
            finish_deferred_start(self, 'start_btn')
            return
        try:
            self._launch_singleplayer_game(config or {})
        except Exception as exc:
            trace = getattr(self, '_game_start_diagnostics', None)
            if trace is not None:
                trace.finish(f'游戏启动失败：{exc}')
            logging.exception('[SinglePlayerWindow] game launch failed after patching')
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, '启动游戏失败', str(exc))
        finally:
            finish_deferred_start(self, 'start_btn')

    @protect_start('start_btn')
    def _on_load_save(self):
        config = self._save_load_page.prepare_selected_save(self.realpath)
        if config is not None:
            self._launch_singleplayer_game(config)

    @protect_start('start_btn')
    def start_today_challenge(self, config):
        """Generate and launch a home-page challenge without showing this UI."""
        if not self._content_ready:
            return False
        if not self._generate_spawn_ini(config):
            return False
        if not self._ensure_gamemd_jump_patched():
            return False
        self._launch_singleplayer_game(config)
        return True

    def _launch_singleplayer_game(self, config):
        set_start_stage(self, '通知主窗口准备计分覆盖层、音乐检测和战绩线程')
        self.game_start_requested.emit(config)
        syringe_env = os.environ.copy()
        syringe_env['WAW_ENABLE_FUCK_RE'] = '0'
        trace = getattr(self, '_game_start_diagnostics', None)
        self._syringe_process = launch_syringe(
            getattr(self, 'realpath', None) or os.getcwd(),
            'Syringe.exe "gamemd.exe" -SPAWN -LOG',
            env=syringe_env,
            **({'diagnostics': trace} if trace is not None else {}),
        )

    def _ensure_gamemd_jump_patched(self):
        """检查 gamemd.exe 是否已打跳过菜单补丁，未打则引导用户打补丁。

        返回:
            bool: True 表示可以继续启动游戏；False 表示用户取消/补丁失败
        """
        try:
            from launcher_lib.core import helpers
            from launcher_lib.core.patch.patch_exe import PatchExe

            window = helpers.window
            if window is None:
                return True  # 拿不到主窗口引用时保守放行，避免阻塞启动

            user_config = window.user_config
            game_root = getattr(window, 'realpath', None) or os.getcwd()
            exe_path = os.path.join(game_root, window.paths.gamemd_exe)
            return PatchExe(exe_path, user_config, parent_widget=self).ensure()
        except Exception as e:
            logging.error(f'[SinglePlayerWindow] 检查跳过菜单补丁失败: {e}')
            return False

    def _pick_random_map(self):
        """根据当前随机设置，从地图列表中抽一张地图并模拟选中"""
        import random

        # 按地图实际支持的人数范围筛选。人数随机模式不能回退到全部地图，
        # 否则会把不符合目标人数的地图重新放入候选池。
        if self._random_settings.map_random_mode == 'all':
            required_players = self._random_map_required_players()
            mode_filter = self.mode_filter_combo.currentData()
            player_offset = 1 if str(mode_filter or '') == '23' else 0
            candidates = []
            for entry in self.filtered_maps:
                try:
                    capacity = int(entry.get('maxplayers', 8)) - player_offset
                except (TypeError, ValueError):
                    continue
                if capacity >= required_players:
                    candidates.append(entry)
        else:
            target_players = int(self._random_settings.map_random_mode)
            mode_filter = self.mode_filter_combo.currentData()
            is_competition = str(mode_filter or '') == '23'
            candidates = [
                m for m in self.filtered_maps
                if _map_supports_player_count(
                    m, target_players,
                    player_offset=1 if is_competition else 0)
            ]

        if not candidates:
            logging.warning(
                '[SinglePlayerWindow] 随机地图无匹配项: mode=%s, maps=%d',
                self._random_settings.map_random_mode,
                len(self.filtered_maps),
            )
            return False

        picked = random.choice(candidates)

        # 更新 filtered_maps 使后面代码不变
        idx = self.filtered_maps.index(picked) if picked in self.filtered_maps else 0
        self.map_list_widget.blockSignals(True)
        self.map_list_widget.setCurrentRow(idx)
        self.map_list_widget.blockSignals(False)
        self._on_map_selected(idx)
        return True

    def _get_random_country(self):
        """根据当前随机设置，返回一个随机国家名"""
        import random

        mode = self._random_settings.country_random_mode
        hidden_name = self._country_id_to_name.get(self._max_country_id, None)
        visible = [n for n in self.country_mapping.keys() if n != hidden_name]

        if mode == 'custom':
            pool = [n for n in self._random_settings.country_random_custom_pool if n in visible]
            if not pool:
                pool = visible  # 兜底
        elif mode == 'all':
            pool = visible
        elif mode == 'allies':
            pool = [n for n in self._country_side_map.get('allies', []) if n in visible]
        elif mode == 'soviet':
            pool = [n for n in self._country_side_map.get('soviet', []) if n in visible]
        elif mode == 'yuri':
            pool = [n for n in self._country_side_map.get('yuri', []) if n in visible]
        elif mode == 'allies_yuri':
            allies = [n for n in self._country_side_map.get('allies', []) if n in visible]
            yuri = [n for n in self._country_side_map.get('yuri', []) if n in visible]
            pool = allies + yuri
        elif mode == 'soviet_yuri':
            soviet = [n for n in self._country_side_map.get('soviet', []) if n in visible]
            yuri = [n for n in self._country_side_map.get('yuri', []) if n in visible]
            pool = soviet + yuri
        else:
            pool = visible

        if not pool:
            pool = visible
        return random.choice(pool)

    def _collect_config(self):
        """收集当前所有配置，返回字典"""
        current_row = self.map_list_widget.currentRow()
        # map comes from filtered_maps
        entry = self.filtered_maps[current_row]
        map_name, section_name = entry.get('name'), entry.get('section')

        # 统计当前可见的 AI 行数
        ai_configs = []
        # 文本到难度代码映射（与 AI_DIFFICULTY 对应）
        text_to_code = {
            '士官：初出茅庐': '6',
            '中校：久经沙场': '5',
            '上将：冷酷凶残': '4',
            # Compatibility with configurations created before the labels
            # were corrected.
            '中等：久经沙场': '5',
            '困难：冷酷凶残': '4',
            '冷酷：困难上将': '4',
        }
        is_spectator = self.option_checkboxes['观察者'].isChecked()

        def _ai_config(slot, country, color, team, position):
            slot_text = slot.currentText()
            return {
                'country': country.currentText(),
                'difficulty': text_to_code.get(slot_text, '5'),
                'color': color.currentData(Qt.UserRole) if color.currentData(Qt.UserRole) is not None else color.currentText(),
                'team': team.currentText(),
                'position': position.currentText(),
            }

        if is_spectator:
            ai_configs.append(_ai_config(
                self.first_ai_slot_combo,
                self.player_country_combo,
                self.player_color_combo,
                self.player_team_combo,
                self.player_position_combo,
            ))

        for row in self.ai_rows:
            # include only enabled (active) AI rows; inactive rows are disabled and cleared
            if not row['country'].isEnabledTo(self):
                continue
            ai_configs.append(_ai_config(
                row['slot'], row['country'], row['color'], row['team'], row['position']
            ))

        # 玩家信息：读取只读玩家名控件
        player_slot_text = self.player_name_combo.currentText()
        player_info = {
            'name': player_slot_text,
            'country': self.player_country_combo.currentText(),
            'color': self.player_color_combo.currentData(Qt.UserRole) if self.player_color_combo.currentData(Qt.UserRole) is not None else self.player_color_combo.currentText(),
            'team': self.player_team_combo.currentText(),
            'position': self.player_position_combo.currentText(),
            'is_spectator': is_spectator,
        }
        # 玩家列为只读标签，默认不包含 difficulty，若需要可在此处设置

        config = {
            'map_section': section_name,
            'map_name': map_name,
            'map_maxplayers': entry.get('maxplayers', 8),
            'player': player_info,
            'ai_count': len(ai_configs),
            'ai_configs': ai_configs,
        }
        return config

    def _generate_spawn_ini(self, config):
        """
        根据配置生成spawn.ini文件。
        TODO: 后续实现完整的spawn.ini生成逻辑。
        当前为占位函数。
        """
        import os
        import random
        # config: { 'map_section','map_name','player', 'ai_count', 'ai_configs' }
        try:
            root = os.getcwd()
            out_path = os.path.join(root, 'spawn.ini')

            player = config.get('player', {})
            ai_list = config.get('ai_configs', [])
            ai_count = len(ai_list)
            is_spectator = bool(player.get('is_spectator', False))
            ai_house_numbers = _ai_house_numbers(ai_count, is_spectator)

            # helper mappings
            def country_id(name):
                try:
                    if name == '随机':
                        random_name = self._get_random_country()
                        return int(self.country_mapping.get(random_name, {}).get('id', 0))
                    return int(self.country_mapping.get(name, {}).get('id', 0))
                except Exception:
                    return 0

            def country_name_for_id(cid):
                """根据国家 ID 获取名称，优先从 country_mapping 反向查找。"""
                # 先从反向映射查（覆盖隐藏国家）
                if hasattr(self, '_country_id_to_name') and cid in self._country_id_to_name:
                    return self._country_id_to_name[cid]
                # 兜底：从 country_list 索引取值（排除"随机"项）
                idx = cid + 1
                if hasattr(self, 'country_list') and 0 <= idx < len(self.country_list):
                    return self.country_list[idx]
                return '未知'

            # Settings header values (mostly defaults from example)
            lines = []
            lines.append('[Settings]')
            # random-ish Name
            name_hex = player['name'] # ''.join([random.choice('0123456789abcdef') for _ in range(12)])
            lines.append(f'Name={name_hex}')
            mapid = config['map_section']
            cb = self.option_checkboxes
            auto_repair = bool(
                cb.get('自动维修建筑') and cb['自动维修建筑'].isChecked()
            )
            # GameMode 23 is the PVE match mode.  Its flag buildings are
            # normally enabled by the menu-selected mode INI; direct SPAWN
            # launches need the same sections embedded in the map.
            lines.append('Scenario=spawnmap.ini')
            # UIGameMode 根据当前选择的模式动态设置
            current_mode_id_for_ui = config.get('mode_id') or self.mode_filter_combo.currentData()
            ui_game_mode = 'Battle'  # 默认
            if current_mode_id_for_ui and current_mode_id_for_ui in self.battle_modes:
                ui_game_mode = self.battle_modes[current_mode_id_for_ui].get('display_name', 'Battle')
            lines.append(f'UIGameMode={ui_game_mode}')
            lines.append(f'UIMapName={config.get("map_name", "")}')
            lines.append(f'MapID={config.get("map_section", "")}')
            # PlayerCount = number of human players (assume 1 if player present)
            # The observer is still the one local human connection, but does
            # not own a Multi house. AI house numbering handles that split.
            lines.append(f'PlayerCount={1 if player else 0}')
            player_country_name = player.get("country", "随机")
            player_country_id = country_id(player_country_name)
            if player_country_name == '随机':
                player_country_name = country_name_for_id(player_country_id)
            lines.append(f'Side={player_country_id} ; {player_country_name}')
            lines.append(f'IsSpectator={"True" if is_spectator else "False"}')
            _color_line_pos = len(lines)
            lines.append('Color=0')  # 占位，稍后根据 HouseColors 分配回写
            lines.append('CustomLoadScreen=Resources/l600s01.pcx')
            lines.append(f'AIPlayers={ai_count}')
            # Keep the launcher-generated seed available to small_Ares' optional
            # deterministic RNG mode. It remains opt-in for normal games.
            fixed_seed = cb.get('固定随机种子')
            deterministic_rng = 'Yes' if fixed_seed and fixed_seed.isChecked() else 'No'
            match_seed = random.randint(0, 2**31-1)
            if deterministic_rng == 'Yes':
                try:
                    match_seed = int(self.random_seed_input.text())
                except (AttributeError, TypeError, ValueError):
                    self._show_message_box(QMessageBox.Warning, '提示', '请输入有效的随机种子值。')
                    return False
            lines.append(f'Seed={match_seed}')
            lines.append(f'DeterministicRNG={deterministic_rng}')
            lines.append(f'DeterministicRNGSeed={match_seed}')
            # 从 UI 控件读取用户选择的参数值
            # --- 复选框 ---
            short_game = 'True' if cb.get('快速游戏') and cb['快速游戏'].isChecked() else 'False'
            mcv_redeploy = 'True' if cb.get('基地重新部署') and cb['基地重新部署'].isChecked() else 'False'
            multi_engineer = 'True' if cb.get('多位工程师') and cb['多位工程师'].isChecked() else 'False'
            superweapons = 'True' if cb.get('超级武器') and cb['超级武器'].isChecked() else 'False'
            build_off_ally = 'True' if cb.get('于盟友基地建设') and cb['于盟友基地建设'].isChecked() else 'False'
            crates = 'True' if cb.get('升级工具箱') and cb['升级工具箱'].isChecked() else 'False'

            # --- Slider ---
            game_speed = self.speed_slider.value()  # 范围 1-6
            credits_val = 10000 + self.funds_slider.value() * 5000  # 范围 10000-50000
            unit_count = self.troops_slider.value()  # 范围 0-20

            # --- 地图模式 → GameMode ---
            # mode_filter_combo 的 currentData 现在直接存储 GameMode 数值（来自 mpmodesmd.ini 的 key）
            current_mode_id = config.get('mode_id') or self.mode_filter_combo.currentData()
            # 如果选择了"全部"（None），默认使用 GameMode=3（标准遭遇战简单）
            game_mode_val = int(current_mode_id) if current_mode_id else 3

            # 获取当前模式对应的 ini 文件名，写入 spawn.ini
            mode_ini_file = ''
            mode_ini_file = config.get('mode_ini_file', '')
            if not mode_ini_file and current_mode_id and current_mode_id in self.battle_modes:
                mode_ini_file = self.battle_modes[current_mode_id].get('ini_file', '')
            self._write_spawn_map(mapid, auto_repair, mode_ini_file=mode_ini_file)

            defaults = [
                f'ShortGame={short_game}',
                f'MCVRedeploy={mcv_redeploy}',
                f'MultiEngineer={multi_engineer}',
                'AlliesAllowed=True',
                'BridgeDestroy=True',
                f'BuildOffAlly={build_off_ally}',
                'Ra2Mode=False',
                'DisableGameSpeed=False',
                f'Crates={crates}',
                'AutoSaveInterval=0',
                f'Credits={credits_val}',
                f'UnitCount={unit_count}',
                f'GameSpeed={6-game_speed}',
                'Bases=Yes',
                f'FogOfWar={"Yes" if cb.get("半透明迷雾") and cb["半透明迷雾"].isChecked() else "No"}',
                'SidebarHack=Yes',
                'ReconnectTimeout=2800',
                'Protocol=0',
                'FrameSendRate=2',
                f'Superweapons={superweapons}',
                'AINamesByDifficulty=Yes',
                'Observer.ShowAIOnSidebar=Yes',
                'SpecialHouseIsAlly=No',
                'DefeatedBecomesObserver=Yes',
                f'GameMode={game_mode_val}',
            ]
            # 如果有对应的模式 ini 文件，加入 MPModeIni 参数
            if mode_ini_file:
                defaults.append(f'MPModeIni={mode_ini_file}')
            lines.extend(defaults)
            lines.append('')

            # HouseHandicaps
            lines.append('[HouseHandicaps];游戏难度，0困难，1中等，2简单')
            for idx, ai in zip(ai_house_numbers, ai_list):
                # use provided difficulty code if present, else default 5
                try:
                    val = int(ai.get('difficulty', 5))
                except Exception:
                    val = 5
                lines.append(f'Multi{idx}={val - 4}')
            lines.append('')

            # HouseCountries
            lines.append('[HouseCountries]; 国家类型，分别是...')
            # player is Multi1
            for idx, ai in zip(ai_house_numbers, ai_list):
                ai_country_name = ai.get("country", "随机")
                ai_country_id = country_id(ai_country_name)
                if ai_country_name == '随机':
                    ai_country_name = country_name_for_id(ai_country_id)
                lines.append(f'Multi{idx}={ai_country_id} ; {ai_country_name}')
            lines.append('')

            # HouseColors
            lines.append('[HouseColors]; 国家颜色')
            # 颜色分配策略：先处理明确颜色，再为"随机"的分配未使用的颜色，避免重复
            all_color_indices = set(color_mapping.values())  # 所有可用颜色索引
            used_color_indices = set()  # 已使用的颜色索引

            # 观察者没有 house 颜色；参战玩家才占用 Multi1。
            participants_color_raw = {}  # {multi_idx: raw_color_value}
            if not is_spectator:
                participants_color_raw[1] = player.get("color", "随机")
            for idx, ai in zip(ai_house_numbers, ai_list):
                participants_color_raw[idx] = ai.get("color", "随机")

            # 解析明确颜色的参与者（非随机）
            participants_color_resolved = {}  # {multi_idx: (color_name, color_index)}
            for multi_idx, raw_color in participants_color_raw.items():
                if raw_color and raw_color != '随机':
                    # 明确指定了颜色
                    if raw_color in self.color_list:
                        # 十六进制颜色码
                        color_text = self.color_list_to_text.get(raw_color, None)
                        if color_text:
                            cidx = self.color_mapping.get(color_text, 0)
                            participants_color_resolved[multi_idx] = (color_text, cidx)
                            used_color_indices.add(cidx)
                        else:
                            # 找不到对应文本，当作随机处理
                            pass
                    elif raw_color in self.color_mapping:
                        # 颜色名称
                        cidx = self.color_mapping[raw_color]
                        participants_color_resolved[multi_idx] = (raw_color, cidx)
                        used_color_indices.add(cidx)

            # 为"随机"的参与者分配未使用的颜色
            available_indices = list(all_color_indices - used_color_indices)
            random.shuffle(available_indices)
            for multi_idx, raw_color in participants_color_raw.items():
                if multi_idx not in participants_color_resolved:
                    # 需要随机分配
                    if available_indices:
                        cidx = available_indices.pop()
                    else:
                        # 所有颜色都用完了，从全部颜色中随机选（极端情况）
                        cidx = random.choice(list(all_color_indices))
                    # 反查颜色名称
                    cname = '未知'
                    for k, v in color_mapping.items():
                        if v == cidx:
                            cname = k
                            break
                    participants_color_resolved[multi_idx] = (cname, cidx)
                    used_color_indices.add(cidx)

            # 按 Multi 索引顺序写入
            for multi_idx in sorted(participants_color_resolved.keys()):
                cname, cidx = participants_color_resolved[multi_idx]
                lines.append(f'Multi{multi_idx}={cidx} ; {cname}')
            lines.append('')

            # 根据 HouseColors 解析结果回写玩家的真实颜色到 Settings 段
            if not is_spectator and 1 in participants_color_resolved:
                try:
                    lines[_color_line_pos] = f'Color={participants_color_resolved[1][1]}'
                except Exception:
                    pass

            # Alliances: 根据玩家与AI的队伍选择进行分配
            # 规则：
            # 1) 如果玩家选择了与部分AI相同的小队（player.team == ai.team），
            #    则这些AI与玩家为一队，其余AI为另一队。
            # 2) 如果玩家未与任何AI同队，则所有AI为一队，玩家为另一队。
            # 3) 如果玩家与所有AI同队，则提示用户并中止（无法开始）。
            # In observer mode Multi1 is reserved for the local observer;
            # AI houses therefore start at Multi2.  Keep the logical AI
            # indices below separate from the actual house numbers so the
            # alliance sections line up with HouseCountries/HouseColors.
            house_offset = 0
            ai_indices = list(ai_house_numbers)

            player_team = player.get('team', '')

            def _is_random(team_val):
                return not team_val or team_val in ('随机', '无')

            # normalize AI team values and find explicit (non-random) teams
            ai_team_vals = {}
            for i, ai in zip(ai_house_numbers, ai_list):
                try:
                    ai_team = ai.get('team', '')
                except Exception:
                    ai_team = ''
                ai_team_vals[i] = ai_team

            # 找出与玩家同队的AI索引（当玩家选择了明确小队）
            # 构建小队列表（每个小队为一组 house 索引）
            # 先将"随机"小队解析为具体标签，避免将不同小队的 AI 误归为同一阵营
            resolved_teams = {}  # {house_idx: team_label}

            team_label_order = ('A', 'B', 'C', 'D')

            # 收集所有已使用的明确小队标签，用于给“无”小队选择合理的默认阵营
            explicit_labels = set()
            if not is_spectator and not _is_random(player_team):
                explicit_labels.add(player_team)
            explicit_ai_labels = set()
            for i, t in ai_team_vals.items():
                if not _is_random(t):
                    explicit_labels.add(t)
                    explicit_ai_labels.add(t)

            # 玩家和所有 AI 都选择“无”时，固定玩家为 A、所有 AI 为 B。
            # 这样默认配置必然形成清晰的玩家阵营与 AI 阵营，不会随机同队。
            all_teams_none = all(ai_team_vals[i] == '无' for i in ai_indices)
            if all_teams_none and is_spectator:
                # With no human combatant, the default must be AI free-for-all;
                # grouping every AI together would produce no battle to watch.
                actual_player_team = None
                resolved_teams.update({i: f'AI-{i}' for i in ai_indices})
            elif all_teams_none:
                actual_player_team = 'A'
                resolved_teams.update({i: 'B' for i in ai_indices})
            else:
                if is_spectator:
                    actual_player_team = None
                elif not _is_random(player_team):
                    actual_player_team = player_team
                else:
                    # 未指定玩家小队时，优先分配未被 AI 明确占用的小队。
                    # 否则“玩家=无、AI=B”会错误同队。
                    preferred_labels = [
                        label for label in team_label_order
                        if label not in explicit_labels
                    ]
                    actual_player_team = preferred_labels[0] if preferred_labels else team_label_order[0]

                # 未设置小队的 AI 默认归入玩家的敌对小队。
                # 例如：玩家和一个 AI 选 A，其余 AI 选“无”时，其余 AI 应归到 B，
                # 而不是继续随机进 A，避免误判成“玩家与所有 AI 同队”。
                enemy_labels = [
                    label for label in team_label_order
                    if label in explicit_ai_labels and label != actual_player_team
                ]
                if enemy_labels:
                    default_ai_team = enemy_labels[0]
                else:
                    default_ai_team = next(
                        label for label in team_label_order
                        if label != actual_player_team
                    )

                for i in ai_indices:
                    t = ai_team_vals[i]
                    if _is_random(t):
                        resolved_teams[i] = (f'AI-{i}' if is_spectator else default_ai_team)
                    else:
                        resolved_teams[i] = t

            # 按解析后的小队标签分组，每个标签 = 一个独立联盟
            from collections import defaultdict
            team_groups = defaultdict(list)
            if not is_spectator:
                team_groups[actual_player_team].append(1)  # 玩家
            for i, label in resolved_teams.items():
                team_groups[label].append(i + house_offset)

            # 检查：所有 AI 与玩家同队 -> 阻止开始
            if (not is_spectator and ai_count > 0
                    and len(team_groups.get(actual_player_team, [])) - 1 == ai_count):
                try:
                    self._show_message_box(
                        QMessageBox.Warning, '提示框',
                        '玩家与所有AI都在同一小队，无法开始游戏。请调整小队设置。')
                except Exception:
                    print('玩家与所有AI都在同一小队，无法开始游戏。')
                return False

            # 转换为 teams 列表格式（每个子列表 = 一个独立联盟）
            teams = [group for group in team_groups.values() if group]

            # 建立 house -> 同队成员 列表（不包含自身）
            house_to_allies = {}
            for team in teams:
                for h in team:
                    house_to_allies[h] = [x - 1 for x in team if x != h]

            # 写入所有参与者（Multi1..MultiN）的 Alliances 节（仅当有盟友时写入）。
            # Multi1 是玩家；遗漏该节会导致玩家能攻击盟友，而盟友不会把玩家
            # 视为友军，联盟关系变成单向的。
            eng = ['One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten']
            for idx in sorted(house_to_allies):
                allies = house_to_allies.get(idx, [])
                if not allies:
                    continue
                lines.append(f'[Multi{idx}_Alliances]')
                for i in range(len(allies)):
                    lines.append(f'HouseAlly{eng[i]}={allies[i]}')
                lines.append('')

            # SpawnLocations: 地图出生点数量由地图容量决定，与当前参战人数无关。
            lines.append('[SpawnLocations] ; 国家在地图中的位置')
            position_values = [] if is_spectator else [player.get('position', '随机')]
            position_values.extend(ai.get('position', '随机') for ai in ai_list)
            spawn_locations = _resolve_spawn_locations(
                position_values,
                config.get(
                    'map_maxplayers',
                    getattr(self, '_current_maxplayers', len(position_values)),
                ),
            )
            for house, location in enumerate(spawn_locations, start=1):
                lines.append(f'Multi{house}={location}')
            lines.append('')

            # write file
            content = '\n'.join(lines)
            with open(out_path, 'w', encoding='utf-8', newline='') as f:
                f.write(content)
            save_spawn_cache('singleplayer', content)

            try:
                pass
                # QMessageBox.information(self, '已生成', f'已生成 {out_path}')
            except Exception:
                print(f'生成 spawn.ini: {out_path}')
            return True
        except Exception as e:
            logging.error(f'[SinglePlayerWindow] 生成 spawn.ini 失败: {e}')
            try:
                self._show_message_box(
                    QMessageBox.Warning, '提示框', f'生成 spawn.ini 失败: {e}')
            except Exception:
                print(f'生成 spawn.ini 失败: {e}')
            return False
