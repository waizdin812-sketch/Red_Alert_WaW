# -*- coding: utf-8 -*-
"""游戏设置与运行 Mixin

包含游戏启动、联机、分辨率设置、画面设置、序列号、出厂设置等功能。
"""
import os
import re
import random
import time
import subprocess
import logging
import traceback

from shutil import rmtree
from ctypes import windll
from functools import partial

from PyQt5 import QtCore, QtWidgets, QtMultimedia
from PyQt5.QtCore import QUrl
from PyQt5.QtWidgets import QApplication, QMessageBox, QWidget, QVBoxLayout, QHBoxLayout

from launcher_lib.core.helpers import (
    error_msg,
    copyfile_force,
    removefile_force,
    get_url,
    run_exe_async,
    subrun,
    proc_exist_ra2,
    terminate_edge_process_gracefully,
    init_adapters_ip,
    is_contain_chinese_space,
)
from launcher_lib.styles.style import (
    break_connection_button_style,
    break_connection_combo_box_style,
    break_connection_combo_box_style_reset,
    break_connection_button_style_reset,
    label_status_style_red,
    label_status_style_black,
)
from launcher_lib.core.logger import log_info, log_error, log_warning

_translate = QtCore.QCoreApplication.translate
SCALE_FACTOR = 1


class GameMixin:
    """游戏设置与运行相关方法的 Mixin"""

    def _singleplayer_debug_log(self, message):
        """使用项目统一日志处理器记录单人窗口首次打开链路。"""
        log_info(f'[SinglePlayerTrace] {message}', force=True)

    def _create_singleplayer_window(self, preloading=False):
        """创建并缓存单人游戏窗口，供预加载和点击入口共用。"""
        if self._singleplayer_window is not None:
            self._singleplayer_debug_log('复用已缓存窗口')
            return self._singleplayer_window

        from launcher_lib.ui.singleplayer_window import SinglePlayerWindow
        self._singleplayer_debug_log(f'开始创建窗口，preloading={preloading}')
        self._singleplayer_window = SinglePlayerWindow(
            parent=self,
            map_value=self.map_value,
            csf_value=self.csf_value,
            country_mapping=self.country_mapping,
            mix_lang=self.mix_lang,
            mix99=self.mix99,
            preloading=preloading,
        )
        self._singleplayer_window.game_start_requested.connect(self._on_singleplayer_start)
        self._singleplayer_debug_log('窗口构造完成并连接信号')
        return self._singleplayer_window

    def _preload_singleplayer_window(self):
        """MIX 准备完成后，在主窗口已经显示时预创建单人游戏窗口。"""
        if self._singleplayer_window is not None or not self._mix_ready:
            return
        try:
            self._singleplayer_debug_log('开始预加载窗口')
            self._create_singleplayer_window(preloading=True)
            self._singleplayer_debug_log('预加载窗口完成')
            log_info('[game_mixin.py] 单人游戏窗口预加载完成')
        except Exception as exc:
            logging.warning(f'[game_mixin.py] 单人游戏窗口预加载失败，将由首次点击重试: {exc}')

    def sound_play(self):
        self.sound_player.stop()
        self.sound_player.play()

    def button1(self):
        # 运行设置
        self.sound_play()
        self._ensure_settings_page_attached()
        self.ui.tabWidget.setCurrentIndex(5)

    def _ensure_settings_page_attached(self):
        """首次打开运行设置页时挂载滚动内容，避免阻塞启动首屏。"""
        if getattr(self, '_settings_page_attached', False):
            return

        started_at = time.perf_counter()
        self.ui.scrollArea_3.setWidget(self.ui.scrollAreaWidgetContents_3)
        elapsed = time.perf_counter() - started_at
        self._settings_page_attached = True
        if hasattr(self, '_timings'):
            self._timings['lazy_settings_attach'] = elapsed
        log_info(
            f'[game_mixin.py] 运行设置滚动内容首次挂载完成，耗时 {elapsed:.4f}s',
            force=True,
        )

    def _ensure_game_help_loaded(self, source='click'):
        """Idempotently replace the fixed placeholder with the full help page."""
        if getattr(self, '_game_help_loaded', False):
            log_info(
                f'[game_mixin.py] Game Help ensure skip: already loaded source={source}',
                force=True,
            )
            return True
        if getattr(self, '_game_help_loading', False):
            log_info(
                f'[game_mixin.py] Game Help ensure skip: loading source={source}',
                force=True,
            )
            return False

        self._game_help_loading = True
        old_page = self.ui.tabWidget.widget(self._game_help_tab_index)
        new_page = None
        log_info(f'[game_mixin.py] Game Help lazy load start source={source}', force=True)
        try:
            from launcher_lib.ui.game_help_page import build_game_help_page
            new_page = build_game_help_page(self.ui, self)
            self.ui.textBrowser_11.setOpenExternalLinks(True)
            self.ui.textBrowser_13.setOpenExternalLinks(True)

            self._game_help_loaded = True
            self._apply_game_help_style()
            index = self._game_help_tab_index
            self.ui.tabWidget.removeTab(index)
            self.ui.tabWidget.insertTab(index, new_page, '')
            old_page.deleteLater()
            log_info(f'[game_mixin.py] Game Help lazy load success source={source}', force=True)
            return True
        except Exception as exc:
            self._game_help_loaded = False
            self.ui.tab_3 = old_page
            if new_page is not None and self.ui.tabWidget.indexOf(new_page) < 0:
                new_page.deleteLater()
            log_error(
                f'[game_mixin.py] Game Help lazy load failed source={source}: {exc}\n'
                f'{traceback.format_exc()}'
            )
            return False
        finally:
            self._game_help_loading = False

    def button2(self):
        # 游戏说明
        self.sound_play()
        if self._ensure_game_help_loaded(source='click'):
            self.ui.tabWidget.setCurrentIndex(self._game_help_tab_index)

    def button3(self):
        # 今日推荐
        self.sound_play()
        self._ensure_today_recommendation_loaded(source='click')
        self.ui.tabWidget.setCurrentIndex(2)

    def button4(self):
        # 多人联机
        self.sound_play()
        self._ensure_multiplayer_page_attached()
        self.ui.tabWidget.setCurrentIndex(3)

    def _ensure_multiplayer_page_attached(self):
        """首次打开多人联机页时挂载滚动内容，避免阻塞启动首屏。"""
        if getattr(self, '_multiplayer_page_attached', False):
            return

        started_at = time.perf_counter()
        self.ui.scrollArea_2.setWidget(self.ui.scrollAreaWidgetContents_2)
        elapsed = time.perf_counter() - started_at
        self._multiplayer_page_attached = True
        if hasattr(self, '_timings'):
            self._timings['lazy_multiplayer_attach'] = elapsed
        log_info(
            f'[game_mixin.py] 多人联机滚动内容首次挂载完成，耗时 {elapsed:.4f}s',
            force=True,
        )

    def button5(self):
        # 赞助作者
        self.sound_play()
        self.ui.tabWidget.setCurrentIndex(4)

    def start_game(self):
        """打开多人游戏（联机遭遇战）—— 嵌入主窗口内显示"""
        log_info('[game_mixin.py] GameMixin.start_game: 嵌入多人联机大厅', force=True)
        try:
            if not self._ensure_mix_data_ready():
                QMessageBox.information(self, '提示', '游戏数据尚未准备完成，请稍后再试。')
                return
            self.sound_play()
            # 检查中文路径
            if is_contain_chinese_space(self.realpath):
                QMessageBox.critical(
                    self, "运行错误", f"请将世界战火放置在不含中文的路径下。当前路径: {self.realpath}")
                return
            # 检查是否第一次运行（未安装游戏）
            if self.first_run == '1':
                self.update_game()
                return
            # 检查是否已注册个人中心（有 user_code 且有 display_name）
            user_code = self.user_config.get('user_code', '')
            display_name = self.user_config.get('display_name', '')
            if not user_code or not display_name:
                from PyQt5.QtWidgets import QMessageBox as _QMB
                _QMB.information(
                    self, "请先注册战绩系统",
                    "进入多人游戏大厅前，请先在「战绩系统」完成注册并设置昵称。\n\n"
                    "即将为您打开战绩系统，注册完成后请重新点击多人游戏。"
                )
                # 自动弹出战绩系统
                try:
                    self._open_personal_center()
                except Exception as _e:
                    log_warning(f'[game_mixin.py] start_game: 打开战绩系统失败 - {_e}')
                return
            display_name = self.user_config.get('display_name', '')
            # 检查虚拟IP：优先使用已连接的n2n虚拟IP，否则扫描所有可能的虚拟IP让用户选择
            n2n_ip = self._resolve_n2n_ip_for_multiplayer()
            if n2n_ip is None:
                # 用户取消选择或没有虚拟IP
                return
            log_info(f'[game_mixin.py] start_game: 使用虚拟IP={n2n_ip}', force=True)

            # 懒加载多人游戏窗口（虚拟IP变化时需要重建）
            if (not hasattr(self, '_multiplayer_window') or self._multiplayer_window is None
                    or getattr(self._multiplayer_window, '_my_n2n_ip', None) != n2n_ip):
                from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
                # 关闭旧窗口
                if self._multiplayer_window is not None:
                    try:
                        self._multiplayer_window.close()
                    except Exception:
                        pass
                # 获取玩家名
                player_name = getattr(self, 'player_id', '') or '玩家'
                display_name = self.user_config.get('display_name', '')
                self._multiplayer_window = MultiPlayerWindow(
                    parent=self,
                    map_value=self.map_value,
                    csf_value=self.csf_value,
                    country_mapping=self.country_mapping,
                    mix_lang=self.mix_lang,
                    mix99=self.mix99,
                    player_name=player_name,
                    display_name=display_name,
                    n2n_ip=n2n_ip,
                )
                # 连接游戏开始信号 → 启动一次性战绩监控线程
                self._multiplayer_window.game_start_requested.connect(self._on_multiplayer_start)
                # 嵌入主窗口
                self._embed_multiplayer_lobby()
            else:
                # 窗口已存在且嵌入过，直接切到嵌入页
                if self._embedded_multiplayer and self._multiplayer_window.isVisible():
                    self._main_stack.setCurrentIndex(8)
                    return
                # 窗口被 n2n 掉线自动关闭过，需重新嵌入
                self._embed_multiplayer_lobby()
        except Exception as e:
            log_error('[game_mixin.py] GameMixin.start_game: 嵌入多人联机窗口错误')
            logging.critical(repr(e))
            error_msg(e)

    def _embed_multiplayer_lobby(self):
        """将已创建的多人联机窗口嵌入主窗口 stacked widget 页面 6"""
        mp = self._multiplayer_window
        if mp is None:
            return

        def _on_mp_return():
            """多人嵌入页面返回到主菜单"""
            self._main_stack.setCurrentIndex(0)

        # 移除 QDialog 窗口标志，转为普通 widget
        mp.setWindowFlags(QtCore.Qt.Widget)
        mp.setParent(self._multiplayer_embed_page)
        # setWindowFlags 可能触发 Qt 内部重建，强制重新应用样式表
        mp_style = mp.styleSheet()
        if mp_style:
            mp.setStyleSheet('')
            mp.setStyleSheet(mp_style)

        embed_container = QWidget()
        embed_container.setStyleSheet('background-color: #0d0d1a;')
        embed_layout = QVBoxLayout(embed_container)
        embed_layout.setContentsMargins(0, 0, 0, 0)
        embed_layout.setSpacing(0)

        # 顶部返回栏
        top_bar = QWidget()
        top_bar.setFixedHeight(36)
        top_bar.setStyleSheet(
            'background-color: #1a0000; border-bottom: 1px solid #800000;')
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(10, 0, 10, 0)
        top_layout.setSpacing(6)

        back_btn = QtWidgets.QPushButton('← 返回主菜单')
        back_btn.setStyleSheet(
            'QPushButton { color: #FFD400; background: transparent;'
            ' border: 1px solid #800000; border-radius: 3px;'
            ' font: 10pt "Microsoft YaHei"; padding: 2px 12px; }'
            'QPushButton:hover { background: #330000; }')
        back_btn.clicked.connect(_on_mp_return)
        top_layout.addWidget(back_btn)
        top_layout.addStretch()
        embed_layout.addWidget(top_bar)

        # 多人联机主体
        embed_layout.addWidget(mp, 1)

        # 嵌入后若窗口因 n2n 断开等原因调用 close()，自动切回主菜单
        # 继承自 QDialog.close() → 会隐藏自己并 emit rejected
        mp.rejected.connect(_on_mp_return)

        # 清空旧布局，放入新容器
        self._clear_layout(self._multiplayer_embed_layout)
        self._multiplayer_embed_layout.addWidget(embed_container)

        # 切换到嵌入页面
        self._main_stack.setCurrentIndex(8)
        self._embedded_multiplayer = True

        # 确保窗口显示
        mp.show()
        mp.ensurePolished()
    def start_singleplayer(self):
        """打开单人游戏（遭遇战）配置 —— 嵌入主窗口内，而非弹出独立对话框"""
        self._singleplayer_debug_log('用户点击单人游戏按钮：进入 start_singleplayer（嵌入模式）')
        log_info('[game_mixin.py] GameMixin.start_singleplayer: 嵌入单人游戏', force=True)
        try:
            self._singleplayer_debug_log('开始检查 MIX 数据')
            if not self._ensure_mix_data_ready():
                self._singleplayer_debug_log('MIX 数据未就绪，返回')
                QMessageBox.information(self, '提示', '游戏数据尚未准备完成，请稍后再试。')
                return
            self.sound_play()
            # 检查中文路径
            if is_contain_chinese_space(self.realpath):
                QMessageBox.critical(
                    self, "运行错误", f"请将世界战火放置在不含中文的路径下。当前路径: {self.realpath}")
                return
            # 检查是否第一次运行（未安装游戏）
            if self.first_run == '1':
                self._singleplayer_debug_log('检测到首次运行，转入 update_game')
                self.update_game()
                return
            # 首次点击时创建窗口
            self._create_singleplayer_window()
            # 嵌入主窗口
            self._embed_singleplayer()
        except Exception as e:
            self._singleplayer_debug_log(f'打开窗口异常：{repr(e)}')
            log_error('[game_mixin.py] GameMixin.start_singleplayer: 嵌入单人游戏窗口错误')
            logging.critical(repr(e))
            error_msg(e)

    def _embed_singleplayer(self):
        """将已创建的单人游戏窗口嵌入主窗口的 stacked widget 页面 1"""
        sp = self._singleplayer_window
        if sp is None:
            return

        # 如果已经嵌入过（只是被隐藏），直接恢复显示
        if self._embedded_singleplayer:
            self._main_stack.setCurrentIndex(1)
            if hasattr(sp, '_has_been_shown') and sp._has_been_shown:
                QtCore.QTimer.singleShot(0, sp._refresh_initial_preview)
            return

        self._singleplayer_debug_log('开始嵌入单人游戏窗口')

        # 1. 移除 QDialog 窗口标志，转为普通 widget
        sp.setWindowFlags(QtCore.Qt.Widget)
        sp.setParent(self._singleplayer_embed_page)
        # setWindowFlags 可能触发 Qt 内部重建，强制重新应用样式表
        sp_style = sp.styleSheet()
        if sp_style:
            sp.setStyleSheet('')
            sp.setStyleSheet(sp_style)

        # 2. 创建嵌入容器：背景由 SinglePlayerWindow 根层统一绘制。
        # 容器必须透明，否则会把 optionsbg.png 完全盖住。
        embed_container = QWidget()
        embed_container.setAttribute(QtCore.Qt.WA_TranslucentBackground)
        embed_container.setStyleSheet('background: transparent;')
        embed_layout = QVBoxLayout(embed_container)
        embed_layout.setContentsMargins(0, 0, 0, 0)
        embed_layout.setSpacing(0)

        # 顶部返回栏
        top_bar = QWidget()
        top_bar.setFixedHeight(36)
        top_bar.setStyleSheet(
            'background-color: #1a0000; border-bottom: 1px solid #800000;'
        )
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(10, 0, 10, 0)
        top_layout.setSpacing(6)

        back_btn = QtWidgets.QPushButton('← 返回主菜单')
        back_btn.setStyleSheet(
            'QPushButton { color: #FFD400; background: transparent;'
            ' border: 1px solid #800000; border-radius: 3px;'
            ' font: 10pt "Microsoft YaHei"; padding: 2px 12px; }'
            'QPushButton:hover { background: #330000; }'
        )
        def _on_singleplayer_embed_return():
            # The save page is a child view of the single-player screen. Its
            # top-left back button should leave the save page first, while
            # the same button on the normal view still leaves to the menu.
            root_stack = getattr(sp, '_root_stack', None)
            if root_stack is not None and root_stack.currentIndex() == 2:
                root_stack.setCurrentIndex(0)
                back_btn.setText('← 返回主菜单')
            else:
                self._exit_embedded_singleplayer()

        back_btn.clicked.connect(_on_singleplayer_embed_return)
        self._singleplayer_embed_back_btn = back_btn
        top_layout.addWidget(back_btn)
        top_layout.addStretch()
        embed_layout.addWidget(top_bar)

        # 单人游戏主体
        sp_widget = sp  # SinglePlayerWindow 本身就是完整的 QWidget
        sp_widget.setStyleSheet(sp_widget.styleSheet())  # 保持原样式不变
        embed_layout.addWidget(sp_widget, 1)  # stretch=1，占据剩余空间

        # 3. 清空旧布局，放入新容器
        self._clear_layout(self._singleplayer_embed_layout)
        self._singleplayer_embed_layout.addWidget(embed_container)

        # 4. 切换到嵌入页面
        self._main_stack.setCurrentIndex(1)
        self._embedded_singleplayer = True

        # 5. 手动触发首次显示逻辑（原 QDialog.showEvent 中的内容）
        if not getattr(sp, '_has_been_shown', False):
            sp._has_been_shown = True
            sp._preloading = False
            sp._sound_enabled = True
            QtCore.QTimer.singleShot(0, sp._refresh_initial_preview)
        else:
            # 再次嵌入时刷新预览
            QtCore.QTimer.singleShot(0, sp._refresh_initial_preview)

        self._singleplayer_debug_log('单人游戏窗口嵌入完成')

    @staticmethod
    def _clear_layout(layout):
        """清空布局中的所有子控件"""
        if layout is None:
            return
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
            elif item.layout():
                GameMixin._clear_layout(item.layout())

    def _exit_embedded_singleplayer(self):
        """从单人游戏嵌入页面返回主菜单"""
        self._singleplayer_debug_log('返回主菜单')
        self._main_stack.setCurrentIndex(0)
        # 不销毁窗口，保持用户之前的选择

    def _on_singleplayer_start(self, config):
        """单人游戏窗口发射开始游戏信号后的处理
        
        以一次性模式启动 GameDetectThread：
        - 线程会在后台轮询检测游戏进程
        - 检测到游戏进入对局后开始记录战绩
        - 游戏进程退出后线程自动停止
        - 若 120 秒内未检测到游戏进程，线程也会自动退出（超时保护）
        """
        log_info(f'[game_mixin.py] GameMixin._on_singleplayer_start: 收到开始游戏请求, 地图={config.get("map_name")}', force=True)

        # 检查 MIX 数据是否就绪（热重载后 rulesmd_value 可能已更新）
        if self.rulesmd_value is None:
            log_warning('[game_mixin.py] _on_singleplayer_start: rulesmd_value 为空，跳过游戏检测')
            return

        # 停止旧的检测线程（安全措施，正常情况旧线程已退出）
        if hasattr(self, 'game_thread') and self.game_thread is not None:
            try:
                self.game_thread.running = False
            except Exception:
                pass

        # 创建新的检测线程，启用一次性模式（完成一轮游戏后自动退出）
        from launcher_lib.core.threads import GameDetectThread
        self.game_thread = GameDetectThread(
            self.rulesmd_value,
            self.csf_value,
            session_ini_path=os.path.join(os.getcwd(), 'spawn.ini'),
        )
        self.game_thread.enable_one_shot()
        self.game_thread.start()
        log_info('[game_mixin.py] _on_singleplayer_start: 一次性游戏检测线程已启动', force=True)

    def _on_multiplayer_start(self, config):
        """多人游戏窗口发射开始游戏信号后的处理
        
        与单人模式相同，以一次性模式启动 GameDetectThread：
        - 线程会在后台轮询检测游戏进程
        - 检测到游戏进入对局后开始记录战绩
        - 游戏进程退出后线程自动停止
        - 若 120 秒内未检测到游戏进程，线程也会自动退出（超时保护）
        
        注意：多人窗口自己有简易的进程监控（QTimer 轮询），用于 UI 层面的状态恢复。
        GameDetectThread 负责深度内存战绩记录，两者并行不冲突。
        """
        log_info(f'[game_mixin.py] _on_multiplayer_start: 收到多人游戏开始请求', force=True)

        # 检查 MIX 数据是否就绪
        if self.rulesmd_value is None:
            log_warning('[game_mixin.py] _on_multiplayer_start: rulesmd_value 为空，跳过游戏检测')
            return

        # 停止旧的检测线程（安全措施，正常情况旧线程已退出）
        if hasattr(self, 'game_thread') and self.game_thread is not None:
            try:
                self.game_thread.running = False
            except Exception:
                pass

        # 创建新的检测线程，启用一次性模式
        from launcher_lib.core.threads import GameDetectThread
        self.game_thread = GameDetectThread(
            self.rulesmd_value,
            self.csf_value,
            session_ini_path=os.path.join(os.getcwd(), 'spawn.ini'),
        )
        self.game_thread.enable_one_shot()
        self.game_thread.start()
        log_info('[game_mixin.py] _on_multiplayer_start: 一次性游戏检测线程已启动', force=True)

    def break_connection(self):
        self.ui.label_2.setStyleSheet(label_status_style_red)
        self.ui.pushButton_8.setDisabled(True)
        self.ui.pushButton_8.setStyleSheet(break_connection_button_style)
        self.ui.comboBox_2.setDisabled(True)
        self.ui.comboBox_2.setStyleSheet(break_connection_combo_box_style)
        self.ui.pushButton_8.setText(_translate("MainWindow", "正在断开..."))

        # 停止 ping 扫描线程
        self._stop_ping_scan()

        terminate_edge_process_gracefully(self.online_server)
        for i in range(50):
            time.sleep(0.1)
            QApplication.processEvents()

        init_adapters_ip(self.virture_ip_mapping)
        self.ui.pushButton_8.setText(_translate("MainWindow", "连接"))
        self.ui.pushButton_8.setDisabled(False)
        self.ui.comboBox_2.setDisabled(False)
        self.ui.comboBox_2.setStyleSheet(break_connection_combo_box_style_reset)
        self.ui.label_2.setStyleSheet(label_status_style_black)
        # 清空虚拟IP相关状态
        self.n2n_ip = None
        self.online_server = None
        self.current_virture_ip = None
        log_info('[game_mixin.py] break_connection: 已清空 n2n_ip / online_server / current_virture_ip', force=True)

    def button7(self):
        # 联机
        log_info('[game_mixin.py] GameMixin.button7: 联机按钮点击')
        try:
            if not self.connect_network or self.player_id in self.bad_ids:
                QMessageBox.critical(self, "网络无法连接", f"网络无法连接，请检查您的网络或关闭加速器，并重新启动启动器")
                return
            
            text = self.ui.pushButton_8.text()
            if text == '连接':
                log_info('[game_mixin.py] GameMixin.button7: 开始连接联机服务器', force=True)
                init_adapters_ip(self.virture_ip_mapping)
                self.online_thread.start()
                # self.detect_online_thread.start()
            elif text == '断开连接':
                log_info('[game_mixin.py] GameMixin.button7: 断开联机连接', force=True)
                self.detect_online_thread.terminate()  # 结束监视进程
                # 停止 ping 扫描线程
                self._stop_ping_scan()
                self.ui.label_2.setStyleSheet(label_status_style_red)
                self.ui.pushButton_8.setDisabled(True)
                self.ui.pushButton_8.setStyleSheet(break_connection_button_style)
                self.ui.comboBox_2.setDisabled(True)
                self.ui.comboBox_2.setStyleSheet(break_connection_combo_box_style)
                self.ui.pushButton_8.setText(_translate("MainWindow", "正在断开..."))

                terminate_edge_process_gracefully(self.online_server)
                for i in range(50):
                    time.sleep(0.1)
                    QApplication.processEvents()
                # terminate_exe('edge.exe')
                init_adapters_ip(self.virture_ip_mapping)
                self.ui.pushButton_8.setText(_translate("MainWindow", "连接"))
                self.ui.pushButton_8.setDisabled(False)
                self.ui.pushButton_8.setStyleSheet(break_connection_button_style_reset)
                self.ui.comboBox_2.setDisabled(False)
                self.ui.comboBox_2.setStyleSheet(break_connection_combo_box_style_reset)
                self.ui.label_2.setStyleSheet(f"border-radius: {10*SCALE_FACTOR}px; \n"
                                          f"border:{3*SCALE_FACTOR}px groove gray;\n"
                                          "border-style: outset;\n"
                                          "background-color: rgb(0, 0, 0)")
                # 清空虚拟IP相关状态
                self.n2n_ip = None
                self.online_server = None
                self.current_virture_ip = None
                log_info('[game_mixin.py] button7: 断开连接，已清空 n2n_ip / online_server / current_virture_ip', force=True)
            else:
                logging.critical('怎么会出这种问题？？？？？我已经手足无措了')
        except Exception as e:
            logging.error('联机错误 (button7)')
            logging.critical(repr(e))
            error_msg(e)

    # ============================================================
    # 在线玩家 ping 扫描 + UDP 昵称广播相关方法
    # ============================================================

    def _start_ping_scan(self, ip_prefix, interval=30):
        """启动 ping 扫描线程 + UDP 昵称广播线程"""
        from launcher_lib.core.threads import PingScanThread, PlayerAnnounceThread
        import socket
        # 先停止旧的
        self._stop_ping_scan()
        log_info(f'[game_mixin.py] _start_ping_scan: 启动 ping 扫描，子网前缀={ip_prefix}')

        # 启动 ping 扫描线程
        self.ping_scan_thread = PingScanThread(ip_prefix=ip_prefix, interval=interval)
        self.ping_scan_thread.players_updated.connect(self._on_players_updated)
        self.ping_scan_thread.start()

        # 启动 UDP 昵称广播线程
        try:
            # 直接使用 n2n 虚拟 IP（由连接时从 edge 日志解析存入）
            my_ip = getattr(self, 'n2n_ip', None)
            if my_ip:
                # 广播地址：子网前缀 + .255
                broadcast_addr = ip_prefix + '.255'
                player_id = getattr(self, 'player_id', '') or '未知玩家'
                self.announce_thread = PlayerAnnounceThread(
                    player_id=player_id,
                    my_ip=my_ip,
                    broadcast_addr=broadcast_addr
                )
                self.announce_thread.players_map_updated.connect(self._on_players_map_updated)
                self.announce_thread.start()
                log_info(f'[game_mixin.py] _start_ping_scan: UDP 广播线程启动，my_ip={my_ip}')
            else:
                log_warning('[game_mixin.py] _start_ping_scan: 未能获取本机虚拟 IP，跳过 UDP 广播')
        except Exception as e:
            log_error(f'[game_mixin.py] _start_ping_scan: 启动 UDP 广播线程失败 - {e}')

    def _resolve_n2n_ip_for_multiplayer(self):
        """
        进入多人大厅前确认虚拟IP。
        1. 如果启动器已连接n2n（n2n_ip有值），直接返回（由 threads 连接成功时从 edge 日志解析存入）。
        2. 否则扫描本机所有网卡，找出前三位符合已知虚拟子网的IP（兼容 easyn2n 等第三方工具）。
           - 只找到一个：直接使用，无需用户确认。
           - 找到多个：弹出选择框让用户选。
        3. 一个都没找到，提示用户先联机，返回 None。
        4. 用户取消选择，返回 None。
        """
        import socket
        from PyQt5.QtWidgets import QMessageBox, QInputDialog

        # 直接使用启动器连接 n2n 时从 edge 日志解析到的完整虚拟IP
        n2n_ip = getattr(self, 'n2n_ip', None)
        if n2n_ip:
            log_info(f'[game_mixin.py] _resolve_n2n_ip_for_multiplayer: '
                     f'已连接n2n，使用虚拟IP={n2n_ip}', force=True)
            return n2n_ip

        # n2n_ip 为空（可能用 easyn2n 等第三方工具连接），扫描本机网卡
        log_info('[game_mixin.py] _resolve_n2n_ip_for_multiplayer: '
                 'n2n_ip 为空，扫描本机网卡寻找虚拟IP', force=True)

        # 获取所有已知虚拟子网前缀
        known_prefixes = list(getattr(self, 'virture_ip_mapping', {}).values())
        if not known_prefixes:
            # 兜底：使用硬编码的已知前缀
            known_prefixes = ['10.128.22', '10.231.81', '10.140.162', '10.183.221', '10.209.148']

        # 扫描本机所有网卡IP
        candidate_ips = []
        try:
            hostname = socket.gethostname()
            all_ips = socket.getaddrinfo(hostname, None)
            seen = set()
            for item in all_ips:
                ip = item[4][0]
                if ip in seen:
                    continue
                seen.add(ip)
                # 只处理 IPv4
                if ':' in ip:
                    continue
                # 检查是否匹配已知虚拟子网前缀
                for prefix in known_prefixes:
                    if ip.startswith(prefix + '.'):
                        candidate_ips.append(ip)
                        break
        except Exception as e:
            log_warning(f'[game_mixin.py] _resolve_n2n_ip_for_multiplayer: 扫描网卡失败 - {e}')

        log_info(f'[game_mixin.py] _resolve_n2n_ip_for_multiplayer: '
                 f'扫描到候选虚拟IP: {candidate_ips}', force=True)

        if len(candidate_ips) == 1:
            # 只有一个，直接使用
            found_ip = candidate_ips[0]
            log_info(f'[game_mixin.py] _resolve_n2n_ip_for_multiplayer: '
                     f'自动使用扫描到的虚拟IP={found_ip}', force=True)
            return found_ip

        if len(candidate_ips) > 1:
            # 多个候选，让用户选择
            chosen, ok = QInputDialog.getItem(
                self, "选择虚拟IP",
                "检测到多个虚拟网络IP，请选择本次联机使用的IP：",
                candidate_ips, 0, False
            )
            if ok and chosen:
                log_info(f'[game_mixin.py] _resolve_n2n_ip_for_multiplayer: '
                         f'用户选择虚拟IP={chosen}', force=True)
                return chosen
            return None

        # 一个都没找到，提示用户先联机
        QMessageBox.warning(
            self, "未检测到虚拟网络",
            "未检测到联机虚拟IP。\n\n"
            "请先通过启动器或 EasyN2N 等工具连接联机服务器后，再进入多人游戏。"
        )
        return None

    def _get_my_virtual_ip(self, ip_prefix):
        """获取本机虚拟 IP（直接返回 n2n_ip，不扫描物理网卡）"""
        return getattr(self, 'n2n_ip', None)

    def _stop_ping_scan(self):
        """停止 ping 扫描线程和 UDP 广播线程，并清空玩家列表"""
        if self.ping_scan_thread is not None and self.ping_scan_thread.isRunning():
            log_info('[game_mixin.py] _stop_ping_scan: 停止 ping 扫描线程')
            self.ping_scan_thread.stop()
            self.ping_scan_thread.wait(3000)
            self.ping_scan_thread = None
        # 停止 UDP 广播线程
        if hasattr(self, 'announce_thread') and self.announce_thread is not None:
            if self.announce_thread.isRunning():
                log_info('[game_mixin.py] _stop_ping_scan: 停止 UDP 广播线程')
                self.announce_thread.stop()
                self.announce_thread.wait(3000)
            self.announce_thread = None
        # 清空昵称映射缓存
        self._players_name_map = {}
        self._last_ping_ips = None
        # 清空列表显示
        try:
            self.ui.listWidget_online_players.clear()
            self.ui.label_online_players_title.setText('当前在线玩家（0人）')
        except Exception:
            pass

    def _on_players_map_updated(self, players_map):
        """UDP 广播收到新的昵称映射时，立即刷新 UI（不再等下次 ping 扫描）"""
        self._players_name_map = players_map
        # 有上一次 ping 扫描的 IP 列表缓存时，直接用新昵称刷新列表
        last_ips = getattr(self, '_last_ping_ips', None)
        if last_ips:
            self._on_players_updated(last_ips)
            log_info(f'[game_mixin.py] _on_players_map_updated: 昵称映射更新，已刷新UI {players_map}')
        else:
            log_info(f'[game_mixin.py] _on_players_map_updated: 昵称映射更新（尚无IP缓存）{players_map}')

    def _on_players_updated(self, ip_list):
        """ping 扫描结果回调，更新 UI 上的在线玩家列表（结合昵称映射显示）"""
        # 缓存最近 IP 列表，供 UDP 昵称到达时立即刷新 UI 使用
        self._last_ping_ips = ip_list
        try:
            from PyQt5.QtWidgets import QListWidgetItem
            self.ui.listWidget_online_players.clear()

            # 过滤掉自己的 IP
            my_ip = None
            if hasattr(self, 'announce_thread') and self.announce_thread is not None:
                my_ip = self.announce_thread.my_ip

            # 分离：自己 / 有昵称的 / 只有IP的
            my_entry = None
            named_players = []
            unnamed_players = []
            name_map = getattr(self, '_players_name_map', {})

            for ip in ip_list:
                if ip == my_ip:
                    my_entry = ip
                elif ip in name_map:
                    named_players.append((ip, name_map[ip]))
                else:
                    unnamed_players.append(ip)

            # 统计总人数（包含自己）
            count = len(ip_list)
            self.ui.label_online_players_title.setText(f'当前在线玩家（{count}人）')

            if count == 0:
                item = QListWidgetItem('  暂无在线玩家')
                self.ui.listWidget_online_players.addItem(item)
            else:
                # 先显示自己
                if my_entry:
                    my_name = getattr(self, 'player_id', '') or '我'
                    item = QListWidgetItem(f'  🟡  {my_name}（我）   ({my_entry})')
                    self.ui.listWidget_online_players.addItem(item)
                # 显示有昵称的玩家
                for ip, name in named_players:
                    item = QListWidgetItem(f'  🟢  {name}   ({ip})')
                    self.ui.listWidget_online_players.addItem(item)
                # 显示只有 IP 的玩家（昵称广播还未收到，显示IP作为临时标识）
                for ip in unnamed_players:
                    item = QListWidgetItem(f'  🟢  {ip}（昵称获取中...）')
                    self.ui.listWidget_online_players.addItem(item)

            log_info(f'[game_mixin.py] _on_players_updated: 更新在线玩家列表，共 {count} 人')
        except Exception as e:
            log_error(f'[game_mixin.py] _on_players_updated: 更新列表出错 - {e}')

    def _on_refresh_players_clicked(self):
        """手动刷新按钮：立即触发一次扫描"""
        if self.ping_scan_thread is not None and self.ping_scan_thread.isRunning():
            # 已有扫描线程在跑，直接重启一次（停止旧的，启动新的）
            ip_prefix = self.ping_scan_thread.ip_prefix
            self._start_ping_scan(ip_prefix)
        else:
            # 未连接状态，提示用户
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.information(self, '提示', '请先连接联机服务器后再刷新玩家列表。')

    def button9(self):
        if not os.path.exists(os.path.join(self.temp_path, 'tap-windows.exe')):
            url = self.paths.url_tap_windows
            get_url(url, self.temp_path)
        run_exe_async(os.path.join(self.temp_path, 'tap-windows.exe'))

    def button13(self, not_user_set=False):
        log_info('[game_mixin.py] GameMixin.button13: 设置全屏模式')
        try:
            if not os.path.exists('ddraw.ini'):
                log_warning('[game_mixin.py] GameMixin.button13: ddraw.ini 不存在，跳过')
                return
            data = self.read_file('ddraw.ini')
            data[13] = 'fullscreen=false\n'
            data[16] = 'windowed=false\n'
            with open('ddraw.ini', 'w', encoding='utf-8') as f:
                for d in data:
                    f.write(d)
            if not not_user_set:
                log_info('[game_mixin.py] GameMixin.button13: 已设置为全屏（用户手动设置）')
                self.user_config.mark_screen_set()
                self.user_config.save_if_dirty()
                with open(self.screen_path, 'w') as f:
                    f.write('1') # 兼容旧文件
            else:
                logging.info('已根据分辨率自动设置为全屏')
        except Exception as e:
            logging.error('全屏错误（button13）')
            logging.critical(repr(e))
            error_msg(e)

    def set_windowed(self, not_user_set=True):
        log_info('[game_mixin.py] GameMixin.set_windowed: 设置窗口化模式')
        try:
            if not os.path.exists('ddraw.ini'):
                log_warning('[game_mixin.py] GameMixin.set_windowed: ddraw.ini 不存在，跳过')
                return
            data = self.read_file('ddraw.ini')
            data[13] = 'fullscreen=false\n'
            data[16] = 'windowed=true\n'
            with open('ddraw.ini', 'w', encoding='utf-8') as f:
                for d in data:
                    f.write(d)
            if not not_user_set:
                log_info('[game_mixin.py] GameMixin.set_windowed: 已设置为窗口化（用户手动设置）')
                self.user_config.mark_screen_set()
                self.user_config.save_if_dirty()
                with open(self.screen_path, 'w') as f:
                    f.write('1') # 兼容旧文件
            else:
                logging.info('已根据分辨率自动设置为窗口化')
        except Exception as e:
            logging.error('窗口化错误（set_windowed）')
            logging.critical(repr(e))
            error_msg(e)

    def button49(self):
        # 开启轮核
        if self.ui.checkBox_2.isChecked():
            text = '开启'
        else:
            text = '关闭'
        data = self.read_file('ddraw.ini')
        index = 0
        for line in data:
            if 'singlecpu' in line:
                break
            index += 1
        if index == 0:
            return
        if text == '关闭':
            data[index] = 'singlecpu=true\n'
            logging.info('已关闭轮核')
        else:
            data[index] = 'singlecpu=false\n'
            logging.info('已开启轮核')
        with open('ddraw.ini', 'w', encoding='utf-8') as f:
            for d in data:
                f.write(d)
        with open(self.multicpu_path, 'w') as f:
            if text == '关闭':
                f.write('0')
                self.user_config.set('multicpu', 0)
            else:
                f.write('1')
                self.user_config.set('multicpu', 1)
        self.user_config.save_if_dirty()

    def button50(self):
        # 回到首页
        self.ui.tabWidget.setCurrentIndex(0)
        logging.info('返回首页')

    def button51(self):
        # 更换首页图像
        from PyQt5.QtGui import QMovie
        filePath, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "选取首页显示文件（.png .jpg .gif）", "./", "*.*")
        if not filePath:
            return
        if 'png' in filePath or 'jpg' in filePath or 'gif' in filePath:
            name = filePath.split('/')[-1]
            prefix = name.split('.')[-1]
            copyfile_force(filePath, os.path.join(self.paths.src_dir, f'page.{prefix}'))
            if self.mp4player is not None:
                self.mp4player.pause()
            self.wgt_video.close()
            self.movie = QMovie(os.path.join(self.paths.src_dir, f'page.{prefix}'))
            self.movie.setScaledSize(QtCore.QSize(self.desktop_width - 1000, self.desktop_height))
            self.ui.label.setMovie(self.movie)
            self.movie.start()
            logging.info('更换首页为其他图象')
        else:
            if self.mp4player is None:
                self.mp4player = QtMultimedia.QMediaPlayer()
                self.mp4playerlist = QtMultimedia.QMediaPlaylist()
                self.mp4player.setVideoOutput(self.wgt_video)
            name = filePath.split('/')[-1]
            prefix = name.split('.')[-1]
            copyfile_force(filePath, os.path.join(self.paths.src_dir, f'page.{prefix}'))
            content = QtMultimedia.QMediaContent(QUrl.fromLocalFile(filePath))
            self.mp4playerlist.addMedia(content)
            self.mp4playerlist.setPlaybackMode(
                QtMultimedia.QMediaPlaylist.CurrentItemInLoop)
            index = self.mp4playerlist.currentIndex()
            self.mp4playerlist.setCurrentIndex(index + 1)
            self.mp4player.setPlaylist(self.mp4playerlist)
            self.mp4player.play()
            self.wgt_video.show()
            logging.info('更换首页为其他视频')
        self.ui.tabWidget.setCurrentIndex(0)
        self.page_path = os.path.join(self.paths.src_dir, f'page.{prefix}')
        with open(self.page_path_file, 'w') as f:
            f.write(self.page_path)
        self.user_config.set('page_path', self.page_path)
        self.user_config.save_if_dirty()
        logging.info('保存用户首页设置')

    def button53(self):
        # 使用默认首页
        from PyQt5.QtGui import QMovie
        if self.mp4player is not None:
            self.mp4player.pause()
        self.wgt_video.close()
        filePath = self.paths.default_page_gif
        self.movie = QMovie(filePath)
        copyfile_force(filePath, os.path.join(self.paths.src_dir, 'page.gif'))
        self.ui.label.setMovie(self.movie)
        self.movie.start()
        self.ui.tabWidget.setCurrentIndex(0)
        self.page_path = os.path.join(self.paths.src_dir, 'page.gif')
        with open(self.page_path_file, 'w') as f:
            f.write(self.page_path)
        self.user_config.set('page_path', self.page_path)
        self.user_config.save_if_dirty()
        logging.info('使用默认首页')

    def button54(self):
        # 今日推荐的立即体验
        try:
            datas = self.read_file(self.inifile_path)
        except Exception as e:
            logging.critical(repr(e))
            logging.error('读取RA2MD.INI失败')
            return
        
        cid, ceng = self.country_mapping[self.country_name2]['id'], self.country_mapping[self.country_name]['eng']
        
        if 'Side=' in datas[19]:
            b = 0
        else:
            b = 1
        datas[19+b] = f'Side={ceng}\n'
        datas[20+b] = 'SideEx=-1\n'
        datas[24+b] = 'GameMode=5\n'
        k = int(190 * random.random())
        datas[25+b] = f'ScenIndex={k}\n'
        datas[26+b] = f'GameSpeed=1\n'
        datas[27+b] = f'Credits=30000\n'
        datas[28+b] = f'UnitCount=15\n'
        datas[34+b] = f'Slot01=4,{cid},-2\n'
        logging.info('当前版本的今日推荐暂不加选地图')
        with open(self.inifile_path, 'w') as f:
            for d in datas:
                f.write(d)
        self.start_game()

    def button55(self):
        # 开启调整画面选项
        subrun('画面调整选项.exe')
        logging.info('已开启画面调整选项')

    def button57(self):
        # 恢复默认选项
        try:
            data = self.read_file(self.inifile_path)
            rw, rh, rwi, rhi, data = self.get_screen_wh(data)
        except Exception as e:
            logging.critical(repr(e))
            logging.error('读取RA2MD.INI失败')
            return
        if self.desktop_width > 1080 and self.desktop_height > 1080:
            logging.info('检测到分辨率大于1080，设置默认全屏')  
            self.button13(True)
            data[rwi] = 'ScreenWidth=1920\n'
            data[rhi] = 'ScreenHeight=1080\n'
            self.modify_resolusion(reso='1920x1080', from_selector=False)
        else:
            logging.info('检测到分辨率小于等于1080，设置默认窗口化')
            self.set_windowed(True)
            data[rwi] = f'ScreenWidth={self.desktop_width}\n'
            data[rhi] = f'ScreenHeight={self.desktop_height}\n'
            self.modify_resolusion(reso=f'{self.desktop_width}x{self.desktop_height}', from_selector=False)
        with open(self.inifile_path, 'w') as f:
            for d in data:
                f.write(d)
        logging.info('已恢复默认')
    
    def button58(self):
        reply = QMessageBox.question(
                self, '温馨提示', '恢复首次安装后，您已下载的游戏文件、配置信息将会清空，游戏版本将回到首次安装时的版本，您确定要恢复吗？', QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            a = self.current_version
            if '_test' in a:
                self.switch_version()
            # 获取出厂时的正式版版本号
            urls = [self.paths.url_test_version,
                    self.paths.url_release_version,]
            if not os.path.exists(os.path.join(self.paths.release_dir, self.paths.version_filename)):
                try:
                    get_url(urls[1], self.release_path)
                    data = self.read_file(os.path.join(self.paths.release_dir, self.paths.version_filename), single=True)
                    version = data.strip('\n')
                    self.connect_network = True
                except Exception as e:
                    logging.critical(repr(e))
                    logging.error('获取release_version失败....')
                    version = self.current_version
                    self.connect_network = False
            else:
                data = self.read_file(os.path.join(self.paths.release_dir, self.paths.version_filename), single=True)
                version = data.strip('\n')
            with open(self.paths.version_filename, 'w') as f:
                f.write(version)
                
            files = os.listdir(self.temp_path)
            for f in files:
                if f != self.paths.launcher_version_filename and '.py' not in f:
                    path = os.path.join(self.temp_path, f)
                    try:
                        if os.path.isdir(path):
                            rmtree(path)
                        else:
                            os.remove(path)
                    except Exception as e:
                        logging.error(e)
                        logging.info(f'尝试删除文件{f}未成功或{f}不存在')
            try:
                os.remove(self.paths.test_version_history_lst)
            except Exception as e:
                logging.error(e)
                logging.info(f'尝试删除测试版本信息')
            try:
                os.remove(self.paths.release_version_history_lst)
            except Exception as e:
                logging.error(e)
                logging.info(f'尝试删除正式版本信息')
            try:
                os.remove(self.paths.inner_member_lst)
            except Exception as e:
                logging.error(e)
                logging.info(f'尝试删除个人配置信息')
            namelist = os.listdir(self.paths.src_dir)
            for name in namelist:
                # user_config.json 不删除，而是在下方重置为默认值（保留 user_code）
                if name == 'user_config.json':
                    continue
                if '.lst' not in name or 'OURKDJLSDKDQWE' in name:
                    continue
                try:
                    src_file = os.path.join(self.paths.src_dir, name)
                    if os.path.exists(src_file):
                        os.remove(src_file)
                except Exception as e:
                    logging.error(e)
                    logging.info(f'尝试删除个人配置信息')

            # 重置 user_config.json 为默认值，但保留 user_code（用户找回云端数据的唯一凭证）
            try:
                import copy
                from launcher_lib.core.user_config import _DEFAULTS
                preserved_user_code = self.user_config.get('user_code', '')
                # 重置所有字段为默认值
                for key, default_val in _DEFAULTS.items():
                    self.user_config.set(key, copy.deepcopy(default_val))
                # 恢复 user_code
                self.user_config.set('user_code', preserved_user_code)
                # 额外清空不在 _DEFAULTS 中但存在于 json 的字段（如 current_music_pack、frameless_window）
                self.user_config.set('current_music_pack', 'default')
                self.user_config.save()
                logging.info(f'已重置 user_config.json 为默认值，保留 user_code={preserved_user_code}')
            except Exception as e:
                logging.error(f'重置 user_config.json 失败: {e}')
            
            for mix in self.paths.factory_reset_mix_ids:
                name = f'expandmd{mix}.mix'
                if os.path.exists(name):
                    os.remove(name)
            if os.path.exists(self.paths.langfile):
                os.remove(self.paths.langfile)

            with open(self.paths.first_run_cc, 'w') as f:
                f.write('1')
                logging.info(f'初始化首次下载...')
            QMessageBox.information(self, "温馨提示", f"恢复出厂设置成功，请重启启动器生效")
        else:
            return
        
    def button59(self):
        name = 'Woldata.key'
        label = ''
        try:
            with open(name, 'r') as f:
                data = f.readline()
            data = list(data)
            label = str(random.randint(0, 9))
            label += str(random.randint(0, 9))
            data[-11] = label[1]
            data[-12] = label[0]
            data = ''.join(data)
            with open(name, 'w') as f:
                f.write(data)
            self.ui.label_16.setText(_translate("MainWindow", f"当前序列号：{label}"))
        except Exception as e:
            logging.error(e)

    def modify_resolusion(self, reso=None, from_selector=True):
        log_info(f'[game_mixin.py] GameMixin.modify_resolusion: 修改分辨率 reso={reso} from_selector={from_selector}')
        if from_selector:
            width = self.resolusion_setting_window.ui.lineEdit.text()
            height = self.resolusion_setting_window.ui.lineEdit_2.text()
            if not width.isdigit() or not height.isdigit():
                self.resolusion_setting_window.ui.label_2.setText(_translate(
                    "Dialog", "<html><head/><body><p align=\"center\">您输入的分辨率格式不正确<br/></p></body></html>"))
                return
            final_res = f"{width}x{height}"
        else:
            final_res = reso
            width, height = reso.split('x')
        if final_res in self.fixed_resolusion:
            position = self.fixed_resolusion.index(final_res)
            self.ui.comboBox.setCurrentIndex(position)
        else:
            if self.fixed_resolusion[-1] == '自定义分辨率':
                self.ui.comboBox.addItem(final_res)
                self.ui.comboBox.setCurrentIndex(
                    self.ui.comboBox.currentIndex()+1)
                self.fixed_resolusion.append(final_res)
            else:
                self.ui.comboBox.removeItem(len(self.fixed_resolusion) - 1)
                self.ui.comboBox.addItem(final_res)
                self.ui.comboBox.setCurrentIndex(
                    self.ui.comboBox.currentIndex()+1)
                self.fixed_resolusion[-1] = final_res
        self.resolusion_setting_window.ui.label_2.setText(_translate(
            "Dialog", "<html><head/><body><p align=\"center\"><br/></p></body></html>"))
        self.resolusion_setting_window.close()
        data = self.read_file(self.inifile_path)
        rw, rh, rwi, rhi, data = self.get_screen_wh(data)
        data[rwi] = f'ScreenWidth={width}\n'
        data[rhi] = f'ScreenHeight={height}\n'
        with open(self.inifile_path, 'w') as f:
            for d in data:
                f.write(d)
        self.screen_x = width
        self.screen_y = height
        log_info(f'[game_mixin.py] GameMixin.modify_resolusion: 修改分辨率成功 - {width}x{height}')

    def resolusion_indexChange(self):
        index = self.ui.comboBox.currentIndex()
        text = self.ui.comboBox.itemText(index)
        if text == '自定义分辨率':
            log_info(
                '[game_mixin.py] GameMixin.resolusion_indexChange: '
                '用户点击自定义分辨率，准备加载 resolusion_setting_window',
                force=True,
            )
            self._ensure_resolution_setting_window().show()
        else:
            rw, rh = text.split('x')
            data = self.read_file(self.inifile_path)
            _, _, rwi, rhi, data = self.get_screen_wh(data) 
            data[rwi] = f'ScreenWidth={rw}\n'
            data[rhi] = f'ScreenHeight={rh}\n'
            with open(self.inifile_path, 'w') as f:
                for d in data:
                    f.write(d)
            self.screen_x = rw
            self.screen_y = rh
    
    def click_key_indexChange(self):
        index = self.ui.comboBox_4.currentIndex()
        text = self.ui.comboBox_4.itemText(index)
        self.click_key = text
        key_mapping = {'Shift': '0', 'Ctrl': '1', 'Alt': '2'}
        with open(self.click_setting_path, 'w') as f:
            f.write(key_mapping[self.click_key] + '\n')
            f.write(str(self.click_num))
    
    def click_num_indexChange(self):
        index = self.ui.comboBox_5.currentIndex()
        text = self.ui.comboBox_5.itemText(index)
        self.click_num = int(text)
        key_mapping = {'Shift': '0', 'Ctrl': '1', 'Alt': '2'}
        with open(self.click_setting_path, 'w') as f:
            f.write(key_mapping[self.click_key] + '\n')
            f.write(str(self.click_num))

    def adjust_ui_based_on_reso(self):
        def replace_font_size(match, label_type):
            original_size = int(match.group(1))
            if label_type == 'QPushButton':
                scale = SCALE_FACTOR
            else:
                scale = SCALE_FACTOR
            new_size = int(original_size * scale)
            return f"font-size: {new_size}pt;"
        def replace_font(match, label_type):
            original_size = int(match.group(1))
            if label_type == 'QPushButton':
                scale = SCALE_FACTOR
            else:
                scale = SCALE_FACTOR
            new_size = int(original_size * scale)
            return f"font: {new_size}pt"
        
        def replace_px(match):
            original_value = int(match.group(1))
            new_value = int(original_value * SCALE_FACTOR)
            return f": {new_value}px"
        
        scalew = self.desktop_width / self.base_width
        scaleh = self.desktop_height / self.base_height 

        with open(self.paths.font_ui_txt, 'r') as f:
            datas = f.readlines()
            datas = [d.strip('\n') for d in datas]
        
        for d in datas:
            label_name, label_type = d.split(' ')
            if not label_name:
                label_name = label_type
            try:
                label = getattr(self.ui, label_name)
            except:
                continue
            existing_stylesheet = label.styleSheet()
            if label_name == 'label_2':
                a = 3
            if 'font-size' in existing_stylesheet:
                replace_size_fn = partial(replace_font_size, label_type=label_type)
                new_stylesheet = re.sub(r'font-size:\s*(\d+)pt;', replace_size_fn, existing_stylesheet)
            else:
                replace_fn = partial(replace_font, label_type=label_type)
                new_stylesheet = re.sub(r'font:\s*(\d+)pt', replace_fn, existing_stylesheet)
            new_stylesheet = re.sub(r':\s*(\d+)px', replace_px, new_stylesheet)
            label.setStyleSheet(new_stylesheet)
        with open(self.paths.min_ui_txt, 'r') as f:
            datas = f.readlines()
        for d in datas:
            label_name, label_type = d.split(' ')
            if not label_name:
                label_name = label_type
            if label_name == 'MainWindow':
                label = self
            else:
                try:
                    label = getattr(self.ui, label_name)
                except:
                    continue
            origin_size = label.minimumSize()
            label.setMinimumSize(QtCore.QSize(scalew * origin_size.width(), scaleh * origin_size.height()))
        with open(self.paths.max_ui_txt, 'r') as f:
            datas = f.readlines()
        for d in datas:
            label_name, label_type = d.split(' ')
            if not label_name:
                label_name = label_type
            if label_name == 'MainWindow':
                label = self
            else:
                try:
                    label = getattr(self.ui, label_name)
                except:
                    continue
            origin_size = label.maximumSize()
            label.setMaximumSize(QtCore.QSize(min(16777215, 2 * scalew * origin_size.width()), min(16777215, 2 * scaleh * origin_size.height())))

    def get_server_name(self, key):
        key = key.replace('官方服务器', '')
        key = key.replace('服务器', '')
        key = key.replace('区', '')
        key = key.replace('小鸭子', 'xyz')
        key  = 'SJZH' + key
        return key

    def _init_screen_and_dpi(self):
        """读取用户主屏幕的分辨率和系统缩放信息。"""
        log_info('[game_mixin.py] GameMixin._init_screen_and_dpi: 开始获取屏幕信息', force=True)
        self.desktop = QApplication.primaryScreen()
        if self.desktop is None:
            raise RuntimeError('无法获取用户主屏幕信息')

        self.base_width = 1280
        self.base_height = 800
        self.screenRect = self.desktop.geometry()
        self.available_screenRect = self.desktop.availableGeometry()
        self.desktop_height = self.screenRect.height()
        self.desktop_width = self.screenRect.width()
        self.available_height = self.available_screenRect.height()
        self.available_width = self.available_screenRect.width()

        self.logical_dpi = self.desktop.logicalDotsPerInch()
        self.device_pixel_ratio = self.desktop.devicePixelRatio()
        try:
            self.screen_scale_percent = int(
                windll.shcore.GetScaleFactorForDevice(0)
            )
        except Exception:
            log_warning('Windows API 获取屏幕缩放率失败，正在尝试 GDI')
            try:
                HORZRES = 8
                LOGPIXELSX = 118
                hdc = windll.user32.GetDC(0)
                try:
                    logical_dpi = windll.gdi32.GetDeviceCaps(hdc, LOGPIXELSX)
                    self.screen_scale_percent = round(100 * logical_dpi / 96)
                finally:
                    windll.user32.ReleaseDC(0, hdc)
            except Exception:
                self.screen_scale_percent = round(self.logical_dpi / 96 * 100)
                log_warning('GDI 获取屏幕缩放率失败，已使用 Qt 逻辑 DPI 推算')

        log_info(
            '[用户屏幕信息] '
            f'主屏幕={self.desktop.name() or "未知"}, '
            f'分辨率={self.desktop_width}x{self.desktop_height}, '
            f'可用区域={self.available_width}x{self.available_height}, '
            f'系统缩放率={self.screen_scale_percent}%, '
            f'逻辑DPI={self.logical_dpi:.2f}, '
            f'设备像素比={self.device_pixel_ratio:.2f}',
            force=True,
        )
        self.dpi_path = self.paths.dpi_lst  # 保留兼容引用
        data = self.user_config.get('dpi_hint', 1024)
        if data == 1024 and self.screen_scale_percent != 100:
            result = QMessageBox.warning(self, "分辨率缩放提示", "您的分辨率缩放非100%，可通过'设置->屏幕->缩放与布局'修改。过高的缩放率可能导致游戏内按钮错位消失等问题。\n（永不提醒请点击忽略ignore）", QMessageBox.Ok, QMessageBox.Ignore)
            self.user_config.set('dpi_hint', result)
            self.user_config.save_if_dirty()
            with open(self.dpi_path, 'w') as f:
                f.write(str(result))

    def _init_server_and_controls(self):
        """初始化服务器配置、播放器和控件状态"""
        log_info('[game_mixin.py] GameMixin._init_server_and_controls: 开始初始化服务器配置')
        # 服务器相关设置
        self.online_mapping = {'WAW官方服务器1区': '106.75.18.134:9527', 'WAW官方服务器2区': '106.75.18.134:9527', 'WAW官方服务器3区': '106.75.18.134:9527', 'WAW官方服务器4区': '106.75.18.134:9527', 'WAW小鸭子区': '106.75.18.134:9527'}
        self.virture_ip_mapping = {'WAW官方服务器1区': '10.128.22', 'WAW官方服务器2区': '10.231.81', 'WAW官方服务器3区': '10.140.162', 'WAW官方服务器4区': '10.183.221', 'WAW小鸭子区': '10.209.148'}
        self.current_virture_ip = None
        self.player = QtMultimedia.QMediaPlayer()
        self.playerlist = QtMultimedia.QMediaPlaylist() 

        self.online_server = 'WAW官方服务器1'
        self.online_server_level = 0

        # 强制窗口化（从统一配置读取）
        self.force_windowed_path = self.paths.force_window_lst  # 保留兼容引用
        force_val = self.user_config.get('force_windowed', 0)
        if force_val == 1:
            self.ui.checkBox.setChecked(True)
        else:
            self.ui.checkBox.setChecked(False)

        # 开启轮核（从统一配置读取）
        self.multicpu_path = self.paths.multicpu_lst  # 保留兼容引用
        multicpu_val = self.user_config.get('multicpu', 0)
        if multicpu_val == 1:
            self.ui.checkBox_2.setChecked(True)
        else:
            self.ui.checkBox_2.setChecked(False)
        self.ui.checkBox_2.stateChanged.connect(self.button49)

    def find_custom_fonts(self, widget):
        from PyQt5.QtWidgets import QApplication, QWidget
        default_font = QApplication.font()  # 获取应用程序的默认字体

        if widget.font() != default_font:  # 判断控件的字体是否与默认字体不同
            self.lists.append(widget.objectName() + ' ' + widget.__class__.__name__)
            # print(f"Widget {widget.objectName()} ({widget.__class__.__name__}) has a custom font: {widget.font().toString()}")
        
        # 遍历子控件
        for child in widget.findChildren(QWidget):
            self.find_custom_fonts(child)

    def find_minimum_size_widgets(self, widget):
        from PyQt5.QtWidgets import QWidget
        if widget.minimumSize() != QtCore.QSize(0, 0):
            self.lists.append(widget.objectName() + ' ' + widget.__class__.__name__)
            # print(f"Widget {widget.objectName()} ({widget.__class__.__name__}) has minimum size set to: {widget.minimumSize()}")
        
        # 遍历子组件
        for child in widget.findChildren(QWidget):
            self.find_minimum_size_widgets(child)
    
    def find_maximum_size_widgets(self, widget):
        from PyQt5.QtWidgets import QWidget
        if widget.maximumSize() != QtCore.QSize(16777215, 16777215):
            self.lists.append(widget.objectName() + ' ' + widget.__class__.__name__)

        # 遍历子组件
        for child in widget.findChildren(QWidget):
            self.find_maximum_size_widgets(child)

    def get_player_id(self):
        # 玩家名直接从个人中心获取；未注册则使用默认名 World at War
        # 由于现在 spawn 直启游戏不再经过游戏菜单，玩家无法自行修改名字，
        # 因此不再需要从 RA2MD.INI 的 Handle 字段解码
        display_name = ''
        try:
            if hasattr(self, 'user_config'):
                display_name = self.user_config.get('display_name', '')
        except Exception:
            pass
        self.player_id = display_name.strip() if display_name and display_name.strip() else 'World at War'

    def get_screen_wh(self, text):
        from launcher_lib.core.helpers import copyfile_force
        rw = None
        rh = None
        i, j = 0, 0
        index = 0
        for line in text:
            if 'ScreenWidth' in line:
                rw = line.split('=')[1].strip('\n')
                i = index
            elif 'ScreenHeight' in line:
                rh = line.split('=')[1].strip('\n')
                j = index
            index += 1
        if rw is None or rh is None:
            try:
                os.remove('./RA2MD.INI')
                copyfile_force('./RA2MD.INI_COPY', './RA2MD.INI')
            except Exception as e:
                logging.error('cannot copy RA2MD.INI')
            return 1920, 1080, 101, 102, self.read_file(self.inifile_path)
        return rw, rh, i, j, text

    def remove_extra_setting_files(self):
        filenames = ['rulesmd.ini', 'artmd.ini', 'aimd.ini', 'soundmd.ini', 'evamd.ini'] # , 'ra2md.csf']
        for f in filenames:
            if os.path.exists(f):
                os.remove(f)
