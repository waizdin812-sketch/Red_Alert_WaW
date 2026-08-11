import os
import time
import json
import logging
import datetime
from pymem import Pymem
from PyQt5.QtCore import QThread, pyqtSignal

from launcher_lib.core import helpers
from launcher_lib.styles.style import (
    _translate,
    OnlineDetectThread_style,
    OnlineThread_style
)
from launcher_lib.core.helpers import (
    get_url,
    show_ip_config,
    init_adapters_ip,
    establish_server,
    check_firewall_status,
    get_n2n_interface,
    proc_exist_ra2,
    proc_exist,
    subrun,
    parse_ini_to_dict,
    DatReader,
    get_rulesmd_remapped_info,
    get_unit_name_mapping
)

from launcher_lib.utils.jizhiduqu3 import (
    GameMemoryReader
)
from launcher_lib.utils.track_kill_value_hook3 import (
    KillValueMonitor, get_process_id, PROCESS_ALL_ACCESS
)
import ctypes
def set_context_threads(c_obj=None, window_obj=None, scale_factor=None):
    """Set module-level context objects used by helper functions."""
    global c, window, SCALE_FACTOR
    if c_obj is not None:
        c = c_obj
    if window_obj is not None:
        window = window_obj
    if scale_factor is not None:
        SCALE_FACTOR = scale_factor

class MusicDetectThread(QThread):
    signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()

    def run(self):
        try:
            while True:
                time.sleep(5)
                if not window:
                    continue
                a = window.player.state()
                b = window.player.playlist().mediaCount()
                if a == 1:
                    logging.info(f'正在播放音乐，当前一共有{b}首音乐在列表')
                elif a == 2:
                    logging.info(f'音乐已暂停，当前一共有{b}首音乐在列表')
                else:
                    logging.info(f'音乐被关闭，异常值为{a}')
        except Exception as e:
            self.signal.emit('MusicDetectThread Class Error: ' + str(e))


class InitThread(QThread):
    def __init__(self):
        super().__init__()

    def run(self):
        window = helpers.window
        if not window:
            return

        # 获取内测名单，顺便检测是否联网
        window.connect_network = True
        url = 'https://gitee.com/ccworld/world-war/releases/download/test/test_list.txt'
        try:
            get_url(url, window.temp_path)
            test_list = window.read_file('.temp/test_list.txt')
            window.test_list = [t.strip('\n') for t in test_list]
            os.remove('.temp/test_list.txt')
            logging.info(f'测试网络')
        except Exception as e:
            window.test_list = []
            window.connect_network = False
            logging.critical(repr(e))
            logging.error('无法连接服务器，网络不佳....')

        # 下载内测文件
        if not window.test_list:
            if os.path.exists(window.inner_path):
                window.is_inner = True
                if hasattr(window, 'update_game_ui') and window.update_game_ui is not None:
                    window.update_game_ui.label_4.setText(_translate(
                        "MainWindow", f"<html><head/><body><p>您已成功认证</p></body></html>"))
            else:
                window.is_inner = False
            logging.error('获取内测成员名单')
        else:
            window.is_inner = window.update_inner_people_list(window.test_list)
            logging.info('检测内测成员信息' + str(window.is_inner))

        try:
            logging.info('初始化配置文件')
            window.remove_extra_setting_files()

            logging.info('初始化游戏文件')
            window.init_game_file()
        except Exception as e:
            logging.error('初始化配置文件或初始化游戏文件出错')
            logging.error(e)

        try:
            window.upload_except_files()
        except Exception as e:
            logging.error('联机数据获取失败')
            logging.error(e)

        window.email_time_path = 'src/last_time.lst'
        if os.path.exists(window.email_time_path):
            window.email_time = window.read_file(window.email_time_path, single=True)
            window.email_time = window.email_time.strip('\n').split(':')
            try:
                window.email_time = [int(et) for et in window.email_time]
            except Exception as e:
                logging.error('email_time_path int error')
                window.email_time = [2023, 1, 1]
        else:
            current_date = datetime.date.today()
            window.email_time = [current_date.year, current_date.month, current_date.day]
            with open(window.email_time_path, 'w') as f:
                f.write(f"{current_date.year}:{current_date.month}:{current_date.day}")

        window.mail_host = 'smtp.163.com'
        window.mail_user = 'wawtest'
        window.mail_pass = 'WAW_sjzh'
        window.email_sender = 'wawtest@163.com'
        window.email_receiver = ['wawtest@163.com']
        try:
            window.sand_email()
        except Exception as e:
            logging.error('sand text failed')
            logging.error(e)


