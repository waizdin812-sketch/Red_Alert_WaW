import os
import re
import cv2
import stat
import logging
import hashlib
import traceback
import random
import subprocess
import time
import zipfile
import json
import numpy as np
from shutil import copyfile
from urllib.request import urlopen, urlretrieve
from PIL import Image
import psutil
from PyQt5.QtWidgets import QMessageBox
from ctypes import windll

from launcher_lib.utils.basereader import load_pal

pal = load_pal("image/cameo.pal")
c = None
window = None
SCALE_FACTOR = 1


def set_context(c_obj=None, window_obj=None, scale_factor=None):
    """Set module-level context objects used by helper functions."""
    global c, window, SCALE_FACTOR
    if c_obj is not None:
        c = c_obj
    if window_obj is not None:
        window = window_obj
    if scale_factor is not None:
        SCALE_FACTOR = scale_factor



class DatReader():
    def __init__(self, key=b"wawisverygood", secret="wawisverygoodcc"):
        self.key = key
        self.secret = secret
    
    def xor_encrypt(self, data: bytes, key: bytes) -> bytes:
        return bytes([b ^ key[i % len(key)] for i, b in enumerate(data)])
    
    def xor_decrypt(self, data: bytes, key: bytes) -> bytes:
        return self.xor_encrypt(data, key)

    def load_dat(self, path: str):
        if not path:
            return
        with open(path, "rb") as f:
            encrypted = f.read()
        decoded = self.xor_decrypt(encrypted, self.key)
        package = json.loads(decoded)
        # 校验签名
        raw = json.dumps(package["data"], sort_keys=True).encode()
        check_sig = hashlib.sha256(raw + self.secret.encode()).hexdigest()
        if check_sig != package["sig"]:
            raise Exception("数据被篡改！")
        all_data = package["data"]
        return all_data

    def save_dat(self, data: list, path: str):
        raw = json.dumps(data, sort_keys=True).encode()
        # 签名（防篡改）
        signature = hashlib.sha256(raw + self.secret.encode()).hexdigest()
        package = {
            "data": data,
            "sig": signature
        }
        package_bytes = json.dumps(package).encode()
        package_bytes = self.xor_encrypt(package_bytes, self.key)
        with open(path, "wb") as f:
            f.write(package_bytes)
    
    def write_dat(self, data: dict, input_path: str):
        if os.path.exists(input_path):
            init_data = self.load_dat(input_path)
            init_data.append(data)
            self.save_dat(init_data, input_path)  
        else:
            self.save_dat([data], input_path)  
        return

    def write_json(self, data: dict, input_path: str):
        if os.path.exists(input_path):
            with open(input_path, "r", encoding="utf-8") as f:
                init_data = json.load(f)
            init_data.append(data)
            with open(input_path, "w", encoding="utf-8") as f:
                json.dump(init_data, f, ensure_ascii=False, indent=4)
        else:
            with open(input_path, "w", encoding="utf-8") as f:
                json.dump([data], f, ensure_ascii=False, indent=4)
        return
    

def error_msg(errors):
    if isinstance(errors, str):
        QMessageBox.critical(c, "启动器崩溃错误", f"{errors}\n遇到问题，无法启动。一般由权限不足或文件缺失导致，请尝试以下方法解决：\n1. 通过“管理员运行”打开\n2. 在杀毒中将游戏安装路径添加信任\n3. 删除并重装游戏，在安装之前，先在杀毒中将安装路径添加信任\n4. 若仍然无法解决，请通过群文件中的导航页，阅读相关说明再尝试")
        logging.error(errors)
    else:
        QMessageBox.critical(c, "启动器崩溃错误", f"{traceback.format_exc()}\n遇到问题，无法启动。一般由权限不足或文件缺失导致，请尝试以下方法解决：\n1. 通过“管理员运行”打开\n2. 在杀毒中将游戏安装路径添加信任\n3. 删除并重装游戏，在安装之前，先在杀毒中将安装路径添加信任\n4. 若仍然无法解决，请通过群文件中的导航页，阅读相关说明再尝试")
        logging.error(errors)
        logging.error(traceback.format_exc())


def error_msg2(strings):
    QMessageBox.critical(c, "连接失败", f"虚拟网卡被占用或未安装\n1. 请关闭游戏加速器、VPN、第三方局域网平台，并重启电脑\n2. 可能先前链接的WAW服务器未能成功退出，请尝试重启电脑\n3. 若上述尝试不生效，请尝试“重装虚拟网卡”按钮\n4. 若仍然无法解决，请通过群文件中的导航页，阅读相关说明再尝试")


