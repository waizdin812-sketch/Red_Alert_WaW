# -*- coding: utf-8 -*-
import os
import re
import time
import zipfile
import logging
import ssl
ssl._create_default_https_context = ssl._create_unverified_context
from launcher_lib.core.helpers import copyfile_force, mergeFile, get_url, copyfile_force_after_save, save_manifest

from shutil import rmtree, move
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication, QDialog, QMessageBox
from launcher_lib.styles.style import _translate
from launcher_lib.core.logger import log_info, log_error, log_warning

def set_context_subwindows(window_obj=None, scale_factor=None):
    """Set module-level context objects used by helper functions."""
    global window, SCALE_FACTOR
    if window_obj is not None:
        window = window_obj
    if scale_factor is not None:
        SCALE_FACTOR = scale_factor

class Second(QDialog):
    def __init__(self, paths=None):
        super().__init__()
        from launcher_lib.ui import update_game
        self.ui = update_game.Ui_MainWindow()
        self.ui.setupUi(self)
        # 加载路径配置
        from launcher_lib.core.config import PathConfig
        self.paths = paths or PathConfig()
        self.temp_path = self.paths.temp_dir + '/'
        self.local_launcher_version_path = self.paths.launcher_version
        self.latest_launcher_version_path = self.paths.launcher_version_new
        self.inner_people_list = []
        self.downloading = False
        self._cancel_requested = False
        self.temp_chunk = 0
        self.all_size = 1
        self.has_size = 0
        self.is_inner = False
        self.user_name = os.getlogin()
        # self.ui.pushButton.clicked.connect(self.ddd)
        self.ui.pushButton_2.clicked.connect(self.inner_test_validate)
        self.ui.pushButton_5.clicked.connect(self.open_update_exe)
        # self.ui.pushButton_3.clicked.connect(self.first_runing_download)
        # 更新页面
        self.ui.label_5.close()
        self.ui.progressBar.close()
        # 首次下载页面
        self.ui.label_8.close()
        self.ui.progressBar_2.close()
        # 启动器更新页面
        self.ui.label_12.close()
        # self.ui.label_13.close()
        self.ui.label_13.setText(_translate("MainWindow", f"最新版启动器需要通过“StartGame.exe”运行，故原“启动游戏.exe”的快捷方式将失效"))
        self.ui.progressBar_3.close()
        # self.ui.label_15.setOpenExternalLinks(True)
        # self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

    def download_single_version(self, basepath, cversion):
        def place_file(base_path, name):
            if '.' in name:
                move(f'{base_path}/{name}', name)
            else:
                names = os.listdir(os.path.join(base_path, name))
                if not os.path.exists(name):
                    os.mkdir(name)
                for n in names:
                    place_file(base_path, os.path.join(name, n))

        url = f'{self.paths.url_base_patch}1.9/{cversion}.zip'
        self.ui.label_13.setText(_translate("MainWindow", f"正在下载{cversion}相关文件..."))
        self.ui.progressBar_3.setProperty("value", 0)
        try:
            step = 100
            index = 0
            print('downloading ', url.split('/')[-1])
            self.get_url(url, self.temp_path, index, step, 3)
            index += 1
            QApplication.processEvents()
        except Exception as e:
            logging.error(f'download_single_version 下载{cversion}相关文件出出错，可能是网络问题,也可能是服务端文件不存在')
            logging.error(e)
            return
        
        temp_dir = self.paths.temp_dir
        if os.path.exists(os.path.join(temp_dir, f'{cversion}.zip')):
            r = zipfile.is_zipfile(os.path.join(temp_dir, f'{cversion}.zip'))
            if r:
                fz = zipfile.ZipFile(os.path.join(temp_dir, f'{cversion}.zip'), 'r')
                for file in fz.namelist():
                    file_size = fz.getinfo(file).file_size
                    new_name = file.encode('cp437').decode('gbk')
                    new_path = os.path.join(self.temp_path, new_name)
                    if file_size > 0:
                        pathsplit = new_path.split('/')
                        root_path = '/'.join(pathsplit[:-1])
                        root_filename = pathsplit[-1]
                        if not os.path.exists(root_path):
                            os.makedirs(root_path)
                        with open(new_path, 'wb') as f:
                            f.write(fz.read(file))
                    else:
                        if not os.path.exists(new_path):
                            os.makedirs(new_path)
                            # os.mkdir(new_path)
                    # fz.extract(file, self.temp_path)
                fz.close()
            names = os.listdir(os.path.join(temp_dir, cversion))
            for name in names:
                if name == 'delete.list' or name == 'rename.list' or name == 'move.list':
                    continue
                try:
                    place_file(os.path.join(temp_dir, cversion), name)
                except Exception as e:
                    pass
        try:
            with open(os.path.join(temp_dir, f'{cversion}/delete.list'), 'r', encoding='utf-8') as f:
                delist = f.readlines()
                delist = [d.strip('\n') for d in delist]
            for d in delist:
                logging.info(f'delete: {d}')
                try:
                    os.remove(d)
                except:
                    continue
        except Exception as e:
            logging.info('download_single_version delete not exists or failed')
            logging.info(e)
            pass
    
        try:
            with open(os.path.join(temp_dir, f'{cversion}/rename.list'), 'r', encoding='utf-8') as f:
                delist = f.readlines()
                delist = [d.strip('\n') for d in delist]
            for d in delist:
                logging.info(f'rename: {d}')
                try:
                    oldname, newname = d.split(' ')
                    os.rename(oldname, newname)
                except:
                    continue
        except Exception as e:
            logging.info('download_single_version rename not exists or failed')
            logging.info(e)
            pass
            
        try:
            with open(os.path.join(temp_dir, f'{cversion}/move.list'), 'r', encoding='utf-8') as f:
                delist = f.readlines()
                delist = [d.strip('\n') for d in delist]
            for d in delist:
                logging.info(f'move: {d}')
                try:
                    oldname, newname = d.split(' ')
                    move(oldname, newname)
                except Exception as e:
                    logging.info('download_single_version move failed')
                    logging.info(e)
                    continue
        except Exception as e:
            logging.info('download_single_version move not exists or failed')
            logging.info(e)
            pass
        
        try:
            os.remove(os.path.join(temp_dir, f'{cversion}.zip'))
        except Exception as e:
            logging.info(f'download_single_version delete {cversion}.zip not exists or failed')
            logging.info(e)
            pass
            
        try:
            rmtree(os.path.join(temp_dir, cversion))
        except Exception as e:
            logging.info(f'download_single_version delete {cversion} not exists or failed')
            logging.info(e)
            pass

    def open_update_exe(self):
        log_info('[subwindows.py] Second.open_update_exe: 开始更新启动器', force=True)
        def get_version_time(ov, nv):
            v1list = ov.split('.')
            v2list = nv.split('.')
            return int(v2list[1]) - int(v1list[1])
        
        had_cn_name = os.path.exists(self.paths.start_game_cn_exe)

        final_name = self.paths.start_game_exe
        tmp_name = final_name + '.tmp'

        possible_old_names = list(self.paths.possible_old_exe_names)
        for name in possible_old_names:
            if os.path.exists(name):
                if os.path.exists(tmp_name):
                    os.remove(tmp_name)
                os.rename(name, tmp_name)

        self.ui.pushButton_5.setDisabled(True)
        self.ui.label_12.show()
        self.ui.label_13.show()
        self.ui.progressBar_3.show()
        self.ui.progressBar_3.setProperty("value", 0)
        url = self.paths.url_run_game
        self.ui.label_13.setText(_translate("MainWindow", "正在更新启动器"))
        try:
            step = 100
            index = 0
            print('downloading ', url.split('/')[-1])
            self.get_url(url, self.temp_path, index, step, 3)
            index += 1
            QApplication.processEvents()
        except Exception as e:
            logging.error('open_update_exe launcher download 启动器 error')
            logging.error(e)
            self.ui.progressBar_3.close()
            self.ui.label_12.close()
            self.ui.label_13.setText(_translate("MainWindow", "更新启动器失败，可能是由于网络原因，请重启启动器重新更新"))
            if not os.path.exists(tmp_name):
                os.rename(tmp_name, final_name)
            return
        
        new_exe_path = os.path.join(self.temp_path, os.path.basename(self.paths.url_run_game))
        if not os.path.exists(new_exe_path):
            self.ui.progressBar_3.close()
            self.ui.label_12.close()
            self.ui.label_13.setText(
                _translate("MainWindow", "更新启动器失败，可能是由于网络原因，请重启启动器重新更新")
            )
            if os.path.exists(tmp_name):
                os.rename(tmp_name, final_name)
            return

        # 覆盖生成最终统一名字
        if os.path.exists(final_name):
            os.remove(final_name)
        move(new_exe_path, final_name)

        if had_cn_name:
            copyfile_force(final_name, self.paths.start_game_cn_exe)

        ov = self.local_launcher_version
        nv = self.latest_launcher_version
        try:
            times = get_version_time(ov, nv) # int((nv - ov) / 0.1)
            ov = str(ov)
            left, right = ov.split('.')
            right = int(right)
        except Exception as e:
            logging.error('open_update_exe launcher times error')
            logging.error(e)
            self.ui.progressBar_3.close()
            self.ui.label_12.close()
            self.ui.label_13.setText(_translate("MainWindow", "检测更新迭代次数失败，可能是由于文件错误，请重启启动器重新更新"))
            if os.path.exists(tmp_name):
                os.rename(tmp_name, final_name)
            return
        
        for i in range(times):
            cversion = f'{left}.{int(right + (i + 1))}'
            self.download_single_version(cversion, cversion)
            self.download_single_version(cversion, cversion + '_1')
            self.download_single_version(cversion, cversion + '_2')
        

        with open(self.local_launcher_version_path, 'w') as f:
            f.write(self.latest_launcher_version)

        logging.info('启动器更新完成')
        log_info('[subwindows.py] Second.open_update_exe: 启动器更新完成', force=True)
        self.ui.label_12.close()
        self.ui.label_13.close()
        self.ui.progressBar_3.close()
        self.ui.pushButton_5.close()
        self.ui.label_11.setText(_translate("MainWindow", f"<html><head/><body><p>您的启动器为最新版{self.latest_launcher_version}</p></body></html>"))
        QMessageBox.information(self, "更新成功", f"启动器版本更新成功, 请重启启动器查看更新")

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
            except FileNotFoundError:
                return None
            except Exception as e:
                logging.error(f'读取文件 {filename} 出错: {repr(e)}')
                return None
        logging.error(f'所有编码均无法读取文件: {filename}')
        return None
    
    def get_url(self, url, basepath, index, step, type):
        def report(count, blockSize, totalSize):
            percent = count*blockSize/totalSize
            lens = int(index * step + percent * step)
            if type == 2:
                self.ui.progressBar_2.setProperty("value", lens)
            elif type == 1:
                self.ui.progressBar.setProperty("value", lens)
            else:
                self.ui.progressBar_3.setProperty("value", lens)
            QApplication.processEvents()
        out_name = url.split('/')[-1]
        out_path = os.path.join(basepath, out_name)
        from urllib.request import urlretrieve
        urlretrieve(url, out_path, reporthook=report)

    async def download(
        self,
        url,
        session,
        semaphore,
        chunk_size=1 << 18,
        basepath=None,
        type=2,
        version=None
    ):
        import asyncio
        async with semaphore:
            if basepath is None:
                basepath = self.paths.release_dir + '/'
            name = url.split('/')[-1]
            if version is not None:
                filename = basepath + name + '_' + version
            else:
                filename = basepath + name

            logging.info('downloading %s', name)

            # 断点续传：检查已有文件大小，构建 Range 请求头
            headers = {}
            existing_size = 0
            if os.path.exists(filename):
                existing_size = os.path.getsize(filename)
                if existing_size > 0:
                    headers['Range'] = f'bytes={existing_size}-'

            async with session.get(url, headers=headers, ssl=False) as response:
                # ① 先校验 HTTP 状态（200=全新下载, 206=断点续传）
                if response.status not in (200, 206):
                    logging.error(
                        "skip %s: HTTP %s",
                        url, response.status
                    )
                    return None
                # ② 校验 Content-Type
                content_type = response.headers.get("Content-Type", "")
                if (
                    "application/json" in content_type
                    or "text/html" in content_type
                    ):
                    logging.error(
                        "skip %s: invalid content-type %s",
                        url, content_type
                    )
                    return None

                # 206 表示服务器支持断点续传，追加写入；否则从头写入
                if response.status == 206:
                    file_mode = 'ab'
                    self.temp_chunk += existing_size  # 已下载部分计入进度
                else:
                    file_mode = 'wb'
                    existing_size = 0  # 服务器不支持续传，从头开始

                last_ui_update = time.monotonic()
                with open(filename, file_mode) as file:
                    while True:
                        # 检查取消标志
                        if self._cancel_requested:
                            logging.info('download cancelled: %s', name)
                            raise asyncio.CancelledError()

                        chunk = await response.content.read(chunk_size)
                        if not chunk:
                            break

                        self.temp_chunk += len(chunk)
                        file.write(chunk)

                        # UI 节流：每 300ms 更新一次进度条，避免频繁刷新拖慢速度
                        now = time.monotonic()
                        if now - last_ui_update >= 0.3:
                            progress = (
                                (self.temp_chunk + self.has_size) / self.all_size
                            ) * 100

                            if type == 2:
                                self.ui.progressBar_2.setProperty("value", progress)
                            else:
                                self.ui.progressBar.setProperty("value", progress)

                            QApplication.processEvents()
                            last_ui_update = now

            logging.info('done %s', name)
            return filename, (response.status, tuple(response.headers.items()))

    def downloading_files(self, urls, basepath, version, type=2):
        import asyncio
        if not urls:
            return
        self.downloading = True
        self._cancel_requested = False

        async def _run_downloads():
            from aiohttp import ClientSession
            async with ClientSession() as session:
                semaphore = asyncio.Semaphore(5)
                tasks = [
                    self.download(
                        url, session, semaphore,
                        chunk_size=1 << 18,
                        basepath=basepath, type=type, version=version
                    )
                    for url in urls
                ]
                results = await asyncio.gather(*tasks, return_exceptions=True)
            # 检查下载结果，收集失败项
            failed = []
            for url, result in zip(urls, results):
                if isinstance(result, asyncio.CancelledError):
                    logging.info('下载已取消: %s', url)
                elif isinstance(result, Exception):
                    logging.error('下载失败 %s: %s', url, result)
                    failed.append(url.split('/')[-1])
                elif result is None:
                    logging.error('下载跳过（HTTP错误或无效内容）: %s', url)
                    failed.append(url.split('/')[-1])
            if failed:
                logging.warning('以下文件下载失败: %s', ', '.join(failed))
            return results

        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(_run_downloads())
            finally:
                loop.close()
        finally:
            self.downloading = False

    def init_is_inner_people(self):
        path = self.paths.inner_member_lst
        if not os.path.exists(path):
            return
        # data = self.read_file(path, single=True)
        try:
            with open(path, 'r') as f:
                data = f.readline()
            code, name = data.split('#')
            if code not in self.inner_people_list:
                true1 = False
            elif name != self.user_name:
                true1 = False
            else:
                true1 = True
        except:
            true1 = False

        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = f.readline()
            code, name = data.split('#')
            if code not in self.inner_people_list:
                true2 = False
            elif name != self.user_name:
                true2 = False
            else:
                true2 = True
        except:
            true2 = False
        
        final_true = true1 or true2
        if not final_true:
            return

        self.ui.label_4.setText(_translate(
            "MainWindow", f"<html><head/><body><p>您已成功认证</p></body></html>"))
        self.is_inner = True
        logging.info('检测是否是内测')
        
    def get_all_update_list(self, label, current_version, test_version):
        '''
            current_version: 本地下载最高的版本
            test_version: 云端最高版本
        '''
        names = self.read_file(os.path.join(self.paths.temp_dir, f'{label}/{self.paths.update_list_filename}'))
        # with open(f'.temp/{label}/update_list.txt', 'r') as f:
        #     names = f.readlines()
        names = [n.strip('\n') for n in names]
        tes_list = {}
        index = 0
        flag = 0
        lens = len(names)
        while index < len(names):
            if names[index][0] == '#' and names[index][1:] == current_version:
                flag = 1
                index += 1
                while names[index][0] != '#':
                    index += 1
            elif names[index][0] == '#' and flag == 1:
                index += 1
                while index < lens and names[index] != '' and names[index][0] != '#':
                    name, size = names[index].split(' ')
                    try:
                        tes_list[name] = int(size)
                    except Exception as e:
                        logging.error('function get_all_update_list int error')
                        logging.error(e)
                    index += 1
            else:
                index += 1
        return tes_list

    def remove_extra_files(self, all_names, temp_path, version):
        exists_files = os.listdir(temp_path)
        for n in all_names:
            for name in exists_files:
                if n in name and '_' not in name and version not in name:
                    os.remove(os.path.join(temp_path, name))

    def delete_files(self, base_path, version):
        def is_bigger(v1, v2):
            # v1是否比v2版本号大
            v1list = v1.split('.')
            v2list = v2.split('.')
            for i in range(len(v1list)):
                if int(v1list[i]) > int(v2list[i]):
                    return True
            return False
        
        def get_file_version(name):
            pattern = r'(\d+\.\d+\.\d+\.\d+)'
            match = re.search(pattern, filename)
            return match.group(0) if match else None

        if '_test' in version:
            version = version.replace('_test', '')
        filelist = os.listdir(base_path)
        for filename in filelist:
            file_version = get_file_version(filename)
            if file_version is not None and is_bigger(version, file_version):
                os.remove(os.path.join(base_path, filename))

    # ============================================================
    # 通用辅助方法（消除三个下载函数的重复代码）
    # ============================================================

    _NETWORK_ERROR_MSG = (
        "遇到问题，无法连接服务器，请尝试以下操作：\n"
        "1. 请检查网络是否畅通，若网络畅通，请重启启动器多次尝试\n"
        "2. 请插上网线后再次尝试，WIFI不稳定容易导致下载失败\n"
        "3. 请关闭游戏加速器、VPN、第三方局域网平台，并重启电脑\n"
        "4. 请在下载游戏时，不要连接世界战火的多人联机服务器\n"
        "5. 部分网吧的网络环境设置特殊，无法下载\n"
        "6. 部分网络运营商(比如北京移动)不友好，无法下载\n"
        "7. 若多次下载失败，可以尝试更换网络下载(比如手机热点)\n"
        "8. 若仍然无法解决，请通过群文件中的导航页，在网盘中下载解压缩包版本"
    )

    _UNZIP_ERROR_MSG = (
        "遇到问题，解压文件失败，请尝试以下操作：\n"
        "1. 通过群文件导航页，将启动器更新至最新版\n"
        "2. 请在杀毒软件中将游戏安装目录设为信任路径\n"
        "3. 若仍然无法解决，请通过群文件中的导航页，阅读相关说明再尝试"
    )

    def _parse_update_list(self, data_lines, temp_path, version):
        """解析 update_list.txt，返回 (all_names, names_to_download)
        同时设置 self.all_size 和 self.has_size
        """
        names = []
        all_names = []
        self.all_size = 0
        self.has_size = 0
        for line in data_lines:
            n, s = line.split(' ')
            try:
                s = int(s)
            except Exception as e:
                logging.error('_parse_update_list int error')
                logging.error(e)
                continue
            self.all_size += s
            all_names.append(n)
            cached_file = os.path.join(temp_path, n + '_' + version)
            if os.path.exists(cached_file):
                stats = os.stat(cached_file)
                if stats.st_size == s:
                    self.has_size += s
                    continue
            names.append(n)
        return all_names, names

    def _install_files(self, all_names, temp_path, version, progress_bar, status_label, copy_func=None):
        """通用的解压安装逻辑
        copy_func: 拷贝到根目录的函数，默认 copyfile_force，内测用 copyfile_force_after_save
        """
        if copy_func is None:
            copy_func = copyfile_force

        flag = []
        manifest_names = list(all_names)
        total = len(all_names) + 1
        index = 0
        progress_bar.setProperty("value", 0)
        status_label.setText(_translate(
            "MainWindow", "<html><head/><body><p>正在解压文件...</p></body></html>"))

        for n in all_names:
            src_file = os.path.join(temp_path, f"{n}_{version}")
            if '.mix' in n and '_' not in n:
                root_parent = os.path.dirname(n)
                if root_parent and not os.path.exists(root_parent):
                    os.makedirs(root_parent)
                copy_func(src_file, n)
                copyfile_force(src_file, os.path.join(temp_path, n))
            elif '.zip' in n:
                if zipfile.is_zipfile(src_file):
                    fz = zipfile.ZipFile(src_file, 'r')
                    for file in fz.namelist():
                        # 统一处理 zip 中文文件名编码
                        try:
                            decoded_name = file.encode('cp437').decode('gbk')
                        except (UnicodeDecodeError, UnicodeEncodeError):
                            decoded_name = file
                        new_path = os.path.join(temp_path, decoded_name)
                        file_info = fz.getinfo(file)
                        if file_info.file_size > 0:
                            # 确保目录存在
                            parent_dir = os.path.dirname(new_path)
                            if parent_dir and not os.path.exists(parent_dir):
                                os.makedirs(parent_dir)
                            with open(new_path, 'wb') as f:
                                f.write(fz.read(file))
                            root_parent = os.path.dirname(decoded_name)
                            if root_parent and not os.path.exists(root_parent):
                                os.makedirs(root_parent)
                            copy_func(new_path, decoded_name)
                            cached_path = os.path.join(temp_path, f'{decoded_name}_{version}')
                            cached_parent = os.path.dirname(cached_path)
                            if cached_parent and not os.path.exists(cached_parent):
                                os.makedirs(cached_parent)
                            copyfile_force(new_path, cached_path)
                            if decoded_name not in manifest_names:
                                manifest_names.append(decoded_name)
                        else:
                            if not os.path.exists(new_path):
                                os.makedirs(new_path)
                    fz.close()
            elif '.mix' in n and '_' in n:
                flag_label = n.split('_')[0]
                if flag_label not in flag:
                    flag.append(flag_label)
            else:  # 其他类型的文件，如exe
                root_parent = os.path.dirname(n)
                if root_parent and not os.path.exists(root_parent):
                    os.makedirs(root_parent)
                copy_func(src_file, n)
                copyfile_force(src_file, os.path.join(temp_path, n))
            index += 1
            progress_bar.setProperty("value", int(100 * index / total))
            QApplication.processEvents()

        flag = list(set(flag))
        if flag:
            for f in flag:
                mergeFile(temp_path, f, version)
                new_name = f'{f}.mix'
                merged_path = os.path.join(temp_path, new_name)
                if not os.path.isfile(merged_path):
                    raise IOError(f'MIX 分片合并失败: {new_name}')
                copyfile_force(merged_path, os.path.join(temp_path, f'{new_name}_{version}'))
                copy_func(merged_path, new_name)
                if new_name not in manifest_names:
                    manifest_names.append(new_name)

        progress_bar.setProperty("value", 100)
        QApplication.processEvents()

        # 安装完成后生成文件清单（manifest），用于版本切换时校验文件完整性
        try:
            save_manifest(temp_path, manifest_names, version)
        except Exception as e:
            logging.error(f'生成文件清单失败: {e}')

    def first_runing_download(self, version):
        log_info('[subwindows.py] Second.first_runing_download: 开始首次下载', force=True)
        # 第一次下载的肯定是正式服
        self.temp_chunk = 0
        input_content = self.ui.lineEdit_3.text().replace(' ', '')
        if input_content != self.paths.download_password.replace(' ', ''):
            QMessageBox.critical(self, "密码错误", f"请在启动器右边菜单栏中找到“游戏说明”按钮，仔细阅读“安装说明”以获取密码，密码输入不正确无法下载")
            return False
        else:
            log_info('[subwindows.py] Second.first_runing_download: 密码正确，开始下载游戏文件', force=True)
            logging.info('密码正确，开始下载')
            self.ui.label_8.show()
            self.ui.progressBar_2.show()
            self.ui.progressBar_2.setProperty("value", 0)

            # 读取要更新的文件名单
            temp_path = self.paths.release_dir + '/'
            url = self.paths.url_release_update_list
            try:
                get_url(url, temp_path)
            except Exception as e:
                logging.critical(repr(e))
                logging.error('网络未连接，请稍后再试...')
                QMessageBox.information(self, "网络无法连接", self._NETWORK_ERROR_MSG)
                self.ui.label_8.close()
                self.ui.progressBar_2.close()
                return False


            data = self.read_file(os.path.join(self.paths.release_dir, self.paths.update_list_filename))
            data = [n.strip('\n') for n in data]
            all_names, names = self._parse_update_list(data, temp_path, version)

            urls = []
            for n in names:
                if 'release_address' not in window.extra_info:
                    urls.append(
                        self.paths.url_release_download_base + n)
                else:
                    for address in window.extra_info['release_address']:
                        urls.append(address + n)
            self.ui.pushButton_3.setDisabled(True)
            try:
                self.downloading_files(urls, temp_path, version, type=2)

                self._install_files(
                    all_names, temp_path, version,
                    progress_bar=self.ui.progressBar_2,
                    status_label=self.ui.label_8,
                    copy_func=copyfile_force
                )

                QMessageBox.information(self, "下载成功", f"您已完成下载，现在可正常运行游戏了")
                log_info('[subwindows.py] Second.first_runing_download: 首次下载完成', force=True)
                self.ui.label_6.setText(_translate(
                    "MainWindow", f"<html><head/><body><p align=\"center\">您已完成首次下载</p></body></html>"))
                self.ui.label_6.setMinimumWidth(0)
                self.ui.label_6.setWordWrap(False)
                self.ui.label_6.setAlignment(Qt.AlignCenter)
                self.ui.label_6.adjustSize()
                self.ui.label_7.close()
                self.ui.label_8.close()
                self.ui.lineEdit_3.close()
                self.ui.pushButton_3.close()
                self.ui.progressBar_2.close()
                self.ui.tab.setDisabled(False)
                self.ui.tab_2.setDisabled(False)
                return True
            except Exception as e:
                logging.critical(repr(e))
                logging.error('网络未连接或不稳定，请稍后再试...')
                return False
    
    def update_games_offical(self, version):
        log_info(f'[subwindows.py] Second.update_games_offical: 开始正式版更新 version={version}', force=True)
        # 正式版更新
        # 读取要更新的文件名单
        temp_path = self.paths.release_dir + '/'
        url = self.paths.url_release_update_list
        try:
            get_url(url, temp_path)
        except Exception as e:
            logging.critical(repr(e))
            logging.error('网络未连接，请稍后再试...')
            QMessageBox.information(self, "网络无法连接", self._NETWORK_ERROR_MSG)
            self.ui.label_5.close()
            self.ui.progressBar.close()
            return False

        data = self.read_file(os.path.join(self.paths.release_dir, self.paths.update_list_filename))
        data = [n.strip('\n') for n in data]
        all_names, names = self._parse_update_list(data, temp_path, version)

        urls = []
        for n in names:
            if 'release_address' not in window.extra_info:
                urls.append(
                    self.paths.url_release_download_base + n)
            else:
                for address in window.extra_info['release_address']:
                    urls.append(address + n)
        self.ui.pushButton.setDisabled(True)
        stage = 'download'
        try:
            self.downloading_files(urls, temp_path, version, type=1)

            stage = 'unzip'
            self._install_files(
                all_names, temp_path, version,
                progress_bar=self.ui.progressBar,
                status_label=self.ui.label_5,
                copy_func=copyfile_force
            )

            stage = 'remove file'
            try:
                self.remove_extra_files(all_names, temp_path, version)
            except:
                pass

            QMessageBox.information(self, "更新成功", f"您已经更新为最新版了")
            log_info(f'[subwindows.py] Second.update_games_offical: 正式版更新成功 version={version}', force=True)
            self.ui.label.setText(_translate(
                "MainWindow", f"<html><head/><body><p>您的版本已是最新版本</p></body></html>"))
            self.ui.label_2.close()
            self.ui.label_5.close()
            self.ui.lineEdit_2.close()
            self.ui.pushButton.close()
            self.ui.progressBar.close()
            self.ui.label_9.setText(_translate(
                    "MainWindow", f"<html><head/><body><p>您现在为正式服版本{version}</p></body></html>"))
            copyfile_force(os.path.join(self.paths.release_dir, self.paths.version_filename), self.paths.version_filename)
            return True
        except Exception as e:
            logging.critical(repr(e))
            logging.error('网络未连接，请稍后再试...')
            if stage == 'download':
                QMessageBox.information(self, "网络无法连接", self._NETWORK_ERROR_MSG)
            elif stage == 'unzip':
                QMessageBox.information(self, "解压失败", self._UNZIP_ERROR_MSG)
            else:
                QMessageBox.information(
                    self, "清理缓存失败", f"可能是未知的错误，请重新尝试")
            self.ui.label_5.close()
            self.ui.progressBar.close()
            self.ui.pushButton.setDisabled(False)
            return False

    def update_games(self, test_version, current_version):
        log_info(f'[subwindows.py] Second.update_games: 开始更新 test_version={test_version} current_version={current_version}', force=True)
        input_content = self.ui.lineEdit_2.text()
        quns = self.read_file(self.paths.qun_lst)
        quns = [q.strip('\n') for q in quns]
        if not input_content and not self.is_inner:
            QMessageBox.critical(self, "输入错误", f"您还未输入您所在的群号，无法下载")
            return False
        elif input_content not in quns and not self.is_inner:
            QMessageBox.critical(self, "输入错误", f"您输入的群号无效")
            return False
        else:
            log_info('[subwindows.py] Second.update_games: 群号正确或内测成员，开始下载更新', force=True)
            logging.info('群号正确或内测成员可下载更新')
            self.ui.label_5.show()
            self.ui.progressBar.show()
            self.ui.progressBar.setProperty("value", 0)

            # 读取要更新的文件名单
            if '_test' in test_version:
                temp_path = self.paths.test_dir + '/'
                label = 'test'
            else:
                temp_path = self.paths.release_dir + '/'
                label = 'release'
            if label == 'release':
                is_update = self.update_games_offical(test_version)
                return is_update
            
            url = f'{self.paths.url_test_download_base}{label}/{self.paths.update_list_filename}'
            try:
                get_url(url, temp_path)
            except Exception as e:
                logging.critical(repr(e))
                logging.error(f'{label}/update_list无法下载...')
                QMessageBox.information(self, "网络无法连接", self._NETWORK_ERROR_MSG)
                self.ui.label_5.close()
                self.ui.progressBar.close()
                return False
            logging.info('获取更新名单')

            self.ui.pushButton.setDisabled(True)
            names_keys = self.get_all_update_list(
                label, current_version, test_version)

            # 内测版使用 names_keys 字典（来自 get_all_update_list），需要单独解析
            names = []
            all_names = []
            self.all_size = 0
            self.has_size = 0
            for n in names_keys:
                s = names_keys[n]
                try:
                    s = int(s)
                except Exception as e:
                    logging.error('update_games int error')
                    logging.error(e)
                    continue
                self.all_size += s
                all_names.append(n)
                if os.path.exists(os.path.join(temp_path, n + '_' + test_version)):
                    stats = os.stat(os.path.join(temp_path, n + '_' + test_version))
                    if stats.st_size == s:
                        self.has_size += s
                        continue
                names.append(n)

            urls = []
            logging.info('开始更新')
            for key in names:
                if 'release_address' not in window.extra_info:
                    urls.append(
                        f'{self.paths.url_test_download_base}{label}/' + key)
                else:
                    for address in window.extra_info['test_address']:
                        urls.append(address + key)
            stage = 'download'
            try:
                self.downloading_files(urls, temp_path, test_version, type=1)

                stage = 'unzip'
                self._install_files(
                    all_names, temp_path, test_version,
                    progress_bar=self.ui.progressBar,
                    status_label=self.ui.label_5,
                    copy_func=copyfile_force_after_save
                )

                QMessageBox.information(self, "更新成功", f"您已经更新为最新版了")
                log_info(f'[subwindows.py] Second.update_games: 更新成功 version={test_version}', force=True)
                self.ui.label.setText(_translate(
                    "MainWindow", f"<html><head/><body><p>您的版本已是最新版本</p></body></html>"))
                self.ui.label_2.close()
                self.ui.label_5.close()
                self.ui.lineEdit_2.close()
                self.ui.pushButton.close()
                self.ui.progressBar.close()
                if label == 'test':
                    self.ui.tab_4.setDisabled(False)
                    self.ui.label_9.setText(_translate(
                        "MainWindow", f"<html><head/><body><p>您现在为内测服版本{test_version}</p></body></html>"))
                else:
                    self.ui.label_9.setText(_translate(
                        "MainWindow", f"<html><head/><body><p>您现在为正式服版本{test_version}</p></body></html>"))
                copyfile_force_after_save(os.path.join(self.paths.temp_dir, f'{label}/{self.paths.version_filename}'), self.paths.version_filename)
                # 删除旧的缓存文件
                try:
                    self.delete_files(temp_path, test_version)
                except:
                    pass
                return True
            except Exception as e:
                logging.critical(repr(e))
                logging.error('网络未连接，请稍后再试...')
                if stage == 'download':
                    QMessageBox.information(self, "网络无法连接", self._NETWORK_ERROR_MSG)
                elif stage == 'unzip':
                    QMessageBox.information(self, "解压失败", self._UNZIP_ERROR_MSG)
                else:
                    QMessageBox.information(
                        self, "清理缓存失败", f"可能是未知的错误，请重新尝试")
                self.ui.label_5.close()
                self.ui.progressBar.close()
                self.ui.pushButton.setDisabled(False)
                return False

    def inner_test_validate(self):
        log_info('[subwindows.py] Second.inner_test_validate: 开始内测认证')
        logging.info('开始内测认证')
        save_path = self.paths.inner_member_lst
        input_content = self.ui.lineEdit.text().strip().lstrip('\ufeff')
        inner_people = {str(code).strip().lstrip('\ufeff') for code in self.inner_people_list if str(code).strip()}
        if not input_content:
            QMessageBox.critical(self, "认证失败", f"您还未输入内测认证码")
        elif input_content not in inner_people:
            QMessageBox.critical(self, "认证失败", f"您的内测认证码无效")
        else:
            if not os.path.exists(save_path):  # 证明是第一次认证用户
                with open(save_path, 'w', encoding='utf-8') as f:
                    f.write(input_content + '#' + self.user_name)
                QMessageBox.information(self, "认证成功", f"请重启启动器以查看是否有最新更新")
                self.ui.label_4.setText(_translate(
                    "MainWindow", f"<html><head/><body><p>您已成功认证</p></body></html>"))
                # self.ui.tab_4.setDisabled(False)
                self.ui.label_2.close()
                self.ui.lineEdit_2.close()
            else:
                # data = self.read_file(save_path, single=True)
                with open(save_path, 'r', encoding='utf-8') as f:
                    data = f.readline()
                data = data.strip('\n')
                code, name = data.split('#')
                if name == self.user_name and input_content == code:
                    QMessageBox.information(self, "温馨提示", f"您已成功认证内测，无需重复认证")
                elif name == self.user_name and input_content != code:
                    QMessageBox.critical(self, "认证异常", f"请勿使用他人的内测认证码，本次认证无效")
                else:
                    QMessageBox.critical(
                        self, "认证异常", f"检测到当前内测用户环境异常，认证失败！请联系我爱二次元FM")

    def modify_update_game(self, state, newest_version, current_version, test_version_history=None, release_verion_history=None):
        '''
            state == 0 不需要更新
        '''
        self.ui.label.setWordWrap(True)
        self.ui.label.setMinimumWidth(300)
        self.ui.label.setMaximumWidth(max(300, self.ui.tab.width() - 80))
        if self.is_inner: # 如果是内测
            self.ui.label_2.close()   # 无群号输入提示
            self.ui.lineEdit_2.close() # 无需写群号

            if not state:
                self.ui.label.setText(_translate(
                    "MainWindow", f"<html><head/><body><p>您的版本已是最新版本{current_version}</p></body></html>"))
                self.ui.label_2.close()
                self.ui.lineEdit_2.close()
                self.ui.pushButton.close()
                if test_version_history is None:
                    self.ui.tab_4.setDisabled(True)
            else:
                if '_test' in newest_version: # 待更新版本为内测版本
                    if test_version_history is None:
                        self.ui.tab_4.setDisabled(True)
                        self.ui.label.setText(_translate(
                            "MainWindow", f"<html><head/><body><p>您的版本落后于最新版本{newest_version}，请及时更新。（当前版本{current_version}）</p></body></html>"))
                        self.ui.pushButton.show()
                    elif test_version_history == newest_version:  # 如历史最新测试版和服务端测试版相同，但本地当前版本为正式服（为切换版本形态）
                        self.ui.label.setText(_translate(
                            "MainWindow", f"您已下载最新版本{newest_version}，当前版本{current_version}"))
                        self.ui.pushButton.close()
                    else:  # 历史测试版本和服务端测试版本不同（必然小于服务端测试版本，说明本地的测试版是旧的）
                        self.ui.label.setText(_translate(
                            "MainWindow", f"<html><head/><body><p>您的版本落后于最新版本{newest_version}，请及时更新。（当前已有测试版本{test_version_history}， 当前版本{current_version}）</p></body></html>"))
                        self.ui.pushButton.show()
                else: # 反之，更新正式版
                    if release_verion_history == newest_version:  # 如历史最新正式版和服务端正式版相同
                        logging.info('这种情况不可能出现')
                        self.ui.label.setText(_translate(
                            "MainWindow", f"您已下载最新版本{newest_version}，当前版本{current_version}"))
                        self.ui.pushButton.close()
                    else:  # 历史最新正式版小于服务端正式版
                        self.ui.label.setText(_translate(
                            "MainWindow", f"<html><head/><body><p>您的版本落后于最新正式版{newest_version}，请及时更新。（当前已有测试版本{test_version_history}， 当前版本{current_version}）</p></body></html>"))
                        self.ui.pushButton.show()
        else:
            if not state:
                self.ui.label.setText(_translate(
                    "MainWindow", f"<html><head/><body><p>您的版本已是最新版本{current_version}</p></body></html>"))
                self.ui.label_2.close()
                self.ui.lineEdit_2.close()
                self.ui.pushButton.close()
                self.ui.tab_4.setDisabled(True)
            else:
                self.ui.tab_4.setDisabled(True)
                self.ui.label.setText(_translate(
                    "MainWindow", f"<html><head/><body><p>您的版本落后于最新版本{newest_version}，请及时更新。（当前版本{current_version}）</p></body></html>"))

    def modify_first_run(self, state):
        if not state:  # 如果不是首次运行
            self.ui.label_6.setText(_translate(
                "MainWindow", f"<html><head/><body><p align=\"center\">您已完成首次下载</p></body></html>"))
            self.ui.label_6.setMinimumWidth(0)
            self.ui.label_6.setWordWrap(False)
            self.ui.label_6.setAlignment(Qt.AlignCenter)
            self.ui.label_6.adjustSize()
            self.ui.label_7.close()
            self.ui.lineEdit_3.close()
            self.ui.pushButton_3.close()
        else:
            self.ui.label_6.setMinimumWidth(1000)
            self.ui.label_6.setWordWrap(True)
            self.ui.label_6.setAlignment(Qt.AlignCenter)
            self.ui.tab.setDisabled(True)
            self.ui.tab_2.setDisabled(True)
            self.ui.tab_4.setDisabled(True)

    def modify_switch_version(self, cv):
        if '_test' in cv:
            self.ui.label_9.setText(_translate(
                "MainWindow", f"<html><head/><body><p>您现在为内测服版本{cv}</p></body></html>"))
        else:
            self.ui.label_9.setText(_translate(
                "MainWindow", f"<html><head/><body><p>您现在为正式服版本{cv}</p></body></html>"))

    def check_launcher_version(self, local_launcher_version):
        def is_bigger(v1, v2):
            # v1是否比v2版本号大
            v1list = v1.split('.')
            v2list = v2.split('.')
            for i in range(len(v1list)):
                if int(v1list[i]) > int(v2list[i]):
                    return True
            return False
        
        # 根据是否内测决定读取哪个版本文件
        if self.is_inner:
            version_file = self.paths.launcher_version_beta
        else:
            version_file = self.paths.launcher_version_new
        
        try:
            new_version = self.read_file(version_file, single=True)
            if new_version:
                new_version = new_version.strip('\n')
            else:
                new_version = local_launcher_version
        except Exception as e:
            new_version = local_launcher_version
            logging.error(f'检测启动器最新版失败（{"内测" if self.is_inner else "正式"}），请重启启动器再次尝试')
            logging.error(e)
        if new_version != local_launcher_version and is_bigger(new_version, local_launcher_version):
            self.ui.label_11.setText(_translate(
                "MainWindow", f"<html><head/><body><p>您的启动器版本落后于最新版本{new_version}，请及时更新。（当前版本{local_launcher_version}）</p></body></html>"))
        else:
            self.ui.label_11.setText(_translate(
                "MainWindow", f"<html><head/><body><p>您的启动器为最新版{local_launcher_version}</p></body></html>"))
            self.ui.pushButton_5.close()
        self.local_launcher_version = local_launcher_version
        self.latest_launcher_version = new_version


    def update_inner_people_list(self, list):
        # 更新内测名单
        for l in list:
            code = str(l).strip().lstrip('\ufeff')
            if code and code not in self.inner_people_list:
                self.inner_people_list.append(code)
        self.init_is_inner_people()
        return self.is_inner

    def closeEvent(self, event):
        if self.downloading:
            reply = QMessageBox.question(
                self, '温馨提示', '您正有下载任务进行中，确定要关闭窗口吗?\n选择"是"将取消当前下载（已下载部分会保留，下次可断点续传）',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if reply == QMessageBox.Yes:
                self._cancel_requested = True  # 通知下载协程停止
                event.accept()
            else:
                event.ignore()