class OnlineDetectThread(QThread):
    signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()

    def run(self):
        window = helpers.window
        if not window:
            return
        try:
            times = 0
            check_game_time = 0
            running_false_time = 0
            while True:
                check_game_time += 2
                time.sleep(2)
                if window.player_id in window.bad_ids:
                    window.break_connection()
                    break
                if check_game_time % 60 == 0:
                    running_game = proc_exist_ra2()
                    if not running_game:
                        running_false_time += 1
                    else:
                        running_false_time = 0
                if running_false_time >= 5:
                    logging.info('未检测到游戏，断开连接...')
                    window.break_connection()
                    break
                if check_game_time > 100000:
                    check_game_time = 0

                for i in range(1):
                    ipconfig = show_ip_config()
                    if ipconfig is None:
                        ip_set_succ = True
                    ipconfig = ipconfig.split('\n')
                    ip_set_succ = False
                    for line in ipconfig:
                        if window.current_virture_ip in line:
                            ip_set_succ = True
                            break
                if ip_set_succ is False:
                    logging.info('检测到服务器断开连接，正在尝试重新连接...')
                    init_adapters_ip(None)
                    window.ui.comboBox_2.setDisabled(True)
                    window.ui.comboBox_2.setStyleSheet(OnlineDetectThread_style['combo_box_style'])
                    window.ui.pushButton_8.setDisabled(True)
                    window.ui.pushButton_8.setText(
                        _translate("MainWindow", "正在重连..."))
                    window.ui.label_2.setStyleSheet(OnlineDetectThread_style['label_status_style_red'])
                    online_mapping = window.online_mapping
                    virture_ip_mapping = window.virture_ip_mapping
                    index = window.ui.comboBox_2.currentIndex()
                    text = window.ui.comboBox_2.itemText(index)
                    server = online_mapping[text]
                    establish_server(text, server)

                    window.ui.pushButton_8.setDisabled(False)
                    window.ui.pushButton_8.setStyleSheet(OnlineDetectThread_style['button_style'])
                    if True:
                        logging.info(f'已连接{text}')
                        interface_name = get_n2n_interface(virture_ip_mapping[text])
                        instr = ""
                        for name in interface_name:
                            instr += name
                            instr += ' '
                        logging.info(f'记录所使用的网卡信息：{interface_name}')
                        window.ui.pushButton_8.setText(
                            _translate("MainWindow", "断开连接"))
                        window.ui.comboBox_2.setStyleSheet(OnlineDetectThread_style['combo_box_style_connected'])
                        window.ui.label_2.setStyleSheet(OnlineDetectThread_style['label_status_style_green'])
                        logging.info('监视联机状态')
                        window.current_virture_ip = virture_ip_mapping[text]
        except Exception as e:
            logging.critical(repr(e))
            self.signal.emit('OnlineDetectThread Class Error: ' + str(e) + '\n请重新启动启动器，待问题解决后再尝试联机，或使用小鸭子联机')


