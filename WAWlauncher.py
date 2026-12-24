# -*- coding: utf-8 -*-
import time
# === 启动耗时统计：记录程序入口时间 ===
_launch_start_time = time.time()
_launch_perf_start = time.perf_counter()

import os
import sys
if __name__ == '__main__':
    from launcher_lib.core.helper_process import run_helper_mode
    _helper_exit_code = run_helper_mode()
    if _helper_exit_code is not None:
        raise SystemExit(_helper_exit_code)

# Keep the argument for the Windows UAC relaunch; set before core imports.
if "--diagnostic-no-code-patches" in sys.argv:
    os.environ["WAW_DIAGNOSTIC_NO_CODE_PATCHES"] = "1"
import subprocess
import datetime
import logging
import math
import re
import time
from dataclasses import dataclass


def _get_frozen_process_start_time(launch_start_time, process=None):
    """Return the earliest creation time for the current frozen launch."""
    if not getattr(sys, 'frozen', False):
        return None
    try:
        if process is None:
            import psutil
            process = psutil.Process()
        current_executable = os.path.normcase(os.path.realpath(sys.executable))
        parent = process.parent()
        if parent is not None:
            parent_executable = os.path.normcase(os.path.realpath(parent.exe()))
            if parent_executable == current_executable:
                process = parent
        started_at = float(process.create_time())
        if started_at <= 0 or started_at > launch_start_time:
            return None
        return started_at
    except Exception:
        return None


# For one-file builds the same-executable parent includes extraction time. For
# onedir builds the current process creation time is the post-UAC launch start.
_frozen_process_start_time = _get_frozen_process_start_time(_launch_start_time)

from launcher_lib.core.session_log import configure_session_logging
_session_log_path = configure_session_logging()

if os.environ.get("WAW_DIAGNOSTIC_NO_CODE_PATCHES") == "1":
    logging.warning("[诊断模式] 已禁用启动器的击杀、计分及分数随机化代码补丁；用于联机对照测试")

import traceback
import threading
try:
    from ctypes import windll
except ImportError:  # Windows-only API; keep UI/test imports portable.
    windll = None
from launcher_lib.ui.dialog import (
    set_context_dialog,
)
if windll is not None:
    from launcher_lib.core.threads import set_context_threads
else:
    def set_context_threads(window_obj=None, scale_factor=None):
        """No-op context hook for portable UI and offscreen test imports."""
        return None

from launcher_lib.core.config import (
    PathConfig,
    LAUNCHER_BASE_WIDTH,
    LAUNCHER_BASE_HEIGHT,
    SIDEBAR_BUTTON_BASE_HEIGHT,
    UI_FONT_BASE_POINT_SIZE,
    GLOBAL_MUSIC_BAR_FRAME_BASE_HEIGHT,
    MUSIC_PLAYER_FRAME_BASE_HEIGHT,
    MUSIC_MARQUEE_VIEWPORT_BASE_HEIGHT,
    MUSIC_ICON_BASE_HEIGHT,
    MUSIC_BUTTON_BASE_SIZE,
    BASE_TODAY_FLAG_W,
    BASE_TODAY_FLAG_H,
    GAME_HELP_TAB_BASE_WIDTH,
    GAME_HELP_TAB_BASE_HEIGHT,
)
from launcher_lib.core.user_config import UserConfig
from launcher_lib.core.helpers import (
    set_context,
    error_msg,
    subrun,
    is_admin,
)
from launcher_lib.core.logger import (
    set_logging_level,
    get_logging_level,
    log_info,
    log_error,
    log_warning,
)
# 留言板（Supabase 后端）已移除；本地化构建不再导入 BulletinMixin。
# Mixin 模块导入
from launcher_lib.ui.kanbanniang_mixin import KanbanniangMixin
from launcher_lib.ui.country_mixin import CountryMixin
from launcher_lib.ui.style_mixin import StyleMixin
from launcher_lib.core.version_mixin import VersionMixin
from launcher_lib.core.map_editor import MAP_EDITOR_ENABLED

HOLOGLOBE_ENABLED = False
from launcher_lib.core.game_mixin import GameMixin
from launcher_lib.core.game_update_mixin import GameUpdateMixin
from launcher_lib.core.music_mixin import MusicMixin
from launcher_lib.core.init_mixin import InitMixin


if hasattr(sys, 'frozen'):
    os.environ['PATH'] = sys._MEIPASS + ";" + os.environ['PATH']

from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QApplication, QMainWindow, QMessageBox, QWidget,
                             QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
                             QStackedWidget, QDialog, QProgressBar, QMenu,
                             QFileDialog, QInputDialog)
try:
    from PyQt5.QtWebEngineWidgets import QWebEngineView
except ImportError:  # Optional dependency; UI scaling tests do not need WebEngine.
    QWebEngineView = None
_translate = QtCore.QCoreApplication.translate

DEBUG = False

from launcher_lib.styles.style import SCALE_FACTOR
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale, scaled_size
from launcher_lib.ui.page_contract import PageHostDispatcher
from launcher_lib.core.performance_diagnostics import slow_stage
from launcher_lib.ui.home_profile_card import HomeProfileCard


logging.info('[UI字体诊断] SCALE_FACTOR=%s, UI_FONT_BASE_POINT_SIZE=%s',
             SCALE_FACTOR, UI_FONT_BASE_POINT_SIZE)
WIKI_EXTERNAL_URL = 'https://wawwiki.pages.dev/'


def logical_size_for_physical_size(physical_size, device_pixel_ratio):
    """Convert one non-DPI physical design dimension to Qt logical pixels."""
    try:
        ratio = max(1.0, float(device_pixel_ratio))
    except (TypeError, ValueError):
        ratio = 1.0
    return max(1, int(round(float(physical_size) / ratio)))


def sidebar_button_font_size_for_scale(screen_scale_percent):
    """Keep the sidebar font at the apparent size of 18pt at 150% scaling."""
    try:
        scale_percent = float(screen_scale_percent)
    except (TypeError, ValueError):
        scale_percent = 150.0

    if not math.isfinite(scale_percent) or scale_percent <= 0:
        scale_percent = 150.0

    # 18pt at 150% occupies 36 physical pixels: 18 * 96 * 1.5 / 72.
    # Scale the requested point size inversely to preserve that physical size.
    return 18.0 * 150.0 / scale_percent


def sidebar_button_font_pixel_size_for_dpr(device_pixel_ratio,
                                           physical_pixel_height=36):
    """Return a logical pixel font size for a fixed physical glyph target."""
    try:
        ratio = max(1.0, float(device_pixel_ratio))
    except (TypeError, ValueError):
        ratio = 1.0
    return max(1, int(round(float(physical_pixel_height) / ratio)))


def sidebar_visual_sizes(logical_screen_height, logical_dpi):
    """Preserve screen-height proportions from 1600px at 150% (Qt DPR 1.5).

    Baseline dimensions are 50 logical pixels and 18 points at 96 logical DPI.
    Screen logical height already includes the current device pixel ratio.
    """
    height = float(logical_screen_height)
    dpi = float(logical_dpi)
    if not math.isfinite(height) or height <= 0:
        height = 1600 / 1.5
    if not math.isfinite(dpi) or dpi <= 0:
        dpi = 96
    scale_factor = height / (1600 / 1.5)
    # Point sizes are interpreted using the widget's logical DPI.  Compensate
    # for non-96-DPI screens so the rendered font keeps the same physical
    # screen-height proportion as the 18pt/96-DPI baseline.
    point_size = 18 * scale_factor * 96 / dpi
    return max(1, round(SIDEBAR_BUTTON_BASE_HEIGHT * scale_factor)), point_size


@dataclass(frozen=True)
class _ScreenHeightFontSpec:
    """One widget whose font follows the shared screen-height factor."""

    widget: object
    base_point_size: float
    box_height_base: object = None


@dataclass
class _ScreenHeightVisualScaleResult:
    """Results shared by the screen-height adapter and its logger."""

    music_widgets: dict
    today_flags: list
    today_text_browsers: list
    game_help_widgets: dict
    additional_page_widgets: dict
    font_states: list
    home_button: object


class _SharedBackgroundTopBar(QWidget):
    """Draw an embedded page's background continuously behind its top bar."""

    def __init__(self, background_source, parent=None):
        super().__init__(parent)
        self._background_source = background_source

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        canvas_size = self.parentWidget().size() if self.parentWidget() else self.size()
        self._background_source.paint_shared_background(
            painter, top_offset=self.y(), canvas_size=canvas_size)
        painter.end()


class _SharedBackgroundContainer(QWidget):
    """Paint a shared background behind an embedded page and its navigation bar."""

    def __init__(self, background_source, parent=None):
        super().__init__(parent)
        self._background_source = background_source
        self.setAutoFillBackground(False)

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        self._background_source.paint_shared_background(painter, canvas_size=self.size())
        painter.end()