def copyfile_force(src, dst):
    # 如果源文件不存在
    if not os.path.exists(src):
        logging.error(f"copyfile_force {src} path not found ...")
        return
    # 如果目标文件存在
    if os.path.exists(dst):
        # 检查并移除只读属性
        if not os.access(dst, os.W_OK):
            os.chmod(dst, stat.S_IWRITE)
    # 尝试复制文件
    try:
        copyfile(src, dst)
    except PermissionError:
        # 如果仍然遇到权限错误，强制移除只读并重试
        os.chmod(dst, stat.S_IWRITE)
        copyfile(src, dst)


def removefile_force(src):
    # 如果源文件不存在
    if not os.path.exists(src):
        logging.error(f"removefile_force {src} path not found ...")
        return
    # 如果目标文件存在
    if os.path.exists(src):
        # 检查并移除只读属性
        if not os.access(src, os.W_OK):
            os.chmod(src, stat.S_IWRITE)
    # 尝删除文件
    try:
        os.remove(src)
    except PermissionError:
        # 如果仍然遇到权限错误，强制移除只读并重试
        os.chmod(src, stat.S_IWRITE)
        os.remove(src)


def copyfile_force_after_save(src, dst):
    # 在更新内测时，要防止当前内测文件在拷贝到根目录之前，把根目录的正式文件覆盖，但被覆盖的正式文件并不在TEMP中缓存，必须检查该文件是否在正式版temp中
    release_path = window.release_path
    release_file = os.path.join(release_path, dst)
    if not os.path.exists(release_file) and os.path.exists(dst):  # 正式版缓存中没有，但根目录有（不管根目录是正式还是内测，对于一个没有出现在正式版缓存中的文件来说，它就是个新文件）
        copyfile_force(dst, release_file)
    copyfile_force(src, dst)


def get_url2(url, basepath):
    f = urlopen(url)
    out_name = url.split('/')[-1]
    out_path = os.path.join(basepath, out_name)
    local_file = open(out_path, 'wb')
    local_file.write(f.read())
    local_file.close()


def get_url(url, basepath):
    def report(count, blockSize, totalSize):
        percent = int(count*blockSize*100/totalSize)
    out_name = url.split('/')[-1]
    out_path = os.path.join(basepath, out_name)
    urlretrieve(url, out_path, reporthook=report)


def check_log_file(lines):
    player_id = None
    player_name = None
    side = None
    color = None
    seed = None
    map = None
    ai_side_list = []
    player_win = None
    player_killed = None
    player_built = None
    player_lost = None
    player_score = None
    ai_killed = None
    ai_built = None
    ai_lost = None
    ai_score = None
    start_time = None
    end_time = None

    results = []
    for index, line in enumerate(lines):
        line = line.strip('\n')
        if 'Player' in line and 'Side' in line and 'Color' in line:  #  and 'Processing Random Assignments...' in lines[index - 1]:
            pattern = r'^Player\s+(\d+),\s+(\w+):\s+Side\s+=\s+(-?\d+),\s+Color\s+=\s+(-?\d+)$'
            match = re.match(pattern, line)
            if match is None:
                continue
            player_id = int(match.group(1))
            player_name = match.group(2)
            side = int(match.group(3))
            color = int(match.group(4))
            ai_side_list = []
            for k in range(8):
                pattern = r'^AI\s+(\d+):\s+Side\s+=\s+(-?\d+),\s+Color\s+=\s+(-?\d+)$'
                match = re.match(pattern, lines[index + 1 + k])
                if match is None:
                    break
                ai_side = int(match.group(2))
                if ai_side != -1:
                    ai_side_list.append(ai_side)
        elif 'Seed is' in line:
            seed = line.replace('Seed is ', '')
        elif 'Reading scenario' in line:
            map = line.replace('Reading scenario: ', '')
        elif 'Starting scnenario:' in line:
            start_time = time.time()
        elif ': Loser' in line and ': Winner' in lines[index + 6] or ': Winner' in line and ': Loser' in lines[index + 6]:
            end_time = time.time()
            if line[0] != 'W':  # 如果首行是玩家
                plen = 0
                alen = 6
            else:
                alen = 0
                plen = 6
            if 'Loser' in line:  # 如果玩家是失败者
                player_win = False
            else:
                player_win = True
            player_killed = lines[index + 3 + plen].split('=')[1]
            player_killed = int(player_killed.replace(' ', '').replace('\n', ''))
            player_built = lines[index + 4 + plen].split('=')[1]
            player_built = int(player_built.replace(' ', '').replace('\n', ''))
            player_lost = lines[index + 2 + plen].split('=')[1]
            player_lost = int(player_lost.replace(' ', '').replace('\n', ''))
            player_score = lines[index + 5 + plen].split('=')[1]
            player_score = float(player_score.replace(' ', '').replace('\n', ''))
            ai_killed = lines[index + 3 + alen].split('=')[1]
            ai_killed = int(ai_killed.replace(' ', '').replace('\n', ''))
            ai_built = lines[index + 4 + alen].split('=')[1]
            ai_built = int(ai_built.replace(' ', '').replace('\n', ''))
            ai_lost = lines[index + 2 + alen].split('=')[1]
            ai_lost = int(ai_lost.replace(' ', '').replace('\n', ''))
            ai_score = lines[index + 5 + alen].split('=')[1]
            ai_score = float(ai_score.replace(' ', '').replace('\n', ''))

        if player_win is not None:
            outdict = {
                'player_id': player_id,
                'player_name': player_name,
                'side': side,
                'color': color,
                'seed': seed,
                'map': map,
                'ai_side_list': ai_side_list,
                'player_win': player_win,
                'player_killed': player_killed,
                'player_built': player_built,
                'player_lost': player_lost,
                'player_score': player_score,
                'ai_killed': ai_killed,
                'ai_built': ai_built,
                'ai_lost': ai_lost,
                'ai_score': ai_score,
                'start_time': start_time,
                'end_time': end_time
            }
            to_remove = []
            if len(ai_side_list) == 0:
                outdict['ai_side_list'] = None
            for key in outdict:
                if outdict[key] is None:
                    to_remove.append(key)
            for key in to_remove:
                outdict.pop(key)

            if outdict:
                results.append(outdict)

            player_id = None
            side = None
            color = None
            seed = None
            map = None
            ai_side_list = []
            player_win = None
            player_killed = None
            player_built = None
            player_lost = None
            player_score = None
            ai_killed = None
            ai_built = None
            ai_lost = None
            ai_score = None
            start_time = None
            end_time = None
    outdict = {
                'player_id': player_id,
                'player_name': player_name,
                'side': side,
                'color': color,
                'seed': seed,
                'map': map,
                'ai_side_list': ai_side_list,
                'player_win': player_win,
                'player_killed': player_killed,
                'player_built': player_built,
                'player_lost': player_lost,
                'player_score': player_score,
                'ai_killed': ai_killed,
                'ai_built': ai_built,
                'ai_lost': ai_lost,
                'ai_score': ai_score,
                'start_time': start_time,
                'end_time': end_time
    }
    to_remove = []
    if len(ai_side_list) == 0:
        outdict['ai_side_list'] = None
    for key in outdict:
        if outdict[key] is None:
            to_remove.append(key)
    for key in to_remove:
        outdict.pop(key)
    if outdict:
        results.append(outdict)
    return results


