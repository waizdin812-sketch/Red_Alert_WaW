# -*- coding: utf-8 -*-
import time
# === 启动耗时统计：记录程序入口时间 ===
_launch_start_time = time.time()

import os
import sys
import subprocess
import datetime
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
from launcher_lib.core.wiki_sync import WikiSyncManager
# Mixin 模块导入
from launcher_lib.ui.kanbanniang_mixin import KanbanniangMixin
from launcher_lib.ui.country_mixin import CountryMixin
from launcher_lib.ui.style_mixin import StyleMixin
from launcher_lib.core.version_mixin import VersionMixin
from launcher_lib.core.game_mixin import GameMixin
from launcher_lib.core.game_update_mixin import GameUpdateMixin
from launcher_lib.core.music_mixin import MusicMixin
from launcher_lib.core.init_mixin import InitMixin


if hasattr(sys, 'frozen'):
    os.environ['PATH'] = sys._MEIPASS + ";" + os.environ['PATH']

from PyQt5 import QtCore, QtGui
from PyQt5.QtCore import QUrl, Qt, QPoint, pyqtSignal
from PyQt5.QtWidgets import (QApplication, QMainWindow, QMessageBox, QWidget,
                             QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
                             QStackedWidget, QDialog, QProgressBar)
from PyQt5.QtWebEngineWidgets import QWebEngineView
_translate = QtCore.QCoreApplication.translate

