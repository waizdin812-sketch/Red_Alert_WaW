import os
from launcher_lib.core.performance_diagnostics import slow_stage
import time
import logging
import threading
import psutil
from launcher_lib.utils.game_process import is_game_process_running
try:
    from launcher_lib.core.logger import log_info, log_error, log_warning
except ImportError:
    def log_info(msg, force=False): logging.info(msg)
    def log_error(msg): logging.error(msg)
    def log_warning(msg): logging.warning(msg)


MANIFEST_FILENAME = 'manifest.json'

pal = None  # cameo.pal 调色板，通过 set_context 注入，不再从本地文件加载
window = None
SCALE_FACTOR = 1


def set_context(window_obj=None, scale_factor=None, cameo_pal=None):
    """Set module-level context objects used by helper functions."""
    global window, SCALE_FACTOR, pal
    if window_obj is not None:
        window = window_obj
    if scale_factor is not None:
        SCALE_FACTOR = scale_factor
    if cameo_pal is not None:
        pal = cameo_pal



def file_sha256(filepath):
    """计算文件的 SHA256 哈希值，返回十六进制字符串"""
    import hashlib
    h = hashlib.sha256()
    try:
        with open(filepath, 'rb') as f:
            while True:
                chunk = f.read(1 << 18)  # 256KB
                if not chunk:
                    break
                h.update(chunk)
        return h.hexdigest()
    except Exception as e:
        log_error(f'[helpers.py] file_sha256: 计算失败 {filepath} - {e}')
        logging.error(f'file_sha256 计算失败: {filepath}, {e}')
        return None


def save_manifest(temp_path, all_names, version):
    """在 temp_path 下生成 manifest.json，记录每个已安装文件的 SHA256
    
    参数:
        temp_path: 缓存目录路径（如 .temp/release/ 或 .temp/test/）
        all_names: 文件名列表（不含版本后缀）
        version: 当前版本号
    """
    manifest = {}
    for name in all_names:
        # 版本 manifest 必须来自缓存原文件，不能读取可能已经被补丁修改的根目录。
        cached_file = os.path.join(temp_path, f'{name}_{version}')
        if not os.path.isfile(cached_file):
            raise IOError(f'安装清单缺少文件: {cached_file}')
        sha = file_sha256(cached_file)
        if not sha:
            raise IOError(f'无法校验安装文件: {cached_file}')
        manifest[name] = sha
    
    manifest_path = os.path.join(temp_path, MANIFEST_FILENAME)
    try:
        import json
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump({'version': version, 'files': manifest}, f, ensure_ascii=False, indent=2)
        log_info(f'[helpers.py] save_manifest: 已生成文件清单 {manifest_path}，共 {len(manifest)} 个文件', force=True)
        logging.info(f'已生成文件清单 {manifest_path}，共 {len(manifest)} 个文件')
    except Exception as e:
        log_error(f'[helpers.py] save_manifest: 写入失败 - {e}')
        logging.error(f'save_manifest 写入失败: {e}')
        raise


def ensure_base_manifest(base_list_path, base_dir, manifest_dir):
    """根据发布时维护的 A 文件名清单生成一次干净基线 manifest。"""
    import json
    os.makedirs(manifest_dir, exist_ok=True)
    manifest_path = os.path.join(manifest_dir, MANIFEST_FILENAME)
    if os.path.exists(manifest_path):
        return manifest_path
    files = {}
    if not os.path.exists(base_list_path):
        logging.warning('A 文件清单不存在: %s', base_list_path)
        return None
    with open(base_list_path, 'r', encoding='utf-8') as stream:
        names = [line.strip().replace('\\', '/') for line in stream
                 if line.strip() and not line.lstrip().startswith('#')]
    for name in names:
        path = os.path.join(base_dir, name.replace('/', os.sep))
        if os.path.isfile(path):
            digest = file_sha256(path)
            if digest:
                files[name] = digest
        else:
            logging.warning('A 文件不存在，未写入 manifest: %s', path)
    with open(manifest_path, 'w', encoding='utf-8') as stream:
        json.dump({'schema': 1, 'kind': 'base', 'files': files}, stream,
                  ensure_ascii=False, indent=2)
    return manifest_path