# 检查防火墙是否关闭
def check_firewall_status():
    command = "netsh advfirewall show allprofiles"
    result = subrun(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, shell=True)
    # result = subrun(command, stdout=subprocess.PIPE,
    #                         stderr=subprocess.PIPE, text=True, shell=True)
    try:
        output = result.stdout
        output = output.split('\n')
    except:
        output = None
        return False
    for line in output:
        if 'State' in line and 'OFF' in line or '状态' in line and '关闭' in line:
            return True
    return False


# 检查IP配置
def show_ip_config():
    command = "ipconfig"
    result = subrun(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, shell=True)
    # result = subrun(command, stdout=subprocess.PIPE,
    #                         stderr=subprocess.PIPE, text=True, shell=True)
    try:
        output = result.stdout
    except:
        output = None
    return output


# 非阻塞运行exe命令
def run_exe_async(command):
    process = subprocess.Popen(command)
    return process


# subprocess.run一个命令
def subrun(command, stdout=None, stderr=None, text=None, shell=False):
    encodes = ['gbk', None, 'gb2312', 'utf-8']
    success = False
    result = None
    for ec in encodes:
        try:
            result = subprocess.run(command, stdout=stdout,
                            stderr=stderr, text=text, shell=shell, encoding=ec)
            success = True
        except Exception as e:
            pass
        if success:
            break
    return result


# 终止某个exe命令
def terminate_exe(exe_name):
    for process in psutil.process_iter():
        try:
            if process.name() == exe_name:
                process.terminate()
                logging.info(f"{exe_name} 已终止")
                break
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass


# 检查某个exe是否存在
def proc_exist(process_name):
    try:
        pl = psutil.pids()
        for pid in pl:
            if psutil.Process(pid).name() == process_name:
                return pid
    except Exception as e:
        logging.error(e)
        return None


def proc_exist_list(process_name):
    pids = []
    try:
        pl = psutil.pids()
        for pid in pl:
            if psutil.Process(pid).name() == process_name:
                pids.append(pid)
    except Exception as e:
        logging.error(e)
    return pids


def proc_exist_ra2():
    names = ['Ra2md.exe', 'YURI.exe', 'gamemd.exe']
    exe_running = False
    for name in names:
        pid = proc_exist(name)
        if isinstance(pid, int):
            exe_running = True
            break
    return exe_running


