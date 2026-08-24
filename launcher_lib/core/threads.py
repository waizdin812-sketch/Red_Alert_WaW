import os
import time
import json
import logging
import datetime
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
    subrun,
    parse_ini_to_dict,
    DatReader,
    get_unit_name_mapping
)
from launcher_lib.core.supabase_client import download_all_battle_records_slim
from launcher_lib.core.logger import log_info, log_error, log_warning
from launcher_lib.utils.jizhiduqu3 import (
    GameMemoryReader
)
from launcher_lib.utils.track_kill_value_hook3 import (
    KillValueMonitor, DeathHook, get_process_id, PROCESS_ALL_ACCESS
)
from launcher_lib.utils.direct_kill_hook import DirectKillHook
from launcher_lib.utils.score_breakdown_monitor import ScoreLedgerHook
import ctypes
import threading

# 保护 window.connect_network 并发写入的全局锁
_connect_network_lock = threading.Lock()

def set_context_threads(window_obj=None, scale_factor=None):
    """Set module-level context objects used by helper functions."""
    global window, SCALE_FACTOR
    if window_obj is not None:
        window = window_obj
    if scale_factor is not None:
        SCALE_FACTOR = scale_factor

class InitThread(QThread):
    def __init__(self):
        super().__init__()

    def run(self):
        log_info('[threads.py] InitThread.run: 初始化线程开始运行', force=True)
        window = helpers.window
        if not window:
            log_error('[threads.py] InitThread.run: window 对象为空，线程退出')
            return
        print('[thread.py]哈哈哈哈哈哈啊哈')
        # 获取内测名单，顺便检测是否联网
        with _connect_network_lock:
            window.connect_network = True
        url = window.paths.url_test_list
        log_info('[threads.py] InitThread.run: 开始获取内测名单并检测网络')
        try:
            get_url(url, window.temp_path)
            test_list = window.read_file(os.path.join(window.paths.temp_dir, window.paths.test_list_filename))
            window.test_list = [t.strip('\n') for t in test_list]
            os.remove(os.path.join(window.paths.temp_dir, window.paths.test_list_filename))
            log_info('[threads.py] InitThread.run: 网络连接成功，内测名单获取完成')
            logging.info(f'测试网络')
        except Exception as e:
            window.test_list = []
            with _connect_network_lock:
                window.connect_network = False
            log_error('[threads.py] InitThread.run: 网络无法连接，内测名单获取失败')
            logging.critical(repr(e))
            logging.error('无法连接服务器，网络不佳....')

        # 下载内测文件
        if not window.test_list:
            if os.path.exists(window.inner_path):
                window.is_inner = True
                window._pending_inner_authenticated = True
            else:
                window.is_inner = False
            logging.error('获取内测成员名单')
        else:
            # 更新窗口是懒加载的，线程只缓存名单，不能直接操作 Qt 窗口。
            window._pending_test_list = window.test_list
            logging.info('检测内测成员信息' + str(window.is_inner))

        try:
            log_info('[threads.py] InitThread.run: 开始初始化配置文件和游戏文件')
            logging.info('初始化配置文件')
            window.remove_extra_setting_files()

            logging.info('初始化游戏文件')
            window.init_game_file()
            log_info('[threads.py] InitThread.run: 配置文件和游戏文件初始化完成')
        except Exception as e:
            log_error('[threads.py] InitThread.run: 初始化配置文件或游戏文件出错')
            logging.error('初始化配置文件或初始化游戏文件出错')
            logging.error(e)

        # ---- 检测 gamemd.exe 是否为跳过菜单版本，同步到 np2_jump 配置 ----
        try:
            from launcher_lib.core.gamemd_patch import is_jump_version
            game_root = getattr(window, 'realpath', None) or os.getcwd()
            exe_path = os.path.join(game_root, window.paths.gamemd_exe)
            is_jump = is_jump_version(exe_path)
            window.user_config.set('np2_jump', is_jump)
            window.user_config.save_if_dirty()
            log_info(
                f'[threads.py] InitThread.run: gamemd.exe 跳过菜单补丁状态 np2_jump={is_jump}',
                force=True,
            )
        except Exception as e:
            log_error(f'[threads.py] InitThread.run: 检测 gamemd.exe 补丁状态失败 - {e}')

        try:
            window.upload_except_files()
        except Exception as e:
            logging.error('联机数据获取失败')
            logging.error(e)

        window.email_time_path = window.paths.email_time_lst  # 保留兼容引用
        email_time_str = window.user_config.get('email_time', '')
        if email_time_str:
            try:
                window.email_time = [int(et) for et in email_time_str.split(':')]
            except Exception as e:
                logging.error('email_time parse error from user_config')
                window.email_time = [2023, 1, 1]
        else:
            current_date = datetime.date.today()
            window.email_time = [current_date.year, current_date.month, current_date.day]
            email_str = f"{current_date.year}:{current_date.month}:{current_date.day}"
            window.user_config.set('email_time', email_str)
            window.user_config.save_if_dirty()
            with open(window.email_time_path, 'w') as f:
                f.write(email_str)

        window.mail_host = window.paths.mail_host
        window.mail_user = window.paths.mail_user
        window.mail_pass = window.paths.mail_pass
        window.email_sender = window.paths.email_sender
        window.email_receiver = list(window.paths.email_receiver)
        try:
            window.sand_email()
        except Exception as e:
            logging.error('sand text failed')
            logging.error(e)

        # ---- 拉取所有用户的简略战绩，供 WAW 总体数据窗口使用 ----
        try:
            log_info('[threads.py] InitThread.run: 开始拉取全局简略战绩')
            all_slim = download_all_battle_records_slim(limit=2000)
            window.global_battle_data = all_slim
            log_info(f'[threads.py] InitThread.run: 已缓存 {len(window.global_battle_data)} 条战绩数据到 window.global_battle_data', force=True)
        except Exception as e:
            log_error(f'[threads.py] InitThread.run: 拉取全局战绩失败 - {e}')

        # ---- 补传断网期间积累的本地进度数据 ----
        if window.connect_network:
            try:
                from launcher_lib.core.supabase_client import retry_pending_uploads
                n = retry_pending_uploads(window.user_config)
                if n > 0:
                    log_info(f'[threads.py] InitThread.run: 已补传 {n} 个用户码的本地进度数据', force=True)
                # 补传缓存的简略战绩
                from launcher_lib.core.supabase_client import retry_pending_slim_records
                m = retry_pending_slim_records()
                if m > 0:
                    log_info(f'[threads.py] InitThread.run: 已补传 {m} 条缓存的简略战绩', force=True)
            except Exception as e:
                log_error(f'[threads.py] InitThread.run: 补传本地进度数据失败 - {e}')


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
                    else:
                        ipconfig = ipconfig.split('\n')
                        ip_set_succ = False
                        for line in ipconfig:
                            if window.current_virture_ip in line:
                                ip_set_succ = True
                                break
                if ip_set_succ is False:
                    logging.info('检测到服务器断开连接，正在尝试重新连接...')
                    # 断网瞬间先清空 n2n_ip，让大厅感知到断网
                    window.n2n_ip = None
                    log_warning('[threads.py] OnlineDetectThread: 断网，已清空 n2n_ip')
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
                    # 重连前清空 server_error.txt，防止旧日志干扰 IP 解析
                    try:
                        import os as _os
                        _server_error_path = _os.path.join(window.realpath, 'server_error.txt')
                        with open(_server_error_path, 'w', encoding='utf-8') as _f:
                            pass
                    except Exception as _e:
                        log_warning(f'[threads.py] OnlineDetectThread: 清空 server_error.txt 失败 - {_e}')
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
                        # 重连成功后重新从日志解析完整虚拟IP
                        try:
                            import re as _re, os as _os
                            _server_error_path = _os.path.join(window.realpath, 'server_error.txt')
                            _ip_prefix = virture_ip_mapping[text]
                            _n2n_ip_found = None
                            with open(_server_error_path, 'r', encoding='utf-8', errors='ignore') as _f:
                                for _line in _f:
                                    _m = _re.search(r'\[ip=(\d+\.\d+\.\d+\.\d+)\]', _line)
                                    if _m:
                                        _candidate = _m.group(1)
                                        if _candidate.startswith(_ip_prefix + '.'):
                                            _n2n_ip_found = _candidate
                                            break
                            if _n2n_ip_found:
                                window.n2n_ip = _n2n_ip_found
                                log_info(f'[threads.py] OnlineDetectThread: 重连成功，n2n_ip={_n2n_ip_found}', force=True)
                            else:
                                window.n2n_ip = None
                                log_warning(f'[threads.py] OnlineDetectThread: 重连后未能解析到完整虚拟IP（前缀={_ip_prefix}）')
                        except Exception as _e:
                            window.n2n_ip = None
                            log_error(f'[threads.py] OnlineDetectThread: 重连后解析虚拟IP失败 - {_e}')
        except Exception as e:
            logging.critical(repr(e))
            self.signal.emit('OnlineDetectThread Class Error: ' + str(e) + '\n请重新启动启动器，待问题解决后再尝试联机，或使用小鸭子联机')


