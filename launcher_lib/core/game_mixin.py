# -*- coding: utf-8 -*-
"""游戏设置与运行 Mixin

包含游戏启动、联机、分辨率设置、画面设置、序列号、出厂设置等功能。
"""
import os
import re
import random
import time
import subprocess
import sys
import logging
import traceback

from shutil import rmtree
try:
    from ctypes import windll
except ImportError:  # Windows-only API; Qt DPI values are used as fallback.
    windll = None
from functools import partial

from PyQt5 import QtCore, QtGui, QtWidgets
try:
    from PyQt5 import QtMultimedia
except ImportError:
    QtMultimedia = None
from PyQt5.QtCore import QUrl
from PyQt5.QtWidgets import QApplication, QMessageBox, QWidget, QVBoxLayout, QHBoxLayout

from launcher_lib.core.map_editor import MAP_EDITOR_ENABLED
from launcher_lib.core.helpers import (
    error_msg,
    copyfile_force,
    removefile_force,
    get_url,
    run_exe_async,
    subrun,
    terminate_edge_process_gracefully,
    init_adapters_ip,
    reset_all_network_resources,
    is_contain_chinese_space,
)
from launcher_lib.styles.style import (
    break_connection_button_style,
    break_connection_combo_box_style,
    break_connection_combo_box_style_reset,
    break_connection_button_style_reset,
)
from launcher_lib.core.logger import log_info, log_error, log_warning

_translate = QtCore.QCoreApplication.translate
SCALE_FACTOR = 1