# 获取带IPV4地址的网络适配器【正在连接中的】
def get_adapter_names_and_ipv4():
    command = "ipconfig /all"  # 针对连接中的
    # command = 'netsh interface ip show addresses'
    result = subrun(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, shell=True)
    output = result.stdout
    output = output.split('\n')
    adapters = {}
    i = 0
    while i < len(output):
        if '适配器' in output[i]:
            key = re.findall(r"适配器 (.+):", output[i])[0]
            i += 1
            adapters[key] = {}
            while i < len(output) and '适配器' not in output[i]:
                if 'IPv4' in output[i]:
                    adapters[key]['ip'] = re.findall(
                        r"IPv4 地址[ .]+: ([\d.]+)", output[i])[0]
                elif '描述' in output[i]:
                    adapters[key]['name'] = output[i].split(':')[1].strip()
                i += 1
        else:
            i += 1
    return adapters


def get_adapter_names_and_ipv4_origin():
    command = 'netsh interface ip show addresses'
    result = subrun(command, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, shell=True)
    output = result.stdout
    output = output.split('\n')
    adapters = {}
    i = 0
    while i < len(output):
        if '配置' in output[i]:
            key = output[i].replace('接口', '')
            key = key.replace('的配置', '')
            i += 1
            while i < len(output) and '配置' not in output[i]:
                if 'IP 地址' in output[i]:
                    match = re.search(
                        r"IP 地址:\s+(\d+\.\d+\.\d+\.\d+)", output[i])
                    if match:
                        ip_address = match.group(1)
                        adapters[key] = ip_address
                i += 1
        else:
            i += 1
    return adapters


# 释放IP
def release_ip(adapter_name):
    release_command = f"ipconfig /release {adapter_name}"
    res = subrun(release_command, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, shell=True)
    logging.info(res.stdout)


# 清除edge.exe
def terminate_edge_process_gracefully(server_name):
    server_name = window.get_server_name(server_name)
    if window.online_server_level != 0:
        server_name = server_name + '_' + str(window.online_server_level)
    cmd = f'nssm stop {server_name}'
    res = subrun(cmd, text=True, shell=True)
    if res.returncode == 0:
        logging.info(f'已断开连接 {server_name}.')


# 初始化相关适配器[虚拟网卡]的ip[清空]
def init_adapters_ip(virture_ip_mapping):
    def stop_server(server_name):
        checkcmd = f'nssm status {server_name}'
        result = subrun(
            checkcmd, stdout=subprocess.PIPE, text=True, shell=True)
        code = result.returncode
        output = result.stdout
        if code != 0:
            return 0
        if code == 0 and ('SERVICE_RUNNING' in output or 'SERVICE_PAUSED' in output):  #服务正在运行中
            logging.info(f'检测到先前的服务正在运行中，尝试关闭中...')
            stopcmd = f'nssm stop {server_name}'
            subrun(stopcmd, shell=True)
            logging.info(f'已关闭{server_name}服务')
        return 1
    
    adapter_names = get_adapter_names_and_ipv4()
    adapter_tobe_init = []
    adapter_save_path = '.temp/adapters.txt'
    has_tap = False
    for key in adapter_names:
        try:
            adapter = adapter_names[key]['name']
        except Exception as e:
            logging.critical(repr(e))
            logging.error('不存在当前虚拟网卡....')
            continue
        if adapter[:3] == 'tap' or adapter[:3] == 'TAP' or adapter[:3] == 'Tap' or \
                adapter[:3] == 'tun' or adapter[:3] == 'TUN' or adapter[:3] == 'Tun':
            adapter_tobe_init.append(key)
            if 'tap' in adapter or 'TAP' in adapter or 'Tap' in adapter:
                has_tap = True
    if not has_tap:
        logging.info('检测到没有安装虚拟网卡')
        if window.tap_tishi:
            result = QMessageBox.warning(window, "虚拟网卡安装提示", "检测到您的电脑没有可用的虚拟网卡进行联机，是否为您安装虚拟网卡？\n点击Ok进行下载安装，点击Ignore忽略不再提醒", QMessageBox.Ok, QMessageBox.Ignore)
            with open(window.tap_path, 'w') as f:
                f.write(str(result))
            if result == 1024:
                url = 'https://gitee.com/ccworld/tap_download/releases/download/release/tap-windows.exe'
                get_url(url, window.temp_path)
                run_exe_async(os.path.join(window.temp_path, 'tap-windows.exe'))

    if os.path.exists(adapter_save_path):
        datas = window.read_file(adapter_save_path)
        # with open(adapter_save_path, 'r') as f:
        #     datas = f.readlines()
        datas = [d.strip('\n') for d in datas]
        datas = list(set(datas))
        for d in datas:
            adapter_tobe_init.append(d)
    else:
        with open(adapter_save_path, 'w', encoding='utf-8') as f:
            pass
    adapter_tobe_init = list(set(adapter_tobe_init))
    for ati in adapter_tobe_init:
        cmd = f'netsh interface ipv4 set address "{ati}" dhcp'
        result = subrun(cmd, text=True, shell=True)
    
    # TODO nssm初始化阶段清理上一阶段的服务
    ulist = []
    for key in window.online_mapping:
        ulist.append(key)
    for key in ulist:
        server_name = window.get_server_name(key) 
        stop_server(server_name)
        for i in range(1, 5):
            temp_sn = server_name + f'_{i}'
            label = stop_server(temp_sn)
            if label == 0:  # 说明之后的服务都没有
                break