class OnlineThread(QThread):
    signal = pyqtSignal(str)
    signal2 = pyqtSignal(str)

    def __init__(self):
        super().__init__()

    def run(self):
        log_info('[threads.py] OnlineThread.run: 联机线程开始运行', force=True)
        window = helpers.window
        if not window:
            log_error('[threads.py] OnlineThread.run: window 对象为空，线程退出')
            return
        try:
            error_type = "START"
            window.ui.label_2.setStyleSheet(OnlineThread_style['label_status_style_red'])
            window.ui.pushButton_8.setDisabled(True)
            window.ui.pushButton_8.setText(_translate("MainWindow", "正在连接..."))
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
            log_info('[threads.py] OnlineThread.run: 开启广播...')
            logging.info('开启广播...')
            subrun('netsh advfirewall set allprofiles state off', shell=True)
            log_info('[threads.py] OnlineThread.run: 关闭防火墙...')
            logging.info('关闭防火墙...')
            # process = run_exe_async(code) # 非阻塞运行
            error_type = '连接服务器'
            # 连接前清空 server_error.txt，防止旧日志干扰后续虚拟IP解析
            try:
                AppDirectory = window.realpath
                server_error_path = os.path.join(AppDirectory, 'server_error.txt')
                with open(server_error_path, 'w', encoding='utf-8') as _f:
                    pass
                log_info('[threads.py] OnlineThread.run: 已清空 server_error.txt')
            except Exception as _e:
                log_warning(f'[threads.py] OnlineThread.run: 清空 server_error.txt 失败 - {_e}')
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
                log_info(f'[threads.py] OnlineThread.run: 联机连接成功 - {text}', force=True)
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
                # 从 server_error.txt 日志中解析 edge 分配的完整虚拟IP
                # 日志格式：Open device [name=...][ip=10.128.22.65][ifName=...][MTU=...][mac=...]
                try:
                    import re as _re
                    _server_error_path = os.path.join(window.realpath, 'server_error.txt')
                    _ip_prefix = virture_ip_mapping[text]
                    _n2n_ip_found = None
                    with open(_server_error_path, 'r', encoding='utf-8', errors='ignore') as _f:
                        for _line in _f:
                            _m = _re.search(r'\[ip=(\d+\.\d+\.\d+\.\d+)\]', _line)
                            if _m:
                                _candidate = _m.group(1)
                                if _candidate.startswith(_ip_prefix + '.'):
                                    _n2n_ip_found = _candidate
                                    break
                    if _n2n_ip_found:
                        window.n2n_ip = _n2n_ip_found
                        log_info(f'[threads.py] OnlineThread.run: 从日志解析到完整虚拟IP={_n2n_ip_found}', force=True)
                    else:
                        window.n2n_ip = None
                        log_warning(f'[threads.py] OnlineThread.run: 未能从 server_error.txt 解析到完整虚拟IP（前缀={_ip_prefix}）')
                except Exception as _e:
                    window.n2n_ip = None
                    log_error(f'[threads.py] OnlineThread.run: 解析虚拟IP失败 - {_e}')
                window.detect_online_thread.start()
                # 启动 ping 扫描线程，显示在线玩家列表
                try:
                    ip_prefix = virture_ip_mapping[text]
                    window._start_ping_scan(ip_prefix, interval=10)
                except Exception as _e:
                    log_error(f'[threads.py] OnlineThread.run: 启动 ping 扫描失败 - {_e}')
            else:
                log_error('[threads.py] OnlineThread.run: 联机连接失败，建议重启或检查网络')
                logging.error('未连接成功，建议重启启动器，或检查网络设置，重启电脑')
                window.ui.pushButton_8.setText(_translate("MainWindow", "连接"))
                window.ui.comboBox_2.setDisabled(False)
                window.ui.comboBox_2.setStyleSheet(OnlineThread_style['combo_box_style_3'])
                window.ui.label_2.setStyleSheet(OnlineThread_style['label_status_style_black'])
                self.signal2.emit('OnlineThread Class E机')
        except Exception as e:
            logging.critical(repr(e))
            try:
                window.ui.pushButton_8.setText(_translate("MainWindow", "连接"))
                window.ui.pushButton_8.setDisabled(False)
                window.ui.comboBox_2.setDisabled(False)
            except Exception:
                pass
            self.signal.emit('OnlineThread Class Error: ' + str(e) + ' ' + error_type + '\n遇到问题，无法连接，请尝试以下操作：\n1. 通过群文件导航页，将启动器更新至最新版\n2. 尝试其他WAW官方服务器分区，个别用户仅能链接一部分服务器\n3. 若仍然无法解决，请通过群文件中的导航页，阅读相关说明再尝试')


