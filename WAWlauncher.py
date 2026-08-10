# -*- coding: utf-8 -*-
import time
# === 启动耗时统计：记录程序入口时间 ===
_launch_start_time = time.time()

import os
import sys
import subprocess
import logging
import time
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s %(levelname)s %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S',  # 返回2016/05/26 03:12:56 PM
                    filename='报错文档.txt',
                    filemode='w' #默认为a
                    )

import traceback
import threading
from ctypes import windll   
from launcher_lib.ui.dialog import (
    set_context_dialog,
)
from launcher_lib.core.threads import set_context_threads

from launcher_lib.core.config import PathConfig
from launcher_lib.core.user_config import UserConfig
from launcher_lib.core.helpers import (
    set_context,
    error_msg,
    subrun,
    is_admin,
)
from launcher_lib.core.logger import (
    set_logging_level,
    log_info,
    log_error,
    log_warning,
)
from launcher_lib.core.bulletin_mixin import BulletinMixin
# Mixin 模块导入
from launcher_lib.ui.kanbanniang_mixin import KanbanniangMixin
from launcher_lib.ui.country_mixin import CountryMixin
from launcher_lib.ui.style_mixin import StyleMixin
from launcher_lib.core.version_mixin import VersionMixin
from launcher_lib.core.game_mixin import GameMixin
from launcher_lib.core.music_mixin import MusicMixin
from launcher_lib.core.init_mixin import InitMixin


if hasattr(sys, 'frozen'):
    os.environ['PATH'] = sys._MEIPASS + ";" + os.environ['PATH']

from PyQt5 import QtCore, QtGui
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtWidgets import (QApplication, QMainWindow, QMessageBox, QWidget,
                             QHBoxLayout, QVBoxLayout, QPushButton, QLabel)

_translate = QtCore.QCoreApplication.translate

DEBUG = False