# 获取edge.exe当前使用的网卡信息
def get_n2n_interface(ip):
    adapter_save_path = '.temp/adapters.txt'
    adapter_names = get_adapter_names_and_ipv4()
    keys = []
    other_keys = []
    for key in adapter_names:
        if 'ip' in adapter_names[key] and ip in adapter_names[key]['ip']:
            with open(adapter_save_path, 'a+', encoding='utf-8') as f:
                f.write(key + '\n')
            keys.append(key)
        else:
            other_keys.append(key)
    if len(keys) == 0:
        logging.warning('未检测到edge使用的虚拟网卡')
    elif len(keys) >= 2:
        logging.warning('检测到多张虚拟网卡被占用，存在IP占用问题')
    else:
        for key in adapter_names:
            if key in keys:  # edge所使用的虚拟网卡跃点数需要比其他人底
                continue
            logging.error(f'修改网卡{key}的跃点数')
            cmd = f'netsh interface ipv4 show interface "{key}"'
            newcmd = f'netsh interface ipv4 set interface "{key}" metric=2'
            result = subrun(cmd, stdout=subprocess.PIPE, text=True, shell=True)
            try:
                result = result.stdout.split('\n')
            except:
                continue
            yuedianshu = 9999
            for line in result:
                if '跃点数' in line:
                    try:
                        yuedianshu = line.replace('跃点数', '')
                        yuedianshu = yuedianshu.replace(' ', '')
                        yuedianshu = yuedianshu.replace(':', '')
                        yuedianshu = int(yuedianshu)
                        if yuedianshu == 1:
                            subrun(newcmd, text=True, shell=True)
                        break
                    except Exception as e:
                        logging.critical(repr(e))
                        logging.error(f'修改网卡{key}跃点数失败...')
                        break
    return keys


# 启动连点器服务（废弃）
def run_click_server():
    server_name = 'CLICK_WAW'
    AppDirectory = window.realpath
    Application_path = os.path.join(AppDirectory, 'click.exe')
    runcmd1 = f'nssm install {server_name} click.exe Application {Application_path} AppDirectory {AppDirectory}'
    runcmd4 = f'nssm set {server_name} Start SERVICE_DEMAND_START'

    checkcmd = f'nssm status {server_name}'
    checkcmd2 = f'nssm get {server_name} Start'
    removecmd = f'nssm remove {server_name} confirm'
    stopcmd = f'nssm stop {server_name}'

    result = subrun( # 
        checkcmd, stdout=subprocess.PIPE, text=True, shell=True)
    code = result.returncode
    output = result.stdout
    if 'SERVICE_RUNNING' in output or 'SERVICE_PAUSED' in output:
        subrun(stopcmd, shell=True)

    result = subrun( #
        checkcmd2, stdout=subprocess.PIPE, text=True, shell=True)
    code2 = result.returncode
    output2 = result.stdout
    if 'SERVICE_AUTO_START' in output2: 
        subrun(runcmd4, shell=True)

    if code != 0 or not output:  
        subrun(runcmd1, shell=True)
        result = subrun(
            runcmd4, stdout=subprocess.PIPE, text=True, shell=True)
        if result.returncode != 0:  
            subrun(removecmd, shell=True)
    runcmd5 = f'nssm start {server_name}'
    logging.info('启动连点器服务')
    subrun(runcmd5, shell=True)