class GameDetectThread(QThread):
    def __init__(self, rulesmd_value, csf_value, session_ini_path=None):
        super().__init__()
        self.running = True
        self.rulesmd_value = rulesmd_value  # 原始务rulesmd数据，用于名称映射
        self.csf_value = csf_value
        # The launcher supplies the exact INI used for this session (for
        # single-player this is spawn.ini).  RA2MD.INI may contain stale menu
        # values and must not override it.
        self.session_ini_path = session_ini_path
        self.name_mapping = None  # 延迟到 run() 开始时构建，避免阻塞主线程启动        log_info('[threads.py] GameDetectThread.__init__: 游戏检测线程初始化')
        self.dat_reader = DatReader(key=window.paths.dat_reader_key if window else b'wawisverygood',
                                     secret=window.paths.dat_reader_secret if window else 'wawisverygoodcc')
        self.gamemory_reader = None  # 延迟到 run() 子线程中初始化，避免 _kill_zombie_process 阻塞主线程
        self._gamemd_exe_name = window.paths.gamemd_exe if window else 'gamemd.exe'
        # The legacy monitors remain in track_kill_value_hook3.py, but the
        # launcher timeline now consumes the direct destruction stream.
        self.kill_monitor = None
        self.death_hook = None
        self.direct_kill_hook = None
        self.process_handle = None  # 进程句柄
        self.score_ledger = None  # 分数拆分监控（击杀/采矿/其他）
        self._score_breakdown = {}  # player_key(hex house) -> {'kill': int, 'mining': int, 'other': int}
        # 汇总数据结构
        self.game_summary = None
        self.check_per_time = 0.5
        # 一次性模式（one-shot）：启用后线程完成一轮游戏检测即自动退出
        self._one_shot = False           # 是否启用一次性模式
        self._has_completed_game = False  # 是否已进入过游戏（用于判断"已完成一轮"）
        self._not_running_ticks = 0      # NOT_RUNNING 状态下的连续计时（用于超时保护）

    def stop(self):
        self.running = False
        self._cleanup_kill_monitor()
        self.wait()

    def enable_one_shot(self):
        """启用一次性模式：线程在完成一轮游戏检测后自动退出。
        
        调用此方法后，线程会在以下两种情况下自动停止：
        1. 检测到游戏进程启动 → 进入对局 → 游戏进程退出 → 自动停止
        2. 120 秒内未检测到游戏进程 → 超时自动停止
        """
        self._one_shot = True
        self._has_completed_game = False
        self._not_running_ticks = 0
        self.running = True
        log_info('[threads.py] GameDetectThread.enable_one_shot: 一次性模式已启用', force=True)

    def _finish_one_shot(self, reason):
        """结束一次性检测，避免结算后的窗口过渡态被识别为新一局。"""
        if not self._one_shot:
            return False
        self._cleanup_kill_monitor()
        self.running = False
        log_info(
            f'[threads.py] GameDetectThread: 一次性模式 — {reason}，线程自动退出',
            force=True,
        )
        return True

    def _legacy_init_kill_monitor(self):
        """初始化击杀价値监控器（安装Hook）"""
        log_info('[threads.py] GameDetectThread._init_kill_monitor: 开始初始化击杀价値监控器')
        try:            
            exe_name = window.paths.gamemd_exe if window else 'gamemd.exe'
            pid = get_process_id(exe_name)
            if pid is None:
                logging.error(f"[KillMonitor] 找不到 {exe_name} 进程")
                return False
            kernel32 = ctypes.windll.kernel32
            self.process_handle = kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
            if self.process_handle == 0:
                logging.error("[KillMonitor] 无法打开进程句柄")
                return False
            self.kill_monitor = KillValueMonitor(self.process_handle)
            if not self.kill_monitor.install(verbose=False):
                logging.error("[KillMonitor] Hook 安装失败")
                self._legacy_cleanup_kill_monitor()
                return False
            self.death_hook = DeathHook(self.process_handle)
            if not self.death_hook.install(verbose=False):
                logging.warning('[KillMonitor] DeathHook 安装失败，受害者地址将仅使用经验 Hook/内存回退')
                log_warning('[threads.py] GameDetectThread: DeathHook 安装失败，时间线无法精确解析被击杀单位', force=True)
                self.death_hook = None
            else:
                logging.info('[KillMonitor] DeathHook 安装成功，已启用精确受害者记录')
                log_info('[threads.py] GameDetectThread: DeathHook 安装成功，已启用精确受害者记录', force=True)
            logging.info("[KillMonitor] Hook 安装成功，击杀价値监控已启动")
            log_info('[threads.py] GameDetectThread._init_kill_monitor: Hook 安装成功')
            return True
        except Exception as e:
            logging.error(f"[KillMonitor] 初始化失败: {e}")
            self._legacy_cleanup_kill_monitor()
            return False

    def _legacy_cleanup_kill_monitor(self):
        """清理击杀价值监控器（卸载Hook、关闭句柄）"""
        try:
            if self.kill_monitor is not None:
                self.kill_monitor.uninstall(verbose=False)
                self.kill_monitor = None
                logging.info("[KillMonitor] Hook 已卸载")
            if self.death_hook is not None:
                self.death_hook.uninstall(verbose=False)
                self.death_hook = None
            if self.process_handle is not None:
                kernel32 = ctypes.windll.kernel32
                kernel32.CloseHandle(self.process_handle)
                self.process_handle = None
        except Exception as e:
            logging.error(f"[KillMonitor] 清理失败: {e}")
            self.kill_monitor = None
            self.process_handle = None

    # New direct-stream lifecycle.  The legacy definitions above are kept for
    # compatibility with older callers, but this later definition is the one
    # used by GameDetectThread.
    def _init_kill_monitor(self):
        log_info('[threads.py] initializing DirectKillHook')
        try:
            exe_name = window.paths.gamemd_exe if window else 'gamemd.exe'
            pid = get_process_id(exe_name)
            if pid is None:
                logging.error(f'[DirectKillHook] process not found: {exe_name}')
                return False
            self.process_handle = ctypes.windll.kernel32.OpenProcess(
                PROCESS_ALL_ACCESS, False, pid
            )
            if not self.process_handle:
                logging.error('[DirectKillHook] OpenProcess failed')
                return False
            self.direct_kill_hook = DirectKillHook(self.process_handle)
            self.direct_kill_hook.install()
            log_info('[threads.py] DirectKillHook installed', force=True)
            self._init_score_ledger()
            return True
        except Exception as exc:
            logging.error(f'[DirectKillHook] install failed: {exc}')
            self._cleanup_kill_monitor()
            return False

    def _cleanup_kill_monitor(self):
        try:
            self._cleanup_score_ledger()
            if self.direct_kill_hook is not None:
                self.direct_kill_hook.uninstall()
                self.direct_kill_hook = None
            if self.kill_monitor is not None:
                self.kill_monitor.uninstall(verbose=False)
                self.kill_monitor = None
            if self.death_hook is not None:
                self.death_hook.uninstall(verbose=False)
                self.death_hook = None
            if self.process_handle is not None:
                ctypes.windll.kernel32.CloseHandle(self.process_handle)
                self.process_handle = None
        except Exception as exc:
            logging.error(f'[DirectKillHook] cleanup failed: {exc}')
            self.direct_kill_hook = None
            self.kill_monitor = None
            self.death_hook = None
            self.score_ledger = None
            self.process_handle = None

    def _init_score_ledger(self):
        """安装 ScoreLedgerHook 以拆分击杀/采矿/其他分数。

        复用 _init_kill_monitor 已打开的进程句柄，模块基址取自
        gamemory_reader.pm.base_address。失败时仅告警，不阻断主流程。
        """
        if self.score_ledger is not None:
            return True
        try:
            if not self.process_handle:
                return False
            base = None
            if self.gamemory_reader is not None and getattr(self.gamemory_reader, 'pm', None):
                base = getattr(self.gamemory_reader.pm, 'base_address', None)
            if not base:
                return False
            self.score_ledger = ScoreLedgerHook(self.process_handle, int(base))
            self.score_ledger.install()
            self._score_breakdown = {}
            log_info('[threads.py] ScoreLedgerHook installed', force=True)
            return True
        except Exception as exc:
            logging.warning(f'[ScoreLedger] install failed: {exc}')
            self.score_ledger = None
            return False

    def _cleanup_score_ledger(self):
        """卸载分数拆分 Hook（需在关闭进程句柄前调用）。"""
        try:
            if self.score_ledger is not None:
                self.score_ledger.uninstall()
                self.score_ledger = None
        except Exception as exc:
            logging.warning(f'[ScoreLedger] cleanup failed: {exc}')
            self.score_ledger = None
        self._score_breakdown = {}

    @staticmethod
    def _append_score_trend(trend, current_time, value):
        """只记录变化点，与 money/score_trend 风格一致。"""
        if not trend or trend[-1][1] != value:
            trend.append([current_time, value])

    def _poll_score_breakdown(self, snapshot):
        """轮询分数 Hook 事件，把击杀/采矿/其他分数写入 game_summary。

        每个玩家的总分数直接复用快照中的 current_score（引擎 PointTotal），
        other = 总分数 - 击杀 - 采矿，用于对齐未被 Hook 覆盖的分数来源。
        结果同时写入顶层（玩家自己）与 player_records（含所有 AI）。
        """
        if self.score_ledger is None or self.game_summary is None or snapshot is None:
            return
        try:
            current_time = snapshot.get('current_time')
            player_snapshots = snapshot.get('player_records') or {}
            if not player_snapshots:
                return
            for category, house, old, new in self.score_ledger.poll():
                key = hex(house)
                if key not in player_snapshots:
                    continue
                delta = ctypes.c_int32((new - old) & 0xFFFFFFFF).value
                if category == 1:
                    bucket = 'kill'
                elif category == 2:
                    bucket = 'mining'
                else:
                    bucket = 'other'
                acc = self._score_breakdown.setdefault(
                    key, {'kill': 0, 'mining': 0, 'other': 0}
                )
                acc[bucket] += delta
            player_records = self.game_summary.setdefault('player_records', {})
            for key, psnap in player_snapshots.items():
                rec = player_records.get(key)
                if rec is None:
                    continue
                total = psnap.get('current_score')
                if total is None:
                    continue
                acc = self._score_breakdown.get(key, {'kill': 0, 'mining': 0, 'other': 0})
                kill = acc['kill']
                mining = acc['mining']
                other = total - kill - mining
                breakdown = rec.setdefault(
                    'score_breakdown',
                    {'kill': [], 'mining': [], 'other': [], 'total': []},
                )
                self._append_score_trend(breakdown['kill'], current_time, kill)
                self._append_score_trend(breakdown['mining'], current_time, mining)
                self._append_score_trend(breakdown['other'], current_time, other)
                self._append_score_trend(breakdown['total'], current_time, total)
                if psnap.get('is_current_player_controlled'):
                    top = self.game_summary.setdefault(
                        'score_breakdown',
                        {'kill': [], 'mining': [], 'other': [], 'total': []},
                    )
                    self._append_score_trend(top['kill'], current_time, kill)
                    self._append_score_trend(top['mining'], current_time, mining)
                    self._append_score_trend(top['other'], current_time, other)
                    self._append_score_trend(top['total'], current_time, total)
        except Exception as exc:
            logging.warning(f'[ScoreLedger] poll failed: {exc}')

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
            'score_trend': [],        # [[时间, 当前评分], ...]
            'score_breakdown': {'kill': [], 'mining': [], 'other': [], 'total': []},  # 玩家自己分数拆分趋势
            'kill_events': [],        # 精确击杀事件（新记录格式）
            'vehicle': {},
            'infantry': {},
            'aircraft': {},
            'building': {},
            # Per-player full-history records; top-level fields remain the
            # current player's record for backward compatibility.
            'player_records': {},
        }

    def _update_summary(self, snapshot, target_summary=None):
        """将一次快照数据合并到汇总数据中
        
        只保留关键值变化的时间点（相邻值相同则不记录）。
        当检测到地址复用（旧单位死亡后新单位占用同一地址）时，
        会将旧数据归档到带序号后缀的key中，当前地址重新开始记录。
        同时通过对比前后快照，检测单位是否死亡并标记 is_dead 字段。
        
        参数:
            snapshot: get_current_game_info_v2 返回的快照字典
        """
        summary = target_summary if target_summary is not None else self.game_summary
        if snapshot is None or summary is None:
            return
        
        current_time = snapshot['current_time']
        
        # 更新 start_time（取最小值）
        if summary['start_time'] is None:
            log_info('[threads.py] 检测到游戏开始时间为 {}'.format(current_time), force=True)
            summary['start_time'] = current_time
        
        # 更新 end_time（取最大值）
        summary['end_time'] = current_time
        
        # 更新金钱趋势（只记录变化点）
        money = snapshot['current_money']
        money_trend = summary['money_trend']
        if not money_trend:
            money_trend.append([current_time, money])
        elif money_trend[-1][1] != money:
            money_trend.append([current_time, money])

        new_kill_events = snapshot.get('kill_events', [])
        if new_kill_events:
            summary.setdefault('kill_events', []).extend(new_kill_events)
        
        # 更新各类型单位的趋势数据
        type_mapping = {
            'vehicle': 'current_vehicle',
            'infantry': 'current_infantry',
            'aircraft': 'current_aircraft',
            'building': 'current_building',
        }
        
        for summary_key, snapshot_key in type_mapping.items():
            current_units = snapshot.get(snapshot_key, {})
            summary_units = summary[summary_key]
            
            # ── 收集当前快照中本类型所有存活的地址 ──
            current_alive_addrs = set(current_units.keys())
            
            # ── 检测死亡：之前存在但当前快照中消失的单位标记为 is_dead ──
            for unit_id, unit_data in summary_units.items():
                for addr_key, trends in unit_data['all_keys'].items():
                    # 跳过已归档的（带#后缀的）和已标记死亡的
                    if '#' in addr_key or trends.get('is_dead', False):
                        continue
                    if addr_key not in current_alive_addrs:
                        trends['is_dead'] = True
                        # 在血量趋势末尾追加死亡时间点 [t, 0]
                        h_trend = trends.get('health_trend', [])
                        if h_trend and h_trend[-1][1] != 0:
                            h_trend.append([current_time, 0])
            
            for addr_key, unit_info in current_units.items():
                unit_id = unit_info['ID']
                cn_name = unit_info['name']
                health = unit_info.get('current_health', 0)
                full_health = unit_info.get('full_health', 0)
                kill_value = unit_info.get('kill_value', 0)
                
                # 确保该单位ID在汇总中存在
                if unit_id not in summary_units:
                    summary_units[unit_id] = {
                        'name': cn_name,
                        'all_keys': {}
                    }
                
                # ── 地址复用检测（同类型同ID） ──
                if addr_key in summary_units[unit_id]['all_keys']:
                    old_trends = summary_units[unit_id]['all_keys'][addr_key]
                    old_h_trend = old_trends['health_trend']
                    if old_h_trend:
                        last_health = old_h_trend[-1][1]
                        # 判定条件：上次血量低于满血50%，当前血量恢复到满血
                        # 说明旧单位已死亡，新单位复用了同一地址
                        if full_health > 0 and last_health < full_health * 0.5 and health == full_health:
                            old_trends['is_dead'] = True
                            # 在血量趋势末尾追加死亡时间点 [t, 0]
                            if old_h_trend and old_h_trend[-1][1] != 0:
                                old_h_trend.append([current_time, 0])
                            suffix = 1
                            while f"{addr_key}#{suffix}" in summary_units[unit_id]['all_keys']:
                                suffix += 1
                            archive_key = f"{addr_key}#{suffix}"
                            summary_units[unit_id]['all_keys'][archive_key] = old_trends
                            del summary_units[unit_id]['all_keys'][addr_key]
                
                # ── 地址复用检测（不同单位ID复用同一地址） ──
                for other_unit_id, other_unit_data in list(summary_units.items()):
                    if other_unit_id == unit_id:
                        continue
                    if addr_key in other_unit_data['all_keys']:
                        old_trends = other_unit_data['all_keys'][addr_key]
                        old_trends['is_dead'] = True
                        # 在血量趋势末尾追加死亡时间点 [t, 0]
                        old_h_trend = old_trends.get('health_trend', [])
                        if old_h_trend and old_h_trend[-1][1] != 0:
                            old_h_trend.append([current_time, 0])
                        suffix = 1
                        while f"{addr_key}#{suffix}" in other_unit_data['all_keys']:
                            suffix += 1
                        archive_key = f"{addr_key}#{suffix}"
                        other_unit_data['all_keys'][archive_key] = old_trends
                        del other_unit_data['all_keys'][addr_key]
                
                # 确保该具体单位（按地址区分）在汇总中存在
                if addr_key not in summary_units[unit_id]['all_keys']:
                    summary_units[unit_id]['all_keys'][addr_key] = {
                        'health_trend': [],
                        'kill_trend': [],
                        'star_trend': [],
                        'is_dead': False,
                    }
                
                unit_trends = summary_units[unit_id]['all_keys'][addr_key]
                
                # 更新血量趋势（只记录变化点）
                h_trend = unit_trends['health_trend']
                if not h_trend:
                    h_trend.append([current_time, health])
                elif h_trend[-1][1] != health:
                    h_trend.append([current_time, health])
                
                # 更新星级趋势（只记录变化点）
                star = unit_info.get('star', 0)
                s_trend = unit_trends.get('star_trend', [])
                if not s_trend:
                    unit_trends['star_trend'] = s_trend
                    s_trend.append([current_time, star])
                elif s_trend[-1][1] != star:
                    s_trend.append([current_time, star])

                # 更新击杀价值趋势（只记录变化点，仅步兵和坦克有）
                if 'kill_value' in unit_info:
                    k_trend = unit_trends['kill_trend']
                    if not k_trend:
                        k_trend.append([current_time, kill_value])
                    elif k_trend[-1][1] != kill_value:
                        k_trend.append([current_time, kill_value])

        # HouseClass exposes a live score at +0x54E8. Fall back to confirmed
        # cumulative kill value only when that memory read is unavailable.
        tracked_score = snapshot.get('current_score')
        if tracked_score is None:
            tracked_score = 0
            for category in ('infantry', 'vehicle'):
                for unit_data in summary.get(category, {}).values():
                    for trends in unit_data.get('all_keys', {}).values():
                        kill_trend = trends.get('kill_trend', [])
                        if kill_trend:
                            tracked_score += kill_trend[-1][1]
        score_trend = summary.setdefault('score_trend', [])
        tracked_score = round(tracked_score)
        if not score_trend or score_trend[-1][1] != tracked_score:
            score_trend.append([current_time, tracked_score])

        # Store the same trend format for every teammate and opponent.  The
        # recursive call updates only the selected player's summary.
        if target_summary is None:
            player_records = self.game_summary.setdefault('player_records', {})
            for player_key, player_snapshot in snapshot.get('player_records', {}).items():
                player_summary = player_records.setdefault(player_key, {
                    'player_address': player_key,
                    'player_name': player_snapshot.get('player_name', ''),
                    'country': player_snapshot.get('country', ''),
                    'map_position': player_snapshot.get('map_position'),
                    'player_type': player_snapshot.get('player_type', ''),
                    'is_human': player_snapshot.get('is_human', False),
                    'is_current_player_controlled': player_snapshot.get('is_current_player_controlled', False),
                    'start_time': None,
                    'end_time': None,
                    'money_trend': [],
                    'score_trend': [],
                    'score_breakdown': {'kill': [], 'mining': [], 'other': [], 'total': []},
                    'kill_events': [],
                    'vehicle': {},
                    'infantry': {},
                    'aircraft': {},
                    'building': {},
                })
                self._update_summary({
                    'current_time': current_time,
                    'current_money': player_snapshot.get('current_money', 0),
                    'current_score': player_snapshot.get('current_score'),
                    'kill_events': player_snapshot.get('kill_events', []),
                    'current_vehicle': player_snapshot.get('vehicle', {}),
                    'current_infantry': player_snapshot.get('infantry', {}),
                    'current_aircraft': player_snapshot.get('aircraft', {}),
                    'current_building': player_snapshot.get('building', {}),
                }, target_summary=player_summary)

    def run(self):
        log_info('[threads.py] GameDetectThread.run: 游戏检测线程开始运行', force=True)
        # 在子线程中初始化 GameMemoryReader（含 _kill_zombie_process，可能阻塞，不能在主线程执行）
        if self.gamemory_reader is None:
            self.gamemory_reader = GameMemoryReader(self._gamemd_exe_name)
        # 延迟构建名称映射表（避免阻塞主线程初始化）
        if self.name_mapping is None:
            log_info('[threads.py] GameDetectThread.run: 开始构建单位名称映射表', force=True)
            self.name_mapping = get_unit_name_mapping(self.rulesmd_value, self.csf_value)
            log_info('[threads.py] GameDetectThread.run: 单位名称映射表构建完成', force=True)
        window = helpers.window
        if not window:
            log_error('[threads.py] GameDetectThread.run: window 对象为空，线程退出')
            return

        state = "NOT_RUNNING"  
        # 状态：
        # NOT_RUNNING → 没开游戏
        # RUNNING → exe已启动
        # IN_GAME → 已进入对局

        ingame_base_iniinfo = None
        pid = None
        in_game_confirm_count = 0  # 连续确认计数器（进入IN_GAME）
        IN_GAME_CONFIRM_THRESHOLD = 3  # 需要连续确认的次数（3次 × 0.5s = 1.5秒）
        pid_check_fail_count = 0  # _check_pid 连续失败计数器（退出IN_GAME/RUNNING）
        PID_CHECK_FAIL_THRESHOLD = 4  # 连续失败阈值（4次 × 0.5s = 2秒，防瞬态误判）
        post_game_cooldown = 0  # 结算后冷却计数器，防止立即重复触发进入游戏
        POST_GAME_COOLDOWN_THRESHOLD = 5  # 结算后冷却5秒，避免重复记录
        last_str = ""
        while self.running:
            try:
                # -------------------------
                # 1️⃣ 检测游戏是否启动
                # -------------------------
                if state == "NOT_RUNNING":
                    # 一次性模式：检查是否应该退出的条件
                    if self._one_shot:
                        self._not_running_ticks += 1
                        if self._has_completed_game:
                            log_info('[threads.py] GameDetectThread: 一次性模式 — 游戏已结束，线程自动退出', force=True)
                            self.running = False
                            break
                        if self._not_running_ticks > 240:  # 120 秒超时（240 次 × 0.5s）
                            log_info('[threads.py] GameDetectThread: 一次性模式超时（120 秒未检测到游戏），线程自动退出', force=True)
                            self.running = False
                            break
                    import psutil as _psutil
                    _dead_statuses = {_psutil.STATUS_ZOMBIE, _psutil.STATUS_STOPPED}
                    _target_names = {window.paths.gamemd_exe, window.paths.yuri_exe}
                    pid = None
                    for _proc in _psutil.process_iter(['pid', 'name', 'status']):
                        try:
                            if _proc.info['name'] in _target_names and _proc.info['status'] not in _dead_statuses:
                                pid = _proc.info['pid']
                                break
                        except (_psutil.NoSuchProcess, _psutil.AccessDenied):
                            continue
                    if isinstance(pid, int):
                        log_info('[threads.py] GameDetectThread.run: 检测到游戏启动', force=True)
                        logging.info("检测到游戏启动")
                        logging.info("[状态机] NOT_RUNNING → RUNNING（检测到游戏进程启动）")
                        state = "RUNNING"
                        continue

                    time.sleep(self.check_per_time)
                    continue

                # -------------------------
                # 2️⃣ 检测是否进入游戏
                # -------------------------
                if state == "RUNNING":
                    # 结算后冷却期：防止结算界面残留状态导致重复记录
                    if post_game_cooldown > 0:
                        post_game_cooldown -= 1
                        # 冷却期内也检测进程退出，加速线程回收
                        # 使用连续失败计数器，防止 _check_pid 瞬态误判
                        if not self.gamemory_reader._check_pid():
                            pid_check_fail_count += 1
                        else:
                            pid_check_fail_count = 0
                        if pid_check_fail_count >= PID_CHECK_FAIL_THRESHOLD:
                            log_info('[threads.py] GameDetectThread.run: 游戏已退出（RUNNING冷却期内检测到）', force=True)
                            logging.info("[状态机] RUNNING → NOT_RUNNING（冷却期内游戏进程连续N次检测失败）")
                            pid_check_fail_count = 0
                            state = "NOT_RUNNING"
                        else:
                            time.sleep(self.check_per_time)
                        continue
                    # 检查游戏进程是否仍存活（防止进程退出后线程卡在RUNNING状态）
                    if not self.gamemory_reader._check_pid():
                        pid_check_fail_count += 1
                    else:
                        pid_check_fail_count = 0
                    if pid_check_fail_count >= PID_CHECK_FAIL_THRESHOLD:
                        log_info('[threads.py] GameDetectThread.run: 游戏已退出（RUNNING状态下检测到）', force=True)
                        logging.info("[状态机] RUNNING → NOT_RUNNING（游戏进程连续N次检测失败）")
                        pid_check_fail_count = 0
                        state = "NOT_RUNNING"
                        continue
                    print('十六点三到了：', self.gamemory_reader.pm)
                    if not self.gamemory_reader.random_set:
                        self.gamemory_reader.set_score_no_random()
                        logging.info("[Pymem] 已设置为非随机分数")
                    # ❗使用多重验证判断是否真的在游戏中
                    # 避免菜单切换过程中短暂的 (1, 0) 状态被误判
                    really_in_game, val1, val2 = self.gamemory_reader.is_really_in_game()
                    # val1, val2 = self.gamemory_reader.get_startgame_status()
                    is_lan = self.gamemory_reader.is_lan_game(val1, val2)
                    print_str = f'状态码={val1},{val2} 游戏确认次数={in_game_confirm_count} 进入游戏={really_in_game} 联网={is_lan}'
                    if print_str != last_str:
                        logging.info(print_str)
                        last_str = print_str
                    # print(print_str)
                    if really_in_game:
                        in_game_confirm_count += 1
                    else:
                        in_game_confirm_count = 0
                    
                    if in_game_confirm_count >= IN_GAME_CONFIRM_THRESHOLD:
                        in_game_confirm_count = 0  # 重置计数器
                        log_info(f'[threads.py] GameDetectThread.run: 玩家已进入游戏（连续{IN_GAME_CONFIRM_THRESHOLD}次确认通过）', force=True)
                        logging.info(f"[Pymem] 玩家已进入游戏（连续{IN_GAME_CONFIRM_THRESHOLD}次确认通过）")
                        logging.info("[状态机] RUNNING → IN_GAME（多重验证通过）")
                        if ingame_base_iniinfo is None: # 加载玩家的当前INI配制
                            # RA2MD.INI is a persistent menu cache.  For a
                            # launcher-started single-player session, use the
                            # exact spawn.ini that was just generated.
                            ingame_base_iniinfo = parse_ini_to_dict(window.paths.ra2md_ini)
                            session_settings = {}
                            if self.session_ini_path and os.path.exists(self.session_ini_path):
                                try:
                                    session_settings = parse_ini_to_dict(self.session_ini_path).get('Settings', {})
                                except Exception as e:
                                    logging.warning(f'[threads.py] 无法读取本局 session INI: {e}')

                            current_player_country = session_settings.get('Side') or ingame_base_iniinfo['MultiPlayer']['Side']
                            current_player_country = str(current_player_country)
                            if ';' in current_player_country:
                                side_value, side_comment = current_player_country.split(';', 1)
                                # spawn.ini writes the numeric side followed
                                # by the human-readable country in a comment.
                                current_player_country = side_comment.strip() or side_value.strip()
                            else:
                                current_player_country = current_player_country.strip()
                            current_player_country = current_player_country.lower()
                            current_game_mode = session_settings.get('GameMode') or ingame_base_iniinfo['MultiPlayer']['GameMode']
                            current_map_index = ingame_base_iniinfo['Skirmish']['ScenIndex']
                            current_start_money = session_settings.get('Credits') or ingame_base_iniinfo['Skirmish']['Credits']
                            current_game_speed = session_settings.get('GameSpeed') or ingame_base_iniinfo['Skirmish']['GameSpeed']
                            current_start_unitconut = session_settings.get('UnitCount') or ingame_base_iniinfo['Skirmish']['UnitCount']
                            enemy_country_mode = ingame_base_iniinfo['Skirmish']['Slot01'][0]
                            start_game_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            source_name = self.session_ini_path or window.paths.ra2md_ini
                            logging.info(f"[Pymem] 本局配置来源: {source_name}, 国家={current_player_country}, GameMode={current_game_mode}")
                            logging.info("[Pymem] 当前国家：" + current_player_country)
                        
                        # 初始化击杀价值监控器
                        if self.direct_kill_hook is None:
                            self._init_kill_monitor()
                        
                        # 初始化汇总数据
                        self._init_game_summary()
                        self.gamemory_reader.reset_timeline_tracking()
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
                        self.game_summary['is_lan'] = is_lan  # 记录是否联机
                        
                        # 第一次快照
                        snapshot = self.gamemory_reader.get_current_game_info_v2(
                            name_mapping=self.name_mapping,
                            kill_monitor=self.kill_monitor,
                            death_hook=self.death_hook,
                            direct_kill_hook=self.direct_kill_hook,
                            rulesmd_value=self.rulesmd_value,
                        )
                        self._update_summary(snapshot)
                        
                        state = "IN_GAME"
                        self._has_completed_game = True  # 标记已进入过游戏，供 one-shot 模式使用
                    time.sleep(self.check_per_time)
                    continue

                # -------------------------
                # 3️⃣ 游戏中状态
                # -------------------------
                if state == "IN_GAME":
                    # 检测是否退出游戏（连续失败计数防瞬态误判）
                    if not self.gamemory_reader._check_pid():
                        pid_check_fail_count += 1
                    else:
                        pid_check_fail_count = 0
                    if pid_check_fail_count >= PID_CHECK_FAIL_THRESHOLD:
                        log_info('[threads.py] GameDetectThread.run: 游戏已退出（IN_GAME连续N次检测失败）', force=True)
                        logging.info("[Pymem] 游戏已退出")
                        pid_check_fail_count = 0
                        self._cleanup_kill_monitor()
                        logging.info("[状态机] IN_GAME → NOT_RUNNING（游戏进程连续检测失败）")
                        state = "NOT_RUNNING"
                        continue
                    really_in_game, val1, val2 = self.gamemory_reader.is_really_in_game()
                    if val1 is None or val2 is None:
                        log_info('[threads.py] 奇怪的异常状态val1=val2=None', force=True)
                        continue
                    is_lan = self.gamemory_reader.is_lan_game(val1, val2)
                    print_str = f'状态码={val1},{val2} 进入游戏={really_in_game} 联网={is_lan}'
                    if print_str != last_str:
                        logging.info(print_str)
                        last_str = print_str
                    # 可选：检测是否返回菜单
                    if (1 <= val1 <= 8) and val2 == 0: # 游戏中（单机val1=1，联机val1=2~8）
                        pid_check_fail_count = 0  # 游戏正常进行，重置失败计数
                        snapshot = self.gamemory_reader.get_current_game_info_v2(
                            name_mapping=self.name_mapping,
                            kill_monitor=self.kill_monitor,
                            death_hook=self.death_hook,
                            direct_kill_hook=self.direct_kill_hook,
                            rulesmd_value=self.rulesmd_value,
                        )
                        self._update_summary(snapshot)
                        self._poll_score_breakdown(snapshot)
                    elif (1 <= val1 <= 8) and val2 == 264: # 结算界面（单机/联机均适用）
                        if ingame_base_iniinfo is None:
                            continue
                        # 最后一次轮询击杀事件，确保不遗漏
                        if self.kill_monitor is not None:
                            self.kill_monitor.poll_events()
                        if self.direct_kill_hook is not None and self.gamemory_reader is not None:
                            try:
                                final_snapshot = self.gamemory_reader.get_current_game_info_v2(
                                    name_mapping=self.name_mapping,
                                    kill_monitor=None,
                                    death_hook=None,
                                    direct_kill_hook=self.direct_kill_hook,
                                    rulesmd_value=self.rulesmd_value,
                                )
                                self._update_summary(final_snapshot)
                                self._poll_score_breakdown(final_snapshot)
                            except Exception as exc:
                                logging.warning(f'[DirectKillHook] final event drain failed: {exc}')
                        
                        # 填充结算信息
                        self.game_summary['victory_label'] = self.gamemory_reader.get_victory_label()
                        self.game_summary['gameover_player_info'] = self.gamemory_reader.get_gameover_player_info()
                        self.game_summary['end_game_time'] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                        gameover_info = self.game_summary.get('gameover_player_info') or {}
                        final_frame = self.game_summary.get('end_time') or 0
                        current_player_name = ''
                        for player_summary in self.game_summary.get('player_records', {}).values():
                            player_name = player_summary.get('player_name', '')
                            player_score = (gameover_info.get(player_name) or {}).get('score')
                            if player_score is not None:
                                trend = player_summary.setdefault('score_trend', [])
                                if not trend or trend[-1][1] != player_score:
                                    trend.append([final_frame, player_score])
                            if player_summary.get('is_current_player_controlled'):
                                current_player_name = player_name
                        final_score = (gameover_info.get(current_player_name) or {}).get('score')
                        if final_score is None:
                            final_score = next((
                                stats.get('score') for stats in gameover_info.values()
                                if isinstance(stats, dict) and stats.get('score') is not None
                            ), None)
                        if final_score is not None:
                            trend = self.game_summary.setdefault('score_trend', [])
                            if not trend or trend[-1][1] != final_score:
                                trend.append([final_frame, final_score])
                        
                        # 只记录 game_mode 为 3/4/5（作战：简单/中等/困难）的对战
                        _gm = str(self.game_summary.get('game_mode', '')).strip()
                        if _gm not in ('3', '4', '5'):
                            logging.info(f'[threads.py] GameDetectThread.run: game_mode={_gm!r} 不在 3/4/5 范围内，跳过记录和上传')
                            self._cleanup_kill_monitor()
                            self.game_summary = None
                            ingame_base_iniinfo = None
                            in_game_confirm_count = 0
                            pid_check_fail_count = 0
                            post_game_cooldown = POST_GAME_COOLDOWN_THRESHOLD
                            logging.info(f"[状态机] IN_GAME → RUNNING（game_mode={_gm!r} 不在3/4/5，跳过记录）")
                            if self._finish_one_shot('本局结束且无需记录'):
                                break
                            state = "RUNNING"
                            continue

                        # 保存汇总数据
                        self.dat_reader.write_dat(self.game_summary, window.paths.game_info_dat)
                        self.dat_reader.write_json(self.game_summary, window.paths.game_info_json)
                        log_info('[threads.py] GameDetectThread.run: 游戏结算，战绩数据已保存', force=True)

                        # ---- 更新战绩统计到 user_config，并检查看板娘解锁 ----
                        try:
                            summary = self.game_summary
                            # 计算本局评分
                            this_score = 0
                            for key in (summary.get('gameover_player_info') or {}):
                                this_score = summary['gameover_player_info'][key].get('score', 0)
                                break
                            # 更新最高评分
                            window.user_config.update_battle_stats(max_score=this_score)
                            # 重新从 global_battle_data 统计总场数/胜场
                            if hasattr(window, '_sync_battle_stats'):
                                window._sync_battle_stats()
                            # 检查是否有新解锁的看板娘动画
                            # 必须在主线程执行（含 QMessageBox），通过 QTimer.singleShot 投递
                            if hasattr(window, '_check_and_unlock_animations'):
                                from PyQt5.QtCore import QTimer
                                QTimer.singleShot(0, window._check_and_unlock_animations)
                            # 通知个人中心刷新战绩（若已打开）
                            record_win = getattr(window, '_record_system_window', None)
                            if record_win is not None:
                                from PyQt5.QtCore import QTimer
                                QTimer.singleShot(500, record_win._on_refresh_clicked)
                        except Exception as e:
                            logging.error(f'[threads.py] 更新战绩统计/解锁检查失败: {e}')

                        # ---- 云端进度上传（签到天数 + 战绩统计 + 简略战绩） ----
                        try:
                            user_code = window.user_config.get('user_code', '')
                            if user_code:
                                from launcher_lib.core.supabase_client import (
                                    upload_user_progress, upload_battle_record_slim_safe
                                )
                                import datetime as _dt
                                today_str = _dt.date.today().isoformat()
                                stats = window.user_config.get_battle_stats()
                                # 统一从 user_config 读取签到天数，确保与云端同步时一致
                                sign_days = window.user_config.get('sign_in_days', 0)
                                # 异步上传，不阻塞游戏检测线程
                                # 注意：必须在启动线程前快照 game_summary，
                                # 因为主线程会在线程启动后立刻将其置 None
                                _game_summary_snapshot = dict(self.game_summary) if self.game_summary else {}
                                import threading as _threading
                                def _upload(s=_game_summary_snapshot):
                                    ok = upload_user_progress(
                                        user_code=user_code,
                                        sign_in_days=sign_days,
                                        total_games=stats['total_games'],
                                        total_wins=stats['total_wins'],
                                        max_score=stats['max_score'],
                                        last_sign_date=today_str,
                                    )
                                    if ok:
                                        # 上传成功，清除 pending_upload 标记，避免下次启动重复补传
                                        try:
                                            window.user_config.clear_pending_upload(user_code)
                                            window.user_config.save_if_dirty()
                                        except Exception:
                                            pass
                                    # 上传本局简略战绩（s 已在线程启动前快照，不受 game_summary=None 影响）
                                    duration = 0
                                    try:
                                        from datetime import datetime as _dt
                                        st = _dt.strptime(s.get('start_game_time', ''), '%Y-%m-%d %H:%M:%S')
                                        et = _dt.strptime(s.get('end_game_time', ''), '%Y-%m-%d %H:%M:%S')
                                        duration = int((et - st).total_seconds())
                                    except Exception:
                                        pass
                                    total_loss, total_kill = 0, 0
                                    for pkey in (s.get('gameover_player_info') or {}):
                                        info = s['gameover_player_info'][pkey]
                                        total_loss = info.get('lost_num', 0)
                                        total_kill = info.get('destroy_num', 0)
                                        break
                                    slim_record = {
                                        't':   s.get('start_game_time', ''),
                                        'et':  s.get('end_game_time', ''),
                                        'c':   s.get('country', ''),
                                        'ac':  s.get('ai_country', []),
                                        'm':   s.get('map_index', 0),
                                        'v':   bool(s.get('victory_label', False)),
                                        's':   this_score,
                                        'd':   duration,
                                        'tl':  total_loss,
                                        'tk':  total_kill,
                                        'st':  s.get('start_time', 0),
                                        'en':  s.get('end_time', 0),
                                        'gm':  s.get('game_mode', ''),
                                        'ecm': s.get('enemy_country_mode', ''),
                                        'sm':  s.get('start_money', ''),
                                        'gs':  s.get('game_speed', ''),
                                        'uc':  s.get('start_unitcount', ''),
                                        'il':  bool(s.get('is_lan', False)),
                                        'pi':  s.get('gameover_player_info', {}),
                                    }
                                    upload_battle_record_slim_safe(user_code, slim_record)
                                _threading.Thread(target=_upload, daemon=True).start()
                        except Exception as e:
                            logging.error(f'[threads.py] 云端进度上传失败（不影响正常使用）: {e}')

                        # 清理击杀监控器
                        self._cleanup_kill_monitor()
                        self.game_summary = None
                        ingame_base_iniinfo = None
                        in_game_confirm_count = 0  # 重置确认计数器
                        pid_check_fail_count = 0
                        post_game_cooldown = POST_GAME_COOLDOWN_THRESHOLD  # 启动冷却期
                        logging.info("[Pymem] 已返回菜单")
                        logging.info("[状态机] IN_GAME → RUNNING（正常结算完成，返回菜单）")
                        if self._finish_one_shot('游戏结算完成'):
                            break
                        state = "RUNNING"
                    elif val1 == 0 and val2 == 258: # 菜单界面（表示玩家直接点了退出）
                        logging.info(f'[threads.py] 玩家退出，本局不做记录')
                        self._cleanup_kill_monitor()
                        self.game_summary = None
                        ingame_base_iniinfo = None
                        in_game_confirm_count = 0
                        pid_check_fail_count = 0
                        post_game_cooldown = POST_GAME_COOLDOWN_THRESHOLD
                        if self._finish_one_shot('玩家主动退出'):
                            break
                        state = "RUNNING"
                    elif val1 == 0 and val2 == 187: # 联机大厅界面（表示联机玩家直接点了退出）
                        logging.info(f'[threads.py] 玩家退出，本局不做记录')
                        self._cleanup_kill_monitor()
                        self.game_summary = None
                        ingame_base_iniinfo = None
                        in_game_confirm_count = 0
                        pid_check_fail_count = 0
                        post_game_cooldown = POST_GAME_COOLDOWN_THRESHOLD
                        if self._finish_one_shot('玩家退出联机大厅'):
                            break
                        state = "RUNNING"
                    elif (1 <= val1 <= 8) and val2 == 115: # 其他菜单界面
                        logging.info("[Pymem] 处于玩家检查当前游戏中有哪些国家的界面")
                    elif (1 <= val1 <= 8) and val2 == 182: # 处于退出和观战界面
                        logging.info("[Pymem] 处于退出和观战界面")
                    elif (1 <= val1 <= 8) and val2 != 0: # 其他菜单界面
                        logging.info(f"[Pymem] val1={val1}, val2={val2}, 处于其他菜单界面")
                    elif val1 is None or val2 is None:
                        logging.info(f"[Pymem] val1={val1}, val2={val2}, 游戏状态未知, 请检查游戏是否正常运行")
                    else: # 可能都是None
                        logging.info(f"[Pymem] val1={val1}, val2={val2}, 游戏状态未知")
                    time.sleep(self.check_per_time)

            except Exception as e:
                print(e)
                time.sleep(self.check_per_time)
           