def load_manifest(temp_path):
    """读取 temp_path 下的 manifest.json，返回 {文件名: sha256} 字典
    
    如果文件不存在或解析失败，返回空字典。
    """
    manifest_path = os.path.join(temp_path, MANIFEST_FILENAME)
    if not os.path.exists(manifest_path):
        return {}
    try:
        import json
        with open(manifest_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data.get('files', {})
    except Exception as e:
        log_error(f'[helpers.py] load_manifest: 读取失败 - {e}')
        logging.error(f'load_manifest 读取失败: {e}')
        return {}


class DatReader():
    MAX_RECORDS = 10

    def __init__(self, key=b"wawisverygood", secret="wawisverygoodcc"):
        self.key = key
        self.secret = secret

    @classmethod
    def keep_latest_records(cls, records):
        """Keep only the ten newest match records, oldest first on ties."""
        if len(records) <= cls.MAX_RECORDS:
            return list(records)

        from datetime import datetime

        def _sort_key(item):
            value = item.get('start_game_time', '') if isinstance(item, dict) else ''
            try:
                return datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
            except (TypeError, ValueError):
                return datetime.min

        return sorted(records, key=_sort_key)[-cls.MAX_RECORDS:]
    
    def xor_encrypt(self, data: bytes, key: bytes) -> bytes:
        return bytes([b ^ key[i % len(key)] for i, b in enumerate(data)])
    
    def xor_decrypt(self, data: bytes, key: bytes) -> bytes:
        return self.xor_encrypt(data, key)

    def load_dat(self, path: str):
        import hashlib, json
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
        import hashlib, json
        raw = json.dumps(data, sort_keys=True).encode()
        # 签名（防篡改）
        signature = hashlib.sha256(raw + self.secret.encode()).hexdigest()
        package = {
            "data": data,
            "sig": signature
        }
        package_bytes = json.dumps(package).encode()
        package_bytes = self.xor_encrypt(package_bytes, self.key)
        # 原子写入：先写临时文件，再重命名，防止断电/崩溃损坏原文件
        tmp_path = path + '.tmp'
        with open(tmp_path, "wb") as f:
            f.write(package_bytes)
        os.replace(tmp_path, path)  # 原子操作（Linux）/ 近似原子（Windows）
    
    def write_dat(self, data: dict, input_path: str):
        if os.path.exists(input_path):
            init_data = self.load_dat(input_path)
            # 去重：如果相同 start_game_time 的记录已存在，跳过写入
            new_start_time = data.get('start_game_time', '')
            if new_start_time:
                for existing in init_data:
                    if existing.get('start_game_time', '') == new_start_time:
                        logging.warning(f'[helpers.py] write_dat: 重复战绩已跳过 start_game_time={new_start_time}')
                        trimmed = self.keep_latest_records(init_data)
                        if len(trimmed) < len(init_data):
                            self.save_dat(trimmed, input_path)
                        return
            init_data.append(data)
            init_data = self.keep_latest_records(init_data)
            self.save_dat(init_data, input_path)  
        else:
            self.save_dat([data], input_path)  
        return

    def write_json(self, data: dict, input_path: str):
        import json
        if os.path.exists(input_path):
            with open(input_path, "r", encoding="utf-8") as f:
                init_data = json.load(f)
            # 去重：如果相同 start_game_time 的记录已存在，跳过写入
            new_start_time = data.get('start_game_time', '')
            if new_start_time:
                for existing in init_data:
                    if existing.get('start_game_time', '') == new_start_time:
                        logging.warning(f'[helpers.py] write_json: 重复战绩已跳过 start_game_time={new_start_time}')
                        trimmed = self.keep_latest_records(init_data)
                        if len(trimmed) < len(init_data):
                            with open(input_path, "w", encoding="utf-8") as f:
                                json.dump(trimmed, f, ensure_ascii=False, indent=4)
                        return
            init_data.append(data)
            init_data = self.keep_latest_records(init_data)
            with open(input_path, "w", encoding="utf-8") as f:
                json.dump(init_data, f, ensure_ascii=False, indent=4)
        else:
            with open(input_path, "w", encoding="utf-8") as f:
                json.dump([data], f, ensure_ascii=False, indent=4)
        return
    

def _show_copyable_msgbox(title, text, icon=None):
    """显示一个文字可复制的 QMessageBox"""
    from PyQt5.QtWidgets import QMessageBox
    from PyQt5.QtCore import Qt
    if icon is None:
        icon = QMessageBox.Critical
    msg = QMessageBox(icon, title, text)
    msg.setTextInteractionFlags(Qt.TextSelectableByMouse)
    msg.exec_()


def error_msg(errors):
    if isinstance(errors, str):
        _show_copyable_msgbox("启动器崩溃错误", f"{errors}\n遇到问题，无法启动。一般由权限不足或文件缺失导致，请尝试以下方法解决：\n1. 通过'管理员运行'打开\n2. 在杀毒中将游戏安装路径添加信任\n3. 删除并重装游戏，在安装之前，先在杀毒中将安装路径添加信任\n4. 若仍然无法解决，请通过群文件中的导航页，阅读相关说明再尝试")
        logging.error(errors)
    else:
        import traceback
        _show_copyable_msgbox("启动器崩溃错误", f"{traceback.format_exc()}\n遇到问题，无法启动。一般由权限不足或文件缺失导致，请尝试以下方法解决：\n1. 通过'管理员运行'打开\n2. 在杀毒中将游戏安装路径添加信任\n3. 删除并重装游戏，在安装之前，先在杀毒中将安装路径添加信任\n4. 若仍然无法解决，请通过群文件中的导航页，阅读相关说明再尝试")
        logging.error(errors)
        logging.error(traceback.format_exc())


def error_msg2(strings):
    _show_copyable_msgbox('连接失败', str(strings) +
                         '\n请查看 server_error.txt 和启动器日志，确认服务、服务器响应及虚拟网卡状态。')

def copyfile_force(src, dst):
    import stat
    from shutil import copyfile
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
    import stat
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
    from urllib.request import urlopen
    f = urlopen(url)
    out_name = url.split('/')[-1]
    out_path = os.path.join(basepath, out_name)
    local_file = open(out_path, 'wb')
    local_file.write(f.read())
    local_file.close()


@slow_stage('launcher.manifest_fetch')
def get_url(url, basepath):
    from urllib.request import urlretrieve
    def report(count, blockSize, totalSize):
        percent = int(count*blockSize*100/totalSize)
    out_name = url.split('/')[-1]
    out_path = os.path.join(basepath, out_name)
    urlretrieve(url, out_path, reporthook=report)


def check_log_file(lines):
    import re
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
    import subprocess
    command = "netsh advfirewall show allprofiles"
    result = subrun(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, shell=True)
    # result = subrun(command, stdout=subprocess.PIPE,
    #                         stderr=subprocess.PIPE, text=True, shell=True)
    try:
        output = result.stdout
        output = output.split('\n')
        states = [line.upper() for line in output if 'OFF' in line.upper() or ' ON' in line.upper()]
        if states:
            return not any(' ON' in line or line.strip().endswith('ON') for line in states)
    except:
        output = None
        return False
    for line in output:
        if 'State' in line and 'OFF' in line or '状态' in line and '关闭' in line:
            return True
    return False


# 检查IP配置
def show_ip_config():
    import subprocess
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
    import subprocess
    process = subprocess.Popen(command)
    return process


# subprocess.run一个命令
def subrun(command, stdout=None, stderr=None, text=None, shell=False):
    result = None
    success = False
    # CREATE_NO_WINDOW：在 PyInstaller -w（无控制台）模式下，
    # 防止调用子进程时弹出黑色命令行窗口
    CREATE_NO_WINDOW = 0x08000000
    for ec in (None,):
        try:
            import subprocess
            result = subprocess.run(command, stdout=stdout,
                            stderr=stderr, text=False, shell=shell,
                            creationflags=CREATE_NO_WINDOW)
            success = True
        except Exception as e:
            pass
        if success:
            break
    if text and result is not None:
        for attr in ('stdout', 'stderr'):
            value = getattr(result, attr, None)
            if isinstance(value, bytes):
                decoded = None
                for encoding in ('utf-8', 'gbk', 'gb18030'):
                    try:
                        decoded = value.decode(encoding)
                        break
                    except UnicodeDecodeError:
                        continue
                setattr(result, attr, decoded if decoded is not None else value.decode('gb18030', errors='replace'))
    return result


# 终止某个exe命令
def terminate_exe(exe_name):
    import psutil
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
    import psutil
    try:
        pl = psutil.pids()
        for pid in pl:
            try:
                if psutil.Process(pid).name() == process_name:
                    return pid
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                # 遍历过程中进程消失或无权限，跳过该进程，不影响整体遍历
                continue
    except Exception as e:
        logging.error(e)
    return None


def proc_exist_list(process_name):
    import psutil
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
    """Compatibility wrapper for the shared game-process detector."""
    return is_game_process_running(
        process_names=('gamemd.exe', 'YURI.exe', 'Ra2md.exe'))


# 获取带IPV4地址的网络适配器【正在连接中的】
def get_adapter_names_and_ipv4():
    import re, subprocess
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


def adapter_has_ipv4(adapter_name, expected_ip, adapters=None):
    """Return whether one named adapter currently owns the exact IPv4 address."""
    if not adapter_name or not expected_ip:
        return False
    if adapters is None:
        adapters = get_adapter_names_and_ipv4()
    info = adapters.get(adapter_name, {})
    return str(info.get('ip', '')).strip() == str(expected_ip).strip()


def wait_for_edge_address(adapter_name, prefix, log_path, timeout=45, interval=0.5):
    """Wait for the selected adapter AND the current edge log to agree."""
    import re
    deadline = time.monotonic() + timeout
    last_ip = ''
    while True:
        last_ip = get_adapter_ipv4(adapter_name)
        if last_ip.startswith(prefix + '.'):
            try:
                with open(log_path, 'r', encoding='utf-8', errors='replace') as stream:
                    addresses = re.findall(r'\[ip=(\d+\.\d+\.\d+\.\d+)\]', stream.read())
                if last_ip in addresses:
                    logging.info('[EdgeConnect] ready adapter=%s ip=%s', adapter_name, last_ip)
                    return last_ip
            except OSError:
                pass
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            logging.error('[EdgeConnect] timeout=%ss adapter=%s ip=%s prefix=%s log=%s',
                          timeout, adapter_name, last_ip, prefix, log_path)
            return None
        time.sleep(min(interval, remaining))


def get_adapter_ipv4(adapter_name, adapters=None):
    """Return the current IPv4 on one named adapter, or an empty string."""
    if not adapter_name:
        return ''
    if adapters is None:
        adapters = get_adapter_names_and_ipv4()
    return str(adapters.get(adapter_name, {}).get('ip', '')).strip()


def is_supported_virtual_adapter(info):
    """Return whether an adapter is a virtual device supported by edge.exe."""
    description = str(info.get('name', '')).strip().lower()
    return (
        description.startswith(('tap', 'tun'))
        or description == 'ngnclient adapter'
    )


def virtual_adapter_priority(info):
    """Order supported adapters as TAP, TUN, then NGNClient."""
    description = str(info.get('name', '')).strip().lower()
    if description.startswith('tap'):
        return 0
    if description.startswith('tun'):
        return 1
    return 2


def select_available_virtual_adapter(adapters):
    """Return one unused supported virtual adapter and the occupied adapters."""
    candidates = []
    occupied = []
    for adapter_name, info in adapters.items():
        if not is_supported_virtual_adapter(info):
            continue

        ip = str(info.get('ip', '')).strip()
        # An adapter with a configured IPv4 may be owned by another edge instance.
        if ip and not ip.startswith('169.254.') and ip != '0.0.0.0':
            occupied.append(adapter_name)
        else:
            candidates.append(adapter_name)

    candidates.sort(key=lambda name: (virtual_adapter_priority(adapters[name]), name))
    occupied.sort()
    return (candidates[0] if candidates else None), candidates, occupied


def nssm_set_app_parameters_command(service_name, app_parameters):
    """Keep edge parameters as one NSSM value so quoted device names survive."""
    return ['nssm', 'set', service_name, 'AppParameters', app_parameters]


def get_adapter_names_and_ipv4_origin():
    import re, subprocess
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
    import subprocess
    release_command = f"ipconfig /release {adapter_name}"
    res = subrun(release_command, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, shell=True)
    logging.info(res.stdout)


def _cleanup_edge_resources(service_name, adapter_name):
    """Run the blocking Windows commands for one launcher instance."""
    if service_name:
        try:
            subrun(f'nssm stop {service_name}', text=True, shell=True)
            removed = subrun(f'nssm remove {service_name} confirm', text=True, shell=True)
            if removed.returncode != 0:
                subrun(f'sc delete {service_name}', text=True, shell=True)
            logging.info(f'已停止并删除当前联机服务 {service_name}')
        except Exception as exc:
            logging.warning(f'清理当前联机服务 {service_name} 失败: {exc}')

    if adapter_name:
        try:
            subrun(f'netsh interface ipv4 set address "{adapter_name}" dhcp',
                   text=True, shell=True)
            logging.info(f'已释放当前联机网卡 {adapter_name}')
        except Exception as exc:
            logging.warning(f'释放当前联机网卡 {adapter_name} 失败: {exc}')


def _current_edge_resource_names(server_name=None):
    """Snapshot this launcher instance's n2n service and adapter names."""
    if window is None:
        return None, None
    service_name = getattr(window, '_edge_service_name', None)
    if not service_name and server_name:
        service_name = window.get_server_name(server_name)
    if service_name and getattr(window, 'online_server_level', 0) != 0:
        service_name = service_name + '_' + str(window.online_server_level)
    return service_name, getattr(window, '_edge_adapter_name', None)


def cleanup_current_edge_resources(server_name=None):
    """Stop/delete only this launcher instance's n2n service and adapter."""
    if window is None:
        return
    service_name, adapter_name = _current_edge_resource_names(server_name)
    _cleanup_edge_resources(service_name, adapter_name)
    window._edge_service_name = None
    window._edge_adapter_name = None
    window.online_server_level = 0


def prepare_current_edge_adapter(virtual_ip_mapping=None):
    """Release this session's previous resources before selecting a device."""
    cleanup_current_edge_resources()
    if window is not None:
        window.n2n_ip = None
    for attempt in range(6):
        selected = init_adapters_ip(virtual_ip_mapping)
        if selected:
            return selected
        if attempt < 5:
            time.sleep(0.2)
    return None


def cleanup_current_edge_resources_for_close(server_name=None):
    """Release n2n resources after the launcher window has begun closing.

    This variant is intentionally asynchronous.  Other callers use the
    synchronous cleanup_current_edge_resources() so their existing ordering
    guarantees remain unchanged.
    """
    if window is None:
        return None
    service_name, adapter_name = _current_edge_resource_names(server_name)
    window._edge_service_name = None
    window._edge_adapter_name = None
    window.online_server_level = 0
    worker = threading.Thread(
        target=_cleanup_edge_resources,
        args=(service_name, adapter_name),
        name='EdgeCloseCleanup',
        daemon=False,
    )
    worker.start()
    logging.info('已在后台启动当前联机资源清理 service=%s adapter=%s',
                 service_name, adapter_name)
    return worker


# 清除当前启动器的 edge.exe / NSSM 服务
def terminate_edge_process_gracefully(server_name):
    cleanup_current_edge_resources(server_name)


# 初始化相关适配器[虚拟网卡]的ip[清空]
def init_adapters_ip(virture_ip_mapping):
    def stop_server(server_name):
        import subprocess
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
    selected, candidates, occupied = select_available_virtual_adapter(adapter_names)
    if selected:
        logging.info(f'本次 edge 选择空闲虚拟网卡: {selected}; 空闲={candidates}; 已配置={occupied}')
        return selected
    logging.warning(f'未检测到空闲 TAP/TUN/NGNClient 网卡；已配置/可能占用={occupied}')
    return None

    # 旧的全局清理逻辑保留在下方仅作历史参考，不再执行。
    adapter_names = get_adapter_names_and_ipv4()
    adapter_tobe_init = []
    adapter_save_path = window.paths.adapters_txt if window else '.temp/adapters.txt'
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
                url = window.paths.url_tap_windows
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


def reset_all_network_resources():
    """启动器退出时执行的全局联机资源清理。

    该操作会停止已知 WAW edge 服务，并将所有 TAP/TUN 网卡恢复为 DHCP。
    仅由主启动器关闭流程调用；联机启动阶段不调用，避免破坏同机其他实例。
    """
    import subprocess

    def stop_service(name):
        try:
            result = subrun(f'nssm status {name}', stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, shell=True)
            if 'SERVICE_RUNNING' in result.stdout or 'SERVICE_PAUSED' in result.stdout:
                subrun(f'nssm stop {name}', shell=True)
                logging.info(f'退出清理：已停止联机服务 {name}')
        except Exception as exc:
            logging.warning(f'退出清理：停止服务 {name} 失败 - {exc}')

    try:
        if window is not None:
            for key in window.online_mapping:
                base = window.get_server_name(key)
                stop_service(base)
                for level in range(1, 5):
                    stop_service(f'{base}_{level}')
    except Exception as exc:
        logging.warning(f'退出清理：扫描联机服务失败 - {exc}')

    try:
        adapters = get_adapter_names_and_ipv4()
        for adapter_name, info in adapters.items():
            description = str(info.get('name', ''))
            if description.lower().startswith(('tap', 'tun')):
                subrun(f'netsh interface ipv4 set address "{adapter_name}" dhcp',
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       text=True, shell=True)
                logging.info(f'退出清理：已重置虚拟网卡 {adapter_name}')
    except Exception as exc:
        logging.warning(f'退出清理：重置虚拟网卡失败 - {exc}')


# 获取edge.exe当前使用的网卡信息
def get_n2n_interface(ip):
    adapter_save_path = window.paths.adapters_txt if window else '.temp/adapters.txt'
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
        import subprocess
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
    import subprocess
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
def establish_server(server_name, server_ip, level=0, adapter_name=None):
    import random, subprocess
    log_info(f'[helpers.py] establish_server: 建立联机服务 server_name={server_name} server_ip={server_ip} level={level}', force=True)
    if level == 4:
        log_error('[helpers.py] establish_server: 已达最大重试次数(4)，联机失败')
        return -1
    if level != 0:
        window.online_server_level = level
    base_server_name = window.get_server_name(server_name)
    # Track the selected device even if service configuration/start raises.
    if adapter_name:
        window._edge_adapter_name = adapter_name
    service_name = getattr(window, '_edge_service_name', None)
    if not service_name:
        # Keep the NSSM service name stable and compatible with the original
        # launcher (for example, SJZHWAW3). The player/session identifier is
        # already randomized in AppParameters below.
        service_name = base_server_name
        window._edge_service_name = service_name
    server_name = service_name
    AppDirectory = window.realpath
    Application_path = os.path.join(AppDirectory, 'edge.exe')

    random_number = str(int(10000000 * random.random())) + str(int(9999 * random.random()))

    name = window.player_id.replace(' ', '')
    # AppParameters = f'-c SJZHBCM1 -l {server_ip} -d "本地连接" -x 1 -I "{name}_{random_number}" -E -z2'
    device_arg = f' -d "{adapter_name}"' if adapter_name else ''
    AppParameters = f'-c SJZHBCM1 -l {server_ip}{device_arg} -x 1 -I "{name}_{random_number}" -E -z2'

    if base_server_name.startswith('SJZHWAW2_'):
        AppParameters = f'-c SJZHBCM2 -l {server_ip}{device_arg} -x 1 -I "{name}_{random_number}" -E -z2'
    elif base_server_name.startswith('SJZHWAW3_'):
        AppParameters = f'-c SJZHBCM3 -l {server_ip}{device_arg} -x 1 -I "{name}_{random_number}" -E -z2'
    elif base_server_name.startswith('SJZHWAW4_'):
        AppParameters = f'-c SJZHBCM4 -l {server_ip}{device_arg} -x 1 -I "{name}_{random_number}" -E -z2'
    logging.info(f'联机命令：edge {AppParameters}')
    AppStdout = os.path.join(AppDirectory, 'server_error.txt')
    logging.info(f'联机日志输出路径：{AppStdout}')
    AppEnvironmentExtra = 'PATH=C:\Windows\System32'
    runcmd1 = f'nssm install {server_name} edge.exe Application {Application_path} AppDirectory {AppDirectory} AppParameters {AppParameters}'
    runcmd_application = f'nssm set {server_name} Application "{Application_path}"'
    runcmd_directory = f'nssm set {server_name} AppDirectory "{AppDirectory}"'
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
        level = establish_server(server_name + f'_{level}', server_ip, level, adapter_name=adapter_name)
        if level == -1:
            logging.critical('联机失败')
        else:
            logging.info('联机服务启动请求已提交，等待虚拟IP验证')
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
    runcmd6 = nssm_set_app_parameters_command(server_name, AppParameters)
    # A service is system-wide, unlike the copied launcher directory. Refresh
    # all per-instance fields on every launch before starting it.
    subrun(runcmd_application, shell=True)
    subrun(runcmd_directory, shell=True)
    subrun(runcmd2, shell=True)
    subrun(runcmd3, shell=True)
    subrun(runcmd4, shell=True)
    subrun(runcmd6)
    runcmd5 = f'nssm start {server_name}'
    logging.info('正在开启服务')
    runres = subrun(runcmd5, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, shell=True)
    logging.info('[EdgeConnect] service start returncode=%s stdout=%s stderr=%s',
                 runres.returncode, runres.stdout, runres.stderr)
    if runres.returncode != 0 and ('系统找不到指定的文件' in runres.stderr or '无法启动服务' in runres.stderr): # 发生过文件错位问题
        subrun(removecmd2, shell=True)
        level += 1
        logging.info('检测到系统存在残余旧服务导致无法启动，正在重新开启服务')
        res = establish_server(server_name + f'_{level}', server_ip, level, adapter_name=adapter_name)
        if res == -1:
            logging.critical('联机失败')
        return res
    else:
        logging.info('联机服务启动请求已提交，等待虚拟IP验证')
        window._edge_adapter_name = adapter_name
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
        from ctypes import windll
        return windll.shell32.IsUserAnAdmin()
    except Exception as e:
        logging.critical(repr(e))
        logging.error('申请管理员权限失败....')
        return False


def get_unit_name_mapping(rulesmd_value, csf_value):
    """根据 rulesmd_value 和 csf_value 构建单位ID到中文名称的映射表
    
    遍历所有步兵、坦克、空军、建筑类型，从 rulesmd 中读取 uiname，
    再从 csf 中查找对应的中文名称。
    
    参数:
        rulesmd_value: 从 mix 文件中解析出的 rulesmd.ini 字典
        csf_value: 从 mix 文件中解析出的 ra2md.csf 字典
    
    返回:
        dict: {单位ID(小写): 中文名称}，例如 {'mtnk': '灰熊坦克', 'e1': '盟军大兵'}
    """
    if rulesmd_value is None or csf_value is None:
        return {}
    name_mapping = {}
    type_keys = ['infantrytypes', 'vehicletypes', 'aircrafttypes', 'buildingtypes']
    
    for type_key in type_keys:
        if type_key not in rulesmd_value:
            continue
        types_dict = rulesmd_value[type_key]
        for _, unit_id in types_dict.items():
            if unit_id not in rulesmd_value:
                continue
            unit_info = rulesmd_value[unit_id]
            if 'uiname' not in unit_info:
                continue
            ui_name = unit_info['uiname']
            ui_name = ui_name.split(':')[-1]
            csf_key = f'name:{ui_name}'
            if csf_key in csf_value:
                name_mapping[unit_id.lower()] = csf_value[csf_key]['text']
            else:
                # 没有中文名就用ID本身
                name_mapping[unit_id.lower()] = unit_id
    
    return name_mapping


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


def get_name_from_id(unit_id, rule, csf):
    """根据单位ID从规则和CSF中获取对应的中文名称
    
    参数:
        unit_id: 单位 ID（如 'mtnk', 'anna', 'e1'）
        rule: 从 rulesmd.ini 解析出来的字典
        csf: 从 ra2md.csf 解析出来的字典
    
    返回:
        str: 单位的中文名称；如果查询失败，返回原始 unit_id
    """
    if unit_id not in rule:
        return unit_id
    
    unit_info = rule[unit_id]
    if 'uiname' not in unit_info:
        return unit_id
    
    # 从 uiname 提取关键字（uiname 通常格式为 "category:keyword"）
    ui_name = unit_info['uiname'].split(':')[-1]
    csf_key = f'name:{ui_name}'
    
    if csf_key not in csf:
        return unit_id
    
    try:
        return csf[csf_key]['text']
    except (KeyError, TypeError):
        return unit_id


def get_heros_info(rule, art, csf):
    # mix 文件未就绪（首次下载前）时直接返回空字典，避免 NoneType 报错
    if rule is None or art is None or csf is None:
        logging.warning('[helpers.py] get_heros_info: mix 数据未就绪（rule/art/csf 为 None），返回空字典')
        return {}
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


def get_shp_image(mix, icon_name, mix_lang=None, mix_cameomd=None):
    """从 mix 中获取 shp 图标图像
    
    查找优先级：
    1. mix (expandmd95.mix) 中查找
    2. mix_lang (language.mix 的 cameo.mix) 中查找
    3. mix_cameomd (langmd.mix 的 cameomd.mix) 中查找
    
    参数:
        mix: 主 MixReader 实例 (expandmd95.mix)
        icon_name: 图标名称 (不含 .shp 后缀)
        mix_lang: 备选 MixReader 实例 (language.mix 中的 cameo.mix)，可选
        mix_cameomd: 备选 MixReader 实例 (langmd.mix 中的 cameomd.mix)，可选
    """
    from PIL import Image
    import numpy as np
    shp = mix.findshp(icon_name + '.shp') if mix else None
    if shp is None and mix_lang is not None:
        shp = mix_lang.findshp(icon_name + '.shp')
    if shp is None and mix_cameomd is not None:
        shp = mix_cameomd.findshp(icon_name + '.shp')
    if shp is None:
        log_warning(f'[helpers.py] get_shp_image: 未找到图标 {icon_name}.shp')
        logging.warning(f'未找到图标 {icon_name}.shp')
        return None
    frame = shp["frames"][0]
    img = Image.frombytes("P", (shp["width"], shp["height"]), frame)
    if pal is None:
        log_warning('[helpers.py] get_shp_image: cameo.pal 未加载，无法渲染图标')
        return None
    img.putpalette(pal)
    img = img.convert("RGB")   
    img = np.array(img)
    return img

def get_shp_sequence_image(unit_id, mix_list, artmd_value, rulesmd_value, pal_data=None):
    """从步兵序列 SHP 中提取前 8 帧（8 个方向），拼成 3×3 九宫格图（中间留空）

    RA2 步兵 SHP 序列的帧排列：每 8 帧为一组，对应 8 个方向。
    方向顺序（RA2 标准）：北、东北、东、东南、南、西南、西、西北
    九宫格布局：
        [西北] [北]  [东北]
        [西]   [空]  [东]
        [西南] [南]  [东南]

    参数:
        unit_id: 单位 ID（如 'e1'）
        mix_list: MixReader 实例列表，按优先级排列，依次查找
        artmd_value: artmd.ini 解析字典
        rulesmd_value: rulesmd.ini 解析字典
        pal_data: 调色板数据，长度 768 的扁平列表 [r,g,b,...]（unittem.pal）。
                  若为 None 则无法渲染，返回 None。

    返回:
        numpy.ndarray: RGBA 格式的拼接图像，失败返回 None
    """
    import numpy as np
    if not mix_list or not unit_id:
        return None

    # 必须有调色板才能渲染
    if pal_data is None or len(pal_data) < 768:
        return None

    # 将调色板转为 numpy 数组，形状 (256, 3)，方便向量化查表
    pal_np = np.array(pal_data, dtype=np.uint8).reshape(256, 3)

    # 获取模型名称：优先使用 rulesmd 中的 image 字段，否则用 unit_id 本身
    unit_info = rulesmd_value.get(unit_id, {})
    image_name = unit_info.get('image', unit_id)

    # 在多个 mix 中查找步兵序列 SHP
    shp_data = None
    shp_filename = image_name + '.shp'
    for mix in mix_list:
        if mix is None:
            continue
        shp_data = mix.find_shplist(shp_filename)
        if shp_data is not None:
            break

    if shp_data is None:
        return None

    frames = shp_data.get('frames', [])
    canvas_w = shp_data.get('canvas_width', 0)
    canvas_h = shp_data.get('canvas_height', 0)

    if canvas_w == 0 or canvas_h == 0 or len(frames) < 8:
        return None

    # 将每帧渲染到画布上，生成 RGBA 图像
    # 方向索引：0=北, 1=东北, 2=东, 3=东南, 4=南, 5=西南, 6=西, 7=西北
    # 九宫格位置映射：(行, 列)
    direction_to_grid = {
        0: (0, 1),  # 北 → 上中
        7: (0, 2),  # 东北 → 右上
        6: (1, 2),  # 东 → 右中
        5: (2, 2),  # 东南 → 右下
        4: (2, 1),  # 南 → 下中
        3: (2, 0),  # 西南 → 左下
        2: (1, 0),  # 西 → 左中
        1: (0, 0),  # 西北 → 左上
    }

    # 渲染每帧到画布（numpy 向量化，避免纯 Python 循环）
    rendered_frames = []
    for i in range(8):
        if i >= len(frames) or frames[i] is None:
            rendered_frames.append(None)
            continue

        frame = frames[i]
        fw, fh = frame['width'], frame['height']
        fx, fy = frame['x'], frame['y']
        pixels = frame['pixels']

        # 创建 RGBA 画布（透明背景）
        canvas = np.zeros((canvas_h, canvas_w, 4), dtype=np.uint8)

        pixel_count = fw * fh
        if len(pixels) < pixel_count:
            rendered_frames.append(canvas)
            continue

        # 将像素索引数组化
        idx_arr = np.frombuffer(pixels[:pixel_count], dtype=np.uint8).reshape(fh, fw)

        # 计算目标画布坐标范围（裁剪到画布边界内）
        y0 = max(0, fy)
        y1 = min(canvas_h, fy + fh)
        x0 = max(0, fx)
        x1 = min(canvas_w, fx + fw)
        if y0 >= y1 or x0 >= x1:
            rendered_frames.append(canvas)
            continue

        # 对应的源帧切片
        sy0 = y0 - fy
        sy1 = sy0 + (y1 - y0)
        sx0 = x0 - fx
        sx1 = sx0 + (x1 - x0)
        src_idx = idx_arr[sy0:sy1, sx0:sx1]  # 形状 (H, W)

        # 非透明像素掩码（索引 0 为透明）
        mask = src_idx != 0  # 形状 (H, W)

        # 向量化查表：将调色板索引映射为 RGB
        rgb = pal_np[src_idx]  # 形状 (H, W, 3)

        # 写入画布（仅非透明像素）
        canvas[y0:y1, x0:x1, :3][mask] = rgb[mask]
        canvas[y0:y1, x0:x1, 3][mask] = 255

        rendered_frames.append(canvas)

    # ---- 背景裁切：对每帧找到非透明像素的 bounding box，裁掉纯色背景 ----
    # SHP 素材本身带有蓝/黑等纯色背景，渲染后背景像素 alpha=0（透明），
    # 直接用 alpha 通道做 bounding box 裁切即可。
    cropped_frames = []
    for frame in rendered_frames:
        if frame is None:
            cropped_frames.append(None)
            continue
        alpha = frame[:, :, 3]
        rows = np.any(alpha > 0, axis=1)
        cols = np.any(alpha > 0, axis=0)
        if not rows.any():
            # 全透明帧，保留一个 1×1 空帧占位
            cropped_frames.append(np.zeros((1, 1, 4), dtype=np.uint8))
            continue
        r0, r1 = np.where(rows)[0][[0, -1]]
        c0, c1 = np.where(cols)[0][[0, -1]]
        cropped_frames.append(frame[r0:r1 + 1, c0:c1 + 1])

    # 统一裁切后各帧的最大尺寸，取高宽最大值作为正方形单格边长（保证九宫格为完整正方形）
    valid_sizes = [(f.shape[0], f.shape[1]) for f in cropped_frames if f is not None]
    if not valid_sizes:
        return None
    cell_size = max(max(s[0] for s in valid_sizes), max(s[1] for s in valid_sizes))
    cell_h = cell_size
    cell_w = cell_size

    # 将每帧居中 padding 到统一的 cell_size × cell_size 正方形格子
    padded_frames = []
    for frame in cropped_frames:
        if frame is None:
            padded_frames.append(np.zeros((cell_h, cell_w, 4), dtype=np.uint8))
            continue
        fh, fw = frame.shape[:2]
        pad_top = (cell_h - fh) // 2
        pad_bottom = cell_h - fh - pad_top
        pad_left = (cell_w - fw) // 2
        pad_right = cell_w - fw - pad_left
        padded = np.pad(frame,
                        ((pad_top, pad_bottom), (pad_left, pad_right), (0, 0)),
                        mode='constant', constant_values=0)
        padded_frames.append(padded)

    # 拼接 3×3 九宫格（整体为正方形）
    grid_w = cell_w * 3
    grid_h = cell_h * 3
    result = np.zeros((grid_h, grid_w, 4), dtype=np.uint8)

    for direction, (grid_row, grid_col) in direction_to_grid.items():
        if direction >= len(padded_frames) or padded_frames[direction] is None:
            continue
        y_start = grid_row * cell_h
        x_start = grid_col * cell_w
        result[y_start:y_start + cell_h, x_start:x_start + cell_w] = padded_frames[direction]

    return result


def get_vxl_sequence_image(unit_id, mix_list, artmd_value, rulesmd_value,
                           pal_data=None, pal_path=None, vpl_data=None, vpl_path=None):
    """从坦克/载具 VXL 模型中渲染 8 个方向，拼成 3×3 九宫格图（中间留空）

    自动处理车身、炮塔、炮管（可选）三个部件的合并渲染。

    RA2 坦克 VXL 文件命名规则：
      - 车身: {name}.vxl + {name}.hva
      - 炮塔: {name}tur.vxl + {name}tur.hva
      - 炮管: {name}barl.vxl + {name}barl.hva（可选，部分单位没有）

    九宫格布局（与步兵 SHP 一致）：
        [西北] [北]  [东北]
        [西]   [空]  [东]
        [西南] [南]  [东南]

    参数:
        unit_id: 单位 ID（如 'mtnk'）
        mix_list: MixReader 实例列表，按优先级排列，依次查找
        artmd_value: artmd.ini 解析字典
        rulesmd_value: rulesmd.ini 解析字典
        pal_data: unittem.pal 调色板数据，长度 768 的扁平列表（优先使用，从 mix 中提取）
        pal_path: unittem.pal 文件路径（可选，pal_data 为 None 时才使用）
        vpl_data: 已解析的 voxels.vpl dict（优先使用，从 mix 中提取）
        vpl_path: voxels.vpl 文件路径（可选，vpl_data 为 None 时才使用）

    返回:
        numpy.ndarray: RGBA 格式的拼接图像，失败返回 None
    """
    import numpy as np
    from launcher_lib.utils.basereader import MixReader

    if not mix_list or not unit_id:
        return None

    # 获取模型名称：优先使用 rulesmd 中的 image 字段，否则用 unit_id 本身
    unit_info = rulesmd_value.get(unit_id, {})
    image_name = unit_info.get('image', unit_id)

    # 需要查找的文件
    # 车身（必须）
    body_vxl_name = f'{image_name}.vxl'
    body_hva_name = f'{image_name}.hva'
    # 炮塔（必须，没有炮塔的载具也尝试查找）
    tur_vxl_name = f'{image_name}tur.vxl'
    tur_hva_name = f'{image_name}tur.hva'
    # 炮管（可选）
    barl_vxl_name = f'{image_name}barl.vxl'
    barl_hva_name = f'{image_name}barl.hva'

    # 从多个 mix 中查找所有部件
    vxl_body = None
    hva_body = None
    vxl_tur = None
    hva_tur = None
    vxl_barl = None
    hva_barl = None

    for mix in mix_list:
        if mix is None:
            continue
        # 车身
        if vxl_body is None:
            vxl_body = mix.findvxl(body_vxl_name)
        if hva_body is None:
            hva_body = mix.findhva(body_hva_name)
        # 炮塔
        if vxl_tur is None:
            vxl_tur = mix.findvxl(tur_vxl_name)
        if hva_tur is None:
            hva_tur = mix.findhva(tur_hva_name)
        # 炮管
        if vxl_barl is None:
            vxl_barl = mix.findvxl(barl_vxl_name)
        if hva_barl is None:
            hva_barl = mix.findhva(barl_hva_name)
        # 车身必须找到才有意义；炮塔和炮管找到就停止
        if vxl_body is not None and hva_body is not None:
            if vxl_tur is not None and hva_tur is not None:
                if vxl_barl is not None and hva_barl is not None:
                    break  # 全部找到

    # 车身是必须的
    if vxl_body is None:
        return None

    # 构建 extra_vxls 列表（炮塔 + 炮管）
    extra_vxl_list = []
    if vxl_tur is not None:
        extra_vxl_list.append((vxl_tur, hva_tur))
    if vxl_barl is not None:
        extra_vxl_list.append((vxl_barl, hva_barl))

    # 8 个方向的旋转角度
    # RA2 等距视角下的方向映射：
    # 0°=北, 45°=东北, 90°=东, 135°=东南, 180°=南, 225°=西南, 270°=西, 315°=西北
    direction_angles = {
        0: 0.0,     # 北
        1: 45.0,    # 东北
        2: 90.0,    # 东
        3: 135.0,   # 东南
        4: 180.0,   # 南
        5: 225.0,   # 西南
        6: 270.0,   # 西
        7: 315.0,   # 西北
    }

    # 九宫格位置映射：(行, 列)
    direction_to_grid = {
        5: (0, 1),  # 北 → 上中
        6: (0, 2),  # 东北 → 右上
        7: (1, 2),  # 东 → 右中
        0: (2, 2),  # 东南 → 右下
        1: (2, 1),  # 南 → 下中
        2: (2, 0),  # 西南 → 左下
        3: (1, 0),  # 西 → 左中
        4: (0, 0),  # 西北 → 左上
    }

    # 渲染 8 个方向
    rendered_frames = []
    canvas_size = 128  # 每个方向的画布尺寸
    for i in range(8):
        angle = direction_angles[i]
        try:
            img = MixReader.render_vxl(
                vxl_body,
                limb_index='all',
                canvas_size=canvas_size,
                frame=0,
                rotation_deg=angle,
                hva_result=hva_body,
                extra_vxls=extra_vxl_list if extra_vxl_list else None,
                external_palette=pal_data,
                pal_path=pal_path,
                external_vpl=vpl_data,
                vpl_path=vpl_path,
            )
            if img is not None:
                # PIL Image (RGBA) → numpy array
                frame_arr = np.array(img)
                rendered_frames.append(frame_arr)
            else:
                rendered_frames.append(None)
        except Exception as e:
            logging.warning(f'渲染 VXL {unit_id} 方向 {i} 失败: {e}')
            rendered_frames.append(None)

    # 统计有效帧
    valid_frames = [f for f in rendered_frames if f is not None]
    if not valid_frames:
        return None

    # 统一所有帧的尺寸为最大尺寸（居中放置）
    max_h = max(f.shape[0] for f in valid_frames)
    max_w = max(f.shape[1] for f in valid_frames)

    def _center_frame(frame, target_h, target_w):
        """将帧居中放置到目标尺寸的画布上"""
        canvas = np.zeros((target_h, target_w, 4), dtype=np.uint8)
        fh, fw = frame.shape[:2]
        y_off = (target_h - fh) // 2
        x_off = (target_w - fw) // 2
        canvas[y_off:y_off + fh, x_off:x_off + fw] = frame
        return canvas

    # 拼接 3×3 九宫格（取高宽最大值作为正方形单格边长，确保整体为正方形）
    cell_size = max(max_h, max_w)
    cell_h = cell_size
    cell_w = cell_size
    grid_h = cell_h * 3
    grid_w = cell_w * 3
    result = np.zeros((grid_h, grid_w, 4), dtype=np.uint8)

    for direction, (grid_row, grid_col) in direction_to_grid.items():
        if direction >= len(rendered_frames) or rendered_frames[direction] is None:
            continue
        centered = _center_frame(rendered_frames[direction], cell_h, cell_w)
        y_start = grid_row * cell_h
        x_start = grid_col * cell_w
        result[y_start:y_start + cell_h, x_start:x_start + cell_w] = centered

    return result


def get_rgba_frame(path):
    if not os.path.exists(path):
        return None
    rgb_path, mask_path = os.path.join(path, 'rgb.mp4'), os.path.join(path, 'mask.mp4')
    if not os.path.exists(rgb_path) or not os.path.exists(mask_path):
        return None
    import cv2, numpy as np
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
    # 释放 VideoCapture 资源，避免文件句柄泄漏
    rgb_cap.release()
    mask_cap.release()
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