DEBUG = False
WIKI_EXTERNAL_URL = 'https://www.baidu.com'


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
             GameUpdateMixin, VersionMixin, GameMixin, MusicMixin, BulletinMixin, QMainWindow):
    # WIKI 同步后台任务完成信号：(action, success, message)
    # action: 'pull' 同步最新 / 'push' 发布更改
    _wiki_sync_finished = pyqtSignal(str, bool, str)
    _wiki_sync_progress = pyqtSignal(str, int)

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

        # ---- 初始化 WIKI 同步管理器（编辑者上传用 Gitee API，其他用户下载用 dulwich git）----
        self.wiki_sync = WikiSyncManager(self.paths, self.user_config)
        self._wiki_sync_finished.connect(self._on_wiki_sync_finished)
        self._wiki_sync_progress.connect(self._on_wiki_sync_progress)
        self._wiki_sync_running = False
        self._wiki_sync_dialog = None
        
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
        self._wiki_server = None          # 离线 WIKI 本地 HTTP 服务器（懒加载）
        self._wiki_server_port = None     # 离线 WIKI 服务器端口

        # 初始化无边框窗口设置
        frameless_enabled = self.user_config.get('enable_frameless_window', 1)
        self.ui.checkBox_3.setChecked(frameless_enabled == 1)
        # 连接无边框窗口复选框事件
        self. ui.checkBox_3.stateChanged.connect(self._on_frameless_window_changed)

        # 第5.5步：安装自定义标题栏（必须在 setupUi 之后）
        if self.user_config.get('enable_frameless_window', 1):
            self._install_title_bar()
        self._apply_fixed_screen_size()

        # ---- 创建 QStackedWidget 用于主菜单与嵌入式子页面的切换 ----
        # Page 0: 原有主菜单内容（tabWidget + 侧边栏）
        # Page 1: 单人游戏嵌入容器（click 单人按钮时切换至此）
        # Page 2: 个人中心嵌入容器
        # Page 3: WAW数据库嵌入容器
        # Page 4: WAW总体数据嵌入容器
        self._main_stack = QStackedWidget()
        self._main_menu_page = self.centralWidget()          # 保存引用
        self._main_stack.addWidget(self._main_menu_page)     # index 0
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
        # 成就奖励嵌入页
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
        self.setCentralWidget(self._main_stack)
        self._main_stack.setCurrentIndex(0)  # 默认显示主菜单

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
        self._global_music_bar_frame.setFixedHeight(58)
        self._global_music_bar_frame.setObjectName('globalMusicBarFrame')
        _bar_layout = QVBoxLayout(self._global_music_bar_frame)
        # 外框左右各留 5px，宽度只比播放器区域略窄。
        _bar_layout.setContentsMargins(12, 0, 12, 0)
        _bar_layout.setSpacing(0)
        _left_vbox.addWidget(self._global_music_bar_frame, stretch=0)
        # 把容器放回原布局
        self.ui.horizontalLayout_34.addWidget(_left_container)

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

        # 六个功能按钮分别复用主界面的前六个按钮槽位。
        _sub_map = [
            ('pushButton_4',  'personal',    '战绩系统',  self._embed_personal_center),
            ('pushButton_3',  'achievement', '成就奖励',  self._embed_achievement_rewards),
            ('pushButton',    'database',    'WAW数据库', self._embed_waw_database),
            ('pushButton_5',  'wiki',        'WAW WIKI', self._embed_waw_wiki),
            ('pushButton_12', 'global',      '总体数据',  self._embed_waw_global_data),
        ]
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

        # 第六个功能按钮占用主界面“指挥中心”入口的槽位。
        bulletin_btn = QPushButton('留言板')
        bulletin_btn.setMinimumSize(0, 50)
        bulletin_btn.setObjectName('pushButton_commander_bulletin')
        bulletin_btn.clicked.connect(self._show_bulletin_in_commander)
        bulletin_btn.hide()
        commander_idx = self.ui.verticalLayout.indexOf(self._commander_btn)
        self.ui.verticalLayout.insertWidget(commander_idx + 1, bulletin_btn)
        self._commander_sub_btns['bulletin'] = bulletin_btn

        # 3) 返回主页按钮：对齐单人游戏按钮
        self._commander_return_btn = QPushButton('返回主页')
        self._commander_return_btn.setMinimumSize(0, 50)
        self._commander_return_btn.setObjectName('commander_return')
        self._commander_return_btn.clicked.connect(self._exit_commander_center)
        self._commander_return_btn.hide()
        idx_sp = self.ui.verticalLayout.indexOf(self.ui.pushButton_singleplayer)
        self.ui.verticalLayout.insertWidget(idx_sp + 1, self._commander_return_btn)

        # 所有指挥官按钮的样式统一由 _sync_commander_button_styles() 管理，
        # 它会在 style_change() 和 _enter_commander_center() 中被调用
        self._sync_commander_button_styles()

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
            QtCore.QTimer.singleShot(100, self._preload_game_update)
            # 启动后延迟 5 秒，静默后台检查 WIKI 更新（仅本地已有 clone 时触发）
            QtCore.QTimer.singleShot(5000, self._auto_wiki_pull_if_cloned)

    def _apply_fixed_screen_size(self):
        """按设计宽高比固定窗口，使其面积约占可用区域的二分之一。

        在物理像素空间计算窗口尺寸（消除 DPI 缩放差异），
        再用 setFixedSize 设置逻辑像素尺寸（AA_EnableHighDpiScaling 模式下由 Qt 自动渲染）。
        """
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        ratio = screen.devicePixelRatio()

        # ---- 在物理像素空间计算，确保跨分辨率和 DPI 下窗口物理大小一致 ----
        phys_avail_w = available.width() * ratio
        phys_avail_h = available.height() * ratio

        aspect_ratio = self._BASE_WIDTH / self._BASE_HEIGHT
        target_area = phys_avail_w * phys_avail_h / 2
        phys_width = max(1, int((target_area * aspect_ratio) ** 0.5))
        phys_height = max(1, int(phys_width / aspect_ratio))

        # 极端纵横比屏幕上优先保证窗口完全位于可用区域内。
        if phys_width > phys_avail_w or phys_height > phys_avail_h:
            fit_scale = min(phys_avail_w / phys_width, phys_avail_h / phys_height)
            phys_width = max(1, int(phys_width * fit_scale))
            phys_height = max(1, int(phys_height * fit_scale))

        # ---- 转回逻辑像素，供 Qt setFixedSize 使用 ----
        width = max(1, int(phys_width / ratio))
        height = max(1, int(phys_height / ratio))

        self.setFixedSize(width, height)
        self.move(
            available.x() + (available.width() - width) // 2,
            available.y() + (available.height() - height) // 2,
        )
        log_info(
            '[WAWlauncher_1.32.py] 主窗口已按1366:986固定，面积约为可用区域的1/2：'
            f'逻辑={width}x{height}，物理≈{int(phys_width)}x{int(phys_height)}，'
            f'可用区域逻辑={available.width()}x{available.height()}，'
            f'devicePixelRatio={ratio:.2f}'
        )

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

    # 初始窗口设计尺寸（与 demo128.py 中 MainWindow.resize 一致）
    _BASE_WIDTH = 1366
    _BASE_HEIGHT = 864

    def resizeEvent(self, event):
        """窗口大小变化时，等比例缩放所有内容"""
        super().resizeEvent(event)

        # --- 1. splitter 左右比例 7:3（setStretchFactor 不影响 resize，需手动 setSizes） ---
        splitter_w = self.ui.splitter.width()
        left_w = int(splitter_w * 7.5 / 10)
        right_w = splitter_w - left_w
        self.ui.splitter.setSizes([left_w, right_w])

        # --- 2. 计算缩放因子（使用物理像素，兼容 HighDPI 缩放） ---
        ratio = self.devicePixelRatio()
        phys_w = self.width() * ratio
        phys_h = self.height() * ratio
        sx = phys_w / self._BASE_WIDTH
        sy = phys_h / self._BASE_HEIGHT
        scale = min(sx, sy)  # 取较小值保持等比例

        # --- 3. 右侧菜单栏按钮等比例缩放 ---
        base_btn_h = 50  # 按钮初始高度
        new_btn_h = max(20, int(base_btn_h * sy))
        for btn in (self.ui.pushButton_4, self.ui.pushButton_3,
                    self.ui.pushButton, self.ui.pushButton_5,
                    self.ui.pushButton_12, self.ui.pushButton_6,
                    self.ui.pushButton_singleplayer):
            btn.setMinimumHeight(new_btn_h)
            btn.setMaximumHeight(int(new_btn_h * 1.5))
        # 指挥中心按钮（如果已创建）
        if hasattr(self, '_commander_btn') and self._commander_btn:
            self._commander_btn.setMinimumHeight(new_btn_h)
            self._commander_btn.setMaximumHeight(int(new_btn_h * 1.5))
        if hasattr(self, '_commander_sub_btns'):
            for btn in self._commander_sub_btns.values():
                btn.setMinimumHeight(new_btn_h)
                btn.setMaximumHeight(int(new_btn_h * 1.5))
        if hasattr(self, '_commander_return_btn') and self._commander_return_btn:
            self._commander_return_btn.setMinimumHeight(new_btn_h)
            self._commander_return_btn.setMaximumHeight(int(new_btn_h * 1.5))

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

    # ============================================================
    # 指挥中心模式
    # ============================================================

    _MAIN_BTN_NAMES = [
        'pushButton_4', 'pushButton_3', 'pushButton', 'pushButton_5',
        'pushButton_12', 'pushButton_6', 'pushButton_singleplayer',
    ]

    def _enter_commander_center(self):
        """进入指挥中心模式，功能按钮替换主界面对应槽位。"""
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

        # 左边切换到默认图页面（tab_2 首页）
        self._main_stack.setCurrentIndex(0)
        self.ui.tabWidget.setCurrentIndex(0)  # 首页

        # 重新刷一下侧边栏按钮高度（resize style）
        ratio = self.devicePixelRatio()
        sy = (self.height() * ratio) / self._BASE_HEIGHT
        new_btn_h = max(20, int(50 * sy))
        for btn in self._commander_sub_btns.values():
            btn.setMinimumHeight(new_btn_h)
            btn.setMaximumHeight(int(new_btn_h * 1.5))
        if self._commander_return_btn:
            self._commander_return_btn.setMinimumHeight(new_btn_h)
            self._commander_return_btn.setMaximumHeight(int(new_btn_h * 1.5))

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

        # 回到主菜单
        self._main_stack.setCurrentIndex(0)
        self.ui.tabWidget.setCurrentIndex(0)
        # 刷新主按钮高度
        ratio = self.devicePixelRatio()
        sy = (self.height() * ratio) / self._BASE_HEIGHT
        new_btn_h = max(20, int(50 * sy))
        for name in self._MAIN_BTN_NAMES:
            btn = getattr(self.ui, name, None)
            if btn:
                btn.setMinimumHeight(new_btn_h)
                btn.setMaximumHeight(int(new_btn_h * 1.5))

    def _create_embed_page(self, widget, embed_layout, embed_page, title_text, back_text='← 返回指挥中心', extra_buttons=None):
        """通用方法：将一个独立窗口嵌入 QStackedWidget 页面。
        对 QMainWindow 会自动提取其 centralWidget 嵌入。
        extra_buttons: 可选，[(按钮文字, 点击回调), ...]，追加到返回按钮右侧。"""
        from PyQt5.QtWidgets import QMainWindow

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
        back_btn.setStyleSheet(
            'QPushButton { color: #FFD400; background: transparent;'
            ' border: 1px solid #800000; border-radius: 3px;'
            ' font: 10pt "Microsoft YaHei"; padding: 2px 12px; }'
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
            widget.setWindowFlags(Qt.Widget)
            widget.setParent(container)
            # setWindowFlags 可能触发 Qt 内部重建，强制重新应用样式表
            current_style = widget.styleSheet()
            if current_style:
                widget.setStyleSheet('')
                widget.setStyleSheet(current_style)
            container_layout.addWidget(widget, 1)

        embed_layout.addWidget(container)

        # The record window owns the page stack but the launcher owns the
        # actual top-left button. Reset it to the normal record destination
        # whenever the embedded page is recreated.
        if hasattr(widget, '_set_record_navigation'):
            widget._set_record_navigation()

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
            self.kbn_frame.hide()
            if self.record_system_window is None:
                self._show_kbn_tip('请先完成首次安装，个人中心功能即可使用~')
                return
            self._ensure_user_code()
            if not self.user_config.get('user_code', ''):
                return

            win = self.record_system_window
            if win is None:
                return

            # 首次打开或切换账号后：连接信号（不再阻塞式同步云端）
            if not self._record_system_signal_connected:
                try:
                    win.signin_signal.disconnect(self.kanbanniang_signin)
                except (TypeError, RuntimeError):
                    pass
                try:
                    win.show_user_code_dialog_signal.disconnect(self._show_user_code_dialog)
                except (TypeError, RuntimeError):
                    pass
                win.signin_signal.connect(self.kanbanniang_signin)
                win.show_user_code_dialog_signal.connect(self._show_user_code_dialog)
                # 先用本地数据快速渲染战绩列表（云端战绩稍后异步合并）
                _uc = self.user_config.get('user_code', '')
                if _uc and hasattr(win, 'reload_for_user_code'):
                    win.reload_for_user_code(_uc, sync_cloud=False)
                self._record_system_signal_connected = True

            extra = getattr(self, 'extra_info', {})
            if extra and not win._info_data.get('97mix'):
                win.update_info_data(extra)
            win.update_sign_in_days(self.sign_in_days)
            _dn = self.user_config.get('display_name', '')
            if _dn and hasattr(win, 'update_display_name'):
                win.update_display_name(_dn)
            self._sync_signin_button_state(win)

            # 嵌入并立即显示（本地数据），让用户马上看到反馈
            self._create_embed_page(win, self._personal_center_embed_layout,
                                    self._personal_center_embed_page, '战绩系统')
            self._main_stack.setCurrentIndex(2)

            # 后台异步同步云端进度 + 云端战绩，完成后自动刷新 UI
            self._async_sync_personal_center(win)
        except Exception as e:
            log_error(f'[WAWlauncher.py] _open_personal_center_embedded: {e}')
            logging.critical(traceback.format_exc())

    def _embed_achievement_rewards(self):
        """嵌入成就奖励页面（从个人中心左栏扩展为独立全屏页面）"""
        self.sound_play()
        try:
            self.kbn_frame.hide()
            win = self.record_system_window
            if win is None:
                self._show_kbn_tip('请先完成首次安装，成就奖励功能即可使用~')
                return
            self._ensure_user_code()
            if not self.user_config.get('user_code', ''):
                return
            # 确保战绩系统数据已同步
            if not self._record_system_signal_connected:
                self._sync_progress_from_cloud_on_open()
                if win is not None:
                    try:
                        win.signin_signal.disconnect(self.kanbanniang_signin)
                    except (TypeError, RuntimeError):
                        pass
                    try:
                        win.show_user_code_dialog_signal.disconnect(self._show_user_code_dialog)
                    except (TypeError, RuntimeError):
                        pass
                    win.signin_signal.connect(self.kanbanniang_signin)
                    win.show_user_code_dialog_signal.connect(self._show_user_code_dialog)
                    self._record_system_signal_connected = True
            # 获取重新设计的成就奖励widget并嵌入
            achieve_widget = win.get_achievement_widget()
            self._create_embed_page(achieve_widget, self._achievement_embed_layout,
                                    self._achievement_embed_page, '成就奖励')
            self._main_stack.setCurrentIndex(3)
        except Exception as e:
            log_error(f'[WAWlauncher.py] _embed_achievement_rewards: {e}')
            logging.critical(traceback.format_exc())

    def _embed_waw_database(self):
        """嵌入WAW数据库"""
        self.sound_play()
        try:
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

    def _ensure_wiki_server(self):
        """启动本地离线 WIKI HTTP 服务器（懒加载，绑定 127.0.0.1）。

        用本地 HTTP 服务器托管离线 WIKI 静态站点（index.html / pages / images），
        而非 file:// 直开，这样页面里的 JS、fetch、相对路径资源都能完整生效。
        返回首页访问 URL；若资源目录不存在则返回 None。
        """
        import threading
        import functools
        from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

        wiki_home = '/pages/1-%E4%B8%96%E7%95%8C%E6%88%98%E7%81%ABWiki%20Wiki/index.html'
        if self._wiki_server is not None:
            return f'http://127.0.0.1:{self._wiki_server_port}{wiki_home}'

        wiki_dir = getattr(self.paths, 'wiki_dir', None)
        if not wiki_dir or not os.path.isdir(wiki_dir):
            log_error(f'[WAWlauncher.py] _ensure_wiki_server: 离线 WIKI 目录不存在 - {wiki_dir}')
            return None

        class _WikiHTTPRequestHandler(SimpleHTTPRequestHandler):
            """在返回 HTML 时注入红警风格样式表，统一所有离线页面外观。"""
            _CSS_TAG = '<link rel="stylesheet" href="/ra2waw_wiki.css">'
            # 注入 JS：拦截所有指向 fandom.com / auth.fandom.com 的外链，阻止跳转；
            # 同时隐藏 MediaWiki 编辑按钮（mw-editsection）
            _JS_TAG = (
                '<script>'
                '(function(){'
                # 隐藏编辑按钮
                'var style=document.createElement("style");'
                'style.textContent=".mw-editsection{display:none!important;}";'
                'document.head.appendChild(style);'
                # 拦截 fandom 外链
                'document.addEventListener("click",function(e){'
                'var el=e.target;'
                'while(el&&el.tagName!=="A")el=el.parentElement;'
                'if(!el)return;'
                'var href=el.getAttribute("href")||"";'
                'if(href.indexOf("fandom.com")!==-1||href.indexOf("wikia.com")!==-1){'
                'e.preventDefault();e.stopPropagation();'
                '}'
                '},true);'
                '})();'
                '</script>'
            )

            def do_GET(self):
                path = self.path.split('?', 1)[0].split('#', 1)[0]
                if path == '/' or path.endswith('/'):
                    path = path + 'index.html'
                if not path.endswith('.html'):
                    return super().do_GET()

                full_path = self.translate_path(path)
                if not os.path.isfile(full_path):
                    return super().do_GET()

                try:
                    with open(full_path, 'rb') as f:
                        raw = f.read()
                    text = raw.decode('utf-8', errors='replace')
                    if self._CSS_TAG not in text:
                        text = text.replace('</head>', self._CSS_TAG + '</head>')
                    if self._JS_TAG not in text:
                        text = text.replace('</body>', self._JS_TAG + '</body>')
                        if '</body>' not in text:
                            text = text + self._JS_TAG
                    body = text.encode('utf-8')
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/html; charset=utf-8')
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except Exception:
                    log_warning(f'[WAWlauncher.py] 注入 WIKI 样式失败，回退默认处理: {path}')
                    super().do_GET()

        handler = functools.partial(_WikiHTTPRequestHandler, directory=wiki_dir)
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
        self._wiki_server_port = server.server_address[1]
        self._wiki_server = server
        threading.Thread(target=server.serve_forever, daemon=True).start()
        log_info(f'[WAWlauncher.py] _ensure_wiki_server: 本地 WIKI 服务器已启动，端口 {self._wiki_server_port}')
        return f'http://127.0.0.1:{self._wiki_server_port}{wiki_home}'

    def _embed_waw_wiki(self):
        """嵌入WAW WIKI页面（内嵌网页浏览器，加载本地离线 WIKI）

        若本地 wiki 目录不存在，自动在后台触发首次 git clone，
        clone 完成后再启动本地服务器并加载页面。
        """
        self.sound_play()
        try:
            from PyQt5.QtCore import QUrl
            self.kbn_frame.hide()

            wiki_dir = getattr(self.paths, 'wiki_dir', None)
            local_missing = not wiki_dir or not os.path.isdir(wiki_dir)

            if False and local_missing:
                # 本地 wiki 目录不存在，先显示"正在下载"占位页，后台 clone
                self._embed_waw_wiki_loading()
                return

            # 本地目录存在，直接启动服务器并加载
            self._embed_waw_wiki_load_page()

        except ImportError:
            log_error('[WAWlauncher.py] _embed_waw_wiki: PyQt5.QtWebEngineWidgets 不可用')
            QMessageBox.warning(self, '缺少组件', 'WAW WIKI 需要 QtWebEngine 组件支持，请安装 PyQtWebEngine。')
        except Exception as e:
            log_error(f'[WAWlauncher.py] _embed_waw_wiki: {e}')
            logging.critical(traceback.format_exc())

    def _embed_waw_wiki_loading(self):
        """显示「正在下载 WIKI」占位页，并在后台触发首次 git clone。"""
        from PyQt5.QtCore import QUrl

        # 构建占位 widget（显示下载提示）
        wiki_widget = QWidget()
        wiki_layout = QVBoxLayout(wiki_widget)
        wiki_layout.setContentsMargins(0, 0, 0, 0)
        wiki_layout.setSpacing(0)

        tip_label = QLabel(
            '<div style="color:#FFD400; font:14pt \'Microsoft YaHei\'; text-align:center; margin-top:80px;">'
            '正在首次下载离线 WIKI，请稍候…<br>'
            '<span style="font-size:11pt; color:#aaa;">下载完成后将自动加载</span>'
            '</div>'
        )
        tip_label.setAlignment(Qt.AlignCenter)
        tip_label.setStyleSheet('background: transparent;')
        wiki_layout.addWidget(tip_label, 1)

        extra_buttons = [('同步最新', self._wiki_sync_pull_clicked)]
        if getattr(self, 'is_inner', False):
            extra_buttons.append(('发布更改', self._wiki_sync_push_clicked))

        extra_buttons = []
        self._create_embed_page(wiki_widget, self._waw_wiki_embed_layout,
                                self._waw_wiki_embed_page, 'WAW WIKI',
                                extra_buttons=extra_buttons)
        self._set_wiki_action_buttons_enabled(
            not getattr(self, '_wiki_sync_running', False))
        self._main_stack.setCurrentIndex(5)

        # 后台 clone（复用已有的 pull 信号机制）
        if getattr(self, '_wiki_sync_running', False):
            return
        self._wiki_sync_running = True
        self._set_wiki_action_buttons_enabled(False)
        log_info('[WAWlauncher.py] _embed_waw_wiki_loading: 本地 WIKI 不存在，开始后台首次 clone')

        def _worker():
            try:
                def progress(message):
                    import re
                    match = re.search(r'(Receiving objects|Resolving deltas|Updating files).*?(\d+)%', message)
                    percent = int(match.group(2)) if match else -1
                    self._wiki_sync_progress.emit(message, percent)
                ok, msg = self.wiki_sync.pull(progress_callback=progress)
                self._wiki_sync_finished.emit('pull_and_open', ok, msg)
            except Exception as e:
                self._wiki_sync_finished.emit('pull_and_open', False, str(e))
            finally:
                self._wiki_sync_running = False
                log_info('[WAWlauncher.py] WIKI clone 后台任务已释放运行状态', force=True)

        threading.Thread(target=_worker, daemon=True).start()

    def _embed_waw_wiki_load_page(self):
        """本地 wiki 目录已就绪，启动服务器并嵌入 WebView。"""
        from PyQt5.QtCore import QUrl

        wiki_url = WIKI_EXTERNAL_URL
        if not wiki_url:
            # 服务器启动失败（极少见），此时才真正回退 fandom
            wiki_url = 'https://ra2waw.fandom.com/zh/wiki/%E4%B8%96%E7%95%8C%E6%88%98%E7%81%ABWiki_Wiki'
            log_warning('[WAWlauncher.py] _embed_waw_wiki_load_page: 本地服务器启动失败，回退到 fandom 在线页')

        wiki_widget = QWidget()
        wiki_layout = QVBoxLayout(wiki_widget)
        wiki_layout.setContentsMargins(0, 0, 0, 0)
        wiki_layout.setSpacing(0)

        self._wiki_webview = QWebEngineView()
        self._wiki_webview.setUrl(QUrl(wiki_url))
        wiki_layout.addWidget(self._wiki_webview)

        def _wiki_go_back():
            if self._wiki_webview.history().canGoBack():
                self._wiki_webview.back()

        def _wiki_go_home():
            self._wiki_webview.setUrl(QUrl(WIKI_EXTERNAL_URL))

        def _wiki_edit():
            self._wiki_edit_clicked()

        extra_buttons = [
            ('← 后退', _wiki_go_back),
            ('🏠 主页', _wiki_go_home),
            ('同步最新', self._wiki_sync_pull_clicked),
        ]
        if getattr(self, 'is_inner', False):
            extra_buttons.append(('✏️ 编辑', _wiki_edit))
            extra_buttons.append(('发布更改', self._wiki_sync_push_clicked))

        extra_buttons = []
        self._create_embed_page(wiki_widget, self._waw_wiki_embed_layout,
                                self._waw_wiki_embed_page, 'WAW WIKI',
                                extra_buttons=extra_buttons)
        self._set_wiki_action_buttons_enabled(
            not getattr(self, '_wiki_sync_running', False))
        self._main_stack.setCurrentIndex(5)

    # ============================================================
    # WIKI 同步（编辑者发布 / 其他用户同步）
    # ============================================================
    def _wiki_sync_pull_clicked(self):
        """点击「同步最新」：后台用 dulwich 拉取 WIKI 最新内容"""
        log_info(
            f'[WAWlauncher.py] _wiki_sync_pull_clicked: 点击回调已进入 '
            f'running={getattr(self, "_wiki_sync_running", False)} '
            f'wiki_page={id(getattr(self, "_waw_wiki_embed_page", None))}',
            force=True)
        if getattr(self, '_wiki_sync_running', False):
            # 即使同步任务由其他入口启动，也要确保当前页面按钮显示忙碌状态。
            log_info('[WAWlauncher.py] _wiki_sync_pull_clicked: 已有任务，先刷新按钮为忙碌状态', force=True)
            self._set_wiki_action_buttons_enabled(False)
            QMessageBox.information(self, '同步 WIKI', '已有同步任务在进行中，请稍候。')
            return
        self._wiki_sync_running = True
        self._set_wiki_action_buttons_enabled(False)
        self._show_wiki_sync_dialog('正在同步 WAW WIKI...')
        log_info('[WAWlauncher.py] _wiki_sync_pull_clicked: 开始后台同步 WIKI')

        def _worker():
            ok, msg = False, ''
            try:
                import re
                def progress(message, percent=-1):
                    # 尝试从 dulwich 输出中解析百分比，如 "Receiving objects: 45%"
                    m = re.search(r'(\d{1,3})%', message or '')
                    if m:
                        percent = int(m.group(1))
                    self._wiki_sync_progress.emit(message, percent)
                # Preserve editor changes if the editor is resolving a
                # publish conflict; the manager will not reset in that case.
                ok, msg = self.wiki_sync.pull(
                    progress_callback=progress, check_local_changes=True)
            except Exception as e:
                msg = str(e)
            finally:
                self._wiki_sync_running = False
                log_info('[WAWlauncher.py] WIKI pull 后台任务已释放运行状态', force=True)
            self._wiki_sync_finished.emit('pull', ok, msg)

        threading.Thread(target=_worker, daemon=True).start()

    def _wiki_edit_clicked(self):
        """点击「✏️ 编辑」：打开所见即所得 WIKI 编辑器（仅内测成员）。

        首次点击时，若未配置 Gitee 凭证，弹出对话框让编辑者输入
        Gitee 账号与私人令牌（用于后续发布 push 认证）。
        """
        if not getattr(self, 'is_inner', False):
            QMessageBox.warning(self, '编辑 WIKI', '仅内测成员可编辑 WIKI 内容。')
            return
        try:
            from launcher_lib.ui.wiki_editor import WikiEditorDialog
        except ImportError as e:
            QMessageBox.warning(self, '编辑 WIKI', f'编辑器组件加载失败：{e}')
            return

        wiki_dir = getattr(self.paths, 'wiki_dir', None)
        if not wiki_dir or not os.path.isdir(wiki_dir):
            QMessageBox.warning(self, '编辑 WIKI', '本地 WIKI 目录不存在，请先同步最新内容。')
            return

        # 首次编辑时配置 Gitee 凭证（账号 + 私人令牌）
        if not self._ensure_wiki_credentials():
            return

        # 获取当前 WebView 正在浏览的 URL
        current_url = ''
        if getattr(self, '_wiki_webview', None) is not None:
            try:
                current_url = self._wiki_webview.url().toString()
            except Exception:
                pass

        dlg = WikiEditorDialog(wiki_dir, current_url, parent=self)
        dlg.exec_()
        # 编辑器关闭后，刷新 WebView 以显示最新内容
        if getattr(self, '_wiki_webview', None) is not None:
            try:
                self._wiki_webview.reload()
            except Exception:
                pass

    def _ensure_wiki_credentials(self):
        """确保已配置 WIKI 编辑令牌（Gitee 私人令牌）。

        已配置则直接返回 True；未配置则弹出输入对话框让编辑者填写。
        返回是否已配置好令牌（用户取消或填写为空时返回 False）。
        """
        if self.wiki_sync.has_token():
            return True

        from PyQt5.QtWidgets import QFormLayout, QDialogButtonBox, QLineEdit

        dialog = QDialog(self)
        dialog.setWindowTitle('配置 WIKI 编辑令牌')
        dialog.setMinimumWidth(420)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        tip = QLabel(
            '首次编辑 WIKI 需要配置 Gitee 私人令牌，用于发布时推送改动。\n'
            '请在 Gitee「个人设置 → 私人令牌」中生成一个令牌（勾选 projects 权限）。'
        )
        tip.setWordWrap(True)
        tip.setStyleSheet('color: #aaa; font-size: 12px;')
        layout.addWidget(tip)

        form = QFormLayout()
        form.setSpacing(8)
        token_edit = QLineEdit()
        token_edit.setPlaceholderText('Gitee 私人令牌（access_token）')
        token_edit.setEchoMode(QLineEdit.Password)
        form.addRow('令牌：', token_edit)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText('确定')
        buttons.button(QDialogButtonBox.Cancel).setText('取消')
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec_() != QDialog.Accepted:
            return False

        token = token_edit.text().strip()
        if not token:
            QMessageBox.warning(self, '配置令牌', '令牌不能为空。')
            return False

        self.wiki_sync.set_token(token)
        log_info('[WAWlauncher.py] _ensure_wiki_credentials: 已保存 WIKI 编辑令牌')
        return True

    def _wiki_sync_push_clicked(self):
        """点击「发布更改」：编辑者通过 git push 发布本地改动"""
        if getattr(self, '_wiki_sync_running', False):
            QMessageBox.information(self, '发布 WIKI', '已有同步任务在进行中，请稍候。')
            return
        if not getattr(self, 'is_inner', False):
            QMessageBox.warning(self, '发布 WIKI', '仅内测成员可编辑并发布 WIKI 内容。')
            return

        # 确保已配置凭证（未配置则引导用户输入）
        if not self._ensure_wiki_credentials():
            return

        username = self.wiki_sync.get_username()
        token = self.wiki_sync.get_token()

        self._wiki_sync_running = True
        self._set_wiki_action_buttons_enabled(False, busy_action='push')
        self._show_wiki_sync_dialog('正在发布 WAW WIKI...')
        log_info('[WAWlauncher.py] _wiki_sync_push_clicked: 开始后台发布 WIKI')

        def _worker():
            ok, msg = False, ''
            try:
                def progress(message, percent=-1):
                    self._wiki_sync_progress.emit(message, percent)
                ok, msg, _stat = self.wiki_sync.push(username, token, progress_callback=progress)
            except Exception as e:
                msg = str(e)
            finally:
                self._wiki_sync_running = False
                log_info('[WAWlauncher.py] WIKI push 后台任务已释放运行状态', force=True)
            self._wiki_sync_finished.emit('push', ok, msg)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_wiki_sync_finished(self, action, success, message):
        """WIKI 同步完成回调（主线程）"""
        log_info(f'[WAWlauncher.py] _on_wiki_sync_finished: action={action} success={success}', force=True)
        self._wiki_sync_running = False
        self._set_wiki_action_buttons_enabled(True)
        self._close_wiki_sync_dialog()
        if action == 'pull_and_open':
            # 首次 clone 完成后，自动加载 WIKI 页面
            if success:
                log_info('[WAWlauncher.py] _on_wiki_sync_finished: 首次 clone 完成，加载 WIKI 页面')
                try:
                    self._embed_waw_wiki_load_page()
                except Exception as e:
                    log_error(f'[WAWlauncher.py] _on_wiki_sync_finished: 加载 WIKI 页面失败 - {e}')
                    QMessageBox.warning(self, '加载 WIKI', f'WIKI 下载成功，但加载页面失败：{e}')
            else:
                QMessageBox.warning(self, '下载 WIKI',
                                    f'首次下载 WIKI 失败：{message}\n\n'
                                    '请检查网络后点击「同步最新」重试。')
        elif action == 'pull':
            if success:
                if getattr(self, '_wiki_webview', None) is not None:
                    try:
                        self._wiki_webview.reload()
                    except Exception:
                        pass
                QMessageBox.information(self, '同步 WIKI', message)
            else:
                QMessageBox.warning(self, '同步 WIKI', message)
        elif action == 'push':
            if success:
                QMessageBox.information(self, '发布 WIKI', message)
            else:
                QMessageBox.warning(self, '发布 WIKI', message)
        elif action == 'auto_pull':
            # 静默后台同步只需恢复按钮状态，不打扰玩家。
            pass

    def _show_wiki_sync_dialog(self, text):
        """Show a small busy progress dialog for user-initiated Wiki sync."""
        self._close_wiki_sync_dialog()
        dialog = QDialog(self)
        dialog.setWindowTitle('WAW WIKI')
        dialog.setModal(False)
        dialog.setFixedSize(360, 125)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(22, 18, 22, 18)
        label = QLabel(text, dialog)
        label.setAlignment(Qt.AlignCenter)
        progress = QProgressBar(dialog)
        progress.setRange(0, 0)
        progress.setTextVisible(False)
        progress.setFixedHeight(12)
        layout.addWidget(label)
        layout.addWidget(progress)
        self._wiki_sync_dialog = dialog
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def _close_wiki_sync_dialog(self):
        dialog = getattr(self, '_wiki_sync_dialog', None)
        self._wiki_sync_dialog = None
        if dialog is not None:
            try:
                dialog.close()
                dialog.deleteLater()
            except RuntimeError:
                pass

    def _set_wiki_action_buttons_enabled(self, enabled, busy_action=None):
        log_info(
            f'[WAWlauncher.py] _set_wiki_action_buttons_enabled: enabled={enabled} '
            f'running={getattr(self, "_wiki_sync_running", False)}',
            force=True)
        for widget in (getattr(self, '_waw_wiki_embed_page', None),
                       getattr(self, '_waw_db_embed_page', None)):
            buttons = getattr(widget, '_wiki_action_buttons', [])
            log_info(
                f'[WAWlauncher.py] WIKI按钮扫描: page={id(widget)} count={len(buttons)}',
                force=True)
            for _text, button in buttons:
                old_text = button.text()
                is_sync_button = ('同步' in str(_text)) or ('同步' in old_text)
                log_info(
                    f'[WAWlauncher.py] WIKI按钮状态前: stored={_text!r} current={old_text!r} '
                    f'button={id(button)} match={is_sync_button}',
                    force=True)
                button.setEnabled(enabled)
                # 以按钮当前文字为后备判断，兼容旧版本或外部页面使用的文案。
                if is_sync_button:
                    button.setText(_text if enabled else '正在同步中')
                elif _text == '发布更改':
                    button.setText('发布更改' if enabled or busy_action != 'push' else '发布中')
                log_info(
                    f'[WAWlauncher.py] WIKI按钮状态后: current={button.text()!r} '
                    f'enabled={button.isEnabled()} button={id(button)}',
                    force=True)

    def _on_wiki_sync_progress(self, message, percent):
        dialog = getattr(self, '_wiki_sync_dialog', None)
        if dialog is None:
            return
        label = dialog.findChild(QLabel)
        progress = dialog.findChild(QProgressBar)
        if label is not None:
            label.setText(message)
        if progress is not None and percent >= 0:
            if progress.minimum() == 0 and progress.maximum() == 0:
                progress.setRange(0, 100)
            progress.setValue(percent)

    def _auto_wiki_pull_if_cloned(self):
        """启动后静默后台检查 WIKI 更新。

        仅当本地已有 git clone（.git 目录存在）时才触发，
        首次 clone 由用户手动点击 WIKI 页面触发，不在此处处理。
        完全静默：不弹任何提示，不阻塞 UI。

        wiki_sync.pull() 内部会先检查本地是否有未发布的改动，
        有改动时跳过 reset --hard 并记录警告，不会覆盖本地编辑内容。
        """
        wiki_dir = getattr(self.paths, 'wiki_dir', None)
        if not wiki_dir:
            return
        git_dir = os.path.join(wiki_dir, '.git')
        if not os.path.isdir(git_dir):
            # 本地尚未 clone，跳过
            return
        if getattr(self, '_wiki_sync_running', False):
            return

        self._wiki_sync_running = True
        self._set_wiki_action_buttons_enabled(False)
        log_info('[WAWlauncher.py] _auto_wiki_pull_if_cloned: 后台静默检查 WIKI 更新')

        def _worker():
            ok, msg = False, ''
            try:
                ok, msg = self.wiki_sync.pull(check_local_changes=True)
                if ok:
                    log_info(f'[WAWlauncher.py] _auto_wiki_pull_if_cloned: WIKI 静默更新完成 - {msg}')
                else:
                    log_warning(f'[WAWlauncher.py] _auto_wiki_pull_if_cloned: WIKI 静默更新失败 - {msg}')
            except Exception as e:
                msg = str(e)
                log_warning(f'[WAWlauncher.py] _auto_wiki_pull_if_cloned: 异常 - {e}')
            self._wiki_sync_finished.emit('auto_pull', ok, msg)

        threading.Thread(target=_worker, daemon=True).start()

    def _embed_waw_global_data(self):
        """嵌入WAW总体数据"""
        self.sound_play()
        try:
            self.kbn_frame.hide()
            win = self.waw_global_data_window
            if win is None:
                return
            data = getattr(self, 'global_battle_data', [])
            win.load_data(data)
            self._create_embed_page(win, self._waw_global_embed_layout,
                                    self._waw_global_embed_page, 'WAW总体数据')
            self._main_stack.setCurrentIndex(6)
        except Exception as e:
            log_error(f'[WAWlauncher.py] _embed_waw_global_data: {e}')

    def _show_bulletin_in_commander(self):
        """在指挥官模式下，左边显示留言板，右边保持指挥官按钮"""
        self.sound_play()
        if not self._ensure_bulletin_loaded(source='click'):
            return
        self._main_stack.setCurrentIndex(0)  # 回到主菜单页面
        self.ui.tabWidget.setCurrentIndex(self._bulletin_tab_index)
        self._bulletin_update_login_state()
        if not self._bulletin_messages:
            self._bulletin_load()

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
        if getattr(self, '_wiki_server', None) is not None:
            try:
                self._wiki_server.shutdown()
                self._wiki_server.server_close()
                self._wiki_server = None
            except Exception as e:
                log_warning(f'[WAWlauncher_1.32.py] closeEvent: 关闭 WIKI 服务器时出错 - {e}')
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

    # 必须在创建 QApplication 前设置。启用后，Qt 的窗口、控件和屏幕
    # geometry 均使用逻辑像素；图片资源按设备像素比选择高分辨率版本。
    # QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    # QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)
    logging.info('已启用 Qt High DPI 逻辑像素缩放和高 DPI 图片支持')

    app = QApplication(sys.argv)
    try:
        paths = PathConfig()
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