class PlayerAnnounceThread(QThread):
    """UDP 广播自己的昵称，并监听同局域网内其他玩家的昵称广播
    
    原理：
      - 每隔 ANNOUNCE_INTERVAL 秒向广播地址发送 {"player_id": "xxx", "ip": "10.x.x.x"}
      - 同时监听 UDP 端口，收到其他玩家广播后更新 ip->昵称 映射表
      - 映射表通过 players_map_updated 信号通知外部
    """
    # 信号：传递 {ip: player_id} 映射字典
    players_map_updated = pyqtSignal(dict)

    ANNOUNCE_PORT = 19790       # UDP 广播端口（选一个不常用的）
    ANNOUNCE_INTERVAL = 5       # 广播间隔（秒）
    PLAYER_TIMEOUT = 20         # 超过此秒数未收到广播则认为玩家离线

    def __init__(self, player_id, my_ip, broadcast_addr):
        """
        :param player_id: 本机玩家昵称
        :param my_ip: 本机虚拟 IP（如 '10.128.22.3'）
        :param broadcast_addr: 广播地址（如 '10.128.22.255'）
        """
        super().__init__()
        self.player_id = player_id
        self.my_ip = my_ip
        self.broadcast_addr = broadcast_addr
        self._stop_flag = False
        self._players = {}          # {ip: {'name': str, 'last_seen': float}}
        self._lock = threading.Lock()

    def stop(self):
        self._stop_flag = True

    def run(self):
        import socket
        log_info(f'[threads.py] PlayerAnnounceThread.run: 启动，my_ip={self.my_ip}, broadcast={self.broadcast_addr}')
        # 创建 UDP socket
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('', self.ANNOUNCE_PORT))
            sock.settimeout(1.0)  # 1秒超时，方便检查停止标志
        except Exception as e:
            log_error(f'[threads.py] PlayerAnnounceThread.run: 创建 socket 失败 - {e}')
            return

        last_announce = 0.0
        try:
            while not self._stop_flag:
                now = time.time()
                # 定时广播自己
                if now - last_announce >= self.ANNOUNCE_INTERVAL:
                    try:
                        msg = json.dumps({
                            'waw_announce': True,
                            'player_id': self.player_id,
                            'ip': self.my_ip
                        }).encode('utf-8')
                        sock.sendto(msg, (self.broadcast_addr, self.ANNOUNCE_PORT))
                        last_announce = now
                        log_info(f'[threads.py] PlayerAnnounceThread: 广播昵称 {self.player_id} @ {self.my_ip}')
                    except Exception as e:
                        log_error(f'[threads.py] PlayerAnnounceThread: 广播失败 - {e}')

                # 接收其他玩家广播
                try:
                    data, addr = sock.recvfrom(512)
                    self._handle_announce(data, addr)
                except socket.timeout:
                    pass
                except Exception as e:
                    if not self._stop_flag:
                        log_error(f'[threads.py] PlayerAnnounceThread: 接收失败 - {e}')

                # 清理超时玩家
                self._cleanup_timeout()
        finally:
            sock.close()
            log_info('[threads.py] PlayerAnnounceThread.run: 线程已停止')

    def _handle_announce(self, data, addr):
        """处理收到的广播消息"""
        try:
            msg = json.loads(data.decode('utf-8'))
            if not msg.get('waw_announce'):
                return
            ip = msg.get('ip', '')
            name = msg.get('player_id', '')
            if not ip or not name:
                return
            # 忽略自己的广播
            if ip == self.my_ip:
                return
            changed = False
            with self._lock:
                old = self._players.get(ip, {})
                if old.get('name') != name or True:  # 每次都更新 last_seen
                    self._players[ip] = {'name': name, 'last_seen': time.time()}
                    changed = True
            if changed:
                self._emit_map()
        except Exception as e:
            log_error(f'[threads.py] PlayerAnnounceThread._handle_announce: 解析失败 - {e}')

    def _cleanup_timeout(self):
        """清理超时（离线）玩家"""
        now = time.time()
        changed = False
        with self._lock:
            to_remove = [ip for ip, v in self._players.items()
                         if now - v['last_seen'] > self.PLAYER_TIMEOUT]
            for ip in to_remove:
                del self._players[ip]
                changed = True
        if changed:
            log_info(f'[threads.py] PlayerAnnounceThread: 清理超时玩家 {to_remove}')
            self._emit_map()

    def _emit_map(self):
        """发出当前 ip->昵称 映射信号"""
        with self._lock:
            snapshot = {ip: v['name'] for ip, v in self._players.items()}
        self.players_map_updated.emit(snapshot)

    def get_players_map(self):
        """获取当前 ip->昵称 映射（线程安全）"""
        with self._lock:
            return {ip: v['name'] for ip, v in self._players.items()}