# 建立edge服务
def establish_server(server_name, server_ip, level=0):
    if level == 4:
        return -1
    if level != 0:
        window.online_server_level = level
    server_name = window.get_server_name(server_name)
    AppDirectory = window.realpath
    Application_path = os.path.join(AppDirectory, 'edge.exe')

    random_number = str(int(10000000 * random.random())) + str(int(9999 * random.random()))

    name = window.player_id.replace(' ', '')
    AppParameters = f'-c SJZHBCM1 -l {server_ip} -x 1 -I "{name}_{random_number}" -E -z2'

    if server_name == 'SJZHWAW2':
        AppParameters = f'-c SJZHBCM2 -l {server_ip} -x 1 -I "{name}_{random_number}" -E -z2'
    elif server_name == 'SJZHWAW3':
        AppParameters = f'-c SJZHBCM3 -l {server_ip} -x 1 -I "{name}_{random_number} -E -z2'
    elif server_name == 'SJZHWAW4':
        AppParameters = f'-c SJZHBCM4 -l {server_ip} -x 1 -I "{name}_{random_number}" -E -z2'
    elif server_name == 'SJZHWAWxyz':
        AppParameters = f'-c RA2WAWN -l {server_ip} -x 1 -I "{name}_{random_number}" -E -z2'
    logging.info(f'联机命令：edge {AppParameters}')
    AppStdout = os.path.join(AppDirectory, 'server_error.txt')
    logging.info(f'联机日志输出路径：{AppStdout}')
    AppEnvironmentExtra = 'PATH=C:\Windows\System32'
    runcmd1 = f'nssm install {server_name} edge.exe Application {Application_path} AppDirectory {AppDirectory} AppParameters {AppParameters}'
    logging.info(runcmd1)
    runcmd2 = f'nssm set {server_name} AppStdout {AppStdout}'
    logging.info(runcmd2)
    runcmd3 = f'nssm set {server_name}  AppEnvironmentExtra {AppEnvironmentExtra}'
    runcmd4 = f'nssm set {server_name} Start SERVICE_DEMAND_START'

    checkcmd = f'nssm status {server_name}'
    checkcmd2 = f'nssm get {server_name} Start'
    removecmd = f'nssm remove {server_name} confirm'
    removecmd2 = f'sc delete {server_name}'
    stopcmd = f'nssm stop {server_name}'

    result = subrun( # 如果服务在运行中【可能运行得不对】，关闭！
        checkcmd, stdout=subprocess.PIPE, text=True, shell=True)
    code = result.returncode
    output = result.stdout
    if 'SERVICE_RUNNING' in output or 'SERVICE_PAUSED' in output:
        subrun(stopcmd, shell=True)
    if 'SERVICE_DISABLED' in output: # 该服务已被禁用
        level += 1
        logging.info('检测到系统残余旧服务已被禁用，正在重新开启服务')
        level = establish_server(server_name + f'_{level}', server_ip, level)
        if level == -1:
            logging.critical('联机失败')
        else:
            logging.critical('联机成功')
        return level
    result = subrun( # 如果服务是开机自启，需要修改
        checkcmd2, stdout=subprocess.PIPE, text=True, shell=True)
    code = result.returncode
    output = result.stdout
    if 'SERVICE_AUTO_START' in output: # 如果是开机自启，需要修改为人为启动
        subrun(runcmd4, shell=True)

    if code != 0 or not output:  # 服务没安装
        subrun(runcmd1, shell=True)
        result = subrun(
            runcmd2, stdout=subprocess.PIPE, text=True, shell=True)
        if result.returncode != 0:  # 表示runcmd1安装失败【但已经存在一个名为server_name的服务】，需要删除
            subrun(removecmd, shell=True)
        else:
            subrun(runcmd3)
            subrun(runcmd4)
    runcmd5 = f'nssm start {server_name}'
    runcmd6 = f'nssm set {server_name} AppParameters {AppParameters}'
    subrun(runcmd2, shell=True)
    subrun(runcmd3, shell=True)
    subrun(runcmd6, shell=True)
    logging.info('正在开启服务')
    runres = subrun(runcmd5, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, shell=True)
    logging.info(runres.stderr)
    if runres.returncode != 0 and ('系统找不到指定的文件' in runres.stderr or '无法启动服务' in runres.stderr): # 发生过文件错位问题
        subrun(removecmd2, shell=True)
        level += 1
        logging.info('检测到系统存在残余旧服务导致无法启动，正在重新开启服务')
        res = establish_server(server_name + f'_{level}', server_ip, level)
        if res == -1:
            logging.critical('联机失败')
    else:
        logging.critical('联机成功')
        return level


def is_contain_chinese_space(check_str):
    for ch in check_str:
        if u'\u4e00' <= ch <= u'\u9fff':
            return True
    return False


def mergeFile(basepath, name, version=None):
    ids = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]
    # files =[f'{name}_1.mix', f'{name}_2.mix', f'{name}_3.mix']
    with open(os.path.join(basepath, f'{name}.mix'), 'wb') as output:
        for id in ids:
            # for eachfile in files:
            if version is None:
                filepath = os.path.join(basepath, f'{name}_{id}.mix')
            else:
                filepath = os.path.join(basepath, f'{name}_{id}.mix_{version}')
            if not os.path.exists(filepath):
                break
            with open(filepath, 'rb') as infile:
                data = infile.read()
                output.write(data)


def is_admin():
    try:
        return windll.shell32.IsUserAnAdmin()
    except Exception as e:
        logging.critical(repr(e))
        logging.error('申请管理员权限失败....')
        return False