class _SinglePlayerTopBar(QtWidgets.QWidget):
    """Top navigation painted as the upper slice of the single-player background."""

    def __init__(self, singleplayer_window, parent=None):
        super().__init__(parent)
        self._singleplayer_window = singleplayer_window

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        canvas_size = self.parentWidget().size() if self.parentWidget() else self.size()
        self._singleplayer_window.paint_shared_background(
            painter, top_offset=self.y(), canvas_size=canvas_size)
        painter.end()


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
            mix_localmd=getattr(self, '_mix_localmd', None),
            preloading=preloading,
            deferred=not preloading,
            resource_paths=getattr(self, '_multiplayer_resource_paths', {}),
        )
        self._singleplayer_window.game_start_requested.connect(self._on_singleplayer_start)
        self._singleplayer_window.content_ready.connect(self._on_singleplayer_content_ready)
        if MAP_EDITOR_ENABLED:
            self._singleplayer_window.map_editor_requested.connect(self._embed_map_editor)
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
        pending = getattr(self, '_pending_native_page_styles', {})
        if 'scrollAreaWidgetContents_3' in pending:
            self.ui.scrollAreaWidgetContents_3.setStyleSheet(pending.pop('scrollAreaWidgetContents_3'))
        pending_style = getattr(self, '_pending_settings_frame_style', None)
        if pending_style is not None:
            self.ui.frame_4.setStyleSheet(pending_style)
            del self._pending_settings_frame_style
        dispatcher = getattr(self, '_settings_page_dispatcher', None)
        if dispatcher is not None:
            dispatcher.request_refresh()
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
            metrics = getattr(self, '_theme_metrics', None)
            if metrics is not None:
                new_page.visual_dispatcher.set_metrics(metrics)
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
        if getattr(self, 'first_run', '0') == '1':
            QMessageBox.information(self, '提示', '游戏数据不完整，请先安装游戏。')
            self.update_game()
            return
        click_started_at = time.perf_counter()
        self.sound_play()
        logging.critical('[TRACE] button4: opening multiplayer page')
        # If the user navigates away while an update check is still running,
        # do not let its completion callback steal the newly selected page.
        if getattr(self, '_pending_update_window_open', False):
            self._pending_update_window_open = False
            logging.info('[TRACE] button4: cancelled pending update-page navigation')
        attach_started_at = time.perf_counter()
        self._ensure_multiplayer_page_attached()
        attach_elapsed = time.perf_counter() - attach_started_at
        self.ui.tabWidget.setCurrentIndex(3)
        apply_qr = getattr(self, '_apply_deferred_qr_image', None)
        if callable(apply_qr):
            QtCore.QTimer.singleShot(0, lambda: apply_qr(self.ui.label_22))
        # Let Qt paint the native connection page before constructing the
        # map list, audio pools, lobby and room controls on the UI thread.
        if getattr(self, '_multiplayer_window', None) is None:
            if not getattr(self, '_multiplayer_mount_pending', False):
                self._multiplayer_mount_pending = True
                QtCore.QTimer.singleShot(50, self._finish_multiplayer_mount)
        else:
            self._show_multiplayer_lobby()
        # The page is often constructed while its tab is still hidden.  In
        # that state the scroll area's viewport has a stale/zero width, so
        # the server combo and connect button can overlap until a later
        # maximize/restore resize.  Re-run the page-owned metrics after the
        # tab has become visible and Qt has delivered its first geometry pass.
        dispatcher = getattr(self, '_multiplayer_landing_dispatcher', None)
        if dispatcher is not None:
            dispatcher.request_refresh()
            QtCore.QTimer.singleShot(0, dispatcher.request_refresh)
        # The page dispatcher already refreshes metrics from the page's real
        # show/resize events. Calling the launcher's full resizeEvent here on
        # every click re-runs scaling across unrelated pages and was visible as
        # a pause during rapid navigation.
        log_info(
            '[performance] stage=multiplayer.button_navigation '
            f'attach={attach_elapsed * 1000:.1f}ms '
            f'synchronous={((time.perf_counter() - click_started_at) * 1000):.1f}ms '
            f'lobby_ready={getattr(self, "_multiplayer_window", None) is not None}',
            force=True,
        )

    def _finish_multiplayer_mount(self):
        if self.ui.tabWidget.currentIndex() != 3:
            self._multiplayer_mount_pending = False
            return
        if not getattr(self, '_mix_ready', False):
            # InitMixin will call this slot when the background MIX loader
            # completes. Keep the request pending without spinning Qt.
            if not getattr(self, '_mix_loading', False):
                self._multiplayer_mount_pending = False
                self.start_game()
            return
        self._multiplayer_mount_pending = False
        started_at = time.perf_counter()
        self.start_game()
        elapsed = time.perf_counter() - started_at
        log_info('[performance] stage=multiplayer.first_mount elapsed=%.1fms' %
                 (elapsed * 1000), force=True)

    def _prepare_multiplayer_assets(self):
        """Worker-only preparation; no QWidget or QPixmap is created here."""
        from launcher_lib.utils.mix_resources import (
            get_mix_image_path, get_multiplayer_room_background_path,
        )
        from launcher_lib.core.config import (
            MIX_UI_COMBO_ARROW_PCX, MIX_UI_CHECKBOX_CHECKED_PCX,
            MIX_UI_CHECKBOX_CLEAR_PCX, MIX_UI_SLIDER_GRIP_PCX,
            MIX_UI_DIFFICULTY_SLIDER_GRIP_PCX,
        )
        started_at = time.perf_counter()
        # This property may read ra2.mix/cache.mix. Resolve it in this worker
        # too, before the GUI completion callback injects the palette.
        _ = self.cameo_pal
        from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
        from launcher_lib.ui.singleplayer_window import SinglePlayerWindow
        reader = self.mix_localmd
        self._multiplayer_resource_paths = {
            name: get_mix_image_path(reader, name) for name in (
                MIX_UI_COMBO_ARROW_PCX, MIX_UI_CHECKBOX_CHECKED_PCX,
                MIX_UI_CHECKBOX_CLEAR_PCX, MIX_UI_SLIDER_GRIP_PCX,
                MIX_UI_DIFFICULTY_SLIDER_GRIP_PCX,
            )
        }
        # Room background SHP extraction and PNG decoding are also data work.
        from PyQt5.QtGui import QImage
        path = get_multiplayer_room_background_path()
        self._multiplayer_resource_paths['_room_background_image'] = (
            QImage(path) if path else QImage())
        from launcher_lib.utils.mix_resources import get_custom_match_lobby_background_path
        path = (get_custom_match_lobby_background_path()
                or os.path.join(self.realpath, 'image', 'optionsbg.png'))
        self._multiplayer_resource_paths['_singleplayer_background_image'] = QImage(path)
        log_info('[performance] stage=multiplayer.assets_worker elapsed=%.1fms' %
                 ((time.perf_counter() - started_at) * 1000), force=True)

    def _schedule_multiplayer_warmup(self):
        """Build just the lobby as soon as its background data is ready."""
        if (getattr(self, '_multiplayer_window', None) is not None
                or getattr(self, '_multiplayer_warmup_scheduled', False)
                or getattr(self, 'first_run', '0') == '1'):
            return
        self._multiplayer_warmup_scheduled = True
        QtCore.QTimer.singleShot(0, self._warmup_multiplayer_window)

    def _warmup_multiplayer_window(self):
        if getattr(self, '_multiplayer_window', None) is not None:
            return
        if not getattr(self, '_mix_ready', False):
            self._multiplayer_warmup_scheduled = False
            return
        started_at = time.perf_counter()
        try:
            # Reuse the regular construction path, but leave the page detached
            # so warmup cannot steal navigation from the user.
            self._construct_multiplayer_window()
            elapsed = time.perf_counter() - started_at
            mp = self._multiplayer_window
            log_info(
                '[performance] stage=multiplayer.warmup elapsed=%.1fms widgets=%d maps=%d' %
                (elapsed * 1000, len(mp.findChildren(QtWidgets.QWidget)),
                 len(getattr(mp, 'map_list', ()))), force=True)
        except Exception:
            self._multiplayer_warmup_scheduled = False
            logging.exception('[game_mixin.py] 多人大厅后台预热失败')

    def _construct_multiplayer_window(self):
        """Construct/cache lobby controls without selecting the lobby page."""
        if getattr(self, '_multiplayer_window', None) is not None:
            return self._multiplayer_window
        from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
        build_started_at = time.perf_counter()
        n2n_ip = getattr(self, 'n2n_ip', None)
        self._multiplayer_window = MultiPlayerWindow(
            parent=self,
            map_value=self.map_value,
            csf_value=self.csf_value,
            country_mapping=self.country_mapping,
            mix_lang=self.mix_lang,
            mix99=self.mix99,
            # Never trigger a lazy archive read from this GUI callback.
            mix_localmd=getattr(self, '_mix_localmd', None),
            resource_paths=getattr(self, '_multiplayer_resource_paths', {}),
            player_name=getattr(self, 'player_id', '') or '玩家',
            display_name=self.user_config.get('display_name', ''),
            n2n_ip=n2n_ip,
        )
        self._multiplayer_window.game_start_requested.connect(self._on_multiplayer_start)
        self._multiplayer_window._show_room_callback = self._embed_multiplayer_room
        self._multiplayer_window._show_lobby_callback = self._show_multiplayer_lobby
        log_info(
            '[performance] stage=multiplayer.widget_build elapsed=%.1fms widgets=%d maps=%d' %
            ((time.perf_counter() - build_started_at) * 1000,
             len(self._multiplayer_window.findChildren(QtWidgets.QWidget)),
             len(getattr(self._multiplayer_window, 'map_list', ()))), force=True)
        return self._multiplayer_window

    def _resize_after_multiplayer_mount(self):
        size = self.size()
        if size.width() <= 0 or size.height() <= 0:
            return
        self.resizeEvent(QtGui.QResizeEvent(size, size))

    def _ensure_multiplayer_page_attached(self):
        """首次打开多人联机页时挂载滚动内容，避免阻塞启动首屏。"""
        if getattr(self, '_multiplayer_page_attached', False):
            return

        started_at = time.perf_counter()
        # The multiplayer tab is vertically scrollable only.  Keep its
        # content width bound to the viewport so the lobby's former dialog
        # size cannot introduce a horizontal scrollbar before/after connect.
        self.ui.scrollArea_2.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.ui.scrollArea_2.setWidgetResizable(True)
        contents = self.ui.scrollAreaWidgetContents_2
        contents.setMinimumWidth(0)
        # Keep the native multiplayer form in the size negotiation.  Ignored
        # made the hidden page receive a zero/stale width on first navigation,
        # so its server row, action buttons and help section overlapped until
        # a later maximize/restore resize.
        contents.setSizePolicy(QtWidgets.QSizePolicy.Expanding,
                               QtWidgets.QSizePolicy.Expanding)
        self.ui.horizontalLayout_17.setContentsMargins(0, 0, 0, 0)
        self.ui.horizontalLayout_17.setSpacing(0)
        self.ui.scrollArea_2.setWidget(self.ui.scrollAreaWidgetContents_2)
        contents.updateGeometry()
        self.ui.scrollArea_2.updateGeometry()
        self.ui.horizontalLayout_17.invalidate()
        self.ui.horizontalLayout_17.activate()
        elapsed = time.perf_counter() - started_at
        self._multiplayer_page_attached = True
        pending = getattr(self, '_pending_native_page_styles', {})
        if 'scrollAreaWidgetContents_2' in pending:
            contents.setStyleSheet(pending.pop('scrollAreaWidgetContents_2'))
        dispatcher = getattr(self, '_multiplayer_landing_dispatcher', None)
        if dispatcher is not None:
            dispatcher.request_refresh()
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
        apply_qr = getattr(self, '_apply_deferred_qr_image', None)
        if callable(apply_qr):
            QtCore.QTimer.singleShot(0, lambda: apply_qr(self.ui.label_18))

    def start_game(self):
        """打开多人游戏（联机遭遇战）—— 嵌入主窗口内显示"""
        log_info('[game_mixin.py] GameMixin.start_game: 嵌入多人联机大厅', force=True)
        logging.critical('[TRACE] start_game entered')
        try:
            if getattr(self, 'first_run', '0') == '1':
                QMessageBox.information(self, '提示', '游戏数据不完整，请先安装游戏。')
                self.update_game()
                return
            logging.critical('[TRACE] start_game before _ensure_mix_data_ready')
            stage_started_at = time.perf_counter()
            if not self._ensure_mix_data_ready():
                if getattr(self, '_mix_loading', False):
                    self._multiplayer_mount_pending = True
                    return
                QMessageBox.information(self, '提示', '游戏数据不完整，请先安装游戏。')
                return
            log_info('[performance] stage=multiplayer.mix_ready elapsed=%.1fms' %
                     ((time.perf_counter() - stage_started_at) * 1000), force=True)
            logging.critical('[TRACE] start_game before sound_play')
            self.sound_play()
            # 检查中文路径
            if is_contain_chinese_space(self.realpath):
                QMessageBox.critical(
                    self, "运行错误", f"请将世界战火放置在不含中文的路径下。当前路径: {self.realpath}")
                return
            # 获取虚拟IP（未连接时为 None，大厅仍可显示但按钮禁用）
            logging.critical('[TRACE] start_game before _resolve_n2n_ip_for_multiplayer')
            n2n_ip = getattr(self, 'n2n_ip', None)
            log_info(f'[game_mixin.py] start_game: 虚拟IP={n2n_ip}', force=True)

            # 懒加载多人游戏窗口（虚拟IP变化时需要重建）
            if (not hasattr(self, '_multiplayer_window')
                    or self._multiplayer_window is None):
                logging.critical('[TRACE] start_game before MultiPlayerWindow construction')
                self._construct_multiplayer_window()
                # 嵌入主窗口
                logging.critical('[TRACE] start_game before _embed_multiplayer_lobby')
                embed_started_at = time.perf_counter()
                self._embed_multiplayer_lobby()
                log_info('[performance] stage=multiplayer.embed elapsed=%.1fms' %
                         ((time.perf_counter() - embed_started_at) * 1000), force=True)
                logging.critical('[TRACE] start_game after _embed_multiplayer_lobby')
            else:
                # The lobby UI is independent of the current virtual IP.
                # Rebuilding 500+ widgets when the network connects used to
                # make the lobby appear only after connection and discarded
                # the page the user had just opened. Update connection state
                # in place instead.
                self._multiplayer_window._my_n2n_ip = n2n_ip
                self._multiplayer_window._set_lobby_connection_state(bool(n2n_ip))
                # 大厅已嵌入，直接切换到多人联机页
                if self._embedded_multiplayer and self._multiplayer_window.isVisible():
                    self._show_multiplayer_lobby()
                    return
                # 窗口被 n2n 掉线自动关闭过，需重新嵌入
                self._embed_multiplayer_lobby()
        except Exception as e:
            log_error('[game_mixin.py] GameMixin.start_game: 嵌入多人联机窗口错误')
            logging.critical(repr(e))
            error_msg(e)

    def _embed_multiplayer_lobby_legacy(self):
        """把大厅/房间组件嵌入 _main_stack 的多人联机专属页（index 8），全屏显示。"""
        mp = self._multiplayer_window
        if mp is None:
            return

        # 清除最小尺寸限制，让大厅自适应主窗口大小
        mp.setMinimumSize(0, 0)

        self._create_embed_page(
            widget=mp,
            embed_layout=self._multiplayer_embed_layout,
            embed_page=self._multiplayer_embed_page,
            title_text='多人游戏大厅',
            back_text='← 返回主菜单',
        )
        self._embedded_multiplayer = True
        self._main_stack.setCurrentIndex(8)
    def _embed_multiplayer_lobby(self):
        """Embed lobby in the multiplayer tab; rooms use the full-screen page."""
        mp = self._multiplayer_window
        if mp is None:
            return
        if hasattr(mp, 'set_embedded_mode'):
            mp.set_embedded_mode(True)
        self._ensure_multiplayer_page_attached()
        lobby = mp._lobby_page
        lobby.setMinimumWidth(0)
        # Ignored horizontal policy lets the page shrink below its dialog-sized
        # sizeHint (the top row contains long labels), preventing the parent
        # scroll area from requesting a wider viewport before connection.
        lobby.setSizePolicy(QtWidgets.QSizePolicy.Expanding,
                            QtWidgets.QSizePolicy.Expanding)
        # The multiplayer window is recreated when n2n finishes connecting;
        # the old boolean flag may then refer to a different lobby widget.
        host = getattr(self, '_multiplayer_lobby_host', None)
        if host is None:
            # Keep the legacy connection/help form in the page.  It contains
            # the server selector, connect/disconnect action and the original
            # multiplayer instructions.  The live lobby is appended below it
            # so opening the multiplayer page does not silently remove those
            # controls.
            old_item = self.ui.horizontalLayout_17.takeAt(0)
            old_layout = old_item.layout() if old_item is not None else None
            if old_layout is not None:
                old_layout.setEnabled(True)

            if old_layout is not None:
                self.ui.horizontalLayout_17.addLayout(old_layout, 1)
            # Insert the lobby between the native action buttons and the
            # connection instructions/QR section.
            host = QtWidgets.QWidget(self.ui.scrollAreaWidgetContents_2)
            host.setMinimumSize(0, 0)
            host.setSizePolicy(QtWidgets.QSizePolicy.Expanding,
                               QtWidgets.QSizePolicy.Expanding)
            host_layout = QtWidgets.QVBoxLayout(host)
            host_layout.setContentsMargins(0, 0, 0, 0)
            host_layout.setSpacing(0)
            self.ui.verticalLayout_14.insertWidget(4, host, 1)
            self._multiplayer_lobby_host = host

        host_layout = host.layout()
        if host_layout.indexOf(lobby) < 0:
            old_lobby = getattr(self, '_multiplayer_embedded_lobby_widget', None)
            if old_lobby is not None and old_lobby is not lobby:
                host_layout.removeWidget(old_lobby)
                old_lobby.setParent(None)
            lobby.setMinimumSize(0, 0)
            lobby.setParent(host)
            host_layout.addWidget(lobby, 1)
            # Widgets created off-screen stay hidden after reparenting; make
            # the embedded lobby visible once it is inserted into the tab.
            lobby.setVisible(True)
            lobby.show()
            self._multiplayer_embedded_lobby_widget = lobby
            self._multiplayer_lobby_attached = True
            logging.info('[game_mixin.py] 多人大厅已重新挂载到多人联机页，layout_index=%s visible=%s',
                         host_layout.indexOf(lobby), lobby.isVisible())
        else:
            lobby.setVisible(True)
            lobby.show()
        self._bind_multiplayer_page_dispatcher(lobby, mp)
        self._embedded_multiplayer = True
        self._main_stack.setCurrentIndex(0)
        self.ui.tabWidget.setCurrentIndex(3)
        mp.prepare_room_page()

    def _embed_multiplayer_room(self):
        mp = self._multiplayer_window
        if mp is None:
            return
        if hasattr(mp, 'set_embedded_mode'):
            mp.set_embedded_mode(True)
        self._create_embed_page(
            widget=mp._room_page,
            embed_layout=self._multiplayer_embed_layout,
            embed_page=self._multiplayer_embed_page,
            title_text='多人游戏房间',
            back_text='返回大厅',
        )
        # Reparenting a page out of QStackedWidget can preserve its hidden
        # state; explicitly show it so the full room UI fills the embed area.
        mp._room_page.setMinimumSize(0, 0)
        mp._room_page.setVisible(True)
        mp._room_page.show()
        self._bind_multiplayer_page_dispatcher(mp._room_page, mp)
        QtCore.QTimer.singleShot(0, mp._sync_player_area_height)
        logging.info('[game_mixin.py] 房间页面已嵌入: visible=%s size=%s',
                     mp._room_page.isVisible(), mp._room_page.size())
        mp._embedded_back_target = self._show_multiplayer_lobby
        self._main_stack.setCurrentIndex(8)

    def _bind_multiplayer_page_dispatcher(self, page, controller):
        """Bind a reparented multiplayer content page to its owning hooks."""
        from launcher_lib.ui.page_contract import PageHostDispatcher

        dispatcher = getattr(page, 'visual_dispatcher', None)
        if dispatcher is None:
            dispatcher = PageHostDispatcher(page, controller)
            page.visual_dispatcher = dispatcher
        metrics = getattr(self, '_theme_metrics', None)
        if metrics is not None:
            dispatcher.set_metrics(metrics)
        return dispatcher

    def _show_multiplayer_lobby(self):
        if not getattr(self, '_multiplayer_lobby_attached', False):
            self._embed_multiplayer_lobby()
            return
        self._main_stack.setCurrentIndex(0)
        self.ui.tabWidget.setCurrentIndex(3)
        mp = getattr(self, '_multiplayer_window', None)
        if mp is not None:
            mp.prepare_room_page()

    def _on_multiplayer_network_connected(self):
        """Refresh an already-open lobby when the async n2n link succeeds."""
        mp = getattr(self, '_multiplayer_window', None)
        ip = getattr(self, 'n2n_ip', None)
        logging.info('[game_mixin.py] 多人连接成功回调: mp=%s ip=%s', mp is not None, ip)
        if mp is not None:
            if ip:
                mp._my_n2n_ip = ip
            mp._set_lobby_connection_state(True)
            logging.info('[game_mixin.py] 多人大厅连接态已刷新: connected=%s players=%d',
                         mp._lobby_connected, mp._lobby_player_list.count())

    def start_singleplayer(self, country=None):
        """Show a navigable page first; prepare skirmish controls afterwards."""
        self._requested_globe_country = country if isinstance(country, str) else None
        if self.first_run == '1':
            self.update_game()
            return
        if is_contain_chinese_space(self.realpath):
            QMessageBox.critical(self, '运行错误',
                f'请将世界战火放置在不含中文的路径下。当前路径: {self.realpath}')
            return
        sp = self._singleplayer_window
        if sp is not None and getattr(sp, '_content_error', False):
            sp.deleteLater()
            self._singleplayer_window = None
            self._embedded_singleplayer = False
        if self._singleplayer_window is not None:
            self._embed_singleplayer()
            self._apply_globe_country()
            return
        if getattr(self, '_pending_singleplayer_open', False):
            self._main_stack.setCurrentIndex(1)
            return
        self._pending_singleplayer_open = True
        self._singleplayer_waited_for_mix = False
        landing = QWidget(self._singleplayer_embed_page)
        layout = QVBoxLayout(landing)
        back = QtWidgets.QPushButton('← 返回主菜单', landing)
        back.clicked.connect(self._exit_embedded_singleplayer)
        layout.addWidget(back, alignment=QtCore.Qt.AlignLeft)
        text = QtWidgets.QLabel('正在准备单人游戏…', landing)
        self._singleplayer_loading_label = text
        text.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(text, 1)
        self._clear_layout(self._singleplayer_embed_layout)
        self._singleplayer_embed_layout.addWidget(landing)
        self._main_stack.setCurrentIndex(1)
        self.sound_play()
        # Give the landing page a paint before any module/controls are created.
        QtCore.QTimer.singleShot(50, self._finish_singleplayer_open)

    def _finish_singleplayer_open(self):
        if (not getattr(self, '_pending_singleplayer_open', False)
                or self._main_stack.currentIndex() != 1):
            self._pending_singleplayer_open = False
            return
        if not getattr(self, '_mix_ready', False):
            if not getattr(self, '_mix_loading', False):
                if self._singleplayer_waited_for_mix:
                    self._pending_singleplayer_open = False
                    self._singleplayer_loading_label.setText('游戏数据加载失败，请返回后重试')
                    QMessageBox.information(self, '提示', '游戏数据加载失败，请重试或检查安装。')
                    return
                self._start_deferred_mix_loading()
            self._singleplayer_waited_for_mix = True
            QtCore.QTimer.singleShot(100, self._finish_singleplayer_open)
            return
        # _mix_ready only covers rules/CSF parsing.  The skirmish page also
        # needs the MIX-derived control sprites and background prepared by the
        # deferred asset worker; constructing before them yields blank controls
        # on the first launch after download, while a restart appears to fix it.
        if (not getattr(self, '_multiplayer_resource_paths', None)
                and hasattr(self, 'cameo_pal')):
            try:
                self._prepare_multiplayer_assets()
            except Exception:
                logging.exception('[SinglePlayerWindow] 单人页素材准备失败')
                self._singleplayer_loading_label.setText('单人游戏素材加载失败，请返回后重试')
                return
        try:
            self.get_player_id()
            self._create_singleplayer_window()
            self._singleplayer_window.update_player_name(self.player_id)
            self._embed_singleplayer()
        except Exception:
            self._singleplayer_loading_label.setText('单人游戏加载失败，请返回后重试')
            if self._singleplayer_window is not None:
                self._singleplayer_window._content_error = True
            logging.exception('[SinglePlayerWindow] 无法打开单人游戏页')
        finally:
            self._pending_singleplayer_open = False

    def _apply_globe_country(self):
        name = getattr(self, '_requested_globe_country', None)
        sp = self._singleplayer_window
        if name and sp is not None and sp._content_ready:
            sp._on_save_load_back()
            sp.player_country_combo.setCurrentText(name)
            self._requested_globe_country = None

    def _on_singleplayer_content_ready(self):
        sp = self._singleplayer_window
        if sp is not None:
            sp.update_player_name(self.player_id)
            sp._sync_participant_area_height()
            self._apply_globe_country()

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
        if hasattr(sp, 'set_embedded_mode'):
            sp.set_embedded_mode(True)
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

        # 顶部返回栏。与单人页主体使用同一背景坐标，图像在栏和主体间连续。
        top_bar = _SinglePlayerTopBar(sp, embed_container)
        top_bar.setFixedHeight(36)
        top_bar.setStyleSheet(
            'background: transparent; border-bottom: 1px solid #800000;'
        )
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(10, 0, 10, 0)
        top_layout.setSpacing(6)

        back_btn = QtWidgets.QPushButton('← 返回主菜单')
        back_btn.setFixedHeight(32)
        back_btn.setStyleSheet(
            'QPushButton { color: #FFD400; background: transparent;'
            ' border: 1px solid #800000; border-radius: 3px;'
            ' font: 11pt "Microsoft YaHei"; padding: 2px 12px; }'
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
        sp_widget._embedded_background_top_offset = top_bar.height()
        sp_widget.setStyleSheet(sp_widget.styleSheet())  # 保持原样式不变
        embed_layout.addWidget(sp_widget, 1)  # stretch=1，占据剩余空间

        # 3. 清空旧布局，放入新容器
        self._clear_layout(self._singleplayer_embed_layout)
        self._singleplayer_embed_layout.addWidget(embed_container)

        # 4. 切换到嵌入页面
        self._main_stack.setCurrentIndex(1)
        self._embedded_singleplayer = True
        # The page was preloaded off-screen and may still have its preload
        # geometry. Activate the host layout and apply the current geometry
        # before the embedded page paints its first visible frame.
        self._singleplayer_embed_layout.activate()
        embed_layout.activate()
        if getattr(sp, '_content_ready', False):
            sp._sync_participant_area_height()
            sp._log_participant_geometry('embed-sync')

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
        self._pending_singleplayer_open = False
        self._main_stack.setCurrentIndex(0)
        # 不销毁窗口，保持用户之前的选择

    def _set_score_overlay_enabled(self, enabled):
        self.user_config.set('score_breakdown_overlay', int(bool(enabled)))
        if not enabled:
            self._stop_score_breakdown_overlay()
            return
        self._start_score_breakdown_overlay()

    def _stop_score_breakdown_overlay(self):
        process = getattr(self, '_score_overlay_process', None)
        if process is None:
            return
        try:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=1)
            self._score_overlay_process = None
            logging.info('[ScoreOverlay] child process stopped')
        except Exception:
            # Retain ownership so aboutToQuit can retry if closeEvent failed.
            logging.exception('[ScoreOverlay] failed to stop child process')

    def _start_score_breakdown_overlay(self):
        thread = getattr(self, 'game_thread', None)
        if thread is not None and getattr(thread, 'multiplayer', False) and thread.isRunning():
            return
        if os.environ.get("WAW_DIAGNOSTIC_NO_CODE_PATCHES") == "1":
            log_info("[诊断模式] 跳过实时计分覆盖层")
            return
        process = getattr(self, '_score_overlay_process', None)
        if process is not None and process.poll() is None:
            return
        if not self.user_config.get('score_breakdown_overlay', 0):
            return
        try:
            from launcher_lib.core.helper_process import score_overlay_command
            creationflags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
            command = score_overlay_command()
            command += ['--launcher-pid', str(os.getpid())]
            from PyQt5.QtWidgets import QApplication
            app = QApplication.instance()
            if app is not None and not getattr(self, '_score_overlay_quit_connected', False):
                app.aboutToQuit.connect(self._stop_score_breakdown_overlay)
                self._score_overlay_quit_connected = True
            self._score_overlay_process = subprocess.Popen(
                command, cwd=getattr(self, 'realpath', os.getcwd()),
                creationflags=creationflags, close_fds=True)
            logging.info('[ScoreOverlay] child_pid=%s frozen=%s command=%s',
                         self._score_overlay_process.pid,
                         getattr(sys, 'frozen', False), command)
            log_info('[game_mixin.py] 实时计分覆盖层已启动')
        except Exception as exc:
            log_warning(f'[game_mixin.py] 启动实时计分覆盖层失败: {exc}')

    def _on_singleplayer_start(self, config):
        """单人游戏窗口发射开始游戏信号后的处理
        
        以一次性模式启动 GameDetectThread：
        - 线程会在后台轮询检测游戏进程
        - 检测到游戏进入对局后开始记录战绩
        - 游戏进程退出后线程自动停止
        - 若 120 秒内未检测到游戏进程，线程也会自动退出（超时保护）
        """
        log_info(f'[game_mixin.py] GameMixin._on_singleplayer_start: 收到开始游戏请求, 地图={config.get("map_name")}', force=True)
        from launcher_lib.core.game_start_diagnostics import set_start_stage
        page = getattr(self, '_singleplayer_window', None)
        set_start_stage(page, '检查并启动实时计分覆盖层（如已启用）')
        self._start_score_breakdown_overlay()
        set_start_stage(page, '提交音乐后台检测任务')
        self.pause_music_for_game_start()

        # 检查 MIX 数据是否就绪（热重载后 rulesmd_value 可能已更新）
        if self.rulesmd_value is None:
            log_warning('[game_mixin.py] _on_singleplayer_start: rulesmd_value 为空，跳过游戏检测')
            return

        # 停止旧的检测线程（安全措施，正常情况旧线程已退出）
        set_start_stage(page, '停止旧战绩检测并创建新检测线程')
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
        # Stop the owned overlay before launching the network game, including
        # an overlay left waiting after a previous single-player match.
        overlay = getattr(self, '_score_overlay_process', None)
        if overlay is not None and overlay.poll() is None:
            overlay.terminate()
            try:
                overlay.wait(timeout=5)
            except subprocess.TimeoutExpired:
                logging.warning('[game_mixin.py] score overlay did not exit within 5 seconds')
                overlay.kill()
        self._score_overlay_process = None
        logging.info('[game_mixin.py] 跳过联机分数代码覆盖层（NP2 完整性校验）')
        self.pause_music_for_game_start()

        # 检查 MIX 数据是否就绪
        if self.rulesmd_value is None:
            log_warning('[game_mixin.py] _on_multiplayer_start: rulesmd_value 为空，跳过游戏检测')
            return

        # 停止旧的检测线程（安全措施，正常情况旧线程已退出）
        if hasattr(self, 'game_thread') and self.game_thread is not None:
            try:
                self.game_thread.running = False
                if self.game_thread.isRunning():
                    self.game_thread.wait(2000)
                # Never replace a still-running detector: doing so leaves two
                # readers competing for the same gamemd process and makes
                # the next session's lifecycle nondeterministic.
                if self.game_thread.isRunning():
                    log_warning('[game_mixin.py] _on_multiplayer_start: old game detection thread did not stop; aborting new detector')
                    return
            except Exception:
                log_warning('[game_mixin.py] _on_multiplayer_start: failed to stop old game detection thread; aborting new detector')
                return

        # Declare multiplayer before process launch, not from loading globals.
        from launcher_lib.core.threads import GameDetectThread
        self.game_thread = GameDetectThread(
            self.rulesmd_value,
            self.csf_value,
            session_ini_path=os.path.join(self.realpath, 'spawn.ini'),
            multiplayer=True,
        )
        self.game_thread.enable_one_shot()
        self.game_thread.start()
        log_info('[game_mixin.py] _on_multiplayer_start: 一次性游戏检测线程已启动', force=True)

    def break_connection(self):
        self.ui.label_2.set_state('busy')
        self.ui.pushButton_8.setDisabled(True)
        self.ui.pushButton_8.setStyleSheet(break_connection_button_style)
        self.ui.comboBox_2.setDisabled(True)
        self.ui.comboBox_2.setStyleSheet(break_connection_combo_box_style)
        self.ui.pushButton_8.setText(_translate("MainWindow", "正在断开..."))

        if getattr(self, '_multiplayer_window', None) is not None:
            self._multiplayer_window.handle_server_disconnected()

        terminate_edge_process_gracefully(self.online_server)
        for i in range(50):
            time.sleep(0.1)
            QApplication.processEvents()

        init_adapters_ip(self.virture_ip_mapping)
        self.ui.pushButton_8.setText(_translate("MainWindow", "连接"))
        self.ui.pushButton_8.setDisabled(False)
        self.ui.comboBox_2.setDisabled(False)
        self.ui.comboBox_2.setStyleSheet(break_connection_combo_box_style_reset)
        self.ui.label_2.set_state('disconnected')
        # 清空虚拟IP相关状态
        self.n2n_ip = None
        self.online_server = None
        self.current_virture_ip = None
        log_info('[game_mixin.py] break_connection: 已清空 n2n_ip / online_server / current_virture_ip', force=True)

    def button7(self):
        if (not self.ui.pushButton_8.isEnabled()
                or self.online_thread.isRunning()):
            return
        # 联机
        log_info('[game_mixin.py] GameMixin.button7: 联机按钮点击')
        try:
            text = self.ui.pushButton_8.text()
            if text == '连接':
                display_name = (self.user_config.get('display_name', '') or '').strip()
                from launcher_lib.core.moderation import nickname_error
                if nickname_error(display_name):
                    dialog = QtWidgets.QDialog(self)
                    dialog.setWindowTitle('设置您的用户名和头像')
                    dialog.setModal(True)
                    dialog.setMinimumWidth(380)
                    form = QtWidgets.QVBoxLayout(dialog)
                    avatar_row = QtWidgets.QHBoxLayout()
                    avatar_preview = QtWidgets.QLabel()
                    avatar_preview.setFixedSize(64, 64)
                    avatar_preview.setAlignment(QtCore.Qt.AlignCenter)
                    avatar_preview.setScaledContents(False)
                    def set_first_avatar_preview(pixmap):
                        dpr = max(1.0, avatar_preview.devicePixelRatioF())
                        physical_size = max(1, round(avatar_preview.width() * dpr))
                        scaled = pixmap.scaled(
                            physical_size, physical_size, QtCore.Qt.KeepAspectRatio,
                            QtCore.Qt.SmoothTransformation)
                        # Crop a square from the center, then apply a smooth,
                        # high-resolution circular alpha mask for the preview.
                        side = min(scaled.width(), scaled.height())
                        scaled = scaled.copy(
                            (scaled.width() - side) // 2,
                            (scaled.height() - side) // 2, side, side)
                        rounded = QtGui.QPixmap(side, side)
                        rounded.fill(QtCore.Qt.transparent)
                        painter = QtGui.QPainter(rounded)
                        painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
                        painter.setRenderHint(QtGui.QPainter.SmoothPixmapTransform, True)
                        path = QtGui.QPainterPath()
                        path.addEllipse(0, 0, side, side)
                        painter.setClipPath(path)
                        painter.drawPixmap(0, 0, scaled)
                        painter.end()
                        scaled = rounded
                        scaled.setDevicePixelRatio(dpr)
                        avatar_preview.setPixmap(scaled)
                    current_avatar = ''
                    if self.user_config:
                        current_avatar = self.user_config.get('avatar_jpeg', '') or ''
                    if current_avatar:
                        try:
                            import base64
                            avatar_image = QtGui.QImage.fromData(base64.b64decode(current_avatar))
                            set_first_avatar_preview(QtGui.QPixmap.fromImage(avatar_image))
                        except Exception:
                            pass
                    if not avatar_preview.pixmap():
                        set_first_avatar_preview(QtGui.QPixmap('logo_trans.png'))
                    avatar_row.addWidget(avatar_preview)
                    name_edit = QtWidgets.QLineEdit()
                    name_edit.setText(display_name)
                    name_edit.setMaxLength(16)
                    name_edit.setPlaceholderText('请输入联机昵称（中英文均可）')
                    avatar_row.addWidget(name_edit, 1)
                    form.addLayout(avatar_row)
                    avatar_actions = QtWidgets.QHBoxLayout()
                    choose_avatar = QtWidgets.QPushButton('\u8bbe\u7f6e\u5934\u50cf\u2026')
                    clear_avatar = QtWidgets.QPushButton('\u4f7f\u7528\u9ed8\u8ba4\u5934\u50cf')
                    avatar_actions.addWidget(choose_avatar)
                    avatar_actions.addWidget(clear_avatar)
                    avatar_actions.addStretch(1)
                    form.addLayout(avatar_actions)
                    selected_avatar = {'data': None}

                    def choose_first_avatar():
                        image_path, _ = QtWidgets.QFileDialog.getOpenFileName(
                            dialog, '\u9009\u62e9\u5934\u50cf\u56fe\u7247', '',
                            '\u56fe\u7247\u6587\u4ef6 (*.png *.jpg *.jpeg *.bmp *.webp)')
                        if not image_path:
                            return
                        try:
                            from launcher_lib.ui.playerinfo_system import _AvatarCropDialog
                            crop_dialog = _AvatarCropDialog(image_path, dialog)
                            if crop_dialog.exec_() == QtWidgets.QDialog.Accepted and crop_dialog.result_pixmap:
                                image_buffer = QtCore.QBuffer()
                                image_buffer.open(QtCore.QIODevice.WriteOnly)
                                crop_dialog.result_pixmap.save(image_buffer, 'PNG')
                                selected_avatar['data'] = bytes(image_buffer.data())
                                image_buffer.close()
                                set_first_avatar_preview(crop_dialog.result_pixmap)
                        except Exception:
                            logging.exception('\u9996\u6b21\u8054\u673a\u8bbe\u7f6e\u5934\u50cf\u5931\u8d25')

                    choose_avatar.clicked.connect(choose_first_avatar)
                    clear_avatar.clicked.connect(lambda: (
                        selected_avatar.update(data=b''),
                        set_first_avatar_preview(QtGui.QPixmap('logo_trans.png'))))
                    buttons = QtWidgets.QDialogButtonBox(
                        QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
                    buttons.accepted.connect(dialog.accept)
                    buttons.rejected.connect(dialog.reject)
                    form.addWidget(buttons)
                    if dialog.exec_() != QtWidgets.QDialog.Accepted:
                        return
                    display_name = name_edit.text().strip()
                    if not display_name:
                        return
                    error = nickname_error(display_name)
                    if error:
                        QMessageBox.warning(self, '无法设置昵称', error)
                        return
                    self.user_config.set('display_name', display_name)
                    if selected_avatar['data'] is not None:
                        import base64
                        encoded = (base64.b64encode(selected_avatar['data']).decode('ascii')
                                   if selected_avatar['data'] else '')
                        self.user_config.set('avatar_jpeg', encoded)
                        self.user_config.set('avatar_path', '')
                    self.user_config.save()
                    # Match edits from the home profile menu: update the visible
                    # card immediately, before starting any network operation.
                    refresh_profile = getattr(self, '_refresh_home_profile_header', None)
                    if callable(refresh_profile):
                        refresh_profile()

                # 大厅可能在注册前就已构建；连接前刷新为刚保存的昵称。
                self.get_player_id()
                multiplayer = getattr(self, '_multiplayer_window', None)
                if multiplayer is not None:
                    old_default_room_name = (
                        f"{multiplayer.display_name or multiplayer.player_name}的房间")
                    multiplayer.player_name = self.player_id
                    multiplayer.display_name = display_name
                    if multiplayer._room_name_input.text() == old_default_room_name:
                        multiplayer._room_name_input.setText(f"{display_name}的房间")

            # Disconnect must remain available even after connectivity or
            # connection eligibility changes during an established session.
            if text == '连接' and (not self.connect_network or self.player_id in self.bad_ids):
                QMessageBox.critical(self, "网络无法连接", f"网络无法连接，请检查您的网络或关闭加速器，并重新启动启动器")
                return

            if text == '连接':
                log_info('[game_mixin.py] GameMixin.button7: 开始连接联机服务器', force=True)
                self.online_thread.selected_server_index = self.ui.comboBox_2.currentIndex()
                self.online_server_selection = self.ui.comboBox_2.currentText()
                self.online_thread.selected_server_text = self.ui.comboBox_2.currentText()
                self.online_thread._apply_ui_state('connecting')
                self.online_thread.start()
                # self.detect_online_thread.start()
            elif text == '断开连接':
                log_info('[game_mixin.py] GameMixin.button7: 断开联机连接', force=True)
                self.detect_online_thread.terminate()  # 结束监视进程
                if getattr(self, '_multiplayer_window', None) is not None:
                    self._multiplayer_window.handle_server_disconnected()
                self.ui.label_2.set_state('busy')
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
                self.ui.label_2.set_state('disconnected')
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

    def _resolve_n2n_ip_for_multiplayer(self):
        """
        进入多人大厅前确认启动器自身 edge 分配的虚拟 IP。
        不再扫描或选择第三方工具的网卡/IP；大厅必须使用启动器连接会话的地址。
        """
        from PyQt5.QtWidgets import QMessageBox

        n2n_ip = getattr(self, 'n2n_ip', None)
        if n2n_ip:
            log_info(f'[game_mixin.py] _resolve_n2n_ip_for_multiplayer: '
                     f'已连接n2n，使用虚拟IP={n2n_ip}', force=True)
            return n2n_ip

        QMessageBox.warning(
            self, "未检测到虚拟网络",
            "未检测到启动器联机会话的虚拟 IP。\n\n"
            "请先通过启动器连接联机服务器，再进入多人游戏。"
        )
        return None

    def _get_my_virtual_ip(self, ip_prefix):
        """获取本机虚拟 IP（直接返回 n2n_ip，不扫描物理网卡）"""
        return getattr(self, 'n2n_ip', None)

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
            from launcher_lib.core.display_mode import set_windowed_mode
            set_windowed_mode('ddraw.ini', False)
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
            from launcher_lib.core.display_mode import set_windowed_mode
            set_windowed_mode('ddraw.ini', True)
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
        # 指挥中心的子页面和主页面共用这个按钮，因此需要先恢复主菜单侧栏。
        if getattr(self, '_commander_mode', False):
            exit_commander = getattr(self, '_exit_commander_center', None)
            if callable(exit_commander):
                exit_commander()
                logging.info('返回首页')
                return

        stack = getattr(self, '_main_stack', None)
        if stack is not None:
            stack.setCurrentIndex(0)
        self.ui.tabWidget.setCurrentIndex(0)
        logging.info('返回首页')

    def button51(self):
        # 更换首页图像
        from PyQt5.QtGui import QMovie
        filePath, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "选取首页显示文件（.png .jpg .gif）", "./", "*.*")
        if not filePath:
            return
        frame_player = getattr(self, '_homepage_frame_player', None)
        if frame_player is not None:
            frame_player.stop()
            frame_player.deleteLater()
            self._homepage_frame_player = None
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
        self._show_homepage_media(self._default_homepage_media_path())
        self.ui.tabWidget.setCurrentIndex(0)
        self.page_path = None
        with open(self.page_path_file, 'w') as f:
            f.write('')
        self.user_config.set('page_path', '')
        self.user_config.save_if_dirty()
        logging.info('使用默认首页')

    def button54(self):
        # 今日推荐的立即体验
        from launcher_lib.core.today_challenge import build_today_challenge_config, canonical_country_name

        country_name = canonical_country_name(getattr(self, 'country_name', None), self.country_mapping)
        opponent_country = canonical_country_name(getattr(self, 'country_name2', None), self.country_mapping)
        if (not country_name or country_name not in self.country_mapping
                or not opponent_country or opponent_country not in self.country_mapping):
            QMessageBox.information(self, '提示', '今日挑战国家信息不可用，请稍后重试。')
            return
        if not getattr(self, '_mix_ready', False):
            if not getattr(self, '_mix_loading', False):
                self._start_deferred_mix_loading()
            if not getattr(self, '_today_challenge_waiting_for_mix', False):
                self._today_challenge_waiting_for_mix = True
                QtCore.QTimer.singleShot(200, self._retry_today_challenge_after_mix)
            return
        try:
            self.get_player_id()
            sp = self._create_singleplayer_window(preloading=False)
            if not sp._content_ready:
                if not getattr(self, '_today_challenge_waiting_for_window', False):
                    self._today_challenge_waiting_for_window = True
                    sp.content_ready.connect(self._run_today_challenge)
                sp.prepare_today_challenge()
                return
            self._run_today_challenge()
        except Exception:
            logging.exception('[今日挑战] 生成或启动挑战失败')
            QMessageBox.warning(self, '提示', '今日挑战启动失败，请检查游戏资源后重试。')

    def _retry_today_challenge_after_mix(self):
        if not getattr(self, '_today_challenge_waiting_for_mix', False):
            return
        if not getattr(self, '_mix_ready', False):
            if getattr(self, '_mix_loading', False):
                QtCore.QTimer.singleShot(200, self._retry_today_challenge_after_mix)
            else:
                self._today_challenge_waiting_for_mix = False
                QMessageBox.warning(self, '提示', '游戏数据加载失败，无法启动今日挑战。')
            return
        self._today_challenge_waiting_for_mix = False
        self.button54()

    def _run_today_challenge(self):
        from launcher_lib.core.today_challenge import build_today_challenge_config, canonical_country_name

        sp = self._singleplayer_window
        if sp is None or not sp._content_ready:
            return
        if getattr(self, '_today_challenge_waiting_for_window', False):
            sp.content_ready.disconnect(self._run_today_challenge)
        self._today_challenge_waiting_for_window = False
        country_name = canonical_country_name(getattr(self, 'country_name', None), self.country_mapping)
        opponent_country = canonical_country_name(getattr(self, 'country_name2', None), self.country_mapping)
        config = build_today_challenge_config(
            sp.map_list, sp.battle_modes, country_name, opponent_country=opponent_country)
        if config is None:
            QMessageBox.information(self, '提示', '没有找到符合“作战：困难”模式的随机双人地图。')
            return
        config['player']['name'] = self.player_id
        try:
            sp.start_today_challenge(config)
        except Exception:
            logging.exception('[今日挑战] 生成或启动挑战失败')
            QMessageBox.warning(self, '提示', '今日挑战启动失败，请检查游戏资源后重试。')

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
        self.user_config.set('resolution_user_selected', False)
        self.user_config.save_if_dirty()
        w, h = self._available_game_resolution()
        self.modify_resolusion(f'{w}x{h}', from_selector=False, user_initiated=False)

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
            preserved = {
                os.path.basename(self.paths.launcher_version_new),
                os.path.basename(self.paths.launcher_version_beta),
            }
            for f in files:
                if f not in preserved and '.py' not in f:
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
            for name in (self.paths.langfile, self.paths.gamemd_exe):
                if os.path.exists(name):
                    os.remove(name)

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
        except Exception as e:
            logging.error(e)

    def release_all_virtual_network_adapters(self):
        """Stop local WAW edge services and release every TAP/TUN adapter."""
        result = QMessageBox.warning(
            self,
            '解除占用网卡',
            '这会断开本机所有正在运行的 WAW 联机连接，并重置全部虚拟网卡。\n\n是否继续？',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if result != QMessageBox.Yes:
            return

        try:
            for thread_name in ('online_thread', 'detect_online_thread'):
                thread = getattr(self, thread_name, None)
                if thread is not None and thread.isRunning():
                    thread.terminate()

            multiplayer = getattr(self, '_multiplayer_window', None)
            if multiplayer is not None:
                multiplayer.handle_server_disconnected()

            reset_all_network_resources()
            self.n2n_ip = None
            self.online_server = None
            self.current_virture_ip = None
            self._edge_adapter_name = None
            self._edge_service_name = None

            self.ui.pushButton_8.setText(_translate('MainWindow', '连接'))
            self.ui.pushButton_8.setDisabled(False)
            self.ui.pushButton_8.setStyleSheet(break_connection_button_style_reset)
            self.ui.comboBox_2.setDisabled(False)
            self.ui.comboBox_2.setStyleSheet(break_connection_combo_box_style_reset)
            self.ui.label_2.set_state('disconnected')
            log_info('[game_mixin.py] 已解除所有 WAW 虚拟网卡占用', force=True)
            QMessageBox.information(self, '解除占用网卡', '已重置全部虚拟网卡，请重新连接服务器。')
        except Exception as exc:
            log_error(f'[game_mixin.py] 解除占用网卡失败 - {exc}')
            QMessageBox.critical(self, '解除占用网卡失败', str(exc))

    def _available_game_resolution(self):
        screen = self.screen() or QApplication.primaryScreen()
        dpr = screen.devicePixelRatio()
        desktop = screen.geometry()
        width = round(desktop.width() * dpr)
        height = round(desktop.height() * dpr)
        if height >= 2160:
            # On 2160p and larger desktops leave room for the bottom taskbar only.
            bottom_inset = max(0, desktop.bottom() - screen.availableGeometry().bottom())
            height = round((desktop.height() - bottom_inset) * dpr)
        return width, height


    def modify_resolusion(self, reso=None, from_selector=True, user_initiated=True):
        if from_selector:
            dialog = self.resolusion_setting_window
            reso = f'{dialog.ui.lineEdit.text().strip()}x{dialog.ui.lineEdit_2.text().strip()}'
        limit_w, limit_h = (self._available_game_resolution() if callable(getattr(self, '_available_game_resolution', None))
                            else (self.screen_x, self.screen_y))
        limit = f'{limit_w}x{limit_h}'
        reso = str(reso).removesuffix('（最大分辨率）').removesuffix('（默认分辨率）')
        match = re.fullmatch(r'([0-9]+)[xX]([0-9]+)', str(reso))
        valid = False
        if match:
            width, height = map(int, match.groups())
            valid = 640 <= width <= limit_w and 480 <= height <= limit_h
        if not valid:
            message = f'分辨率无效：请输入 640x480 ~ {limit_w}x{limit_h}'
            if from_selector:
                self.resolusion_setting_window.ui.label_2.setText(message)
            else:
                QMessageBox.warning(self, '分辨率无效', message)
                combo = self.ui.comboBox
                old = combo.blockSignals(True)
                previous = f'{self.screen_x}x{self.screen_y}'
                decorated = previous + ('（默认分辨率）' if previous == limit else '')
                combo.setCurrentText(decorated if combo.findText(decorated) >= 0 else previous)
                combo.blockSignals(old)
            return False
        final_res = f'{width}x{height}'
        data = self.read_file(self.inifile_path)
        _, _, rwi, rhi, data = self.get_screen_wh(data)
        data[rwi] = f'ScreenWidth={width}\n'
        data[rhi] = f'ScreenHeight={height}\n'
        with open(self.inifile_path, 'w') as stream:
            stream.writelines(data)
        self.screen_x, self.screen_y = width, height
        combo = self.ui.comboBox
        old = combo.blockSignals(True)
        display_res = final_res + ('（默认分辨率）' if final_res == limit else '')
        if combo.findText(display_res) < 0:
            display_res = final_res
        if combo.findText(display_res) < 0:
            combo.addItem(final_res)
        combo.setCurrentText(display_res)
        combo.blockSignals(old)
        if final_res not in self.fixed_resolusion:
            self.fixed_resolusion.append(final_res)
        if user_initiated:
            self.user_config.set('resolution_user_selected', True)
            self.user_config.save_if_dirty()
        if from_selector:
            self.resolusion_setting_window.ui.label_2.clear()
            self.resolusion_setting_window.close()
        return True

    def resolusion_indexChange(self):
        text = self.ui.comboBox.currentText()
        if text == '自定义分辨率':
            self._ensure_resolution_setting_window().show()
        else:
            self.modify_resolusion(text, from_selector=False)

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
            if label.__class__.__name__ == 'StretchBackgroundLabel':
                configured_max = 1000000
                if hasattr(self, 'user_config'):
                    try:
                        configured_max = int(self.user_config.get(
                            'stretch_background_max_size', configured_max))
                    except (TypeError, ValueError):
                        configured_max = 1000000
                configured_max = max(1, min(16777214, configured_max))
                if origin_size.width() != configured_max or origin_size.height() != configured_max:
                    label.setMaximumSize(configured_max, configured_max)
                continue
            # Qt uses QWIDGETSIZE_MAX for an unconstrained dimension.  Do not
            # feed that sentinel back through setMaximumSize(): after scaling
            # it repeatedly, Qt emits QWidget::setMaximumSize warnings.
            widget_max = 16777215
            target_width = min(widget_max, int(2 * scalew * origin_size.width()))
            target_height = min(widget_max, int(2 * scaleh * origin_size.height()))
            if origin_size.width() < widget_max and target_width < widget_max:
                label.setMaximumWidth(target_width)
            if origin_size.height() < widget_max and target_height < widget_max:
                label.setMaximumHeight(target_height)

    def get_server_name(self, key):
        from launcher_lib.core.n2n_service_identity import service_instance_suffix

        key = key.replace('官方服务器', '')
        key = key.replace('服务器', '')
        key = key.replace('区', '')
        key = 'SJZH' + key
        install_dir = getattr(self, 'realpath', os.getcwd())
        key = f'{key}_{service_instance_suffix(install_dir)}'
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
            if windll is None:
                raise RuntimeError('Windows DPI API unavailable')
            self.screen_scale_percent = int(windll.shcore.GetScaleFactorForDevice(0))
        except Exception:
            log_warning('Windows API 获取屏幕缩放率失败，正在尝试 GDI')
            try:
                HORZRES = 8
                LOGPIXELSX = 118
                if windll is None:
                    raise RuntimeError('Windows GDI API unavailable')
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
            # Do not interrupt launcher startup with a modal DPI warning. The
            # custom-resolution dialog is opened only from the resolution
            # combo box handler (resolusion_indexChange).
            log_info(
                '[用户屏幕信息] 检测到系统缩放率非100%，跳过启动阶段DPI提示弹窗',
                force=True,
            )

    def _init_server_and_controls(self):
        """初始化服务器配置、播放器和控件状态"""
        log_info('[game_mixin.py] GameMixin._init_server_and_controls: 开始初始化服务器配置')
        # 服务器相关设置
        self.online_mapping = {'WAW官方服务器1区': '106.75.18.134:9527', 'WAW官方服务器2区': '106.75.18.134:9527', 'WAW官方服务器3区': '106.75.18.134:9527', 'WAW官方服务器4区': '106.75.18.134:9527'}
        self.virture_ip_mapping = {'WAW官方服务器1区': '10.128.22', 'WAW官方服务器2区': '10.231.81', 'WAW官方服务器3区': '10.140.162', 'WAW官方服务器4区': '10.183.221'}
        self.current_virture_ip = None
        self.player = QtMultimedia.QMediaPlayer()
        self.player.setVolume(100)
        self.playerlist = QtMultimedia.QMediaPlaylist() 
        self._game_music_active = False
        self._game_music_user_enabled = None
        self._start_game_music_monitor()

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
        if not getattr(self, 'is_inner', False) or not self.user_config.get('auto_clean_non_waw_files', 1):
            logging.info('跳过自动清理非WAW配置文件')
            return
        filenames = ['rulesmd.ini', 'artmd.ini', 'aimd.ini', 'soundmd.ini', 'evamd.ini', 'ra2md.csf']
        for f in filenames:
            if os.path.exists(f):
                os.remove(f)