class PingScanThread(QThread):
    """定时 ping 扫描虚拟子网，获取当前在线玩家列表"""
    # 信号：传递在线玩家 IP 列表
    players_updated = pyqtSignal(list)

    def __init__(self, ip_prefix, interval=30):
        """
        :param ip_prefix: 虚拟子网前缀，如 '10.128.22'
        :param interval: 扫描间隔（秒），默认 30 秒
        """
        super().__init__()
        self.ip_prefix = ip_prefix
        self.interval = interval
        self._stop_flag = False

    def stop(self):
        self._stop_flag = True

    def run(self):
        import concurrent.futures
        import subprocess as sp
        log_info(f'[threads.py] PingScanThread.run: 开始扫描虚拟子网 {self.ip_prefix}.x')
        while not self._stop_flag:
            try:
                online_ips = self._scan(self.ip_prefix)
                if not self._stop_flag:
                    self.players_updated.emit(online_ips)
                    log_info(f'[threads.py] PingScanThread.run: 扫描完成，在线 {len(online_ips)} 人: {online_ips}')
            except Exception as e:
                log_error(f'[threads.py] PingScanThread.run: 扫描出错 - {e}')
            # 等待下次扫描，每秒检查一次停止标志
            for _ in range(self.interval):
                if self._stop_flag:
                    break
                time.sleep(1.0)
        log_info('[threads.py] PingScanThread.run: 扫描线程已停止')

    @staticmethod
    def _ping_once(ip):
        """ping 单个 IP，返回 IP（在线）或 None（离线）"""
        import subprocess as sp
        try:
            # CREATE_NO_WINDOW：在 PyInstaller -w（无控制台）模式下，
            # 防止每次调用 ping.exe 时弹出黑色命令行窗口
            CREATE_NO_WINDOW = 0x08000000
            result = sp.run(
                ['ping', '-n', '1', '-w', '200', ip],
                stdout=sp.DEVNULL, stderr=sp.DEVNULL,
                timeout=2,
                creationflags=CREATE_NO_WINDOW
            )
            return ip if result.returncode == 0 else None
        except Exception:
            return None

    def _scan(self, ip_prefix, max_hosts=254):
        """并发 ping 扫描，返回在线 IP 列表"""
        import concurrent.futures
        ips = [f'{ip_prefix}.{i}' for i in range(1, max_hosts + 1)]
        online = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=50) as executor:
            results = executor.map(self._ping_once, ips)
            online = [ip for ip in results if ip is not None]
        return online