class OnlineThread(QThread):
    signal = pyqtSignal(str)
    signal2 = pyqtSignal(str)

    def __init__(self):
        super().__init__()

    def run(self):
        window = helpers.window
        if not window:
            return
        try:
            error_type = "START"
            window.ui.label_2.setStyleSheet(OnlineThread_style['label_status_style_red'])
            window.ui.pushButton_8.setDisabled(True)
            window.ui.pushButton_8.setStyleSheet(OnlineThread_style['button_style'])
            window.ui.comboBox_2.setDisabled(True)
            window.ui.comboBox_2.setStyleSheet(OnlineThread_style['combo_box_style'])

            index = window.ui.comboBox_2.currentIndex()
            text = window.ui.comboBox_2.itemText(index)
            online_mapping = window.online_mapping
            virture_ip_mapping = window.virture_ip_mapping
            server = online_mapping[text]
            # ... rest of logic remains the same, using helpers.* style helpers
            subrun('cd WinIPBroadcast && WinIPBroadcast.exe', shell=True)
            # status = os.system('cd WinIPBroadcast && WinIPBroadcast.exe')
            logging.info('开启广播...')
            subrun('netsh advfirewall set allprofiles state off', shell=True)
            # status = os.system('netsh advfirewall set allprofiles state off')
            logging.info('关闭防火墙...')
            # process = run_exe_async(code) # 非阻塞运行
            error_type = '连接服务器'
            establish_server(text, server)
            time.sleep(3)

            # 检查阶段
            error_type = '检查防火墙'
            try:
                firewall_status = check_firewall_status()
            except:
                firewall_status = False
            if firewall_status is True:
                logging.info('防火墙已关闭')
            else:
                logging.error('防火墙是否关闭未知，请自行检查，直接游戏可能导致无法联机，但可以先试试')

            error_type = '三次检查连接'
            ip_set_succ = False  # 三次检查
            logging.info(virture_ip_mapping[text])
            for i in range(3):
                time.sleep(0.4)
                ipconfig = show_ip_config()
                if ipconfig is None:
                    ip_set_succ = True
                    break
                try:
                    ipconfig = ipconfig.split('\n')
                except:
                    continue
                for line in ipconfig:
                    if virture_ip_mapping[text] in line:
                        ip_set_succ = True
                        break
            window.ui.pushButton_8.setDisabled(False)
            window.ui.pushButton_8.setStyleSheet(OnlineThread_style['button_style_2'])
            if ip_set_succ:
                error_type = '获取网卡信息'
                logging.info(f'已连接{text}')
                interface_name = get_n2n_interface(virture_ip_mapping[text]) # 获取所使用的网卡信息
                instr = ""
                for name in interface_name:
                    instr += name
                    instr += ' '
                logging.info(f'记录所使用的网卡信息：{interface_name}')
                logging.info('设置跃点数...')
                error_type = '设置跃点数'
                newcmd = f'netsh interface ipv4 set interface "{interface_name[0]}" metric=1'
                subrun(newcmd, text=True, shell=True)
                window.ui.pushButton_8.setText(_translate("MainWindow", "断开连接"))
                window.ui.comboBox_2.setStyleSheet(OnlineThread_style['combo_box_style_2'])
                window.ui.label_2.setStyleSheet(OnlineThread_style['label_status_style_green'])
                logging.info('监视联机状态')
                window.online_server = text
                window.current_virture_ip = virture_ip_mapping[text]
                window.detect_online_thread.start()
            else:
                logging.error('未连接成功，建议重启启动器，或检查网络设置，重启电脑')
                window.ui.pushButton_8.setText(_translate("MainWindow", "连接"))
                window.ui.comboBox_2.setDisabled(False)
                window.ui.comboBox_2.setStyleSheet(OnlineThread_style['combo_box_style_3'])
                window.ui.label_2.setStyleSheet(OnlineThread_style['label_status_style_black'])
                self.signal2.emit('OnlineThread Class E机')
        except Exception as e:
            logging.critical(repr(e))
            self.signal.emit('OnlineThread Class Error: ' + str(e) + ' ' + error_type + '\n遇到问题，无法连接，请尝试以下操作：\n1. 通过群文件导航页，将启动器更新至最新版\n2. 尝试其他WAW官方服务器分区，个别用户仅能链接一部分服务器\n3. 若仍然无法解决，请通过群文件中的导航页，阅读相关说明再尝试')