class Window(InitMixin, KanbanniangMixin, CountryMixin, StyleMixin,
             VersionMixin, GameMixin, MusicMixin, BulletinMixin, QMainWindow):
    def __init__(self, paths=None, parent=None, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        # === 模块耗时统计 ===
        self._timings = {}
        self._timings['0_imports'] = time.time() - _launch_start_time
        self._tick = time.time()  # 记录 init 开始时间
        # ====================
        log_info('[WAWlauncher_1.32.py] Window.__init__: 启动器主窗口初始化开始', force=True)

        # ---- 加载路径配置 ----
        self.paths = paths or PathConfig()
        log_info('[WAWlauncher_1.32.py] Window.__init__: 路径配置加载完成', force=True)

        # ---- 初始化用户配置 ----
        self.user_config = UserConfig(self.paths)
        self.user_config.load()
        
        # ---- 设置日志详细程度 ----
        logging_level = self.user_config.get('logging_level', 'simple')
        set_logging_level(logging_level)
        log_info(f'[WAWlauncher_1.32.py] Window.__init__: 日志级别设置为 {logging_level}', force=True)

        # ---- 无边框窗口 + 自定义标题栏 ----
        log_info('[WAWlauncher_1.32.py] Window.__init__: 开始设置无边框窗口')
        self._setup_frameless_window()
        log_info('[WAWlauncher_1.32.py] Window.__init__: 无边框窗口设置完成')
        self._timings['0a_config_and_frameless'] = time.time() - self._tick; self._tick = time.time()

        # ---- 注入上下文：将 self 传递给各模块 ----
        log_info('[WAWlauncher_1.32.py] Window.__init__: 开始注入上下文到各模块')
        set_context_threads(window_obj=self)
        set_context(window_obj=self)
        set_context_dialog(window_obj=self)
        from launcher_lib.ui.subwindows import set_context_subwindows
        set_context_subwindows(window_obj=self)
        log_info('[WAWlauncher_1.32.py] Window.__init__: 上下文注入完成')
        self._timings['0b_context_injection'] = time.time() - self._tick; self._tick = time.time()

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
        self._timings['2_paths_and_mappings'] = time.time() - self._tick; self._tick = time.time()

        # 第3步：获取屏幕分辨率和 DPI 缩放信息
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤3] 开始获取屏幕分辨率和DPI')
        self._init_screen_and_dpi()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤3] 屏幕分辨率和DPI获取完成')
        self._timings['3_screen_and_dpi'] = time.time() - self._tick; self._tick = time.time()

        # 第4步：读取基础配置（base_lst），初始化 tap 提示信息
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤4] 开始读取基础配置')
        self._init_base_config()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤4] 基础配置读取完成')
        self._timings['4_base_config'] = time.time() - self._tick; self._tick = time.time()

        # 第5步：创建 UI 组件（主界面、更新窗口、分辨率设置窗口等）
        #   依赖：rulesmd_value, csf_value, artmd_value, map_value（来自第1步）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤5] 开始创建UI组件', force=True)
        ui_started_at = time.perf_counter()
        self._init_ui_components()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤5] UI组件创建完成', force=True)
        self._timings['5_ui_components'] = time.perf_counter() - ui_started_at
        self._tick = time.time()

        # 第5.1步：仅添加留言板固定索引占位页，控件在点击或显示后预加载。
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤5.1] 初始化留言板占位页')
        self._init_bulletin_placeholder()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤5.1] 留言板占位页初始化完成')
        self._timings['5.1_bulletin'] = time.time() - self._tick; self._tick = time.time()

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
        self.ui.checkBox_3.stateChanged.connect(self._on_frameless_window_changed)

        # 第5.5步：安装自定义标题栏（必须在 setupUi 之后）
        if self.user_config.get('enable_frameless_window', 1):
            self._install_title_bar()
        self._timings['5.5_title_bar'] = time.time() - self._tick; self._tick = time.time()

        # 第6步：看板娘依赖 MIX，随 MIX 完成后再初始化，不阻塞首屏。
        self._kanbanniang_initialized = False
        self._timings['6_kanbanniang'] = 0

        # 第7步：初始化联机服务器配置和控制选项
        #   依赖：ui（来自第5步）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤7] 开始初始化联机服务器配置')
        self._init_server_and_controls()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤7] 联机服务器配置完成')
        self._timings['7_server_controls'] = time.time() - self._tick; self._tick = time.time()

        # 第8步：绑定 UI 事件信号与槽函数
        #   依赖：ui, update_window, resolusion_setting_window（来自第5步）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤8] 开始绑定UI事件')
        self._init_event_bindings()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤8] UI事件绑定完成')
        self._timings['8_event_bindings'] = time.time() - self._tick; self._tick = time.time()

        # 第9步：检测游戏版本、设置分辨率、判断是否首次运行
        #   依赖：inifile_path（来自第2步）, ui（来自第5步）,
        #         width/height（来自第3步）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤9] 开始检测游戏版本和分辨率')
        self._init_version_and_resolution()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤9] 游戏版本和分辨率检测完成')
        self._timings['9_version_resolution'] = time.time() - self._tick; self._tick = time.time()

        # 第10步：加载 UI 主题样式和音效设置
        #   依赖：ui（来自第5步）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤10] 开始加载UI主题和音效')
        self._init_style_and_sound()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤10] UI主题和音效加载完成')
        self._timings['10_style_and_sound'] = time.time() - self._tick; self._tick = time.time()

        # 第10.5步：应用窗口风格主题
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤10.5] 开始应用窗口风格主题')
        self.apply_window_theme()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤10.5] 窗口风格主题应用完成')
        self._timings['10.5_window_theme'] = time.time() - self._tick; self._tick = time.time()

        # 第11步：初始化媒体播放器和首页内容（今日推荐国家等）
        #   依赖：width/height（来自第3步）, first_run（来自第9步）,
        #         init_today_country（CountryMixin）, style_change（StyleMixin）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤11] 开始初始化媒体播放器和首页')
        self._init_media_and_homepage()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤11] 媒体播放器和首页初始化完成')
        self._timings['11_media_and_homepage'] = time.time() - self._tick; self._tick = time.time()

        # 第12步：构建单位数据字典，启动后台线程（联机检测、游戏检测等）
        #   依赖：rulesmd_value, csf_value（来自第1步）, ui（来自第5步）
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤12] 开始构建数据字典和启动后台线程', force=True)
        self._init_data_and_threads()
        log_info('[WAWlauncher_1.32.py] Window.__init__: [步骤12] 数据字典和后台线程启动完成', force=True)
        self._timings['12_data_and_threads'] = time.time() - self._tick; self._tick = time.time()
        
        self._timings['total_init'] = time.time() - _launch_start_time
        log_info('[WAWlauncher_1.32.py] Window.__init__: 启动器主窗口初始化完成！', force=True)

    def showEvent(self, event):
        super().showEvent(event)
        if not getattr(self, '_post_show_started', False):
            self._post_show_started = True
            # 先把首帧交给事件循环绘制，再预加载今日推荐。用户若在此之前
            # 点击“今日推荐”，button3 会通过同一幂等方法立即完成加载。
            QtCore.QTimer.singleShot(
                0,
                lambda: self._ensure_today_recommendation_loaded(source='preload'),
            )
            # 留言板使用自己的状态与定时器，不依赖今日推荐或 MIX 是否完成。
            QtCore.QTimer.singleShot(
                80,
                lambda: self._ensure_bulletin_loaded(source='preload'),
            )
            # Game Help has independent state and can race safely with button2.
            QtCore.QTimer.singleShot(
                160,
                lambda: self._ensure_game_help_loaded(source='preload'),
            )
            self._start_deferred_mix_loading()
            # 让 MIX/单人窗口预加载先完成，更新窗口随后再创建，避免两个重型
            # UI 构造任务在同一首帧事件循环中互相重入。
            QtCore.QTimer.singleShot(100, self._preload_update_window)

    # ============================================================
    # 启动耗时统计
    # ============================================================

    def print_timing_stats(self):
        """打印启动耗时统计到日志和控制台"""
        import time as _time
        lines = []
        lines.append('=' * 60)
        lines.append('  启动耗时统计 (从双击到界面显示)')
        lines.append('=' * 60)
        lines.append(f'  {"模块":<35} {"耗时":>10}')
        lines.append('-' * 60)
        total = 0.0
        order = [
            ('0_imports', '0. 导入模块'),
            ('0a_config_and_frameless', '0a. 配置加载+无边框窗口'),
            ('0b_context_injection', '0b. 上下文注入'),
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
            ('5f_child_window_state', '   5f. 子窗口状态初始化'),
            ('5.1_bulletin', '5.1 留言板页面'),
            ('5.5_title_bar', '5.5 自定义标题栏'),
            ('6_kanbanniang', '6. 看板娘系统'),
            ('7_server_controls', '7. 联机服务器配置'),
            ('8_event_bindings', '8. UI 事件绑定'),
            ('9_version_resolution', '9. 版本和分辨率检测'),
            ('10_style_and_sound', '10. UI主题和音效'),
            ('10.5_window_theme', '10.5 窗口风格主题'),
            ('11_media_and_homepage', '11. 媒体播放器和首页'),
            ('12_data_and_threads', '12. 数据字典和后台线程'),
        ]
        detail_keys = {
            '5a_demo128_import', '5b_ui_instance', '5c_setup_ui',
            '5d_lazy_page_state', '5e_layout_scaling', '5f_child_window_state',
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
        lines.append(f'  {"从双击到show()完成":<35} {show_total:>8.2f}s')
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
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground, False)

        # 拖动相关变量
        self._drag_pos = None
        self._is_maximized = False
        
        # 窗口边缘拖拽调整大小相关变量
        self._resize_direction = None
        self._resize_start_pos = None
        self._resize_start_geometry = None
        self._border_width = 5  # 边缘检测宽度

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
        title_layout.addWidget(self.title_label)

        title_layout.addStretch()

        # 最小化按钮
        self.btn_minimize = QPushButton("\ue921", self.title_bar)  # Segoe MDL2 最小化图标
        self.btn_minimize.setObjectName("btnMinimize")
        self.btn_minimize.setToolTip("最小化")
        self.btn_minimize.clicked.connect(self.showMinimized)
        title_layout.addWidget(self.btn_minimize)

        # 最大化/还原按钮
        self.btn_maximize = QPushButton("\ue922", self.title_bar)  # Segoe MDL2 最大化图标
        self.btn_maximize.setObjectName("btnMaximize")
        self.btn_maximize.setToolTip("最大化")
        self.btn_maximize.clicked.connect(self._toggle_maximize)
        title_layout.addWidget(self.btn_maximize)

        # 关闭按钮
        self.btn_close = QPushButton("\ue8bb", self.title_bar)  # Segoe MDL2 关闭图标
        self.btn_close.setObjectName("btnClose")
        self.btn_close.setToolTip("关闭")
        self.btn_close.clicked.connect(self.close)
        title_layout.addWidget(self.btn_close)

        # 将标题栏插入到主窗口的最顶部
        # 需要在 setupUi 之后调用，所以先保存引用
        self._title_bar_installed = False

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
        log_info('[WAWlauncher_1.32.py] _install_title_bar: 自定义标题栏安装完成')

    def _toggle_maximize(self):
        """切换最大化/还原"""
        if self.isMaximized():
            self.showNormal()
            self.btn_maximize.setText("\ue922")  # 最大化图标
            self.btn_maximize.setToolTip("最大化")
        else:
            self.showMaximized()
            self.btn_maximize.setText("\ue923")  # 还原图标
            self.btn_maximize.setToolTip("还原")

    def mousePressEvent(self, event):
        """鼠标按下事件 - 用于拖动窗口和调整大小"""
        if not hasattr(self, '_resize_direction'):
            return super().mousePressEvent(event)
        if event.button() == Qt.LeftButton:
            # 检查是否在边缘区域
            edge = self._get_edge_at_position(event.pos())
            if edge:
                self._resize_direction = edge
                self._resize_start_pos = event.globalPos()
                self._resize_start_geometry = self.geometry()
                event.accept()
                return
            
            # 只在标题栏区域允许拖动
            if self.title_bar.geometry().contains(event.pos()):
                self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
                event.accept()

    def mouseMoveEvent(self, event):
        """鼠标移动事件 - 拖动窗口和调整大小"""
        if not hasattr(self, '_resize_direction'):
            return super().mouseMoveEvent(event)
        if self._resize_direction is not None and event.buttons() == Qt.LeftButton:
            self._handle_resize(event.globalPos())
            event.accept()
            return
        
        # 处理窗口拖动
        if self._drag_pos is not None and event.buttons() == Qt.LeftButton:
            # 如果是最大化状态，先还原再拖动
            if self.isMaximized():
                # 计算还原后鼠标应该在窗口的相对位置
                ratio = event.globalPos().x() / self.width()
                self.showNormal()
                self.btn_maximize.setText("\ue922")
                new_x = event.globalPos().x() - int(self.width() * ratio)
                new_y = event.globalPos().y() - 18  # 标题栏高度的一半
                self._drag_pos = event.globalPos() - QPoint(new_x, new_y)
            self.move(event.globalPos() - self._drag_pos)
            event.accept()
            return
        
        # 更新光标形状（当鼠标移动到边缘时即时显示双箭头）
        edge = self._get_edge_at_position(event.pos())
        if edge:
            self._set_resize_cursor(edge)
            event.accept()
        else:
            self.unsetCursor()

    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        if not hasattr(self, '_resize_direction'):
            return super().mouseReleaseEvent(event)
        self._drag_pos = None
        self._resize_direction = None
        self._resize_start_pos = None
        self._resize_start_geometry = None
        self.unsetCursor()

    def _get_edge_at_position(self, pos):
        """检测鼠标位置所在的窗口边缘"""
        rect = self.rect()
        x, y = pos.x(), pos.y()
        
        # 检测四个边缘和四个角
        if x <= self._border_width and y <= self._border_width:
            return 'top_left'
        elif x >= rect.width() - self._border_width and y <= self._border_width:
            return 'top_right'
        elif x <= self._border_width and y >= rect.height() - self._border_width:
            return 'bottom_left'
        elif x >= rect.width() - self._border_width and y >= rect.height() - self._border_width:
            return 'bottom_right'
        elif x <= self._border_width:
            return 'left'
        elif x >= rect.width() - self._border_width:
            return 'right'
        elif y <= self._border_width:
            return 'top'
        elif y >= rect.height() - self._border_width:
            return 'bottom'
        return None

    def _set_resize_cursor(self, edge):
        """根据边缘位置设置光标形状"""
        if edge in ['left', 'right']:
            self.setCursor(Qt.SizeHorCursor)
        elif edge in ['top', 'bottom']:
            self.setCursor(Qt.SizeVerCursor)
        elif edge in ['top_left', 'bottom_right']:
            self.setCursor(Qt.SizeFDiagCursor)
        elif edge in ['top_right', 'bottom_left']:
            self.setCursor(Qt.SizeBDiagCursor)

    def _handle_resize(self, global_pos):
        """处理窗口大小调整"""
        if not self._resize_start_pos or not self._resize_start_geometry:
            return
        
        delta = global_pos - self._resize_start_pos
        geo = self._resize_start_geometry
        
        if self._resize_direction == 'left':
            new_width = max(self.minimumWidth(), geo.width() - delta.x())
            self.setGeometry(geo.x() + delta.x(), geo.y(), new_width, geo.height())
        elif self._resize_direction == 'right':
            new_width = max(self.minimumWidth(), geo.width() + delta.x())
            self.setGeometry(geo.x(), geo.y(), new_width, geo.height())
        elif self._resize_direction == 'top':
            new_height = max(self.minimumHeight(), geo.height() - delta.y())
            self.setGeometry(geo.x(), geo.y() + delta.y(), geo.width(), new_height)
        elif self._resize_direction == 'bottom':
            new_height = max(self.minimumHeight(), geo.height() + delta.y())
            self.setGeometry(geo.x(), geo.y(), geo.width(), new_height)
        elif self._resize_direction == 'top_left':
            new_width = max(self.minimumWidth(), geo.width() - delta.x())
            new_height = max(self.minimumHeight(), geo.height() - delta.y())
            self.setGeometry(geo.x() + delta.x(), geo.y() + delta.y(), new_width, new_height)
        elif self._resize_direction == 'top_right':
            new_width = max(self.minimumWidth(), geo.width() + delta.x())
            new_height = max(self.minimumHeight(), geo.height() - delta.y())
            self.setGeometry(geo.x(), geo.y() + delta.y(), new_width, new_height)
        elif self._resize_direction == 'bottom_left':
            new_width = max(self.minimumWidth(), geo.width() - delta.x())
            new_height = max(self.minimumHeight(), geo.height() + delta.y())
            self.setGeometry(geo.x() + delta.x(), geo.y(), new_width, new_height)
        elif self._resize_direction == 'bottom_right':
            new_width = max(self.minimumWidth(), geo.width() + delta.x())
            new_height = max(self.minimumHeight(), geo.height() + delta.y())
            self.setGeometry(geo.x(), geo.y(), new_width, new_height)

    def mouseDoubleClickEvent(self, event):
        """双击标题栏切换最大化"""
        if not hasattr(self, 'title_bar'):
            return super().mouseDoubleClickEvent(event)
        if event.button() == Qt.LeftButton:
            if self.title_bar.geometry().contains(event.pos()):
                self._toggle_maximize()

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

    # 初始窗口设计尺寸（与 demo128.py 中 MainWindow.resize 一致）
    _BASE_WIDTH = 1366
    _BASE_HEIGHT = 986

    def resizeEvent(self, event):
        """窗口大小变化时，等比例缩放所有内容"""
        super().resizeEvent(event)

        # --- 1. splitter 左右比例 7:3（setStretchFactor 不影响 resize，需手动 setSizes） ---
        splitter_w = self.ui.splitter.width()
        left_w = int(splitter_w * 7.5 / 10)
        right_w = splitter_w - left_w
        self.ui.splitter.setSizes([left_w, right_w])

        # --- 2. 计算缩放因子 ---
        cur_w = self.width()
        cur_h = self.height()
        sx = cur_w / self._BASE_WIDTH
        sy = cur_h / self._BASE_HEIGHT
        scale = min(sx, sy)  # 取较小值保持等比例

        # --- 3. 右侧菜单栏按钮等比例缩放 ---
        base_btn_h = 50  # 按钮初始高度
        new_btn_h = max(20, int(base_btn_h * sy))
        for btn in (self.ui.pushButton_4, self.ui.pushButton_3,
                    self.ui.pushButton, self.ui.pushButton_5,
                    self.ui.pushButton_12, self.ui.pushButton_6,
                    self.ui.pushButton_63, self.ui.pushButton_singleplayer):
            btn.setMinimumHeight(new_btn_h)
            btn.setMaximumHeight(int(new_btn_h * 1.5))

        # --- 4. tab_4 今日推荐：国旗 graphicsView 保持宽高比 ---
        # 国旗图片原始比例约 4:3，根据窗口缩放
        base_flag_w, base_flag_h = 280, 210
        new_flag_w = max(80, int(base_flag_w * scale))
        new_flag_h = max(60, int(base_flag_h * scale))
        for gv in (self.ui.graphicsView, self.ui.graphicsView_2):
            gv.setMinimumSize(new_flag_w, new_flag_h)
            gv.setMaximumSize(int(new_flag_w * 1.3), int(new_flag_h * 1.3))

        # --- 5. tab_5 多人联机：联机说明 label_8 ---
        base_label8_h = 240
        new_label8_h = max(80, int(base_label8_h * sy))
        self.ui.label_8.setMinimumHeight(new_label8_h)

        # --- 6. tab_6 赞助作者：二维码图片 label_18 ---
        base_qr_size = 350
        new_qr_size = max(100, int(base_qr_size * scale))
        self.ui.label_18.setMinimumSize(new_qr_size, new_qr_size)
        self.ui.label_18.setMaximumSize(int(new_qr_size * 1.4), int(new_qr_size * 1.4))

        # --- 9. tab_7 运行设置：frame_4 设置面板 ---
        # frame_4 保持固定最小高度 500px，不随窗口缩小而压缩
        # scrollArea_3 会自动提供滚动条，让用户滚动查看被遮挡的内容
        self.ui.frame_4.setMinimumHeight(500)
        # scrollAreaWidgetContents_3 也保持足够高度，防止内容被压缩
        self.ui.scrollAreaWidgetContents_3.setMinimumHeight(500)
        # 播放音乐/自定义音乐/自定义首页/默认首页 4个按钮设置最小宽度，
        # 防止窗口宽度压缩时按钮互相重叠
        for btn in (self.ui.pushButton_52, self.ui.pushButton_11,
                    self.ui.pushButton_51, self.ui.pushButton_53):
            btn.setMinimumWidth(100)

        # --- 10. tab_5 多人联机：label_5 鸣谢区域 ---
        base_label5_h = 120
        new_label5_h = max(40, int(base_label5_h * sy))
        self.ui.label_5.setMinimumHeight(new_label5_h)
        self.ui.label_5.setMaximumHeight(int(new_label5_h * 1.5))

        # --- 11. tab_2 首页：背景 label ---
        base_home_label_h = 220
        new_home_label_h = max(60, int(base_home_label_h * sy))
        self.ui.label.setMinimumHeight(new_home_label_h)

    @property
    def waw_global_data_window(self):
        """懒加载：首次访问时才创建 WawGlobalDataWindow"""
        if self._waw_global_data_window is None:
            try:
                from launcher_lib.ui.waw_global_data_window import WawGlobalDataWindow
                log_info('[WAWlauncher_1.32.py] waw_global_data_window: 首次访问，开始创建 WawGlobalDataWindow', force=True)
                self._waw_global_data_window = WawGlobalDataWindow(
                    rulesmd_value=self.rulesmd_value,
                    csf_value=self.csf_value,
                    map_value=self.map_value,
                )
                log_info('[WAWlauncher_1.32.py] waw_global_data_window: WawGlobalDataWindow 创建完成', force=True)
            except Exception as e:
                log_error(f'[WAWlauncher_1.32.py] waw_global_data_window: 创建 WawGlobalDataWindow 失败 - {e}')
                logging.critical(traceback.format_exc())
                return None
        return self._waw_global_data_window

    def closeEvent(self, event):
        log_info('[WAWlauncher_1.32.py] closeEvent: 启动器关闭事件触发', force=True)
        def stop_server(server_name):
            checkcmd = f'nssm status {server_name}'
            result = subrun(
                checkcmd, stdout=subprocess.PIPE, text=True, shell=True)
            code = result.returncode
            output = result.stdout
            if code != 0:
                return 0
            if code == 0 and ('SERVICE_RUNNING' in output or 'SERVICE_PAUSED' in output):  #服务正在运行中
                logging.info(f'检测到{server_name}服务正在运行中，正在关闭...')
                stopcmd = f'nssm stop {server_name}'
                subrun(stopcmd, shell=True)
                logging.info(f'已关闭{server_name}服务')
            return 1

        ulist = []
        for key in self.online_mapping:
            ulist.append(key)

        for key in ulist:
            server_name = self.get_server_name(key) 
            stop_server(server_name)
            for i in range(1, 5):
                temp_sn = server_name + f'_{i}'
                label = stop_server(temp_sn)
                if label == 0: # 说明之后的服务都没有
                    break
        # 保存强制窗口化设置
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
        
        # 关闭时统一保存用户配置
        log_info('[WAWlauncher_1.32.py] closeEvent: 保存用户配置', force=True)
        self.user_config.save_if_dirty()
        
        if self.game_thread.isRunning():
            self.game_thread.stop()

        # 停止 ping 扫描线程
        self._stop_ping_scan()

        # 直接终止后台线程，不等待（避免关闭时卡顿）
        for t in [self.my_thread, self.init_thread, self.detect_online_thread, self.online_thread]:
            try:
                if t is not None and t.isRunning():
                    t.quit()
                    t.terminate()
            except Exception as e:
                log_warning(f'[WAWlauncher_1.32.py] closeEvent: 终止线程时出错 - {e}')

        # 以防万一，恢复tmp文件
        base_name = self.paths.start_game_cn_exe
        tmp_name = base_name + '.tmp'
        if not os.path.exists(base_name) and os.path.exists(tmp_name):
            os.rename(tmp_name, base_name)
        if self.update_window is not None:
            self.update_window.close()
        if self.resolusion_setting_window is not None:
            self.resolusion_setting_window.close()
        if getattr(self, '_kanbanniang_initialized', False):
            self.kbn_label.close()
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
        if self._singleplayer_window is not None:
            self._singleplayer_window.close()
        if self._multiplayer_window is not None:
            self._multiplayer_window.close()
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