class MyThread(QThread):
    signal = pyqtSignal()
    finished_signal = pyqtSignal()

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
        urls = [window.paths.url_test_version,
                window.paths.url_release_version,
                window.paths.url_launcher_version,
                window.paths.url_bad_id,
                window.paths.url_info_json]
        temp_path = window.paths.temp_dir if window else '.temp'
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
            data = window.read_file(os.path.join(window.paths.test_dir, window.paths.version_filename), single=True)
            # with open('.temp/test/version.txt', 'r') as f:
            #     data = f.readline()
            version = data.strip('\n')
            logging.info(f'获取最新测试版本{version}')
        except Exception as e:
            num += 1
            with _connect_network_lock:
                window.connect_network = False
            logging.critical(repr(e))
            logging.error('网络无法连接，最新测试版本获取失败')

        # 下载正式版本更新信息
        try:
            get_url(urls[1], release_path)
            # 读取版本信息
            data = window.read_file(os.path.join(window.paths.release_dir, window.paths.version_filename), single=True)
            # with open('.temp/release/version.txt', 'r') as f:
            #     data = f.readline()
            version = data.strip('\n')
            logging.info(f'获取最新正式版本{version}')
            with _connect_network_lock:
                window.connect_network = True
        except Exception as e:
            num += 1
            with _connect_network_lock:
                window.connect_network = False
            logging.critical(repr(e))
            logging.error('网络无法连接，最新正式版本获取失败')

        # 下载启动器更新版本信息（正式版）
        try:
            get_url(urls[2], temp_path)
            logging.info(f'获取启动器正式版本信息')
            new_version = window.read_file(window.paths.launcher_version_new, single=True)
            new_version = new_version.strip('\n')
            with _connect_network_lock:
                window.connect_network = True
        except Exception as e:
            num += 1
            logging.critical(repr(e))
            new_version = '1.7'
            with _connect_network_lock:
                window.connect_network = False
            logging.error('网络无法连接，获取启动器正式版本信息失败....')

        # 下载启动器更新版本信息（内测版）
        try:
            get_url(window.paths.url_launcher_version_beta, temp_path)
            logging.info(f'获取启动器内测版本信息')
        except Exception as e:
            logging.warning(f'获取启动器内测版本信息失败: {repr(e)}')
        
        # 下载坏名单信息
        try:
            get_url(urls[3], temp_path)
            logging.info(f'获取启动器版本信息')
            bad_ids = window.read_file(os.path.join(window.paths.temp_dir, window.paths.bad_id_filename), single=False)
            bad_ids = [b.strip('\n') for b in bad_ids]
            window.bad_ids = bad_ids
        except Exception as e:
            num += 1
            window.bad_ids = []
            logging.critical(repr(e))
            with _connect_network_lock:
                window.connect_network = False
            logging.error('网络无法连接，获取名单信息失败....')
        
        # 下载网址信息
        try:
            get_url(urls[4], temp_path)
            logging.info(f'获取额外信息')
            with open(os.path.join(window.paths.temp_dir, window.paths.info_json_filename), 'r', encoding='utf-8') as f:
                extra_info = json.load(f)
            print(extra_info)
            window.extra_info = extra_info
            # 从 info.json 中读取 glm_api_key 和 kbn_system_prompt，写入 user_config
            if 'glm_api_key' in extra_info and extra_info['glm_api_key']:
                window.user_config.set('glm_api_key', extra_info['glm_api_key'])
                logging.info('已从 info.json 更新 glm_api_key')
            if 'kbn_system_prompt' in extra_info and extra_info['kbn_system_prompt']:
                window.user_config.set('kbn_system_prompt', extra_info['kbn_system_prompt'])
                logging.info('已从 info.json 更新 kbn_system_prompt')
            # 从 info.json 中读取邮件配置，覆盖 paths 中的默认值
            mail_cfg = extra_info.get('mail', {})
            if mail_cfg:
                if mail_cfg.get('mail_host'):
                    window.paths.mail_host = mail_cfg['mail_host']
                if mail_cfg.get('mail_user'):
                    window.paths.mail_user = mail_cfg['mail_user']
                if mail_cfg.get('mail_pass'):
                    window.paths.mail_pass = mail_cfg['mail_pass']
                if mail_cfg.get('email_sender'):
                    window.paths.email_sender = mail_cfg['email_sender']
                logging.info('已从 info.json 更新邮件配置')
            window.user_config.save_if_dirty()
            # 刷新设置页面音乐包选择器和个人中心奖励页面
            if hasattr(window, 'refresh_music_pack_selector'):
                window.refresh_music_pack_selector(extra_info)
            # 删除跑马灯相关调用（simple_text 在 info2.json 中，不在 info.json 中）
        except Exception as e:
            num += 1
            window.extra_info = {}
            logging.critical(repr(e))
            with _connect_network_lock:
                window.connect_network = False
            logging.error('网络无法连接，获取额外信息失败....')

        # 下载公告信息（info2.json）
        try:
            get_url(window.paths.url_info2_json, temp_path)
            logging.info('获取公告信息')
            with open(os.path.join(window.paths.temp_dir, window.paths.info2_json_filename), 'r', encoding='utf-8') as f:
                info2_data = json.load(f)
            window.extra_info2 = info2_data
        except Exception as e:
            window.extra_info2 = {}
            logging.warning(f'获取公告信息失败: {repr(e)}')

        if os.path.exists(os.path.join(window.paths.temp_dir, window.paths.launcher_version_filename)):
            old_version = window.read_file(os.path.join(window.paths.temp_dir, window.paths.launcher_version_filename), single=True)
            old_version = old_version.strip('\n')
        else:
            old_version = '1.7'

        if num >= 1:
            self.signal.emit()
        try:
            window.update_over = True
        except:
            pass
        self.finished_signal.emit()