class GameDetectThread(QThread):
    def __init__(self, rulesmd_value, csf_value):
        super().__init__()
        self.running = True
        self.rulesmd_value = rulesmd_value  # 原始rulesmd数据，用于名称映射
        self.csf_value = csf_value
        self.name_mapping = get_unit_name_mapping(rulesmd_value, csf_value)
        self.dat_reader = DatReader(key = b"wawisverygood", secret = "wawisverygoodcc")
        self.gamemory_reader = GameMemoryReader('gamemd.exe')
        self.kill_monitor = None  # 击杀价值监控器
        self.process_handle = None  # 进程句柄
        # 汇总数据结构
        self.game_summary = None

    def stop(self):
        self.running = False
        self._cleanup_kill_monitor()
        self.wait()

    def _init_kill_monitor(self):
        """初始化击杀价值监控器（安装Hook）"""
        try:
            pid = get_process_id("gamemd.exe")
            if pid is None:
                logging.error("[KillMonitor] 找不到 gamemd.exe 进程")
                return False
            kernel32 = ctypes.windll.kernel32
            self.process_handle = kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
            if self.process_handle == 0:
                logging.error("[KillMonitor] 无法打开进程句柄")
                return False
            self.kill_monitor = KillValueMonitor(self.process_handle)
            if not self.kill_monitor.install(verbose=False):
                logging.error("[KillMonitor] Hook 安装失败")
                self._cleanup_kill_monitor()
                return False
            logging.info("[KillMonitor] Hook 安装成功，击杀价值监控已启动")
            return True
        except Exception as e:
            logging.error(f"[KillMonitor] 初始化失败: {e}")
            self._cleanup_kill_monitor()
            return False

    def _cleanup_kill_monitor(self):
        """清理击杀价值监控器（卸载Hook、关闭句柄）"""
        try:
            if self.kill_monitor is not None:
                self.kill_monitor.uninstall(verbose=False)
                self.kill_monitor = None
                logging.info("[KillMonitor] Hook 已卸载")
            if self.process_handle is not None:
                kernel32 = ctypes.windll.kernel32
                kernel32.CloseHandle(self.process_handle)
                self.process_handle = None
        except Exception as e:
            logging.error(f"[KillMonitor] 清理失败: {e}")
            self.kill_monitor = None
            self.process_handle = None

    def _init_game_summary(self):
        """初始化一局游戏的汇总数据结构"""
        self.game_summary = {
            'start_time': None,       # 游戏开始帧数
            'end_time': None,         # 游戏结束帧数
            'country': None,          # 玩家国家
            'ai_country': [],         # AI国家列表
            'game_mode': None,
            'enemy_country_mode': None,
            'map_index': None,
            'start_money': None,
            'game_speed': None,
            'start_unitcount': None,
            'start_game_time': None,  # 现实开始时间
            'end_game_time': None,    # 现实结束时间
            'victory_label': None,
            'gameover_player_info': None,
            'money_trend': [],        # [[时间, 金钱], ...]
            'vehicle': {},
            'infantry': {},
            'aircraft': {},
            'building': {},
        }

    def _update_summary(self, snapshot):
        """将一次快照数据合并到汇总数据中
        
        只保留关键值变化的时间点（相邻值相同则不记录）。
        
        参数:
            snapshot: get_current_game_info_v2 返回的快照字典
        """
        if snapshot is None or self.game_summary is None:
            return
        
        current_time = snapshot['current_time']
        
        # 更新 start_time（取最小值）
        if self.game_summary['start_time'] is None:
            self.game_summary['start_time'] = current_time
        
        # 更新 end_time（取最大值）
        self.game_summary['end_time'] = current_time
        
        # 更新金钱趋势（只记录变化点）
        money = snapshot['current_money']
        money_trend = self.game_summary['money_trend']
        if not money_trend:
            money_trend.append([current_time, money])
        elif money_trend[-1][1] != money:
            money_trend.append([current_time, money])
        
        # 更新各类型单位的趋势数据
        type_mapping = {
            'vehicle': 'current_vehicle',
            'infantry': 'current_infantry',
            'aircraft': 'current_aircraft',
            'building': 'current_building',
        }
        
        for summary_key, snapshot_key in type_mapping.items():
            current_units = snapshot.get(snapshot_key, {})
            summary_units = self.game_summary[summary_key]
            
            for addr_key, unit_info in current_units.items():
                unit_id = unit_info['ID']
                cn_name = unit_info['name']
                health = unit_info.get('current_health', 0)
                kill_value = unit_info.get('kill_value', 0)
                
                # 确保该单位ID在汇总中存在
                if unit_id not in summary_units:
                    summary_units[unit_id] = {
                        'name': cn_name,
                        'all_keys': {}
                    }
                
                # 确保该具体单位（按地址区分）在汇总中存在
                if addr_key not in summary_units[unit_id]['all_keys']:
                    summary_units[unit_id]['all_keys'][addr_key] = {
                        'health_trend': [],
                        'kill_trend': [],
                    }
                
                unit_trends = summary_units[unit_id]['all_keys'][addr_key]
                
                # 更新血量趋势（只记录变化点）
                h_trend = unit_trends['health_trend']
                if not h_trend:
                    h_trend.append([current_time, health])
                elif h_trend[-1][1] != health:
                    h_trend.append([current_time, health])
                
                # 更新击杀价值趋势（只记录变化点，仅步兵和坦克有）
                if 'kill_value' in unit_info:
                    k_trend = unit_trends['kill_trend']
                    if not k_trend:
                        k_trend.append([current_time, kill_value])
                    elif k_trend[-1][1] != kill_value:
                        k_trend.append([current_time, kill_value])

    def run(self):
        window = helpers.window
        if not window:
            return

        state = "NOT_RUNNING"  
        # 状态：
        # NOT_RUNNING → 没开游戏
        # RUNNING → exe已启动
        # IN_GAME → 已进入对局

        ingame_base_iniinfo = None
        pid = None
        while self.running:
            try:
                # -------------------------
                # 1️⃣ 检测游戏是否启动
                # -------------------------
                if state == "NOT_RUNNING":
                    pid = proc_exist('gamemd.exe') or proc_exist('YURI.exe')

                    if isinstance(pid, int):
                        logging.info("检测到游戏启动")
                        state = "RUNNING"
                        continue

                    time.sleep(1)
                    continue

                # -------------------------
                # 2️⃣ 检测是否进入游戏
                # -------------------------
                if state == "RUNNING":
                    if self.gamemory_reader.pm is None:
                        self.gamemory_reader._attach_process()
                        logging.info("[Pymem] 已初始化")
                        self.gamemory_reader.set_score_no_random()
                        logging.info("[Pymem] 已设置为非随机分数")
                    # ❗这里是关键：读取你找到的 ScenarioClass 地址
                    val1, val2 = self.gamemory_reader.get_startgame_status()
                    print('HAHAHAHAcd :', val1, val2)
                    if val1 == 1 and val2 == 0:
                        logging.info("[Pymem] 玩家已进入游戏")
                        if ingame_base_iniinfo is None: # 加载玩家的当前INI配制
                            ingame_base_iniinfo = parse_ini_to_dict('RA2MD.INI')
                            current_player_country = ingame_base_iniinfo['MultiPlayer']['Side']
                            current_player_country = current_player_country.lower()
                            current_game_mode = ingame_base_iniinfo['MultiPlayer']['GameMode']
                            current_map_index = ingame_base_iniinfo['Skirmish']['ScenIndex']
                            current_start_money = ingame_base_iniinfo['Skirmish']['Credits']
                            current_game_speed = ingame_base_iniinfo['Skirmish']['GameSpeed']
                            current_start_unitconut = ingame_base_iniinfo['Skirmish']['UnitCount']
                            enemy_country_mode = ingame_base_iniinfo['Skirmish']['Slot01'][0]
                            start_game_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            logging.info("[Pymem] 当前国家：" + current_player_country)
                        
                        # 初始化击杀价值监控器
                        if self.kill_monitor is None:
                            self._init_kill_monitor()
                        
                        # 初始化汇总数据
                        self._init_game_summary()
                        self.game_summary['country'] = current_player_country
                        self.game_summary['game_mode'] = current_game_mode
                        self.game_summary['map_index'] = current_map_index
                        self.game_summary['start_money'] = current_start_money
                        self.game_summary['game_speed'] = current_game_speed
                        self.game_summary['start_unitcount'] = current_start_unitconut
                        self.game_summary['enemy_country_mode'] = enemy_country_mode
                        self.game_summary['start_game_time'] = start_game_time
                        
                        # 获取AI国家名称
                        ai_countries = self.gamemory_reader.get_ai_country_names()
                        self.game_summary['ai_country'] = ai_countries
                        
                        # 第一次快照
                        snapshot = self.gamemory_reader.get_current_game_info_v2(
                            name_mapping=self.name_mapping,
                            kill_monitor=self.kill_monitor
                        )
                        self._update_summary(snapshot)
                        
                        state = "IN_GAME"
                    time.sleep(1)
                    continue

                # -------------------------
                # 3️⃣ 游戏中状态
                # -------------------------
                if state == "IN_GAME":
                    # 检测是否退出游戏
                    if not proc_exist('gamemd.exe'):
                        logging.info("[Pymem] 游戏已退出")
                        self._cleanup_kill_monitor()
                        state = "NOT_RUNNING"
                        continue
                    val1, val2 = self.gamemory_reader.get_startgame_status()
                    print('HAHAHAHAcd :', val1, val2)
                    # 可选：检测是否返回菜单
                    if val1 == 1 and val2 == 0: # 游戏中
                        snapshot = self.gamemory_reader.get_current_game_info_v2(
                            name_mapping=self.name_mapping,
                            kill_monitor=self.kill_monitor
                        )
                        self._update_summary(snapshot)
                    elif val1 == 1 and val2 == 264: # 结算界面 
                        if ingame_base_iniinfo is None:
                            continue
                        # 最后一次轮询击杀事件，确保不遗漏
                        if self.kill_monitor is not None:
                            self.kill_monitor.poll_events()
                        
                        # 填充结算信息
                        self.game_summary['victory_label'] = self.gamemory_reader.get_victory_label()
                        self.game_summary['gameover_player_info'] = self.gamemory_reader.get_gameover_player_info()
                        self.game_summary['end_game_time'] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        
                        # 保存汇总数据
                        self.dat_reader.write_dat(self.game_summary, "game_info.dat")
                        self.dat_reader.write_json(self.game_summary, "game_info.json")

                        # 清理击杀监控器
                        self._cleanup_kill_monitor()
                        self.game_summary = None
                        ingame_base_iniinfo = None
                        logging.info("[Pymem] 已返回菜单")
                        state = "RUNNING"
                    elif val1 == 1 and val2 != 0: # 其他菜单界面
                        logging.info("[Pymem] 处于其他菜单界面")
                    elif val1 is None or val2 is None:
                        logging.info("[Pymem] 游戏状态未知, 请检查游戏是否正常运行")
                    else: # 可能都是None
                        logging.info("[Pymem] 游戏状态未知")
                    time.sleep(1)

            except Exception as e:
                print(e)
                time.sleep(1)
           