if __name__ == '__main__':

    # ---- 全局异常钩子：确保任何未捕获的异常都记录到报错文档 ----
    def _global_exception_hook(exc_type, exc_value, exc_tb):
        """全局异常钩子，捕获所有未处理的异常并写入日志"""
        import traceback as _tb
        error_text = ''.join(_tb.format_exception(exc_type, exc_value, exc_tb))
        sys.stderr.write(error_text)
        sys.stderr.flush()
        logging.critical(f'[全局未捕获异常] {exc_type.__name__}: {exc_value}')
        logging.critical(error_text)
        # 同时输出到 stderr（方便调试）
        sys.__excepthook__(exc_type, exc_value, exc_tb)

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

    if not is_admin():
        windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, " ".join(sys.argv), None, 1)
        sys.exit(0)
    logging.info("启动器正在以管理员权限运行，您无需手动申请管理员")
    app = QApplication(sys.argv)
    try:
        paths = PathConfig()
        # 在主窗口初始化前关闭 splash 画面，避免遮挡初始化过程中弹出的提示框
        # （仅在 PyInstaller --splash 打包时生效）
        try:
            import pyi_splash
            pyi_splash.close()
        except ImportError:
            pass  # 非打包环境下直接跳过
        window = Window(paths=paths)
        window.show()
        window._timings['total_to_show'] = time.time() - _launch_start_time
        window.print_timing_stats()
        sys.exit(app.exec_())
    except Exception as e:
        error_text = traceback.format_exc()
        sys.stderr.write(error_text)
        sys.stderr.flush()
        error_msg(e)
        logging.error(e)
        logging.error(error_text)