def get_rulesmd_remapped_info(rulesmd_value, csf_value):
    def get_side(value):
        base_name = {
            'power': 'all',
            'factory': 'thirdside',
            'barracks': 'nod',
            'proc': 'gdi',
            'radar': 'gdi',
            'tech': 'all',
            'nacnst': 'nod',
            'gacnst': 'gdi',
            'yacnst': 'thirdside',
            'cac01': 'middleest'
        }
        if value in base_name:
            return [base_name[value]]
        current_iniinfo = rulesmd_value[value]
        if 'prerequisite' in current_iniinfo:
            prerequisite = current_iniinfo['prerequisite'].split(',')
            output = []
            for p in prerequisite:
                result = get_side(p)
                if result:
                    output.extend(result)
            output = list(set(output))
            if 'all' in output and len(output) > 1:
                output.remove('all')
            return output
        else:
            return []
        
    def check_one(value, SecretInfantries, drop_infantries, map_key='infantry'):
        if value not in rulesmd_value:
            return None
        # 排除掉科技解锁的建筑
        if value[-1] == 'u' and value[:-1] in rulesmd_value:
            return None
        current_infantry = rulesmd_value[value]
        if 'owner' not in current_infantry or 'uiname' not in current_infantry or 'prerequisite' not in current_infantry:
            return None
        if 'techlevel' not in current_infantry or current_infantry['techlevel'] == '-1':
            return None
        UIName = current_infantry['uiname']
        UIName = UIName.split(':')[-1]
        csfname = f'name:{UIName}'
        if csfname not in csf_value:
            return None
        csf_info = csf_value[csfname]

        # 判断是否是Ai使用的单位, 去掉AI尾巴后，仍然存在于rulesmd_value中，说明是Ai使用的单位，不处理
        if current_infantry['prerequisite'] == 'unitlock' and value[-2:] == 'ai' and value[:-2] in rulesmd_value:
            return None
        
        # 初始化owners
        owners = set(current_infantry.get('owner', '').split(',')) if current_infantry.get('owner') else set()
        speical_flag = 'common'
    
        side = get_side(value)
        if side is None:
            return None
        elif len(side) == 1:
            if side[0] in sides:
                owners &= sides[side[0]]
                if len(owners) == 0:
                    owners = sides[side[0]].copy()
            else:
                owners = set(side)
        else:
            owners = owner_all_countries.copy()
            speical_flag = 'mixtech'
        

        if 'requiredhouses' in current_infantry: # 独有
            requiredhouses = set(current_infantry['requiredhouses'].split(','))
            owners &= requiredhouses
        if 'forbiddenhouses' in current_infantry: # 禁用
            forbiddenhouses  = set(current_infantry['forbiddenhouses'].split(','))
            owners -= forbiddenhouses 

        # 初始化flag
        
        if any(k in current_infantry for k in [
            'requiresstolenalliedtech',
            'requiresstolenthirdtech',
            'requiresstolensoviettech'
        ]):
            speical_flag = 'stolen'
        if 'cahero' in current_infantry['prerequisite']: # 酒馆英雄单位
            owners=owner_all_countries.copy()
            speical_flag = 'herobar'
        if len(owners) == 1:
            speical_flag = 'special'
        
        if current_infantry['prerequisite'] == 'unitlock': # 空降单位/秘密科技单位
            if SecretInfantries is not None and value in SecretInfantries:
                speical_flag = 'secrettech'
                owners = owner_all_countries.copy()
            elif drop_infantries is not None and value in drop_infantries:
                speical_flag = 'drop'
                owners = set(drop_infantries[value])
            else:
                speical_flag = 'unknown' # 未知单位，无法建造？
                owners = set()
        # # 处理建筑
        # if map_key == 'building':
        #     side = get_side(value)
        #     if side is None:
        #         pass
        #     elif side == 'all':
        #         pass
        #     elif side in sides:
        #         owners &= sides[side]
        #     else: # 可能是地方武装啥的，暂时不做任何处理
        #         owners = set({side})
        if map_key == 'vehicle':
            if 'caresc' in current_infantry['prerequisite']:
                speical_flag = 'resc'
        for owner in owners:
            if owner not in remapped_value:
                continue
            if value not in remapped_value[owner][map_key]:
                remapped_value[owner][map_key][value] = {
                    'id': index, 
                    'name': csf_info['text'], 
                    'level':speical_flag,
                    'num': []
                }
        return owners

    allcountries = rulesmd_value['countries']
    sides = rulesmd_value['sides']
    sides = {key: set(value.split(',')) for key, value in sides.items()}
    infantrys = rulesmd_value['infantrytypes'] 
    vehicles = rulesmd_value['vehicletypes'] 
    aircrafts = rulesmd_value['aircrafttypes'] 
    buildings = rulesmd_value['buildingtypes']
    SecretInfantries = rulesmd_value['general']['secretinfantry'].split(',')
    SecretUnits = rulesmd_value['general']['secretunits'].split(',')

    drop_infantries = {}
    drop_vehicles = {}

    owner_all_countries = set([value for value in allcountries.values()])
    remapped_value = {}
    for key, value in allcountries.items():
        remapped_value[value] = {'id': key, 'infantry': {}, 'vehicle': {}, 'aircraft': {}, 'building': {}, 'money': []}
    
    index = 1
    for key, value in buildings.items():
        owners = check_one(value, None, None, map_key='building')
        index += 1
        if owners is None:
            continue
        # 额外操作，检查该建筑是否有超级武器，如果有超级武器，需要看是否是空降，更新drop_infantries中的信息
        superweapon_labels = ['superweapon', 'superweapon2']
        for label in superweapon_labels:
            if label not in rulesmd_value[value]:
                continue
            superweapon_name = rulesmd_value[value][label]
            if 'drop' not in superweapon_name or 'special' not in superweapon_name:
                continue
            superweapon = rulesmd_value[superweapon_name]
            if 'dropinf' in superweapon:
                dropinfs = superweapon['dropinf'].split(',')
                for dis in dropinfs:
                    if dis not in drop_infantries:
                        drop_infantries[dis] = owners
                    else:
                        for ow in owners:
                            if ow not in drop_infantries[dis]:
                                drop_infantries[dis].add(ow)
            if 'dropunits' in superweapon:
                dropunits = superweapon['dropunits'].split(',')
                for dis in dropunits:
                    if dis not in drop_vehicles:
                        drop_vehicles[dis] = owners
                    else:
                        for ow in owners:
                            if ow not in drop_vehicles[dis]:
                                drop_vehicles[dis].add(ow)

    index = 1
    for key, value in infantrys.items():
        owners = check_one(value, SecretInfantries, drop_infantries)
        index += 1

    index = 1
    for key, value in vehicles.items():
        if value == 'mxtnk':
            a = 3
        owners = check_one(value, SecretUnits, drop_vehicles, map_key='vehicle') 
        index += 1
    
    index = 1
    for key, value in aircrafts.items():
        owners = check_one(value, SecretInfantries, drop_infantries, map_key='aircraft')
        index += 1
    return remapped_value


