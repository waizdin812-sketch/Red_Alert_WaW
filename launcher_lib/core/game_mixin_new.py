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
from PyQt5.QtWidgets import QApplication, QMessageBox, QWidget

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

    def sound_play(self):
        self.sound_player.stop()
        self.sound_player.play()

    def button1(self):
        # 运行设置
        self.sound_play()
        self.ui.tabWidget.setCurrentIndex(7)

    def button2(self):
        # 游戏说明
        self.sound_play()
        self.ui.tabWidget.setCurrentIndex(1)

    def button3(self):
        # 今日推荐
        self.sound_play()
        self._ensure_today_recommendation_loaded(source='click')
        self.ui.tabWidget.setCurrentIndex(2)

    def button4(self):
        # 多人联机
        self.sound_play()
        self.ui.tabWidget.setCurrentIndex(3)

    def button5(self):
        # 赞助作者
        self.sound_play()
        self.ui.tabWidget.setCurrentIndex(4)

    def start_game(self):
        """打开多人游戏（联机遭遇战）配置窗口"""
        log_info('[game_mixin.py] GameMixin.start_game: 打开多人游戏窗口', force=True)
        try:
            self.sound_play()
            # 检查中文路径
            if is_contain_chinese_space(self.realpath):
                QMessageBox.critical(
                    self, "运行错误", f"请将世界战火放置在不含中文的路径下。当前路径: {self.realpath}")
                return
            # 检查是否第一次运行（未安装游戏）
            if self.first_run == '1':
                QMessageBox.warning(self, "提示", "请先安装游戏后再使用多人游戏功能。")
                return
            # 检查是否有昵称，没有则弹出输入框让用户设置
            display_name = self.user_config.get('display_name', '')
            if not display_name:
                import re as _re
                from PyQt5.QtWidgets import QInputDialog, QMessageBox as _QMB
                msg = ("请先设置您的昵称（2~16位，仅限英文字母、数字和下划线）：\n"
                       "该昵称将显示在大厅房间名称中。")
                while True:
                    nick, ok = QInputDialog.getText(
                        self, "设置昵称", msg, text="")
                    if not ok:
                        return  # 用户点击取消
                    nick = nick.strip()
                    if not nick:
                        _QMB.warning(self, "提示", "昵称不能为空，请重新输入。")
                        continue
                    if not _re.match(r'^[A-Za-z0-9_]{2,16}$', nick):
                        _QMB.warning(self, "提示",
                                     "昵称格式不正确，仅限英文字母、数字和下划线，2~16位。")
                        continue
                    self.user_config.set('display_name', nick)
                    self.user_config.save_if_dirty()
                    display_name = nick
                    break
            # 检查是否已连接联机服务器
            try:
                btn_text = self.ui.pushButton_8.text()
                if btn_text != '断开连接':
                    QMessageBox.warning(self, "提示",
                        "请先在「多人联机」页面连接服务器后，再使用多人游戏功能。\n\n"
                        "操作步骤：\n"
                        "1. 点击右侧「多人联机」按钮\n"
                        "2. 选择服务器并点击「连接」\n"
                        "3. 等待连接成功后再回来点击「多人游戏」")
                    return
            except Exception:
                pass  # pushButton_8 不存在时跳过检查（兼容性）
            # 懒加载多人游戏窗口
            if not hasattr(self, '_multiplayer_window') or self._multiplayer_window is None:
                from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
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
                )
            self._multiplayer_window.show()
            self._multiplayer_window.raise_()
            self._multiplayer_window.activateWindow()
        except Exception as e:
            log_error('[game_mixin.py] GameMixin.start_game: 打开多人游戏窗口错误')
            logging.critical(repr(e))
            error_msg(e)

    def start_singleplayer(self):
        """打开单人游戏（遭遇战）配置窗口"""
        log_info('[game_mixin.py] GameMixin.start_singleplayer: 打开单人游戏窗口', force=True)
        try:
            self.sound_play()
            # 检查中文路径
            if is_contain_chinese_space(self.realpath):
                QMessageBox.critical(
                    self, "运行错误", f"请将世界战火放置在不含中文的路径下。当前路径: {self.realpath}")
                return
            # 检查是否第一次运行（未安装游戏）
            if self.first_run == '1':
                QMessageBox.warning(self, "提示", "请先安装游戏后再使用单人游戏功能。")
                return
            # 懒加载单人游戏窗口
            if not hasattr(self, '_singleplayer_window') or self._singleplayer_window is None:
                from launcher_lib.ui.singleplayer_window import SinglePlayerWindow
                self._singleplayer_window = SinglePlayerWindow(
                    parent=self,
                    map_value=self.map_value,
                    csf_value=self.csf_value,
                    country_mapping=self.country_mapping,
                    mix_lang=self.mix_lang,
                    mix99=self.mix99,
                )
                self._singleplayer_window.game_start_requested.connect(self._on_singleplayer_start)
            self._singleplayer_window.show()
            self._singleplayer_window.raise_()
            self._singleplayer_window.activateWindow()
        except Exception as e:
            log_error('[game_mixin.py] GameMixin.start_singleplayer: 打开单人游戏窗口错误')
            logging.critical(repr(e))
            error_msg(e)

    def _on_singleplayer_start(self, config):
        """单人游戏窗口发射开始游戏信号后的处理"""
        log_info(f'[game_mixin.py] GameMixin._on_singleplayer_start: 收到开始游戏请求, 地图={config.get("map_name")}', force=True)
        # TODO: 后续实现：根据config生成spawn.ini，然后启动gamemd.exe -SPAWN
        pass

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
        """启动 N2N 管理端口查询线程，获取在线玩家及昵称

        不再使用 ping 扫描和 UDP 广播。通过 edge 的 -t 5644 管理端口
        发送 'r edges' 命令，直接获取所有 peer 的 IP 地址和昵称。
        """
        from launcher_lib.core.threads import N2NQueryThread
        self._stop_ping_scan()
        log_info(f'[game_mixin.py] _start_ping_scan: 启动 N2N 查询，子网前缀={ip_prefix}')

        self.n2n_query_thread = N2NQueryThread()
        self.n2n_query_thread.players_updated.connect(self._on_n2n_players_updated)
        self.n2n_query_thread.start()

        # 保存 ip_prefix，供 _on_n2n_players_updated 获取本机 IP
        self._n2n_ip_prefix = ip_prefix

    def _get_my_virtual_ip(self, ip_prefix):
        """获取本机在指定虚拟子网上的 IP 地址"""
        import socket
        try:
            # 通过 socket 连接到子网内任意地址，获取本机出口 IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(1)
            s.connect((ip_prefix + '.1', 80))
            my_ip = s.getsockname()[0]
            s.close()
            # 验证确实在该子网内
            if my_ip.startswith(ip_prefix + '.'):
                return my_ip
        except Exception:
            pass
        # 备用方案：遍历本机所有网卡 IP
        try:
            hostname = socket.gethostname()
            all_ips = socket.getaddrinfo(hostname, None, socket.AF_INET)
            for item in all_ips:
                ip = item[4][0]
                if ip.startswith(ip_prefix + '.'):
                    return ip
        except Exception:
            pass
        return None

    def _stop_ping_scan(self):
        """停止 N2N 管理端口查询线程，清空玩家列表"""
        if hasattr(self, 'n2n_query_thread') and self.n2n_query_thread is not None:
            if self.n2n_query_thread.isRunning():
                log_info('[game_mixin.py] _stop_ping_scan: 停止 N2N 查询线程')
                self.n2n_query_thread.stop()
                self.n2n_query_thread.wait(3000)
            self.n2n_query_thread = None
        # 清空列表显示
        try:
            self.ui.listWidget_online_players.clear()
            self.ui.label_online_players_title.setText('当前在线玩家（0人）')
        except Exception:
            pass

    def _on_n2n_players_updated(self, players):
        """N2N 管理端口查询结果回调 —— 直接更新 UI 玩家列表

        players 格式：[(ip, nickname, is_self), ...]
        nickname 已由 N2NQueryThread 从 edge -I 描述中提取。
        """
        try:
            from PyQt5.QtWidgets import QListWidgetItem
            self.ui.listWidget_online_players.clear()

            if not players:
                self.ui.label_online_players_title.setText('当前在线玩家（0人）')
                item = QListWidgetItem('  暂无在线玩家')
                self.ui.listWidget_online_players.addItem(item)
                return

            count = len(players)
            self.ui.label_online_players_title.setText(f'当前在线玩家（{count}人）')

            # 分离自己和其他玩家
            my_entries = []
            other_entries = []
            for ip, nickname, is_self in players:
                if is_self:
                    my_entries.append((ip, nickname))
                else:
                    other_entries.append((ip, nickname))

            # 先显示自己
            my_name = getattr(self, 'player_id', '') or '我'
            for ip, nickname in my_entries:
                display_name = nickname if nickname != ip else my_name
                item = QListWidgetItem(f'  🟡  {display_name}（我）   ({ip})')
                self.ui.listWidget_online_players.addItem(item)

            # 再显示其他玩家（按 IP 排序稳定显示）
            for ip, nickname in sorted(other_entries, key=lambda x: x[0]):
                if nickname and nickname != ip:
                    item = QListWidgetItem(f'  🟢  {nickname}   ({ip})')
                else:
                    item = QListWidgetItem(f'  🟢  {ip}')
                self.ui.listWidget_online_players.addItem(item)

            log_info(f'[game_mixin.py] _on_n2n_players_updated: 在线 {count} 人')
        except Exception as e:
            log_error(f'[game_mixin.py] _on_n2n_players_updated: 更新 UI 出错 - {repr(e)}')

    def _on_players_updated(self, ip_list):
        """ping 扫描结果回调，更新 UI 上的在线玩家列表（结合昵称映射显示）"""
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
        """手动刷新按钮：重启 N2N 查询线程，立即获取最新玩家列表"""
        if hasattr(self, 'n2n_query_thread') and self.n2n_query_thread is not None \
                and self.n2n_query_thread.isRunning():
            ip_prefix = getattr(self, '_n2n_ip_prefix', None)
            if ip_prefix:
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
            self.resolusion_setting_window.show()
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
        """初始化屏幕分辨率、DPI缩放等"""
        log_info('[game_mixin.py] GameMixin._init_screen_and_dpi: 开始获取屏幕信息')
        self.desktop = QApplication.primaryScreen()
        self.base_width = 1280
        self.base_height = 800
        self.screenRect = self.desktop.geometry() 
        self.available_screenRect = self.desktop.availableGeometry()
        self.desktop_height = self.screenRect.height()
        self.desktop_width = self.screenRect.width()
        self.available_height = self.available_screenRect.height()
        self.available_width = self.available_screenRect.width()

        dpi = self.desktop.logicalDotsPerInch()
        SCALE_FACTOR = 96 / dpi
        is_not_win10 = False
        try:
            ScaleFactor = windll.shcore.GetScaleFactorForDevice(0)
        except Exception as e:
            logging.error('获取屏幕缩放率失败，正在尝试切换命令')
            is_not_win10 = True
        if is_not_win10:
            try:
                HORZRES = 8
                LOGPIXELSX = 118
                hdc = windll.user32.GetDC(0)
                ScaleFactor = 100 * windll.gdi32.GetDeviceCaps(hdc, HORZRES) /windll.gdi32.GetDeviceCaps(hdc, LOGPIXELSX)
                windll.user32.ReleaseDC(0, hdc)
            except Exception as e:
                ScaleFactor = 100
                logging.error('获取屏幕缩放率失败，按100%处理')

        log_info(f'[game_mixin.py] GameMixin._init_screen_and_dpi: 屏幕分辨率 {self.desktop_width}x{self.desktop_height}, 可用区域 {self.available_width}x{self.available_height}')
        self.dpi_path = self.paths.dpi_lst  # 保留兼容引用
        data = self.user_config.get('dpi_hint', 1024)
        if data == 1024 and not ScaleFactor == 100:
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
        import random
        data = self.read_file(self.inifile_path)
        for d in data:
            if 'Handle' in d:
                name = d.split('=')[1]
                name = name.replace(',\n', '')
                break
        lists = name.split(',')
        final_name = ""
        for k in lists:
            decimal_value = int(k, 16)
            char = chr(decimal_value)
            final_name += char
        self.player_id = final_name
        if self.player_id == '':
            random_number = str(int(10000000 * random.random())) + str(int(9999 * random.random()))
            self.player_id = random_number + '_undefined_id'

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