class MyThread(QThread):
    signal = pyqtSignal()

    def __init__(self):
        super().__init__()

    def is_bigger(self, v1, v2):
        # v1是否比v2版本号大
        v1list = v1.split('.')
        v2list = v2.split('.')
        for i in range(len(v1list)):
            try:
                if int(v1list[i]) > int(v2list[i]):
                    return True
            except:
                return False
        return False

    def run(self):
        urls = ['https://gitee.com/ccworld/world-war/releases/download/test/version.txt',
                'https://gitee.com/ccworld/world-war-official/releases/download/release/version.txt',
                'https://gitee.com/ccworld/world-war/releases/download/launcher/launcher_version_new.txt',
                'https://gitee.com/ccworld/world-war/releases/download/launcher/bad_id.txt',
                'https://gitee.com/ccworld/world-war/releases/download/launcher/info.json']
        temp_path = '.temp'
        if not os.path.exists(temp_path):
            os.mkdir(temp_path)
        release_path = os.path.join(temp_path, 'release')
        os.path.exists(release_path) or os.mkdir(release_path)
        test_path = os.path.join(temp_path, 'test')
        os.path.exists(test_path) or os.mkdir(test_path)

        num = 0
        # 下载内测版本更新信息
        try:
            get_url(urls[0], test_path)
            # 读取版本信息
            data = window.read_file('.temp/test/version.txt', single=True)
            # with open('.temp/test/version.txt', 'r') as f:
            #     data = f.readline()
            version = data.strip('\n')
            logging.info(f'获取最新测试版本{version}')
        except Exception as e:
            num += 1
            window.connect_network = False
            logging.critical(repr(e))
            logging.error('网络无法连接，最新测试版本获取失败')

        # 下载正式版本更新信息
        try:
            get_url(urls[1], release_path)
            # 读取版本信息
            data = window.read_file('.temp/release/version.txt', single=True)
            # with open('.temp/release/version.txt', 'r') as f:
            #     data = f.readline()
            version = data.strip('\n')
            logging.info(f'获取最新正式版本{version}')
            window.connect_network = True
        except Exception as e:
            num += 1
            window.connect_network = False
            logging.critical(repr(e))
            logging.error('网络无法连接，最新正式版本获取失败')

        # 下载启动器更新版本信息
        try:
            get_url(urls[2], temp_path)
            logging.info(f'获取启动器版本信息')
            new_version = window.read_file('.temp/launcher_version_new.txt', single=True)
            new_version = new_version.strip('\n')
            window.connect_network = True
        except Exception as e:
            num += 1
            logging.critical(repr(e))
            new_version = '1.7'
            window.connect_network = False
            logging.error('网络无法连接，获取启动器版本信息失败....')
        
        # 下载坏名单信息
        try:
            get_url(urls[3], temp_path)
            logging.info(f'获取启动器版本信息')
            bad_ids = window.read_file('.temp/bad_id.txt', single=False)
            bad_ids = [b.strip('\n') for b in bad_ids]
            window.bad_ids = bad_ids
        except Exception as e:
            num += 1
            window.bad_ids = []
            logging.critical(repr(e))
            window.connect_network = False
            logging.error('网络无法连接，获取名单信息失败....')
        
        # 下载网址信息
        try:
            get_url(urls[4], temp_path)
            logging.info(f'获取额外信息')
            with open('.temp/info.json', 'r') as f:
                extra_info = json.load(f)
            print(extra_info)
            window.extra_info = extra_info
        except Exception as e:
            num += 1
            window.extra_info = {}
            logging.critical(repr(e))
            window.connect_network = False
            logging.error('网络无法连接，获取额外信息失败....')

        if os.path.exists('.temp/launcher_version.txt'):
            old_version = window.read_file('.temp/launcher_version.txt', single=True)
            old_version = old_version.strip('\n')
        else:
            old_version = '1.7'

        if num >= 1:
            self.signal.emit()
        try:
            window.update_over = True
        except:
            pass