def get_heros_info(rule, art, csf):
    herosdicts = {}
    all_infantry_types = rule['infantrytypes']
    for infantry_key in all_infantry_types:
        infantry_name = all_infantry_types[infantry_key]
        ini_info = rule[infantry_name]
        if 'armor' in ini_info and ini_info['armor'] == 'heroinf':
            if 'image' not in ini_info:
                art_info = art[infantry_name]
            else:
                art_info = art[rule[infantry_name]['image']]
            if 'cameo' not in art_info:
                logging.error(f'{infantry_name}的图鉴信息中缺少cameo字段')
                continue
            cameo_name = art_info['cameo']
            UIName = ini_info['uiname']
            UIName = UIName.split(':')[-1]
            csfname = f'name:{UIName}'
            csf_info = csf[csfname]
            herosdicts[infantry_name] = {'ID': infantry_name, 'name': csf_info['text'], 'cameo': cameo_name}
    return herosdicts


def get_shp_image(mix, icon_name):
    if icon_name == 'tanyicon':
        shp = mix.findshp_fromfile('image/kbn/othershp/tanyicon.shp')
    else:
        shp = mix.findshp(icon_name + '.shp')
    frame = shp["frames"][0]
    img = Image.frombytes("P", (shp["width"], shp["height"]), frame)
    img.putpalette(pal)
    img = img.convert("RGB")   
    img = np.array(img)
    return img

def get_rgba_frame(path):
    if not os.path.exists(path):
        return None
    rgb_path, mask_path = os.path.join(path, 'rgb.mp4'), os.path.join(path, 'mask.mp4')
    if not os.path.exists(rgb_path) or not os.path.exists(mask_path):
        return None
    rgb_cap = cv2.VideoCapture(rgb_path)
    mask_cap = cv2.VideoCapture(mask_path)
    rgbas = []
    while True:
        ret1, rgb = rgb_cap.read()
        ret2, mask = mask_cap.read()
        if not ret1 or not ret2:
            break
        if mask.ndim == 3:
            mask = mask[:, :, 0]
        rgb = cv2.cvtColor(rgb, cv2.COLOR_BGR2RGB)
        rgba = np.dstack((rgb, mask))
        rgbas.append(rgba)
    return rgbas


def parse_ini_to_dict(file_path):
    result = {}
    current_section = None

    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()

            # 跳过空行 / 注释
            if not line or line.startswith(";"):
                continue

            # ===== 处理 [Section] =====
            if line.startswith("[") and line.endswith("]"):
                current_section = line[1:-1]
                result[current_section] = {}
                continue

            # ===== 处理 key=value =====
            if "=" in line and current_section:
                key, value = line.split("=", 1)

                key = key.strip()
                value = value.strip()

                # ---- 如果包含逗号 → list ----
                if "," in value:
                    value = [v.strip() for v in value.split(",")]
                
                result[current_section][key] = value

    return result