class Window(InitMixin, KanbanniangMixin, CountryMixin, StyleMixin,
             GameUpdateMixin, VersionMixin, GameMixin, MusicMixin, QMainWindow):
    # WIKI 同步后台任务完成信号：(action, success, message)
    # action: 'pull' 同步最新 / 'push' 发布更改

    def __init__(self, paths=None, parent=None, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        # === 模块耗时统计 ===
        self._timings = {}
        self._timings['0_imports'] = _module_import_duration
        self._timings['0c_application_setup'] = max(
            0.0, time.perf_counter() - _launch_perf_start - _module_import_duration)
        self._tick = time.perf_counter()  # 记录 init 开始时间
        # ====================
        log_info('[WAWlauncher_1.32.py] Window.__init__: 启动器主窗口初始化开始', force=True)

        # ---- 加载路径配置 ----
        self.paths = paths or PathConfig()
        # showEvent can start deferred MIX loading before version initialization;
        # provide the executable directory before that early callback runs.
        self.realpath = os.path.dirname(os.path.abspath(sys.argv[0]))
        log_info('[WAWlauncher_1.32.py] Window.__init__: 路径配置加载完成', force=True)

        # ---- 初始化用户配置 ----
        self.user_config = UserConfig(self.paths)
        self.user_config.load()
        # show() is called before the synchronous version check; initialize
        # deferred media state before showEvent can fire.
        self.music_state = self.user_config.get('music_state', 1)
        self._music_autoplay_ready = False
        self._homepage_playback_pending = False

        # ---- 初始化 WIKI 同步管理器（编辑者上传用 Gitee API，其他用户下载用 dulwich git）----
        
        # ---- 设置日志详细程度 ----
        logging_level = self.user_config.get('logging_level', 'simple')
        set_logging_level(logging_level)
        log_info(f'[WAWlauncher_1.32.py] Window.__init__: 日志级别设置为 {logging_level}', force=True)

        # ---- 无边框窗口 + 自定义标题栏 ----
        log_info('[WAWlauncher_1.32.py] Window.__init__: 开始设置无边框窗口')
        self._setup_frameless_window()
        log_info('[WAWlauncher_1.32.py] Window.__init__: 无边框窗口设置完成')
        self._timings['0a_config_and_frameless'] = time.perf_counter() - self._tick; self._tick = time.perf_counter()

        # ---- 注入上下文：将 self 传递给各模块 ----
        log_info('[WAWlauncher_1.32.py] Window.__init__: 开始注入上下文到各模块')
        set_context_threads(window_obj=self)
        set_context(window_obj=self)
        set_context_dialog(window_obj=self)
        from launcher_lib.ui.subwindows import set_context_subwindows
        set_context_subwindows(window_obj=self)
        log_info('[WAWlauncher_1.32.py] Window.__init__: 上下文注入完成')
        self._timings['0b_context_injection'] = time.perf_counter() - self._tick; self._tick = time.perf_counter()

        # ============================================================
        # 按功能模块依次初始化（顺序不可随意调整，存在变量依赖关系）
        # ============================================================

        # 第1步：首屏不读取 MIX。MIX 数据在窗口显示后后台预加载，
        # 用户点击单人游戏/看板娘等功能时由 _ensure_mix_data_ready() 兜底。
        self._init_mix_placeholders()
        self._timings['1_mix_data'] = 0

        # 第2步：初始化各类文件路径、国家/地图映射表
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤2] 开始初始化路径和映射表', force=True)
        self._init_paths_and_mappings()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤2] 路径和映射表初始化完成', force=True)
        self._timings['2_paths_and_mappings'] = time.perf_counter() - self._tick; self._tick = time.perf_counter()

        # 第3步：获取屏幕分辨率和 DPI 缩放信息
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤3] 开始获取屏幕分辨率和DPI')
        self._init_screen_and_dpi()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤3] 屏幕分辨率和DPI获取完成')
        self._timings['3_screen_and_dpi'] = time.perf_counter() - self._tick; self._tick = time.perf_counter()

        # 第4步：读取基础配置（base_lst），初始化 tap 提示信息
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤4] 开始读取基础配置')
        self._init_base_config()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤4] 基础配置读取完成')
        self._timings['4_base_config'] = time.perf_counter() - self._tick; self._tick = time.perf_counter()

        # 第5步：创建 UI 组件（主界面、更新窗口、分辨率设置窗口等）
        #   依赖：rulesmd_value, csf_value, artmd_value, map_value（来自第1步）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤5] 开始创建UI组件', force=True)
        ui_started_at = time.perf_counter()
        self._init_ui_components()
        self._setup_home_profile_header()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤5] UI组件创建完成', force=True)
        self._timings['5_ui_components'] = time.perf_counter() - ui_started_at
        self._tick = time.perf_counter()

        # 第5.1步：留言板（Supabase 后端）已整体移除，不再创建占位页。
        self._timings['5.1_bulletin'] = 0

        # 第5.2步：WAW 总体数据窗口改为懒加载，首次点击时才创建
        self._waw_global_data_window = None
        self._singleplayer_window = None  # 单人游戏窗口懒加载
        self._multiplayer_window = None   # 多人游戏窗口懒加载
        self.n2n_ip = None                # 连接n2n后存储完整虚拟IP（如 10.128.22.65），由 edge 日志解析，初始为None
        self.global_battle_data = []  # 初始为空，InitThread 运行后填充

        # 初始化无边框窗口设置
        frameless_enabled = self.user_config.get('enable_frameless_window', 1)
        self.ui.checkBox_3.setChecked(frameless_enabled == 1)
        # 连接无边框窗口复选框事件
        self. ui.checkBox_3.stateChanged.connect(self._on_frameless_window_changed)

        # 第5.5步：安装自定义标题栏（必须在 setupUi 之后）
        assembly_tick = time.perf_counter()
        if self.user_config.get('enable_frameless_window', 1):
            self._install_title_bar()
        assembly_tick = self._record_startup_detail('5.5a_title_install', assembly_tick)
        self._apply_fixed_screen_size()
        assembly_tick = self._record_startup_detail('5.5b_initial_geometry', assembly_tick)

        # ---- 创建 QStackedWidget 用于主菜单与嵌入式子页面的切换 ----
        # Page 0: 原有主菜单内容（tabWidget + 侧边栏）
        # Page 1: 单人游戏嵌入容器（click 单人按钮时切换至此）
        # Page 2: 个人中心嵌入容器
        # Page 3: WAW数据库嵌入容器
        # Page 4: WAW总体数据嵌入容器
        # The menu was attached before setupUi populated its widget tree.
        self._singleplayer_embed_page =  QWidget()
        self._singleplayer_embed_layout = QVBoxLayout(self._singleplayer_embed_page)
        self._singleplayer_embed_layout.setContentsMargins(0, 0, 0, 0)
        self._singleplayer_embed_layout.setSpacing(0)
        self._main_stack.addWidget(self._singleplayer_embed_page)  # index 1
        # 个人中心嵌入页
        self._personal_center_embed_page = QWidget()
        self._personal_center_embed_layout = QVBoxLayout(self._personal_center_embed_page)
        self._personal_center_embed_layout.setContentsMargins(0, 0, 0, 0)
        self._personal_center_embed_layout.setSpacing(0)
        self._main_stack.addWidget(self._personal_center_embed_page)  # index 2
        # 预留占位页（原“成就奖励”页已删除；保留该槽位以维持 _main_stack 后续索引稳定）
        self._achievement_embed_page = QWidget()
        self._achievement_embed_layout = QVBoxLayout(self._achievement_embed_page)
        self._achievement_embed_layout.setContentsMargins(0, 0, 0, 0)
        self._achievement_embed_layout.setSpacing(0)
        self._main_stack.addWidget(self._achievement_embed_page)  # index 3
        # WAW数据库嵌入页
        self._waw_db_embed_page = QWidget()
        self._waw_db_embed_layout = QVBoxLayout(self._waw_db_embed_page)
        self._waw_db_embed_layout.setContentsMargins(0, 0, 0, 0)
        self._waw_db_embed_layout.setSpacing(0)
        self._main_stack.addWidget(self._waw_db_embed_page)  # index 4
        # WAW WIKI嵌入页（内嵌网页）
        self._waw_wiki_embed_page = QWidget()
        self._waw_wiki_embed_layout = QVBoxLayout(self._waw_wiki_embed_page)
        self._waw_wiki_embed_layout.setContentsMargins(0, 0, 0, 0)
        self._waw_wiki_embed_layout.setSpacing(0)
        self._main_stack.addWidget(self._waw_wiki_embed_page)  # index 5
        # WAW总体数据嵌入页
        self._waw_global_embed_page = QWidget()
        self._waw_global_embed_layout = QVBoxLayout(self._waw_global_embed_page)
        self._waw_global_embed_layout.setContentsMargins(0, 0, 0, 0)
        self._waw_global_embed_layout.setSpacing(0)
        self._main_stack.addWidget(self._waw_global_embed_page)  # index 6
        # 风格选择嵌入页
        self._style_select_embed_page = QWidget()
        self._style_select_embed_layout = QVBoxLayout(self._style_select_embed_page)
        self._style_select_embed_layout.setContentsMargins(0, 0, 0, 0)
        self._style_select_embed_layout.setSpacing(0)
        self._main_stack.addWidget(self._style_select_embed_page)  # index 7
        # 多人联机大厅嵌入页
        self._multiplayer_embed_page = QWidget()
        self._multiplayer_embed_layout = QVBoxLayout(self._multiplayer_embed_page)
        self._multiplayer_embed_layout.setContentsMargins(0, 0, 0, 0)
        self._multiplayer_embed_layout.setSpacing(0)
        self._main_stack.addWidget(self._multiplayer_embed_page)  # index 8
        # 看板娘风格选择嵌入页
        self._kbn_style_embed_page = QWidget()
        self._kbn_style_embed_layout = QVBoxLayout(self._kbn_style_embed_page)
        self._kbn_style_embed_layout.setContentsMargins(0, 0, 0, 0)
        self._kbn_style_embed_layout.setSpacing(0)
        self._main_stack.addWidget(self._kbn_style_embed_page)  # index 9
        # WAW详细介绍嵌入页（内嵌网页）
        self._waw_intro_embed_page = QWidget()
        self._waw_intro_embed_layout = QVBoxLayout(self._waw_intro_embed_page)
        self._waw_intro_embed_layout.setContentsMargins(0, 0, 0, 0)
        self._waw_intro_embed_layout.setSpacing(0)
        self._main_stack.addWidget(self._waw_intro_embed_page)
        self._main_stack.setCurrentIndex(0)  # 默认显示主菜单
        assembly_tick = self._record_startup_detail('5.5c_stack_assembly', assembly_tick)

        # ---- 重构左侧 frame 布局：tabWidget 上方 + 全局播放器条下方 ----
        # frame（左侧主内容区）原布局：horizontalLayout_34 → tabWidget
        # 改为：horizontalLayout_34 → 容器widget（VBox：tabWidget + 播放器条）
        _left_container = QWidget()
        _left_vbox = QVBoxLayout(_left_container)
        _left_vbox.setContentsMargins(0, 0, 0, 0)
        _left_vbox.setSpacing(0)
        # 从原布局中取出 tabWidget，放入新容器
        self.ui.horizontalLayout_34.removeWidget(self.ui.tabWidget)
        _left_vbox.addWidget(self.ui.tabWidget, stretch=1)
        # 创建全局播放器条占位 frame（高度固定 58px，给放大的控件留出空间）
        self._global_music_bar_frame = QWidget(_left_container)
        self._global_music_bar_frame.setFixedHeight(40)
        self._global_music_bar_frame.setObjectName('globalMusicBarFrame')
        _bar_layout = QVBoxLayout(self._global_music_bar_frame)
        # 外框左右各留 5px，宽度只比播放器区域略窄。
        _bar_layout.setContentsMargins(12, 0, 12, 0)
        _bar_layout.setSpacing(0)
        _left_vbox.addWidget(self._global_music_bar_frame, stretch=0)
        # 把容器放回原布局
        self.ui.horizontalLayout_34.addWidget(_left_container)
        assembly_tick = self._record_startup_detail('5.5d_player_layout', assembly_tick)

        self._embedded_singleplayer = False   # 当前是否处于嵌入式单人模式
        self._embedded_multiplayer = False    # 当前是否处于嵌入式多人模式
        self._commander_mode = False          # 当前是否处于指挥中心模式

        # ---- 动态添加"指挥中心"按钮到侧边栏（检查更新之后、赞助作者之前）----
        # 留言板已迁移至指挥中心子页面，主侧边栏按钮隐藏
        self.ui.pushButton_63.hide()
        self._commander_btn = QPushButton('指挥中心')
        self._commander_btn.setMinimumSize(0, 50)
        self._commander_btn.setObjectName('pushButton_commander')
        self._commander_btn.clicked.connect(self._enter_commander_center)
        # 主菜单按钮间的实际间距由 InitMixin 统一调整为固定 20 px。
        # 所有新增 spacer 最终都会被改为 Fixed/Minimum (20,20)，因此
        # 检查更新和指挥中心之间插入与原有按钮相同的 Expanding spacer。
        from PyQt5.QtWidgets import QSpacerItem, QSizePolicy
        _sp = lambda: QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)

        # 1) 指挥中心入口按钮：插入到检查更新和赞助作者之间
        idx_update = self.ui.verticalLayout.indexOf(self.ui.pushButton_12)
        self.ui.verticalLayout.insertItem(idx_update + 1, _sp())
        self.ui.verticalLayout.insertWidget(idx_update + 2, self._commander_btn)

        # 功能按钮复用主界面的按钮槽位。
        _sub_map = [
            ('pushButton_4',  'personal',    '个人战绩',  self._embed_personal_center),
            ('pushButton',    'database',    'WAW数据库', self._embed_waw_database),
            ('pushButton_5',  'wiki',        'WAW WIKI', self._embed_waw_wiki),
            ('pushButton_6',  'intro',       'WAW详细介绍', self._embed_waw_intro),
        ]
        if HOLOGLOBE_ENABLED:
            _sub_map.insert(1, ('pushButton_3', 'hologlobe', '全球全息投影', self._embed_hologlobe))
        if MAP_EDITOR_ENABLED:
            _sub_map.append(('pushButton_12', 'map_editor', '地图编辑器', self._embed_map_editor))
        self._commander_sub_btns = {}
        for main_name, btn_id, text, slot in _sub_map:
            btn = QPushButton(text)
            btn.setMinimumSize(0, 50)
            btn.setObjectName(f'pushButton_commander_{btn_id}')
            btn.clicked.connect(slot)
            btn.hide()
            main_idx = self.ui.verticalLayout.indexOf(getattr(self.ui, main_name))
            self.ui.verticalLayout.insertWidget(main_idx + 1, btn)
            self._commander_sub_btns[btn_id] = btn
        # 3) 返回主页按钮：对齐单人游戏按钮
        self._commander_return_btn = QPushButton('返回主页')
        self._commander_return_btn.setMinimumSize(0, 50)
        self._commander_return_btn.setObjectName('commander_return')
        self._commander_return_btn.clicked.connect(self._exit_commander_center)
        self._commander_return_btn.hide()
        idx_sp = self.ui.verticalLayout.indexOf(self.ui.pushButton_singleplayer)
        self.ui.verticalLayout.insertWidget(idx_sp + 1, self._commander_return_btn)
        self._commander_sidebar_layout = self.ui.verticalLayout
        self._commander_sidebar_spacing = self.ui.verticalLayout.spacing()
        self._commander_spacer_items = []
        self._commander_bottom_stretch = None
        for index in range(self.ui.verticalLayout.count()):
            item = self.ui.verticalLayout.itemAt(index)
            if item.spacerItem() is None:
                continue
            self._commander_spacer_items.append((index, item))
        assembly_tick = self._record_startup_detail('5.5e_navigation', assembly_tick)

        # 所有指挥官按钮的样式统一由 _sync_commander_button_styles() 管理，
        # 它会在 style_change() 和 _enter_commander_center() 中被调用
        self._sync_commander_button_styles()
        self._record_startup_detail('5.5f_navigation_style', assembly_tick)

        self._timings['5.5_title_bar'] = time.perf_counter() - self._tick; self._tick = time.perf_counter()

        # 第6步：看板娘依赖 MIX，随 MIX 完成后再初始化，不阻塞首屏。
        self._kanbanniang_initialized = False
        self._timings['6_kanbanniang'] = 0

        # 第7步：初始化联机服务器配置和控制选项
        #   依赖：ui（来自第5步）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤7] 开始初始化联机服务器配置')
        self._init_server_and_controls()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤7] 联机服务器配置完成')
        self._timings['7_server_controls'] = time.perf_counter() - self._tick; self._tick = time.perf_counter()

        # 第8步：绑定 UI 事件信号与槽函数
        #   依赖：ui, update_window, resolusion_setting_window（来自第5步）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤8] 开始绑定UI事件')
        self._init_event_bindings()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤8] UI事件绑定完成')
        self._timings['8_event_bindings'] = time.perf_counter() - self._tick; self._tick = time.perf_counter()

        # Apply the saved theme before the first paint. The full style setup
        # later remains responsible for controls and media-specific styling.
        self.ui_state = self.user_config.get('ui_state', 0)
        self.page_path = None
        # Prevent the pre-media style pass from trying to start playback.
        self._homepage_playback_pending = True
        from PyQt5 import QtMultimedia
        from PyQt5.QtGui import QPixmap
        self.sound_player = QtMultimedia.QMediaPlayer(self)
        self.style_change()
        self.apply_window_theme()
        # Keep a static image in the media area until playback starts.
        first_frame = os.path.join(self.realpath, 'image', 'round.png')
        if os.path.isfile(first_frame):
            self.ui.label.setScaledContents(True)
            self.ui.label.setPixmap(QPixmap(first_frame))
            self.ui.label.show()
        # 第9步：检测游戏版本、设置分辨率、判断是否首次运行
        #   依赖：inifile_path（来自第2步）, ui（来自第5步）,
        #         width/height（来自第3步）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤9] 开始检测游戏版本和分辨率')
        self._init_version_and_resolution()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤9] 游戏版本和分辨率检测完成')
        self._timings['9_version_resolution'] = time.perf_counter() - self._tick; self._tick = time.perf_counter()

        # 第10步：加载 UI 主题样式和音效设置
        #   依赖：ui（来自第5步）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤10] 开始加载UI主题和音效')
        self._init_style_and_sound()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤10] UI主题和音效加载完成')
        self._timings['10_style_and_sound'] = time.perf_counter() - self._tick; self._tick = time.perf_counter()

        # 第10.5步：应用窗口风格主题
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤10.5] 开始应用窗口风格主题')
        self.apply_window_theme()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤10.5] 窗口风格主题应用完成')
        self._timings['10.5_window_theme'] = time.perf_counter() - self._tick; self._tick = time.perf_counter()

        # 第11步：初始化媒体播放器和首页内容（今日推荐国家等）
        #   依赖：width/height（来自第3步）, first_run（来自第9步）,
        #         init_today_country（CountryMixin）, style_change（StyleMixin）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤11] 开始初始化媒体播放器和首页')
        self._init_media_and_homepage()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤11] 媒体播放器和首页初始化完成')
        self._timings['11_media_and_homepage'] = time.perf_counter() - self._tick; self._tick = time.perf_counter()

        # 第12步：构建单位数据字典，启动后台线程（联机检测、游戏检测等）
        #   依赖：rulesmd_value, csf_value（来自第1步）, ui（来自第5步）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤12] 开始构建数据字典和启动后台线程', force=True)
        self._init_data_and_threads()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤12] 数据字典和后台线程启动完成', force=True)
        self._timings['12_data_and_threads'] = time.perf_counter() - self._tick; self._tick = time.perf_counter()
        
        self._timings['total_init'] = time.perf_counter() - _launch_perf_start
        log_info('[WAWlauncher_1.32.py] Window.__init__: 启动器主窗口初始化完成！', force=True)

    def showEvent(self, event):
        super().showEvent(event)
        if not getattr(self, '_sidebar_screen_connected', False):
            self.windowHandle().screenChanged.connect(self._sidebar_screen_changed)
            self._sidebar_screen_connected = True

    def paintEvent(self, event):
        super().paintEvent(event)
        if not getattr(self, '_first_paint_recorded', False):
            self._first_paint_recorded = True
            elapsed = time.perf_counter() - _launch_perf_start
            self._timings['total_to_first_paint'] = elapsed
            log_info(f'[StartupTiming] Python入口到首次主窗口paint事件完成={elapsed:.4f}s', force=True)
            # Allow the complete widget tree to paint before starting preloads.
            QtCore.QTimer.singleShot(100, self._start_post_paint_tasks)

    def _start_post_paint_tasks(self):
        if not self.isVisible() or getattr(self, '_post_show_started', False):
            return
        self._post_show_started = True
        self._sidebar_screen_changed(self.screen(), refresh=False)
        self._initialize_first_show_geometry()
        self._schedule_startup_playback()
        self._start_deferred_mix_loading()

    def _apply_deferred_qr_image(self, label):
        image_path = label.property('deferredQrImage')
        if image_path:
            if os.path.isfile(image_path):
                label.setStyleSheet(f'image: url({image_path});')

    def _setup_home_profile_header(self):
        """Install the overlapping profile card over the home artwork."""
        frame = getattr(self.ui, 'frame_5', None)
        if frame is None or getattr(self, '_home_profile_card', None) is not None:
            return
        # Replace the artwork widget itself, not an overlay above its image.
        card = HomeProfileCard(frame.parentWidget())
        card.setObjectName(frame.objectName())
        card.setSizePolicy(frame.sizePolicy())
        card.setStyleSheet(frame.styleSheet())
        self.ui.horizontalLayout.removeWidget(self.ui.pushButton_50)
        self.ui.pushButton_50.setParent(card)
        card.home_button = self.ui.pushButton_50
        self.ui.pushButton_50.show()
        slot = QWidget(frame.parentWidget())
        slot.setSizePolicy(frame.sizePolicy())
        slot.setObjectName('home_profile_layout_slot')
        self.ui.verticalLayout_6.replaceWidget(frame, slot)
        card.attach_layout_slot(slot)
        self._home_profile_slot = slot
        frame.hide()
        frame.setObjectName('retired_home_artwork')
        frame.setStyleSheet('')
        # Theme switching already targets ui.frame_5; route it to the card.
        self.ui.frame_5 = card
        card.show()
        card.profile_menu_requested.connect(self._show_home_profile_menu)
        self._home_profile_card = card
        self._home_profile_avatar = card
        self._home_profile_name = card
        self._refresh_home_profile_header()

    def _refresh_home_profile_header(self):
        self.get_player_id()
        singleplayer = getattr(self, '_singleplayer_window', None)
        if singleplayer is not None:
            singleplayer.update_player_name(self.player_id)
        multiplayer = getattr(self, '_multiplayer_window', None)
        if multiplayer is not None:
            multiplayer.sync_local_profile()
        card = getattr(self, '_home_profile_card', None)
        if card is None:
            return
        import base64
        image = QtGui.QPixmap()
        encoded = self.user_config.get('avatar_jpeg', '') or ''
        if encoded:
            try:
                image = QtGui.QPixmap.fromImage(QtGui.QImage.fromData(base64.b64decode(encoded)))
            except Exception:
                image = QtGui.QPixmap()
        if image.isNull():
            image = QtGui.QPixmap(os.path.join(self.realpath, 'logo_trans.png'))
        side = max(128, round(card.height() * .54))
        dpr = max(1.0, card.devicePixelRatioF())
        render_side = max(128, round(side * dpr))
        image = image.scaled(render_side, render_side, Qt.KeepAspectRatioByExpanding,
                             Qt.SmoothTransformation)
        if image.width() != side or image.height() != side:
            image = image.copy((image.width() - render_side) // 2,
                               (image.height() - render_side) // 2,
                               render_side, render_side)
        image.setDevicePixelRatio(dpr)
        display_name = self.user_config.get('display_name', '') or '未设置昵称'
        card.set_profile(display_name, image)

    def _show_home_profile_menu(self, _pos):
        menu = QMenu(self)
        change_avatar = menu.addAction('更换头像')
        change_name = menu.addAction('修改昵称')
        action = menu.exec_(QtGui.QCursor.pos())
        if action == change_avatar:
            path, _ = QFileDialog.getOpenFileName(self, '选择头像图片', '',
                                                  '图片文件 (*.png *.jpg *.jpeg *.bmp *.webp)')
            if path:
                from launcher_lib.ui.playerinfo_system import _AvatarCropDialog
                dlg = _AvatarCropDialog(path, self)
                if dlg.exec_() == QDialog.Accepted and dlg.result_pixmap is not None:
                    buffer = QtCore.QBuffer()
                    buffer.open(QtCore.QIODevice.WriteOnly)
                    dlg.result_pixmap.save(buffer, 'PNG')
                    import base64
                    self.user_config.set('avatar_jpeg', base64.b64encode(bytes(buffer.data())).decode('ascii'))
                    self.user_config.set('avatar_path', '')
                    self.user_config.save_if_dirty()
                    self._refresh_home_profile_header()
        elif action == change_name:
            current = self.user_config.get('display_name', '') or ''
            value, ok = QInputDialog.getText(self, '修改昵称', '新昵称：', text=current)
            if ok and value.strip():
                value = value.strip()
                from launcher_lib.core.moderation import nickname_error
                error = nickname_error(value)
                if error:
                    QMessageBox.warning(self, '无法修改昵称', error)
                    return
                self.user_config.set('display_name', value)
                self.user_config.save_if_dirty()
                self._refresh_home_profile_header()

    def _initialize_first_show_geometry(self):
        """Run the complete resize pipeline once after the first real show."""
        if self.width() <= 0 or self.height() <= 0:
            return
        size = self.size()
        self.resizeEvent(QtGui.QResizeEvent(size, size))

    def _apply_fixed_screen_size(self):
        """按设计宽高比初始化窗口，使其面积约占可用区域的二分之一。

        在 Qt 的逻辑像素空间计算窗口尺寸。启用 High DPI 后，Qt 已经负责
        逻辑像素到物理像素的换算，业务代码不能再次应用 devicePixelRatio。
        """
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()

        aspect_ratio = LAUNCHER_BASE_WIDTH / LAUNCHER_BASE_HEIGHT
        target_area = available.width() * available.height() / 2
        width = max(1, int((target_area * aspect_ratio) ** 0.5))
        height = max(1, int(width / aspect_ratio))

        # 极端纵横比屏幕上优先保证窗口完全位于可用区域内。
        if width > available.width() or height > available.height():
            fit_scale = min(available.width() / width, available.height() / height)
            width = max(1, int(width * fit_scale))
            height = max(1, int(height * fit_scale))

        self.setMinimumSize(width, height)
        self.resize(width, height)
        self.move(
            available.x() + (available.width() - width) // 2,
            available.y() + (available.height() - height) // 2,
        )
        log_info(
            f'[WAWlauncher_1.32.py] 主窗口已按{LAUNCHER_BASE_WIDTH}:{LAUNCHER_BASE_HEIGHT}初始化，'
            f'面积约为可用区域的1/2：逻辑={width}x{height}，'
            f'可用区域逻辑={available.width()}x{available.height()}'
        )

    # ============================================================
    # 启动耗时统计
    # ============================================================

    def _record_startup_detail(self, key, started_at):
        ended_at = time.perf_counter()
        self._timings[key] = ended_at - started_at
        return ended_at

    def print_timing_stats(self):
        """打印启动耗时统计到日志和控制台"""
        import time as _time
        lines = []
        lines.append('=' * 60)
        lines.append('  启动耗时统计 (到界面显示)')
        lines.append('=' * 60)
        lines.append(f'  {"模块":<35} {"耗时":>10}')
        lines.append('-' * 60)
        total = 0.0
        order = [
            ('0_imports', '0. 导入模块'),
            ('0a_config_and_frameless', '0a. 配置加载+无边框窗口'),
            ('0b_context_injection', '0b. 上下文注入'),
            ('0c_application_setup', '0c. Qt应用与入口准备'),
            ('1_mix_data', '1. mix 数据文件读取'),
            ('2_paths_and_mappings', '2. 路径和映射表初始化'),
            ('3_screen_and_dpi', '3. 屏幕分辨率和DPI'),
            ('4_base_config', '4. 基础配置读取'),
            ('5_ui_components', '5. UI 组件创建'),
            ('5a_demo128_import', '   5a. demo128 导入'),
            ('5b_ui_instance', '   5b. Ui_MainWindow 实例化'),
            ('5c_setup_ui', '   5c. setupUi'),
            ('5c0_create_splitter_panes', '      5c0. 提前创建左右面板'),
            ('5c1_shell_and_home', '      5c1. 框架和首页'),
            ('5c2_help_placeholder', '      5c2. 帮助占位页'),
            ('5c3_today_page', '      5c3. 今日推荐页'),
            ('5c4_multiplayer_page', '      5c4. 多人联机页'),
            ('5c4a_server_selector', '         5c4a. 服务器选择控件'),
            ('5c4b_server_actions', '         5c4b. 服务器操作控件'),
            ('5c4c_player_list', '         5c4c. 在线玩家列表'),
            ('5c4d_help_text', '         5c4d. 联机说明控件'),
            ('5c4e_qr_section', '         5c4e. 二维码区域'),
            ('5c4f_scroll_finalize', '         5c4f. 滚动区布局收尾'),
            ('5c4f1_set_scroll_widget', '            5c4f1. 挂载滚动内容'),
            ('5c4f2_add_scroll_area', '            5c4f2. 加入页面布局'),
            ('5c4f3_add_tab', '            5c4f3. 加入主标签页'),
            ('5c5_sponsor_page', '      5c5. 赞助页面'),
            ('5c6_settings_page', '      5c6. 运行设置页'),
            ('5c6a_settings_controls', '         5c6a. 运行设置控件'),
            ('5c6b_settings_finalize', '         5c6b. 滚动区布局收尾'),
            ('5c6b1_set_scroll_widget', '            5c6b1. 挂载滚动内容'),
            ('5c6b2_add_scroll_area', '            5c6b2. 加入页面布局'),
            ('5c6b3_add_tab', '            5c6b3. 加入主标签页'),
            ('5c7_navigation_and_finalize', '      5c7. 右侧导航和收尾'),
            ('5c7a_attach_tab_widget', '         5c7a. 挂载主标签页'),
            ('5c7b_sidebar_header', '         5c7b. 侧栏外框和顶部'),
            ('5c7b1_frame2_properties', '            5c7b1. frame_2 属性'),
            ('5c7b1a_create_frame2', '               5c7b1a. 复用 frame_2'),
            ('5c7b1b_frame2_size_policy', '               5c7b1b. 创建尺寸策略'),
            ('5c7b1c_frame2_height_for_width', '               5c7b1c. 高度适配计算'),
            ('5c7b1d_frame2_set_policy', '               5c7b1d. 应用尺寸策略'),
            ('5c7b1e_frame2_size_limits', '               5c7b1e. 设置尺寸限制'),
            ('5c7b2_frame2_style', '            5c7b2. frame_2 样式'),
            ('5c7b3_frame2_layouts', '            5c7b3. frame_2 布局'),
            ('5c7b4_frame5_properties', '            5c7b4. frame_5 属性'),
            ('5c7b5_frame5_style', '            5c7b5. frame_5 背景样式'),
            ('5c7b6_frame5_layout', '            5c7b6. frame_5 布局'),
            ('5c7c_navigation_container', '         5c7c. 导航按钮容器'),
            ('5c7d1_today_button', '            5c7d1. 今日推荐按钮'),
            ('5c7d2_help_button', '            5c7d2. 游戏说明按钮'),
            ('5c7d3_multiplayer_button', '            5c7d3. 多人联机按钮'),
            ('5c7d4_sponsor_button', '            5c7d4. 赞助作者按钮'),
            ('5c7d5_settings_button', '            5c7d5. 运行设置按钮'),
            ('5c7d6_exit_button', '            5c7d6. 退出游戏按钮'),
            ('5c7d7_extra_button', '            5c7d7. 附加导航按钮'),
            ('5c7e_singleplayer_and_footer', '         5c7e. 单人按钮和页脚'),
            ('5c7f_attach_sidebar_layout', '         5c7f. 挂载侧栏布局'),
            ('5c7g_set_central_widget', '         5c7g. 设置中央控件'),
            ('5c8_retranslate', '      5c8. 文本和富文本设置'),
            ('5c9_set_initial_index', '      5c9. 设置初始页面'),
            ('5d_lazy_page_state', '   5d. 懒加载页面状态'),
            ('5e_layout_scaling', '   5e. 布局缩放修复'),
            ('5f_page_controllers', '   5f. 页面控制器初始化'),
            ('5g_child_window_state', '   5g. 子窗口状态初始化'),
            ('5h_update_page', '   5h. 游戏更新占位页'),
            ('5.1_bulletin', '5.1 留言板页面'),
            ('5.5_title_bar', '5.5 主窗口组装与布局'),
            ('5.5a_title_install', '   5.5a 标题栏安装'),
            ('5.5b_initial_geometry', '   5.5b 初始窗口尺寸'),
            ('5.5c_stack_assembly', '   5.5c 主堆栈挂载'),
            ('5.5d_player_layout', '   5.5d 播放器布局挂载'),
            ('5.5e_navigation', '   5.5e 导航控件'),
            ('5.5f_navigation_style', '   5.5f 导航样式'),
            ('6_kanbanniang', '6. 看板娘系统'),
            ('7_server_controls', '7. 联机服务器配置'),
            ('8_event_bindings', '8. UI 事件绑定'),
            ('9_version_resolution', '9. 版本和分辨率检测'),
            ('10_style_and_sound', '10. UI主题和音效'),
            ('10.5_window_theme', '10.5 窗口风格主题'),
            ('11_media_and_homepage', '11. 媒体播放器和首页'),
            ('11a_config', '   11a 媒体配置'),
            ('11b_video_widget', '   11b 视频控件'),
            ('11c_player_controls', '   11c 音乐播放器控件'),
            ('11d_homepage_style', '   11d 首页主题应用'),
            ('12_data_and_threads', '12. 数据字典和后台线程'),
        ]
        detail_keys = {
            '5.5a_title_install', '5.5b_initial_geometry', '5.5c_stack_assembly',
            '5.5d_player_layout', '5.5e_navigation', '5.5f_navigation_style',
            '11a_config', '11b_video_widget', '11c_player_controls', '11d_homepage_style',
            '5a_demo128_import', '5b_ui_instance', '5c_setup_ui',
            '5d_lazy_page_state', '5e_layout_scaling',
            '5f_page_controllers', '5g_child_window_state', '5h_update_page',
            '5c0_create_splitter_panes', '5c1_shell_and_home',
            '5c2_help_placeholder', '5c3_today_page',
            '5c4_multiplayer_page', '5c5_sponsor_page', '5c6_settings_page',
            '5c4a_server_selector', '5c4b_server_actions',
            '5c4c_player_list', '5c4d_help_text', '5c4e_qr_section',
            '5c4f_scroll_finalize',
            '5c4f1_set_scroll_widget', '5c4f2_add_scroll_area',
            '5c4f3_add_tab',
            '5c6a_settings_controls', '5c6b_settings_finalize',
            '5c6b1_set_scroll_widget', '5c6b2_add_scroll_area',
            '5c6b3_add_tab',
            '5c7_navigation_and_finalize', '5c8_retranslate',
            '5c9_set_initial_index',
            '5c7a_attach_tab_widget', '5c7b_sidebar_header',
            '5c7b1_frame2_properties',
            '5c7b1a_create_frame2', '5c7b1b_frame2_size_policy',
            '5c7b1c_frame2_height_for_width', '5c7b1d_frame2_set_policy',
            '5c7b1e_frame2_size_limits', '5c7b2_frame2_style',
            '5c7b3_frame2_layouts', '5c7b4_frame5_properties',
            '5c7b5_frame5_style', '5c7b6_frame5_layout',
            '5c7c_navigation_container',
            '5c7d1_today_button', '5c7d2_help_button',
            '5c7d3_multiplayer_button', '5c7d4_sponsor_button',
            '5c7d5_settings_button', '5c7d6_exit_button',
            '5c7d7_extra_button', '5c7e_singleplayer_and_footer',
            '5c7f_attach_sidebar_layout', '5c7g_set_central_widget',
        }
        for key, name in order:
            # setupUi 内部的 5a-5c9 分项过于详细，保留计时数据但不输出。
            if (key == '5a_demo128_import' or key == '5b_ui_instance'
                    or key.startswith('5c')
                    or key in {
                        '5d_lazy_page_state', '5e_layout_scaling',
                        '5f_page_controllers', '5g_child_window_state',
                        '5h_update_page', '5.1_bulletin',
                        '11a_config', '11b_video_widget',
                        '11c_player_controls', '11d_homepage_style',
                    }
                    or key.startswith('5.5')):
                continue
            elapsed = self._timings.get(key, 0)
            if key not in detail_keys:
                total += elapsed
            precision = 4 if key in detail_keys else 2
            lines.append(f'  {name:<35} {elapsed:>8.{precision}f}s')
        ui_outer = self._timings.get('5_ui_components', 0)
        ui_internal = self._timings.get('5_internal_total', 0)
        lines.append(
            f'  {"   5x. 步骤5内外计时差":<35} '
            f'{max(0.0, ui_outer - ui_internal):>8.4f}s')
        lines.append('-' * 60)
        lines.append(f'  {"各模块合计":<35} {total:>8.2f}s')
        init_total = self._timings.get('total_init', 0)
        lines.append(f'  {"总初始化耗时 (imports+init)":<35} {init_total:>8.2f}s')
        show_total = self._timings.get('total_to_show', 0)
        lines.append(f'  {"show()同步布局和显示":<35} '
                     f'{self._timings.get("show_call", 0):>8.4f}s')
        lines.append(f'  {"Python入口到show()完成":<35} {show_total:>8.2f}s')
        frozen_total = self._timings.get('frozen_process_to_show')
        if frozen_total is not None:
            bootstrap_total = max(0.0, frozen_total - show_total)
            lines.append(
                f'  {"UAC授权后EXE启动到show()完成":<35} '
                f'{frozen_total:>8.2f}s')
            lines.append(
                f'  {"其中PyInstaller引导/解包":<35} '
                f'{bootstrap_total:>8.2f}s')
        lines.append('=' * 60)
        for line in lines:
            print(line)
        log_info('\n' + '\n'.join(lines), force=True)

    def _setup_frameless_window(self):
        """设置无边框窗口和自定义标题栏（根据配置决定是否启用）"""
        log_info('[WAWlauncher_1.32.py] _setup_frameless_window: 开始设置无边框窗口')
        # 检查配置，如果禁用则不设置无边框窗口
        if hasattr(self, 'user_config') and self.user_config.get('enable_frameless_window', 1) == 0:
            log_info('[WAWlauncher_1.32.py] _setup_frameless_window: 无边框窗口已禁用，跳过设置')
            self._title_bar_installed = True  # 标记为已安装，跳过后续安装
            return
            
        # 启用无边框窗口
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.Window | Qt.CustomizeWindowHint |
            Qt.WindowMinimizeButtonHint | Qt.WindowCloseButtonHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground, False)

        # 拖动相关变量
        self._drag_pos = None
        self._is_maximized = False
        
        # 创建自定义标题栏
        self.title_bar = QWidget(self)
        self.title_bar.setObjectName("titleBar")
        self.title_bar.setFixedHeight(36)

        # 标题栏布局
        title_layout = QHBoxLayout(self.title_bar)
        title_layout.setContentsMargins(10, 0, 0, 0)
        title_layout.setSpacing(0)

        # 窗口图标
        self.title_icon = QLabel(self.title_bar)
        self.title_icon.setFixedSize(24, 24)
        icon_pixmap = QtGui.QPixmap("logo_trans.png")
        if not icon_pixmap.isNull():
            self.title_icon.setPixmap(icon_pixmap.scaled(24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        title_layout.addWidget(self.title_icon)

        # 标题文字
        self.title_label = QLabel("红色警戒：世界战火 启动器", self.title_bar)
        self.title_label.setObjectName("titleLabel")
        log_info('[HighDPI视觉校验] title_label created', force=True)
        title_layout.addWidget(self.title_label)

        title_layout.addStretch()

        # 最小化按钮
        self.btn_minimize = QPushButton("\ue921", self.title_bar)  # Segoe MDL2 最小化图标
        self.btn_minimize.setObjectName("btnMinimize")
        self.btn_minimize.setToolTip("最小化")
        self.btn_minimize.clicked.connect(self.showMinimized)
        title_layout.addWidget(self.btn_minimize)

        # 关闭按钮
        self.btn_close = QPushButton("\ue8bb", self.title_bar)  # Segoe MDL2 关闭图标
        self.btn_close.setObjectName("btnClose")
        self.btn_close.setToolTip("关闭")
        self.btn_close.clicked.connect(self.close)
        title_layout.addWidget(self.btn_close)

        # 将标题栏插入到主窗口的最顶部
        # 需要在 setupUi 之后调用，所以先保存引用
        self._title_bar_installed = False

    def _attach_initial_menu_root(self, central):
        """Build final root ownership before the menu has costly descendants."""
        self.setCentralWidget(central)
        if self.user_config.get('enable_frameless_window', 1):
            self._install_title_bar()
        self._main_menu_page = self.takeCentralWidget()
        self._main_stack = QStackedWidget(self)
        self._main_stack.addWidget(self._main_menu_page)
        self.setCentralWidget(self._main_stack)

    def _install_title_bar(self):
        """在 UI 初始化完成后，将标题栏插入到主窗口布局中"""
        log_info('[WAWlauncher_1.32.py] _install_title_bar: 开始安装自定义标题栏')
        if self._title_bar_installed:
            log_info('[WAWlauncher_1.32.py] _install_title_bar: 标题栏已安装，跳过')
            return
        # 获取 centralwidget 的布局
        central = self.centralWidget()
        if central is None:
            return
        # 创建一个新的垂直布局包裹标题栏和原有内容
        wrapper = QWidget(self)
        wrapper_layout = QVBoxLayout(wrapper)
        wrapper_layout.setContentsMargins(0, 0, 0, 0)
        wrapper_layout.setSpacing(0)

        # 添加标题栏
        wrapper_layout.addWidget(self.title_bar)

        # 将原有的 centralwidget 移入 wrapper
        wrapper_layout.addWidget(central)

        self.setCentralWidget(wrapper)
        self._title_bar_installed = True
        screen = self.screen() or QApplication.primaryScreen()
        if screen:
            dpi, dpr = float(screen.logicalDotsPerInchY() or 96), float(screen.devicePixelRatio() or 1)
            f = self.title_label.font(); f.setPointSizeF(12.0 * 144.0 / (dpi * dpr)); self.title_label.setFont(f)
            ink = QtGui.QFontMetricsF(f, self.title_label).tightBoundingRect(self.title_label.text()).height()
            log_info('[HighDPI视觉物理校验] title_label ink_physical=%.2fpx' % (ink * dpr), force=True)
        log_info('[WAWlauncher_1.32.py] _install_title_bar: 自定义标题栏安装完成')

    def mousePressEvent(self, event):
        """鼠标按下事件：只允许从自定义标题栏拖动窗口位置。"""
        if not hasattr(self, 'title_bar'):
            return super().mousePressEvent(event)
        if event.button() == Qt.LeftButton:
            # 只在标题栏区域允许拖动
            if self.title_bar.geometry().contains(event.pos()):
                self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
                event.accept()

    def mouseMoveEvent(self, event):
        """鼠标移动事件：拖动窗口位置，不改变窗口大小。"""
        if not hasattr(self, 'title_bar'):
            return super().mouseMoveEvent(event)
        # 处理窗口拖动
        if self._drag_pos is not None and event.buttons() == Qt.LeftButton:
            self.move(event.globalPos() - self._drag_pos)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        if not hasattr(self, 'title_bar'):
            return super().mouseReleaseEvent(event)
        self._drag_pos = None
        event.accept()

    def _on_frameless_window_changed(self):
        """无边框窗口设置改变事件"""
        enabled = self.ui.checkBox_3.isChecked()
        self.user_config.set('enable_frameless_window', 1 if enabled else 0)
        # 同步 comboBox_window_style：
        # 禁用无边框 -> 选"系统默认"(0)；启用 -> 选上次保存的主题（至少为1）
        combo = self.ui.comboBox_window_style
        combo.blockSignals(True)
        if not enabled:
            combo.setCurrentIndex(0)
        else:
            saved_theme = self.user_config.get('window_theme', 0)
            if saved_theme <= 0:
                saved_theme = 1
            combo.setCurrentIndex(saved_theme)
        combo.blockSignals(False)
        self.user_config.save_if_dirty()
        # 显示重启提示
        QMessageBox.information(self, "提示", "无边框窗口设置已保存，重启启动器后生效。")

    # ============================================================
    # Event 方法（保留在主文件）
    # ============================================================

    def _sidebar_screen_changed(self, screen, refresh=True):
        previous = getattr(self, '_sidebar_observed_screen', None)
        if previous is not None:
            for signal in (previous.geometryChanged, previous.logicalDotsPerInchChanged):
                signal.disconnect(self._sidebar_screen_metrics_changed)
        self._sidebar_observed_screen = screen
        for signal in (screen.geometryChanged, screen.logicalDotsPerInchChanged):
            signal.connect(self._sidebar_screen_metrics_changed)
        if refresh:
            self._sidebar_screen_metrics_changed()

    def _sidebar_screen_metrics_changed(self, *args):
        QtCore.QTimer.singleShot(0, self._apply_sidebar_button_dpi_compensation)
        QtCore.QTimer.singleShot(0, self._refresh_screen_height_page_visual_scaling)

    def _sidebar_buttons(self):
        """Return every native and dynamic button occupying the right sidebar."""
        buttons = [
            getattr(self.ui, name, None) for name in (
                'pushButton_4', 'pushButton_3', 'pushButton', 'pushButton_5',
                'pushButton_12', 'pushButton_6', 'pushButton_63',
                'pushButton_singleplayer',
            )
        ]
        buttons.append(getattr(self, '_commander_btn', None))
        buttons.extend(getattr(self, '_commander_sub_btns', {}).values())
        buttons.append(getattr(self, '_commander_return_btn', None))
        return [button for button in buttons if button is not None]

    def _apply_sidebar_button_dpi_compensation(self):
        """Keep the sidebar's physical height and apparent font size stable."""
        dpi_ratio = max(1.0, float(self.devicePixelRatioF()))
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return dpi_ratio
        metrics_factory = getattr(self, '_theme_metrics_for_screen', None)
        metrics = (metrics_factory(screen) if callable(metrics_factory)
                   else Window._theme_metrics_for_screen(self, screen))
        button_height = metrics.scaled_size(SIDEBAR_BUTTON_BASE_HEIGHT)
        font_size = metrics.scaled_font(18)
        scale_factor = metrics.scale.scale_factor
        # The designer-created outer layout defaults to 9 logical pixels on
        # each side. Scale that margin with the same screen-height factor used
        # by the home button and sidebar fonts.
        frame5_layout = getattr(self.ui, 'verticalLayout_5', None)
        if frame5_layout is not None:
            frame5_margin = max(0, round(9 * scale_factor))
            frame5_layout.setContentsMargins(
                frame5_margin, frame5_margin, frame5_margin, frame5_margin)
        metrics_key = (round(scale_factor, 6), button_height)
        if getattr(self, '_sidebar_scale_log_key', None) != metrics_key:
            log_info(
                '[边栏缩放诊断] SCALE_FACTOR=%s, scale_factor=%.6f, '
                'button_height=%d, font_size=%.3fpt '
                '(基准: 高度50px/字体18pt)' %
                (SCALE_FACTOR, scale_factor, button_height, font_size),
                force=True)
            self._sidebar_scale_log_key = metrics_key

        for button in self._sidebar_buttons():
            button.setFixedHeight(button_height)
            selector = button.objectName()
            if not selector:
                continue
            marker = '/* sidebar-high-dpi-font */'
            style = button.styleSheet()
            compensation = (
                f'\n{marker}\n'
                f'QPushButton#{selector} {{ font-size: {font_size:.6f}pt; }}'
            )
            if marker in style:
                style = style[:style.index(marker)].rstrip()
            button.setStyleSheet(style + compensation)

        self._sidebar_compensated_font_size = font_size
        self._sidebar_compensated_font_unit = 'pt'
        self._sidebar_compensated_button_height = button_height
        return dpi_ratio

    @staticmethod
    def _scaled_visual_size(base_size, scale_factor):
        """Return one resolution-scaled logical dimension."""
        return scaled_size(base_size, scale_factor)

    @staticmethod
    def _runtime_stylesheet_base(widget, marker, remove_font_size=False):
        """Strip a runtime block before writing the next idempotent block."""
        style = widget.styleSheet()
        if marker in style:
            style = style[:style.index(marker)].rstrip()
        if remove_font_size:
            style = re.sub(r'(?i)font-size\s*:\s*[^;]+;\s*', '', style)
        # A number of generated Qt Designer stylesheets omit the final
        # semicolon.  Ensure the next runtime selector cannot be consumed as
        # part of the preceding declaration (which can invalidate ``color``).
        if style and not style.rstrip().endswith((';', '}')):
            style = style.rstrip() + ';'
        return style

    @staticmethod
    def _screen_height_visual_context(screen):
        """Build the shared screen-height scaling context used by UI controls."""
        return VisualScale.from_screen(screen).as_legacy_context()

    def _theme_metrics_for_screen(self, screen):
        """Return the one immutable metrics snapshot shared by this host."""
        snapshot = VisualScale.from_screen(screen)
        metrics = getattr(self, '_theme_metrics', None)
        if metrics is None or metrics.scale != snapshot:
            metrics = self._theme_metrics = ThemeMetrics.from_scale(snapshot)
        return metrics

    def _music_player_widgets(self):
        """Return the music bar and all of its runtime-scaled child controls."""
        return {
            'bar': getattr(self, '_global_music_bar_frame', None),
            'player_frame': getattr(self, '_music_player_frame', None),
            'icon': getattr(self, '_music_icon_label', None),
            'viewport': getattr(self, '_music_marquee_viewport', None),
            'label': getattr(self, '_music_track_label', None),
            'buttons': [
                getattr(self, '_music_prev_button', None),
                getattr(self, '_music_play_button', None),
                getattr(self, '_music_next_button', None),
                getattr(self, '_music_mode_btn', None),
            ],
        }

    def _apply_music_player_visual_scaling(self, scale_factor):
        """Apply screen-height scaling to the player controls only."""
        widgets = self._music_player_widgets()
        music_bar = widgets['bar']
        if music_bar is not None:
            music_bar.setFixedHeight(self._scaled_visual_size(
                GLOBAL_MUSIC_BAR_FRAME_BASE_HEIGHT, scale_factor))

        music_player_frame = widgets['player_frame']
        if music_player_frame is not None:
            music_player_frame.setFixedHeight(self._scaled_visual_size(
                MUSIC_PLAYER_FRAME_BASE_HEIGHT, scale_factor))

        music_icon = widgets['icon']
        if music_icon is not None:
            icon_size = self._scaled_visual_size(MUSIC_ICON_BASE_HEIGHT, scale_factor)
            music_icon.setFixedSize(icon_size, icon_size)

        music_viewport = widgets['viewport']
        if music_viewport is not None:
            music_viewport.setMinimumWidth(self._scaled_visual_size(100, scale_factor))
            music_viewport.setMaximumWidth(self._scaled_visual_size(900, scale_factor))
            music_viewport.setFixedHeight(self._scaled_visual_size(
                MUSIC_MARQUEE_VIEWPORT_BASE_HEIGHT, scale_factor))

        music_label = widgets['label']
        if music_label is not None:
            music_label.setFixedHeight(self._scaled_visual_size(
                MUSIC_MARQUEE_VIEWPORT_BASE_HEIGHT, scale_factor))
            music_style = self._runtime_stylesheet_base(
                music_label, '/* runtime-music-scale */', remove_font_size=True)
            music_label.setStyleSheet(
                music_style.rstrip() + '\n/* runtime-music-scale */\n'
                'font-size: %.6fpx;' % (12.0 * scale_factor))

        play_button = getattr(self, '_music_play_button', None)
        for music_button in widgets['buttons']:
            if music_button is None:
                continue
            button_size = self._scaled_visual_size(MUSIC_BUTTON_BASE_SIZE, scale_factor)
            icon_pt = 19.0 if music_button is play_button else 20.0
            button_style = self._runtime_stylesheet_base(
                music_button, '/* runtime-music-button-scale */',
                remove_font_size=True)
            music_button.setFixedSize(button_size, button_size)
            button_font = music_button.font()
            button_font.setPixelSize(max(1, round(icon_pt * scale_factor)))
            music_button.setFont(button_font)
            music_button.setStyleSheet(
                button_style + '\n/* runtime-music-button-scale */\n'
                'QPushButton { min-width: %dpx; max-width: %dpx; '
                'min-height: %dpx; max-height: %dpx; font-size: %.6fpx; }' %
                (button_size, button_size, button_size, button_size,
                 icon_pt * scale_factor))

        return widgets

    def _apply_scaled_font(self, widget, base_point_size, scale_factor,
                           box_height_base=None):
        """Apply one runtime font and optional fixed-height box."""
        point_size = float(base_point_size) * scale_factor
        font = widget.font()
        font.setPointSizeF(point_size)
        widget.setFont(font)
        selector = widget.objectName()
        if selector:
            style = self._runtime_stylesheet_base(
                widget, '/* runtime-label-scale */')
            if isinstance(widget, QPushButton):
                font_rule = 'QPushButton#%s { font: %.6fpt "%s"; }' % (
                    selector, point_size, font.family())
            else:
                font_rule = 'font: %.6fpt "%s";' % (
                    point_size, font.family())
            widget.setStyleSheet(
                style + '\n/* runtime-label-scale */\n'
                + font_rule)
        if box_height_base is not None:
            box_height = self._scaled_visual_size(box_height_base, scale_factor)
            widget.setMinimumHeight(box_height)
            widget.setMaximumHeight(box_height)
        return font, point_size

    def _apply_scaled_label_font(self, widget, base_point_size, scale_factor,
                                 box_height_base=None):
        """Backward-compatible label-specific alias for the generic adapter."""
        return self._apply_scaled_font(
            widget, base_point_size, scale_factor, box_height_base)

    def _apply_home_button_visual_scaling(self, scale_factor):
        """Apply the existing selector-specific home-button override."""
        home_button = getattr(self.ui, 'pushButton_50', None)
        if home_button is None:
            return None
        home_style = self._runtime_stylesheet_base(
            home_button, '/* home-button-scale */')
        home_button.setStyleSheet(
            home_style + '\n/* home-button-scale */\n'
            'QPushButton#pushButton_50 { font-size: %.6fpt; }' %
            (14.0 * scale_factor))
        return home_button

    def _apply_today_flag_visual_scaling(self, scale_factor):
        """Scale both today-page flags with the shared screen-height factor."""
        new_flag_w = self._scaled_visual_size(BASE_TODAY_FLAG_W, scale_factor)
        new_flag_h = self._scaled_visual_size(BASE_TODAY_FLAG_H, scale_factor)
        flag_views = (self.ui.graphicsView, self.ui.graphicsView_2)
        for flag_view in flag_views:
            flag_view.setMinimumSize(0, new_flag_h)
            flag_view.setMaximumSize(new_flag_w, new_flag_h)
            flag_view.setSizePolicy(QtWidgets.QSizePolicy.Preferred,
                                    QtWidgets.QSizePolicy.Fixed)
        return flag_views

    def _apply_today_text_browser_visual_scaling(self, scale_factor):
        """Scale both today-page rich-text explanation blocks."""
        base_width, base_height = 280, 100
        text_browsers = (
            getattr(self.ui, 'textBrowser', None),
            getattr(self.ui, 'textBrowser_5', None),
        )
        for text_browser in text_browsers:
            if text_browser is None:
                continue
            width = self._scaled_visual_size(base_width, scale_factor)
            height = self._scaled_visual_size(base_height, scale_factor)
            text_browser.setMinimumSize(0, height)
            text_browser.setMaximumSize(width, height)
            text_browser.setSizePolicy(QtWidgets.QSizePolicy.Preferred,
                                       QtWidgets.QSizePolicy.Fixed)
            browser_font = text_browser.font()
            browser_font.setPointSizeF(9.0 * scale_factor)
            text_browser.setFont(browser_font)
            self._scale_today_text_browser_html(text_browser, scale_factor)
        return [text_browser for text_browser in text_browsers
                if text_browser is not None]

    def _scale_today_text_browser_html(self, text_browser, scale_factor):
        """Scale inline HTML point sizes from an unscaled content snapshot."""
        self._scale_rich_text_widget(
            text_browser, scale_factor, '_today_text_browser_html_cache')

    def _scale_game_help_html(self, text_browser, scale_factor):
        """Scale game-help inline HTML point sizes from an unscaled snapshot."""
        self._scale_rich_text_widget(
            text_browser, scale_factor, '_game_help_html_cache')

    def _scale_rich_text_html(self, text_browser, scale_factor,
                              cache_attribute):
        """Backward-compatible QTextBrowser HTML scaling entry point."""
        self._scale_rich_text_widget(
            text_browser, scale_factor, cache_attribute)

    def _scale_rich_text_widget(self, widget, scale_factor, cache_attribute):
        """Scale HTML in QTextBrowser/QLabel from a stable source snapshot."""
        if hasattr(widget, 'toHtml') and hasattr(widget, 'setHtml'):
            current_html = widget.toHtml()
            set_content = widget.setHtml
        elif isinstance(widget, QtWidgets.QLabel):
            current_html = widget.text()
            set_content = widget.setText
        else:
            return
        font_pattern = re.compile(
            r'(?i)(font-size\s*:\s*)([0-9]+(?:\.[0-9]+)?)(\s*pt)')
        structure = font_pattern.sub(r'\1\3', current_html)
        cache = getattr(self, cache_attribute, None)
        if cache is None:
            cache = {}
            setattr(self, cache_attribute, cache)
        cache_key = id(widget)
        entry = cache.get(cache_key)
        if entry is None or entry['structure'] != structure:
            entry = {'structure': structure, 'base_html': current_html}
            cache[cache_key] = entry

        def scale_font(match):
            return '%s%.6f%s' % (
                match.group(1),
                float(match.group(2)) * scale_factor,
                match.group(3),
            )

        scaled_html = font_pattern.sub(scale_font, entry['base_html'])
        if scaled_html != current_html:
            set_content(scaled_html)

    def _apply_game_help_visual_scaling(self, scale_factor):
        """Scale game-help tabs and rich text without changing page behavior."""
        tab_widget = getattr(self.ui, 'tabWidget_3', None)
        page = getattr(self.ui, 'tab_3', None)
        if page is not None and page.property('responsivePageManaged'):
            return {}
        text_browsers = tuple(
            text_browser for text_browser in (
                getattr(self.ui, 'textBrowser_11', None),
                getattr(self.ui, 'textBrowser_13', None),
            ) if text_browser is not None
        )
        if tab_widget is not None:
            tab_widget.tabBar().setUsesScrollButtons(True)
            tab_widget.tabBar().setExpanding(False)
            tab_style = self._runtime_stylesheet_base(
                tab_widget, '/* runtime-game-help-tab-scale */')
            tab_style += '\n/* runtime-game-help-tab-scale */\n'
            tab_style += (
                'QTabBar::tab { min-width: %dpx; min-height: %dpx; '
                'font-size: %.6fpt; }\n'
                'QTabBar::tab:selected { font-size: %.6fpt; }\n'
                'QTabBar::tab_8 { min-width: %dpx; min-height: %dpx; '
                'font-size: %.6fpt; }\n'
                'QTabBar::tab_8:selected { font-size: %.6fpt; }\n' %
                (
                    self._scaled_visual_size(GAME_HELP_TAB_BASE_WIDTH, scale_factor),
                    self._scaled_visual_size(GAME_HELP_TAB_BASE_HEIGHT, scale_factor),
                    12.0 * scale_factor,
                    14.0 * scale_factor,
                    self._scaled_visual_size(1, scale_factor),
                    self._scaled_visual_size(GAME_HELP_TAB_BASE_HEIGHT, scale_factor),
                    1.0 * scale_factor,
                    1.0 * scale_factor,
                ))
            tab_widget.setStyleSheet(tab_style)

        for text_browser in text_browsers:
            browser_font = text_browser.font()
            browser_font.setPointSizeF(9.0 * scale_factor)
            text_browser.setFont(browser_font)
            self._scale_game_help_html(text_browser, scale_factor)

        return {
            'tab_widget': tab_widget,
            'tab_bar': tab_widget.tabBar() if tab_widget is not None else None,
            'text_browsers': list(text_browsers),
        }

    def _refresh_game_help_visual_scaling(self):
        """Refresh game-help visuals after lazy construction or theme changes."""
        if not getattr(self, '_game_help_loaded', False):
            return None
        page = getattr(self.ui, 'tab_3', None)
        dispatcher = getattr(page, 'visual_dispatcher', None)
        if dispatcher is not None:
            metrics = getattr(self, '_theme_metrics', None)
            if metrics is not None:
                dispatcher.set_metrics(metrics)
            else:
                dispatcher.request_refresh()
            return {}
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return None
        context = self._screen_height_visual_context(screen)
        game_help_widgets = self._apply_game_help_visual_scaling(
            context['scale_factor'])
        self._log_game_help_visual_metrics(context, game_help_widgets)
        return game_help_widgets


    def _refresh_screen_height_page_visual_scaling(self):
        """Dispatch one metrics snapshot to responsive embedded pages."""
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return {}
        context = self._screen_height_visual_context(screen)
        # All content pages own their metrics. A newly added page must opt into
        # the responsive contract instead of being silently QSS-scaled.
        page_widgets = {}
        metrics_factory = getattr(self, '_theme_metrics_for_screen', None)
        metrics = (metrics_factory(screen) if callable(metrics_factory)
                   else Window._theme_metrics_for_screen(self, screen))
        stack = getattr(self, '_main_stack', None)
        multiplayer = getattr(self, '_multiplayer_window', None)
        if multiplayer is not None:
            hook = getattr(multiplayer, 'apply_visual_metrics', None)
            if callable(hook):
                hook(metrics)
        if stack is not None:
            for dispatcher in stack.findChildren(PageHostDispatcher):
                dispatcher.set_metrics(metrics)
            for index in range(stack.count()):
                page = stack.widget(index)
                hook = getattr(page, 'apply_visual_metrics', None)
                if callable(hook):
                    dispatcher = getattr(page, 'visual_dispatcher', None)
                    if dispatcher is None:
                        dispatcher = PageHostDispatcher(page)
                        page.visual_dispatcher = dispatcher
                    dispatcher.set_metrics(metrics)
        self._log_additional_page_visual_metrics(context, page_widgets)
        return page_widgets

    def _schedule_screen_height_page_visual_scaling(self):
        """Coalesce repeated resize events into one page metrics pass."""
        if getattr(self, '_page_metrics_refresh_pending', False):
            return
        # 页面自身的 Resize/Show 事件已经触发各自的响应式重排；这里只负责在
        # 屏幕/DPI 基准变化时把新 metrics 推给所有页面。窗口在同屏内改变尺寸
        # 时 metrics 不变（ThemeMetrics 是冻结数据类，可比较相等），可整轮跳过，
        # 避免“自适应 UI 每次 resize 都全量重排”的开销。
        screen = self.screen() or QApplication.primaryScreen()
        if screen is not None:
            metrics = self._theme_metrics_for_screen(screen)
            if metrics == getattr(self, '_last_resize_metrics', None):
                return
            self._last_resize_metrics = metrics
        self._page_metrics_refresh_pending = True

        def refresh():
            self._page_metrics_refresh_pending = False
            if self.isVisible():
                self._refresh_screen_height_page_visual_scaling()

        QtCore.QTimer.singleShot(0, refresh)

    def _screen_height_font_specs(self):
        """Declare all currently registered screen-height-scaled text controls.

        Add a ``_ScreenHeightFontSpec`` here for a new label or text button.
        The shared adapter and diagnostics will process it automatically.
        """
        specs = []
        if hasattr(self, 'title_label'):
            specs.append(_ScreenHeightFontSpec(self.title_label, 12.0))
        # Keep the existing version-label behavior and its 30px box baseline.
        specs.append(_ScreenHeightFontSpec(
            getattr(self.ui, 'label_78', None), 13.0, box_height_base=30))
        # Migrated TodayPageController owns these controls in production.
        today_page = getattr(self.ui, 'tab_4', None)
        today_page_font_specs = () if (
            today_page is not None
            and today_page.property('responsivePageManaged')) else (
                ('label_4', 24.0),
                ('label_19', 18.0),
                ('label_20', 24.0),
                ('label_21', 18.0),
                ('label_24', 24.0),
                ('pushButton_54', 14.0),
            )
        for object_name, base_point_size in today_page_font_specs:
            widget = getattr(self.ui, object_name, None)
            if widget is not None:
                specs.append(_ScreenHeightFontSpec(widget, base_point_size))
        return specs

    def _apply_screen_height_visual_scaling(self, context):
        """Apply all screen-height-scaled controls without emitting diagnostics."""
        scale_factor = context['scale_factor']
        music_widgets = self._apply_music_player_visual_scaling(scale_factor)
        today_page = getattr(self.ui, 'tab_4', None)
        if today_page is not None and today_page.property('responsivePageManaged'):
            today_flags = []
            today_text_browsers = []
        else:
            today_flags = self._apply_today_flag_visual_scaling(scale_factor)
            today_text_browsers = self._apply_today_text_browser_visual_scaling(
                scale_factor)
        game_help_widgets = self._apply_game_help_visual_scaling(scale_factor)
        # Embedded/content pages are refreshed through the dispatcher below;
        # keep this method limited to the launcher's own visual surfaces.
        additional_page_widgets = {}

        font_states = []
        for spec in self._screen_height_font_specs():
            font_states.append((spec.widget, *self._apply_scaled_font(
                spec.widget, spec.base_point_size, scale_factor,
                spec.box_height_base)))
        home_button = self._apply_home_button_visual_scaling(scale_factor)
        return _ScreenHeightVisualScaleResult(
            music_widgets=music_widgets,
            today_flags=today_flags,
            today_text_browsers=today_text_browsers,
            game_help_widgets=game_help_widgets,
            additional_page_widgets=additional_page_widgets,
            font_states=font_states,
            home_button=home_button,
        )

    def _log_scaled_label_visual_metrics(self, widget, font, context, point_size):
        """Log the existing logical, physical, and equivalent label metrics."""
        logical_height = context['logical_height']
        screen_width = context['screen_width']
        logical_dpi = context['logical_dpi']
        dpr = context['dpr']
        ink_height = QtGui.QFontMetricsF(font, widget).tightBoundingRect(
            widget.text()).height()
        log_info('[HighDPI视觉尺寸] label=%s screen=%sx%s dpi=%.2f dpr=%.2f '
                 'factor=%.4f point=%.3f ink=%.2f logical=%sx%s' %
                 (widget.objectName(), int(logical_height), screen_width,
                  logical_dpi, dpr, context['scale_factor'], point_size,
                  ink_height, widget.width(), widget.height()), force=True)
        log_info('[HighDPI视觉物理校验] %s ink_physical=%.2fpx' %
                 (widget.objectName(), ink_height * dpr), force=True)
        physical_screen_height = logical_height * dpr
        physical_ink = ink_height * dpr
        log_info('[HighDPI视觉等效校验] %s: 字形高度=[%.2fpx, 占屏高=%.3f%%, '
                 '1600px基准等效=%.2fpx]; 屏幕物理高度=%.0fpx' %
                 (widget.objectName(), physical_ink,
                  physical_ink / physical_screen_height * 100.0,
                  physical_ink / physical_screen_height * 1600.0,
                  physical_screen_height), force=True)

    def _log_music_player_visual_metrics(self, context, music_widgets):
        """Log the rendered music controls after all player sizing is applied."""
        logical_height = context['logical_height']
        screen_width = context['screen_width']
        logical_dpi = context['logical_dpi']
        dpr = context['dpr'] or 1.0
        next_button = getattr(self, '_music_next_button', None)
        if next_button is not None:
            next_font = next_button.font()
            next_ink_height = QtGui.QFontMetricsF(
                next_font, next_button).tightBoundingRect(
                    next_button.text()).height()
            physical_screen_height = logical_height * dpr
            next_physical_ink = next_ink_height * dpr
            log_info(
                '[HighDPI视觉尺寸] 下一首按钮: '
                'screen=%sx%s dpi=%.2f dpr=%.2f factor=%.4f '
                'button=%sx%s font=%.3fpt glyph=%.2f logicalpx '
                'glyph_physical=%.2fpx 占屏高=%.3f%% 1600px基准等效=%.2fpx '
                '文字=%r' %
                (int(logical_height), screen_width, logical_dpi, dpr,
                 context['scale_factor'], next_button.width(), next_button.height(),
                 next_font.pointSizeF(), next_ink_height, next_physical_ink,
                 next_physical_ink / physical_screen_height * 100.0,
                 next_physical_ink / physical_screen_height * 1600.0,
                 next_button.text()), force=True)
        widgets = [music_widgets['bar'], music_widgets['player_frame'],
                   music_widgets['icon'], music_widgets['viewport'],
                   music_widgets['label']] + music_widgets['buttons']
        if any(widget is not None for widget in widgets):
            log_info(
                '[音乐播放器缩放] scale_factor=%.6f ' % context['scale_factor'] +
                ', '.join(
                    '%s=%sx%s min=%sx%s max=%sx%s font=%.3fpt' %
                    (widget.objectName() or type(widget).__name__,
                     widget.width(), widget.height(),
                     widget.minimumWidth(), widget.minimumHeight(),
                     widget.maximumWidth(), widget.maximumHeight(),
                     widget.font().pointSizeF())
                    for widget in widgets if widget is not None
                ), force=True)

    def _log_home_button_visual_metrics(self, context, home_button):
        """Log the final rendered size of the themed home button."""
        if home_button is None:
            return
        dpr = context['dpr'] or 1.0
        ink_height = QtGui.QFontMetricsF(
            home_button.font(), home_button).tightBoundingRect(
                home_button.text()).height()
        physical_screen_height = context['logical_height'] * dpr
        physical_ink = ink_height * dpr
        log_info('[HighDPI视觉等效校验] %s: 字形高度=[%.2fpx, 占屏高=%.3f%%, '
                 '1600px基准等效=%.2fpx]; 屏幕物理高度=%.0fpx' %
                 (home_button.objectName(), physical_ink,
                  physical_ink / physical_screen_height * 100.0,
                  physical_ink / physical_screen_height * 1600.0,
                  physical_screen_height), force=True)

    def _log_today_flag_visual_metrics(self, context, today_flags):
        """Log both today-page flag boxes after their runtime scaling."""
        if not today_flags:
            return
        logical_height = context['logical_height']
        logical_width = context['screen_width']
        dpr = context['dpr']
        physical_screen_height = logical_height * dpr
        for flag_view in today_flags:
            physical_width = flag_view.width() * dpr
            physical_height = flag_view.height() * dpr
            log_info(
                '[HighDPI视觉尺寸] 国旗控件=%s screen=%sx%s dpi=%.2f dpr=%.2f '
                'factor=%.4f target=%sx%s actual=%sx%s logical '
                'physical=%sx%s 占屏高=%.3f%%' %
                (flag_view.objectName(), int(logical_height), int(logical_width),
                 context['logical_dpi'], dpr, context['scale_factor'],
                 flag_view.width(), flag_view.height(),
                 flag_view.width(), flag_view.height(),
                 int(round(physical_width)), int(round(physical_height)),
                 physical_height / physical_screen_height * 100.0),
                force=True)

    def _log_today_text_browser_visual_metrics(self, context, text_browsers):
        """Log scaled dimensions and document font sizes for explanation blocks."""
        if not text_browsers:
            return
        dpr = context['dpr']
        physical_screen_height = context['logical_height'] * dpr
        font_pattern = re.compile(
            r'(?i)font-size\s*:\s*([0-9]+(?:\.[0-9]+)?)\s*pt')
        for text_browser in text_browsers:
            physical_height = text_browser.height() * dpr
            html_sizes = list(dict.fromkeys(
                float(size) for size in font_pattern.findall(
                    text_browser.toHtml())))
            log_info(
                '[HighDPI视觉尺寸] 今日推荐说明=%s screen=%sx%s dpi=%.2f '
                'dpr=%.2f factor=%.4f logical=%sx%s min=%sx%s max=%sx%s '
                'widget_font=%.3fpt html_fonts=%s 占屏高=%.3f%%' %
                (text_browser.objectName(), int(context['logical_height']),
                 int(context['screen_width']), context['logical_dpi'], dpr,
                 context['scale_factor'], text_browser.width(),
                 text_browser.height(), text_browser.minimumWidth(),
                 text_browser.minimumHeight(), text_browser.maximumWidth(),
                 text_browser.maximumHeight(),
                 text_browser.font().pointSizeF(),
                 ','.join('%.3f' % size for size in html_sizes),
                 physical_height / physical_screen_height * 100.0),
                force=True)

    def _log_game_help_visual_metrics(self, context, game_help_widgets):
        """Log game-help tab geometry and rich-text document font sizes."""
        if not game_help_widgets:
            return
        dpr = context['dpr'] or 1.0
        physical_screen_height = context['logical_height'] * dpr
        tab_widget = game_help_widgets.get('tab_widget')
        tab_bar = game_help_widgets.get('tab_bar')
        if tab_widget is not None and tab_bar is not None:
            tab_sizes = []
            for index in range(tab_bar.count()):
                rect = tab_bar.tabRect(index)
                tab_sizes.append('%sx%s' % (rect.width(), rect.height()))
            log_info(
                '[HighDPI视觉尺寸] 游戏说明Tab=%s screen=%sx%s dpi=%.2f '
                'dpr=%.2f factor=%.4f tabbar=%sx%s tabs=%s' %
                (tab_widget.objectName(), int(context['logical_height']),
                 int(context['screen_width']), context['logical_dpi'], dpr,
                 context['scale_factor'], tab_bar.width(), tab_bar.height(),
                 ','.join(tab_sizes)), force=True)

        font_pattern = re.compile(
            r'(?i)font-size\s*:\s*([0-9]+(?:\.[0-9]+)?)\s*pt')
        for text_browser in game_help_widgets.get('text_browsers', ()):
            physical_height = text_browser.height() * dpr
            html_sizes = list(dict.fromkeys(
                float(size) for size in font_pattern.findall(
                    text_browser.toHtml())))
            log_info(
                '[HighDPI视觉尺寸] 游戏说明富文本=%s screen=%sx%s dpi=%.2f '
                'dpr=%.2f factor=%.4f logical=%sx%s widget_font=%.3fpt '
                'html_fonts=%s 占屏高=%.3f%%' %
                (text_browser.objectName(), int(context['logical_height']),
                 int(context['screen_width']), context['logical_dpi'], dpr,
                 context['scale_factor'], text_browser.width(),
                 text_browser.height(), text_browser.font().pointSizeF(),
                 ','.join('%.3f' % size for size in html_sizes),
                 physical_height / physical_screen_height * 100.0),
                force=True)

    def _log_additional_page_visual_metrics(self, context, page_widgets):
        """Log all controls adapted below the registered secondary pages."""
        if not page_widgets:
            return
        html_pattern = re.compile(
            r'(?i)font-size\s*:\s*([0-9]+(?:\.[0-9]+)?)\s*pt')
        for page_name, widgets in page_widgets.items():
            if not widgets:
                continue
            details = []
            for widget in widgets:
                name = widget.objectName() or type(widget).__name__
                font = widget.font().pointSizeF()
                detail = '%s=%sx%s/font=%.3fpt' % (
                    name, widget.width(), widget.height(), font)
                if widget.minimumWidth() > 0 or widget.minimumHeight() > 0:
                    detail += '/min=%sx%s' % (
                        widget.minimumWidth(), widget.minimumHeight())
                if isinstance(widget, (QtWidgets.QAbstractButton,
                                       QtWidgets.QComboBox)):
                    radii = re.findall(
                        r'(?i)border\s*-\s*radius\s*:\s*'
                        r'([0-9]+(?:\.[0-9]+)?)\s*px',
                        widget.styleSheet() or '')
                    if radii:
                        detail += '/radius=' + ','.join(radii)
                if isinstance(widget, (QtWidgets.QLabel, QtWidgets.QTextBrowser)):
                    sizes = list(dict.fromkeys(
                        float(size) for size in html_pattern.findall(
                            widget.toHtml() if hasattr(widget, 'toHtml')
                            else widget.text())))
                    if sizes:
                        detail += '/html=' + ','.join(
                            '%.3f' % size for size in sizes)
                details.append(detail)
            log_info(
                '[HighDPI视觉尺寸] 页面=%s screen=%sx%s dpi=%.2f dpr=%.2f '
                'factor=%.4f controls=%s' %
                (page_name, int(context['logical_height']),
                 int(context['screen_width']), context['logical_dpi'],
                 context['dpr'], context['scale_factor'], '; '.join(details)),
                force=True)
            if page_name == 'game_update':
                tab_widget = next((item for item in widgets
                                   if isinstance(item, QtWidgets.QTabWidget)),
                                  None)
                if tab_widget is not None:
                    tabs = []
                    tab_bar = tab_widget.tabBar()
                    for index in range(tab_widget.count()):
                        page = tab_widget.widget(index)
                        page_name_text = page.objectName() if page is not None else ''
                        rect = tab_bar.tabRect(index)
                        tabs.append(
                            '%s(%s)=%sx%s' %
                            (tab_widget.tabText(index), page_name_text,
                             rect.width(), rect.height()))
                    log_info(
                        '[检查更新缩放] screen=%sx%s dpi=%.2f dpr=%.2f '
                        'factor=%.4f tab_style=%s tabs=%s' %
                        (int(context['logical_height']),
                         int(context['screen_width']), context['logical_dpi'],
                         context['dpr'], context['scale_factor'],
                         re.sub(r'\s+', ' ', tab_widget.tabBar().styleSheet()),
                         '; '.join(tabs)),
                        force=True)

    def _log_screen_height_visual_metrics(self, context, result):
        """Emit diagnostics only after every screen-height adaptation is done."""
        self._log_music_player_visual_metrics(context, result.music_widgets)
        self._log_today_flag_visual_metrics(context, result.today_flags)
        self._log_today_text_browser_visual_metrics(
            context, result.today_text_browsers)
        self._log_game_help_visual_metrics(context, result.game_help_widgets)
        self._log_additional_page_visual_metrics(
            context, result.additional_page_widgets)
        for widget, font, point_size in result.font_states:
            self._log_scaled_label_visual_metrics(
                widget, font, context, point_size)
        self._log_home_button_visual_metrics(context, result.home_button)

    @slow_stage('launcher.main_window_resize')
    def resizeEvent(self, event):
        """窗口大小变化时，等比例缩放所有内容"""
        super().resizeEvent(event)

        # --- 1. splitter 左右比例 7:3（setStretchFactor 不影响 resize，需手动 setSizes） ---
        splitter_w = self.ui.splitter.width()
        if splitter_w != getattr(self, '_last_main_splitter_width', None):
            left_w = int(splitter_w * 7.5 / 10)
            right_w = splitter_w - left_w
            self.ui.splitter.setSizes([left_w, right_w])
            self._last_main_splitter_width = splitter_w

        # --- 顶部标题、返回首页及右下角版本号：按屏幕高度保持视觉尺寸 ---
        # 视觉缩放只取决于屏幕/DPI 基准，与窗口尺寸无关。这里做变化检测，
        # 只有基准变化（换屏/改缩放/首帧）时才重排控件与写 QSS，避免拖拽
        # 窗口时每次 resize 都触发大量 setStyleSheet/setFont（卡顿主因之一）。
        screen = self.screen() or QApplication.primaryScreen()
        scale_changed = False
        if screen:
            metrics = self._theme_metrics_for_screen(screen)
            context = metrics.scale.as_legacy_context()
            scale_key = (
                round(context['scale_factor'], 4),
                int(context['logical_height']), int(context['screen_width']),
                int(context['logical_dpi']), round(context['dpr'], 3),
                round(max(1.0, float(self.devicePixelRatioF())), 3),
            )
            if scale_key != getattr(self, '_visual_scale_key', None):
                self._visual_scale_key = scale_key
                scale_changed = True
                visual_scale_result = self._apply_screen_height_visual_scaling(context)
                if get_logging_level() == 'detailed':
                    self._log_screen_height_visual_metrics(context, visual_scale_result)
            # 页面自身的响应式重排仍按窗口尺寸触发（内部含断点/去抖判断）。
            self._schedule_screen_height_page_visual_scaling()

        # --- 3. 右侧菜单栏按钮统一保持非 DPI 设计稿的物理观感 ---
        dpi_ratio = getattr(self, '_sidebar_last_dpi_ratio', None)
        if dpi_ratio is None or scale_changed:
            dpi_ratio = self._apply_sidebar_button_dpi_compensation()
            self._sidebar_last_dpi_ratio = dpi_ratio
        if (get_logging_level() == 'detailed'
                and not getattr(self, '_sidebar_button_dpi_logged', False)):
            today_font = self.ui.pushButton_4.font()
            log_info(
                '[HighDPI诊断] 右侧栏按钮: '
                f'dpi={dpi_ratio:.3f}, window={self.width()}x{self.height()}, '
                f'button={self.ui.pushButton_4.width()}x{self.ui.pushButton_4.height()}, '
                f'system_scale={self.screen_scale_percent}%, '
                f'compensated_font={self._sidebar_compensated_font_size}'
                f'{self._sidebar_compensated_font_unit}, '
                f'font_point={today_font.pointSizeF():.3f}, '
                f'font_pixel={today_font.pixelSize()}, '
                f'sizeHint={self.ui.pushButton_4.sizeHint().width()}x'
                f'{self.ui.pushButton_4.sizeHint().height()}',
                force=True,
            )
            self._sidebar_button_dpi_logged = True
            button = self.ui.pushButton_4
            screen_height = button.screen().geometry().height()
            ratio = button.devicePixelRatioF()
            metrics = QtGui.QFontMetricsF(today_font, button)
            em_height = (today_font.pixelSize() if today_font.pixelSize() > 0
                         else today_font.pointSizeF() * button.logicalDpiY() / 72)
            glyph_height = metrics.tightBoundingRect(button.text()).height()
            # Screen-height fractions express visual size on equal-height displays.
            def visual_height(value):
                return (f'{value * ratio:.2f}px, '
                        f'占屏高={value / screen_height:.3%}, '
                        f'1600+150%基准等效={value / screen_height * 1600:.2f}px')
            log_info(
                '[HighDPI视觉尺寸] 右侧栏按钮: '
                f'屏幕像素高度={screen_height * ratio:.0f}px; '
                f'按钮高度=[{visual_height(button.height())}]; '
                f'字体em高度=[{visual_height(em_height)}]; '
                f'字形包围框高度=[{visual_height(glyph_height)}]; '
                f'文字={button.text()!r}',
                force=True,
            )

        # Settings and home pages own their scroll/layout geometry.  The host
        # no longer rewrites their minimum heights on every resize.

    # ============================================================
    # 指挥中心模式
    # ============================================================

    _MAIN_BTN_NAMES = [
        'pushButton_4', 'pushButton_3', 'pushButton', 'pushButton_5',
        'pushButton_12', 'pushButton_6', 'pushButton_singleplayer',
                ]

    def _enter_commander_center(self):
        """进入指挥中心模式，功能按钮替换主界面对应槽位。"""
        if getattr(self, 'first_run', '0') == '1':
            QMessageBox.information(self, '提示', '游戏数据不完整，请先安装游戏。')
            return
        self.sound_play()
        self._commander_mode = True

        # 确保指挥官按钮样式与主按钮当前主题一致
        self._sync_commander_button_styles()

        # 隐藏主菜单侧边栏按钮（含指挥中心入口按钮自身）
        for name in self._MAIN_BTN_NAMES:
            btn = getattr(self.ui, name, None)
            if btn:
                btn.hide()
        if hasattr(self, '_commander_btn') and self._commander_btn:
            self._commander_btn.hide()
        # 显示指挥官子按钮；它们已经位于对应的布局槽位。
        for btn in self._commander_sub_btns.values():
            btn.show()
        self._commander_return_btn.show()
        self._set_commander_sidebar_spacing(True)

        # 左边切换到默认图页面（tab_2 首页）
        self._main_stack.setCurrentIndex(0)
        self.ui.tabWidget.setCurrentIndex(0)  # 首页

        self._apply_sidebar_button_dpi_compensation()
        # DPI compensation can invalidate the sidebar layout; reapply the
        # command-center arrangement after the buttons have their final size.
        self._set_commander_sidebar_spacing(True)

    def _exit_commander_center(self):
        """退出指挥中心模式，恢复主菜单侧边栏"""
        self.sound_play()
        self._commander_mode = False

        # 显示主菜单侧边栏按钮
        for name in self._MAIN_BTN_NAMES:
            btn = getattr(self.ui, name, None)
            if btn:
                btn.show()
        if hasattr(self, '_commander_btn') and self._commander_btn:
            self._commander_btn.show()
        # 隐藏指挥官子按钮
        for btn in self._commander_sub_btns.values():
            btn.hide()
        self._commander_return_btn.hide()
        self._set_commander_sidebar_spacing(False)

        # 回到主菜单
        self._main_stack.setCurrentIndex(0)
        self.ui.tabWidget.setCurrentIndex(0)
        self._apply_sidebar_button_dpi_compensation()

    def _set_commander_sidebar_spacing(self, enabled):
        """Keep the command-center buttons separated by equal vertical gaps."""
        layout = getattr(self, '_commander_sidebar_layout', None)
        if layout is None:
            return
        if enabled:
            # The original sidebar has a different number of spacers between
            # the reused button slots. Remove them so every command-center
            # button pair is separated by the same layout spacing.
            for _, item in reversed(getattr(self, '_commander_spacer_items', ())):
                if layout.indexOf(item) >= 0:
                    layout.takeAt(layout.indexOf(item))
            layout.setSpacing(20)
            return_index = layout.indexOf(self._commander_return_btn)
            if return_index >= 0 and self._commander_bottom_stretch is None:
                self._commander_bottom_stretch = QtWidgets.QSpacerItem(
                    0, 0, QtWidgets.QSizePolicy.Minimum,
                    QtWidgets.QSizePolicy.Expanding)
                layout.insertItem(return_index, self._commander_bottom_stretch)
        else:
            bottom_stretch = getattr(self, '_commander_bottom_stretch', None)
            if bottom_stretch is not None and layout.indexOf(bottom_stretch) >= 0:
                layout.takeAt(layout.indexOf(bottom_stretch))
            self._commander_bottom_stretch = None
            layout.setSpacing(getattr(self, '_commander_sidebar_spacing', -1))
            for index, item in getattr(self, '_commander_spacer_items', ()):
                layout.insertItem(min(index, layout.count()), item)
        layout.invalidate()
        layout.activate()

    def _create_embed_page(self, widget, embed_layout, embed_page, title_text, back_text='← 返回指挥中心', extra_buttons=None):
        """通用方法：将一个独立窗口嵌入 QStackedWidget 页面。
        对 QMainWindow 会自动提取其 centralWidget 嵌入。
        extra_buttons: 可选，[(按钮文字, 点击回调), ...]，追加到返回按钮右侧。"""
        from PyQt5.QtWidgets import QMainWindow

        embedded_mode = getattr(widget, 'set_embedded_mode', None)
        if callable(embedded_mode):
            embedded_mode(True)

        # 在清除布局前，先把上次嵌入的内容抢救出来，防止被 Qt 一同销毁
        saved_content = None
        for i in range(embed_layout.count()):
            item = embed_layout.itemAt(i)
            if item and item.widget():
                old_container = item.widget()
                old_cl = old_container.layout()
                if old_cl and old_cl.count() >= 2:
                    # 第一项是 top_bar，第二项是嵌入内容
                    content_item = old_cl.itemAt(1)
                    if content_item and content_item.widget():
                        saved_content = content_item.widget()
                        saved_content.setParent(None)  # 解除父子关系，防止跟旧容器一起销毁

        # 清除旧内容
        self._clear_layout(embed_layout)

        # 如果抢救出了内容且 widget 是 QMainWindow，恢复其 centralWidget
        if saved_content is not None and isinstance(widget, QMainWindow):
            widget.setCentralWidget(saved_content)

        supports_shared_background = callable(
            getattr(widget, 'paint_shared_background', None))
        container = (_SharedBackgroundContainer(widget)
                     if supports_shared_background else QWidget())
        is_multiplayer_page = (
            embed_page is getattr(self, '_multiplayer_embed_page', None)
        )
        if is_multiplayer_page or supports_shared_background:
            # The multiplayer room paints optionsbg.png itself.  A solid
            # embed surface here would cover an embedded page's own background.
            container.setStyleSheet('background-color: transparent;')
            embed_page.setStyleSheet('background-color: transparent;')
            container.setAutoFillBackground(False)
            embed_page.setAutoFillBackground(False)
        else:
            container.setStyleSheet(
                'background-color: #0d0d1a;'  # 与原窗口深色主题匹配，防止白底露出
            )
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)

        # 顶部返回栏
        top_bar = (_SharedBackgroundTopBar(widget, container)
                   if supports_shared_background else QWidget())
        top_bar.setFixedHeight(36)
        top_bar.setStyleSheet(
            ('background: transparent; border-bottom: 1px solid #800000;'
             if supports_shared_background else
             'background-color: #1a0000; border-bottom: 1px solid #800000;'))
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(10, 0, 10, 0)
        top_layout.setSpacing(6)

        back_btn = QPushButton(back_text)
        back_btn.setFixedHeight(32)
        back_btn.setStyleSheet(
            'QPushButton { color: #FFD400; background: transparent;'
            ' border: 1px solid #800000; border-radius: 3px;'
            ' font: 11pt "Microsoft YaHei"; padding: 2px 12px; }'
            'QPushButton:hover { background: #330000; }')

        # Embedded pages may temporarily replace the destination of this
        # existing button (the battle timeline returns to the record page).
        # Keep the button owned by the embed container so pages never create
        # duplicate top-left navigation controls.
        def _embedded_back_clicked():
            target = getattr(widget, '_embedded_back_target', None)
            if callable(target):
                target()
            else:
                self._main_stack.setCurrentIndex(0)

        back_btn.clicked.connect(_embedded_back_clicked)
        widget._embedded_back_btn = back_btn
        widget._embedded_default_back_target = lambda: self._main_stack.setCurrentIndex(0)
        widget._embedded_back_target = widget._embedded_default_back_target
        top_layout.addWidget(back_btn)
        top_layout.addStretch()

        # 可选：在返回按钮右侧追加额外操作按钮（如 WIKI 同步/发布）
        if extra_buttons:
            widget._wiki_action_buttons = []
            # 状态管理通过 embed_page 查找按钮；保留同一列表引用，避免
            # 按钮实际挂在内容 widget 上而外层页面扫描不到。
            embed_page._wiki_action_buttons = widget._wiki_action_buttons
            for text, slot in extra_buttons:
                extra_btn = QPushButton(text)
                extra_btn.setStyleSheet(
                    'QPushButton { color: #FFD400; background: transparent;'
                    ' border: 1px solid #800000; border-radius: 3px;'
                    ' font: 10pt "Microsoft YaHei"; padding: 2px 12px; }'
                    'QPushButton:hover { background: #330000; }'
                    'QPushButton:disabled { color: #666666; background: #151515;'
                    ' border-color: #444444; }')
                extra_btn.clicked.connect(slot)
                top_layout.addWidget(extra_btn)
                widget._wiki_action_buttons.append((text, extra_btn))
                log_info(
                    f'[WAWlauncher.py] WIKI按钮创建: page={id(widget)} text={text!r} button={id(extra_btn)}',
                    force=True)

        container_layout.addWidget(top_bar)
        if supports_shared_background:
            widget._embedded_background_top_offset = top_bar.height()

        # 嵌入内容：QMainWindow 提取 centralWidget，其他直接嵌入
        if isinstance(widget, QMainWindow):
            content = widget.centralWidget()
            if content is None:
                content = widget
            widget.setWindowFlags(Qt.Widget)
            content.setParent(container)
            if supports_shared_background:
                # QStackedWidget/QScrollArea use the platform palette unless
                # this is disabled explicitly.  That opaque surface would
                # otherwise cover the MIX image painted by the container.
                content.setAutoFillBackground(False)
                content.setAttribute(Qt.WA_TranslucentBackground)
            # setWindowFlags 可能触发 Qt 内部重建，导致样式表丢失；
            # 重新应用原 QMainWindow 的样式表，并将 QMainWindow 选择器
            # 替换为对 centralWidget 生效的通用选择器，确保背景色不丢失。
            main_style = widget.styleSheet()
            if main_style:
                widget.setStyleSheet('')
                widget.setStyleSheet(main_style)
                # 把 QMainWindow { ... } 改为对 content 也生效
                content.setStyleSheet(
                    main_style.replace('QMainWindow', 'QWidget#embedContent') +
                    'QStackedWidget#embedContent { background: transparent; }')
                content.setObjectName('embedContent')
            container_layout.addWidget(content, 1)
        else:
            content = widget
            widget.setWindowFlags(Qt.Widget)
            widget.setParent(container)
            # setWindowFlags 可能触发 Qt 内部重建，强制重新应用样式表
            current_style = widget.styleSheet()
            if current_style:
                widget.setStyleSheet('')
                widget.setStyleSheet(current_style)
            container_layout.addWidget(widget, 1)

        embed_layout.addWidget(container)

        if (callable(getattr(widget, 'apply_visual_metrics', None))
                and callable(getattr(widget, 'relayout_for_size', None))):
            dispatcher = getattr(content, 'visual_dispatcher', None)
            if dispatcher is None:
                dispatcher = PageHostDispatcher(content, widget)
                content.visual_dispatcher = dispatcher
            metrics = getattr(self, '_theme_metrics', None)
            if metrics is not None:
                dispatcher.set_metrics(metrics)

        # The record window owns the page stack but the launcher owns the
        # actual top-left button. Reset it to the normal record destination
        # whenever the embedded page is recreated.
        if hasattr(widget, '_set_record_navigation'):
            widget._set_record_navigation()

    def _embed_hologlobe(self):
        if not HOLOGLOBE_ENABLED:
            return
        from launcher_lib.ui.hologlobe import Hologlobe

        if not hasattr(self, '_hologlobe_page'):
            self._hologlobe_page = QWidget()
            layout = QVBoxLayout(self._hologlobe_page)
            layout.setContentsMargins(0, 0, 0, 0)
            self._main_stack.addWidget(self._hologlobe_page)
            globe = Hologlobe(self.country_mapping, introductions=self.country_introductions)
            self._hologlobe = globe
            globe.startRequested.connect(self.start_singleplayer)
            self._create_embed_page(globe, layout,
                                    self._hologlobe_page, '全球全息投影')
        self._refresh_globe_battles()
        self._main_stack.setCurrentWidget(self._hologlobe_page)

    def _refresh_globe_battles(self):
        globe = getattr(self, '_hologlobe', None)
        if globe is None:
            return
        window = self.record_system_window
        names = {info['eng'].casefold(): name for name, info in self.country_mapping.items()}
        counts = {}
        seen = set()
        for rows, country_field, time_field in (
            (getattr(window, '_cloud_slim_stats_records', None), 'c', 't'),
            (getattr(window, 'all_data', None), 'country', 'start_game_time'),
        ):
            for row in rows or ():
                key = window._country_key(row.get(country_field)).casefold()
                name = names.get(key)
                timestamp = row.get(time_field)
                if not name or (timestamp and timestamp in seen):
                    continue
                counts[name] = counts.get(name, 0) + 1
                if timestamp:
                    seen.add(timestamp)
        globe.set_battle_counts(counts)

    def _embed_map_editor(self, entry=None):
        """Create the editor only when requested; reuse the standard return bar."""
        if not MAP_EDITOR_ENABLED:
            return
        from launcher_lib.ui.map_editor_page import MapEditorPage
        if not isinstance(entry, dict):
            entry = None
        origin = self._main_stack.currentWidget()
        page = getattr(self, '_map_editor_page', None)
        if page is None:
            page = self._map_editor_page = MapEditorPage(self.realpath)
            wrapper = self._map_editor_embed_page = QWidget()
            layout = QVBoxLayout(wrapper)
            wrapper.setObjectName("mapEditorFrame")
            wrapper.setStyleSheet("#mapEditorFrame { background: #181215; border: 2px solid #84332b; }")
            layout.setContentsMargins(5, 5, 5, 5)
            layout.setSpacing(0)
            self._main_stack.addWidget(wrapper)
            self._create_embed_page(page, layout, wrapper, '地图编辑器')
        else:
            page.stop()
        if origin is self._map_editor_embed_page:
            origin = self._main_menu_page
        page._embedded_back_btn.setText('← 返回单人游戏' if entry else '← 返回指挥中心')
        page._embedded_back_btn.setToolTip('返回会关闭地图编辑器，请先保存地图。')
        page._embedded_back_target = lambda: self._main_stack.setCurrentWidget(origin)
        self._main_stack.setCurrentWidget(self._map_editor_embed_page)
        page.open_entry(entry)

    def _embed_personal_center(self):
        """嵌入个人中心"""
        self.sound_play()
        try:
            self._open_personal_center_embedded()
        except Exception as e:
            log_error(f'[WAWlauncher.py] _embed_personal_center: {e}')
            logging.critical(traceback.format_exc())

    def _open_personal_center_embedded(self):
        """嵌入版本的个人中心打开逻辑（复制自 kanbanniang_mixin 并改为嵌入）

        优化：先用本地数据立即渲染并嵌入显示，云端进度/战绩后台异步同步，
        避免网络慢时界面卡顿、点击无反应。
        """
        try:
            if hasattr(self, 'kbn_frame'):
                self.kbn_frame.hide()
            if self.record_system_window is None:
                self._show_kbn_tip('请先完成首次安装，个人中心功能即可使用~')
                return
            win = self.record_system_window
            if win is None:
                return

            extra = getattr(self, 'extra_info', {})
            if extra and not win._info_data.get('97mix'):
                win.update_info_data(extra)
            _dn = self.user_config.get('display_name', '')
            if _dn and hasattr(win, 'update_display_name'):
                win.update_display_name(_dn)
            if hasattr(win, '_load_avatar'):
                win._load_avatar()

            # 嵌入并立即显示（本地数据），让用户马上看到反馈
            self._create_embed_page(win, self._personal_center_embed_layout,
                                    self._personal_center_embed_page, '个人战绩')
            self._main_stack.setCurrentIndex(2)

        except Exception as e:
            log_error(f'[WAWlauncher.py] _open_personal_center_embedded: {e}')
            logging.critical(traceback.format_exc())

    def _embed_waw_database(self):
        """嵌入WAW数据库"""
        self.sound_play()
        try:
            if hasattr(self, 'kbn_frame'):
                self.kbn_frame.hide()
            win = self.waw_database_window
            if win is None:
                self._show_kbn_tip('请先完成首次安装，数据库功能即可使用~')
                return
            self._create_embed_page(win, self._waw_db_embed_layout,
                                    self._waw_db_embed_page, 'WAW数据库')
            self._main_stack.setCurrentIndex(4)
        except Exception as e:
            log_error(f'[WAWlauncher.py] _embed_waw_database: {e}')

    def _embed_waw_wiki(self):
        """在内嵌浏览器中展示独立 WIKI 网页。"""
        self.sound_play()
        if hasattr(self, 'kbn_frame'):
            self.kbn_frame.hide()
        webview = QWebEngineView()
        from PyQt5.QtCore import QUrl
        webview.setUrl(QUrl(WIKI_EXTERNAL_URL))
        self._create_embed_page(
            webview, self._waw_wiki_embed_layout,
            self._waw_wiki_embed_page, 'WAW WIKI')
        self._main_stack.setCurrentIndex(5)

    def _embed_waw_intro(self):
        """以与 WAW WIKI 相同的内嵌浏览器展示详细介绍。"""
        self.sound_play()
        if hasattr(self, 'kbn_frame'):
            self.kbn_frame.hide()
        webview = QWebEngineView()
        from PyQt5.QtCore import QUrl
        webview.setUrl(QUrl('https://docs.qq.com/doc/DU1pKbVZ6UUdTbU9B'))
        self._create_embed_page(
            webview, self._waw_intro_embed_layout,
            self._waw_intro_embed_page, 'WAW详细介绍')
        self._main_stack.setCurrentWidget(self._waw_intro_embed_page)

    def _embed_waw_global_data(self):
        """嵌入 WAW 总体数据页面。"""
        self.sound_play()
        try:
            if hasattr(self, 'kbn_frame'):
                self.kbn_frame.hide()
            win = self.waw_global_data_window
            if win is None:
                return
            win.load_data(getattr(self, 'global_battle_data', []))
            self._create_embed_page(
                win, self._waw_global_embed_layout,
                self._waw_global_embed_page, 'WAW总体数据')
            self._main_stack.setCurrentIndex(6)
        except Exception as e:
            log_error(f'[WAWlauncher.py] _embed_waw_global_data: {e}')

    def _show_bulletin_in_commander(self):
        """Legacy bulletin callback; the Supabase-backed page is disabled."""
        return

    @property
    def waw_global_data_window(self):
        """懒加载总体数据窗口，避免启动时创建重量级界面。"""
        if self._waw_global_data_window is None:
            try:
                from launcher_lib.ui.waw_global_data_window import WawGlobalDataWindow
                self._waw_global_data_window = WawGlobalDataWindow(
                    rulesmd_value=self.rulesmd_value,
                    csf_value=self.csf_value,
                    map_value=self.map_value,
                )
            except Exception as e:
                log_error(f'[WAWlauncher.py] waw_global_data_window: 创建失败 - {e}')
                logging.critical(traceback.format_exc())
                return None
        return self._waw_global_data_window

    def closeEvent(self, event):
        editor = getattr(self, '_map_editor_page', None)
        if editor is not None:
            editor.stop()
        shutdown_started_at = time.perf_counter()

        def log_shutdown_timing(step, started_at):
            elapsed_ms = (time.perf_counter() - started_at) * 1000
            log_info(
                f'[ShutdownTiming] step={step} elapsed_ms={elapsed_ms:.1f}',
                force=True,
            )

        log_info('[WAWlauncher_1.32.py] closeEvent: 启动器关闭事件触发', force=True)
        # 保存强制窗口化设置
        step_started_at = time.perf_counter()
        with open(self.force_windowed_path, 'w') as f:
            if self.ui.checkBox.isChecked():
                f.write('1')
                self.user_config.set('force_windowed', 1)
            else:
                f.write('0')
                self.user_config.set('force_windowed', 0)
        
        # 保存无边框窗口设置
        if self.ui.checkBox_3.isChecked():
            self.user_config.set('enable_frameless_window', 1)
        else:
            self.user_config.set('enable_frameless_window', 0)
        log_shutdown_timing('save_window_settings', step_started_at)
        
        # 关闭时统一保存用户配置
        log_info('[WAWlauncher_1.32.py] closeEvent: 保存用户配置', force=True)
        step_started_at = time.perf_counter()
        self.user_config.save_if_dirty()
        log_shutdown_timing('save_user_config', step_started_at)

        # 仅清理当前目录的服务和网卡，避免关闭一份启动器影响同机另一份。
        step_started_at = time.perf_counter()
        try:
            from launcher_lib.core.helpers import cleanup_current_edge_resources_for_close
            cleanup_current_edge_resources_for_close()
        except Exception as exc:
            log_warning(f'[WAWlauncher_1.32.py] closeEvent: 联机资源清理失败 - {exc}')
        log_shutdown_timing('cleanup_current_edge_resources', step_started_at)
        
        step_started_at = time.perf_counter()
        if self.game_thread.isRunning():
            self.game_thread.stop()
        log_shutdown_timing('game_detect_thread_stop', step_started_at)

        # 直接终止后台线程，不等待（避免关闭时卡顿）
        step_started_at = time.perf_counter()
        for t in [self.my_thread, self.init_thread, self.detect_online_thread, self.online_thread]:
            try:
                if t is not None and t.isRunning():
                    t.quit()
                    t.terminate()
            except Exception as e:
                log_warning(f'[WAWlauncher_1.32.py] closeEvent: 终止线程时出错 - {e}')
        log_shutdown_timing('terminate_background_threads', step_started_at)

        # 关闭离线 WIKI 本地 HTTP 服务器
        step_started_at = time.perf_counter()
        log_shutdown_timing('wiki_server_shutdown', step_started_at)

        # 以防万一，恢复tmp文件
        step_started_at = time.perf_counter()
        base_name = self.paths.start_game_cn_exe
        tmp_name = base_name + '.tmp'
        if not os.path.exists(base_name) and os.path.exists(tmp_name):
            os.rename(tmp_name, base_name)
        log_shutdown_timing('restore_tmp_exe', step_started_at)

        # 关闭时检查是否有下载任务进行中
        step_started_at = time.perf_counter()
        if not self._game_update_closing_cleanup():
            log_shutdown_timing('update_download_guard', step_started_at)
            log_shutdown_timing('total_cancelled', shutdown_started_at)
            event.ignore()
            return
        log_shutdown_timing('update_download_guard', step_started_at)

        step_started_at = time.perf_counter()
        self._stop_score_breakdown_overlay()
        log_shutdown_timing('stop_score_overlay', step_started_at)

        step_started_at = time.perf_counter()
        if self.update_window is not None:
            self.update_window.close()
        if self.resolusion_setting_window is not None:
            self.resolusion_setting_window.close()
        if getattr(self, '_kanbanniang_initialized', False):
            self.kbn_label.close()
            if hasattr(self, 'kbn_frame'):
                self.kbn_frame.close()
        if hasattr(self, 'kbn_bubble') and self.kbn_bubble is not None:
            self.kbn_bubble.close()
        if self._record_system_window is not None:
            self._record_system_window.close()
        if self._kanbanniang_style_window is not None:
            self._kanbanniang_style_window.close()
        if self._style_change_window is not None:
            self._style_change_window.close()
        if self._waw_database_window is not None:
            self._waw_database_window.close()
        if self._waw_global_data_window is not None:
            self._waw_global_data_window.close()
        log_shutdown_timing('close_secondary_windows', step_started_at)

        step_started_at = time.perf_counter()
        if self._singleplayer_window is not None:
            try:
                self._singleplayer_window.game_start_requested.disconnect()
            except TypeError:
                pass
            self._singleplayer_window.close()
        log_shutdown_timing('close_singleplayer_window', step_started_at)

        step_started_at = time.perf_counter()
        if self._multiplayer_window is not None:
            try:
                self._multiplayer_window.game_start_requested.disconnect()
            except TypeError:
                pass
            self._multiplayer_window.close()
        log_shutdown_timing('close_multiplayer_window', step_started_at)
        log_shutdown_timing('total', shutdown_started_at)
        log_info('[WAWlauncher_1.32.py] closeEvent: 启动器关闭完成', force=True)

    # ============================================================
    # 核心工具方法（保留在主文件）
    # ============================================================

    def read_file(self, filename, single=False):
        """尝试多种编码读取文本文件，返回内容或 None"""
        # 优先 utf-8，其次 gbk（gb2312 是其子集，无需单独列出），最后 windows-1252 兜底
        encodings = ['utf-8', 'gbk', 'windows-1252']
        for enc in encodings:
            try:
                with open(filename, 'r', encoding=enc, errors='strict') as f:
                    return f.readline() if single else f.readlines()
            except (UnicodeDecodeError, LookupError):
                logging.warning(f'编码 {enc} 读取 {filename} 失败，尝试下一种编码...')
            except Exception as e:
                logging.error(f'读取文件 {filename} 出错: {repr(e)}')
                return None
        logging.error(f'所有编码均无法读取文件: {filename}')
        return None

    def box(self):
        box_text = f"遇到问题，无法连接服务器，请尝试以下操作：\n1. 请检查网络是否畅通，若网络畅通，请重启启动器多次尝试\n2. 请插上网线后再次尝试，WIFI不稳定容易导致下载失败\n3. 请关闭游戏加速器、VPN、第三方局域网平台，并重启电脑\n4. 请在下载游戏时，不要连接世界战火的多人联机服务器\n5. 部分网吧的网络环境设置特殊，无法下载\n6. 部分网络运营商(比如北京移动)不友好，无法下载\n7. 若多次下载失败，可以尝试更换网络下载(比如手机热点)\n8. 若仍然无法解决，请通过群文件中的导航页，在网盘中下载解压缩包版本"
        QMessageBox.information(
                        self, "网络无法连接", box_text)


_module_import_duration = time.perf_counter() - _launch_perf_start


if __name__ == '__main__':

    # ---- 全局异常钩子：确保任何未捕获的异常都记录到报错文档 ----
    def _global_exception_hook(exc_type, exc_value, exc_tb):
        """全局异常钩子，捕获所有未处理的异常并写入日志"""
        import traceback as _tb
        error_text = ''.join(_tb.format_exception(exc_type, exc_value, exc_tb))
        # PyInstaller 的 windowed 程序没有控制台，sys.stderr 可能为 None。
        # 优先使用当前 stderr，否则使用原始 stderr；两者都不可用时仅写日志。
        error_stream = getattr(sys, 'stderr', None) or getattr(sys, '__stderr__', None)
        if error_stream is not None:
            try:
                error_stream.write(error_text)
                error_stream.flush()
            except Exception:
                pass
        logging.critical(f'[全局未捕获异常] {exc_type.__name__}: {exc_value}')
        logging.critical(error_text)
        # 同时输出到 stderr（方便调试）
        default_hook = getattr(sys, '__excepthook__', None)
        if callable(default_hook) and default_hook is not _global_exception_hook:
            try:
                default_hook(exc_type, exc_value, exc_tb)
            except Exception:
                pass

    sys.excepthook = _global_exception_hook

    def _thread_exception_hook(args):
        """将后台线程中的未捕获异常也输出到终端和日志。"""
        _global_exception_hook(args.exc_type, args.exc_value, args.exc_traceback)

    threading.excepthook = _thread_exception_hook

    # ---- PyQt5 未处理异常钩子（信号槽中的异常不会触发 sys.excepthook） ----
    def _qt_message_handler(msg_type, context, msg):
        """Qt 消息处理器，捕获 Qt 内部的警告和错误"""
        if msg_type == QtCore.QtCriticalMsg or msg_type == QtCore.QtFatalMsg:
            logging.critical(f'[Qt Critical] {msg} (file: {context.file}, line: {context.line})')
        elif msg_type == QtCore.QtWarningMsg:
            logging.warning(f'[Qt Warning] {msg}')

    QtCore.qInstallMessageHandler(_qt_message_handler)

    if windll is not None and not is_admin():
        windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, " ".join(sys.argv), None, 1)
        sys.exit(0)
    logging.info("启动器正在以管理员权限运行，您无需手动申请管理员")

    # 必须在创建 QApplication 前设置。启用后，Qt 的窗口、控件和屏幕
    # geometry 均使用逻辑像素；图片资源按设备像素比选择高分辨率版本。
    QApplication.setHighDpiScaleFactorRoundingPolicy(
      QtCore.Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    try:
        from launcher_lib.ui.startup_intro import play_startup_intro
        startup_intro = play_startup_intro()
        paths = PathConfig()
        window = Window(paths=paths)
        # Keep the launcher hidden until the startup artwork has faded and closed.
        startup_intro.handoff_to(window)
        shown_at = time.time()
        window._timings['total_to_show'] = time.perf_counter() - _launch_perf_start
        if _frozen_process_start_time is not None:
            window._timings['frozen_process_to_show'] = (
                shown_at - _frozen_process_start_time
            )
        window.print_timing_stats()
        from launcher_lib.core.performance_diagnostics import monitor_ui_responsiveness
        monitor_ui_responsiveness(app)
        sys.exit(app.exec_())
    except Exception as e:
        error_text = traceback.format_exc()
        sys.stderr.write(error_text)
        sys.stderr.flush()
        error_msg(e)
        logging.error(e)
        logging.error(error_text)

