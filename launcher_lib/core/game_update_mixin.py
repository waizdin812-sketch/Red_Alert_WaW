# -*- coding: utf-8 -*-
"""游戏更新 Mixin

将原 subwindows.Second 类的所有业务逻辑迁移至主窗口 Mixin，
使游戏更新界面直接嵌入主窗口 tab 中，而非弹出独立对话框。
"""
import os
import filecmp
import re
import time
import zipfile
import logging
import ssl

# ZIP member names may be decoded as GBK during background installation.
# Load the codec before worker threads start to avoid concurrent first-import
# initialization from Qt and the executor threads.
import codecs
codecs.lookup('gbk')

ssl._create_default_https_context = ssl._create_unverified_context

from shutil import rmtree, move

from PyQt5.QtCore import Qt, QEventLoop, QThread, pyqtSignal
from PyQt5.QtWidgets import QApplication, QMessageBox

from launcher_lib.core.helpers import (
    copyfile_force,
    mergeFile,
    get_url as helpers_get_url,
    copyfile_force_after_save,
    save_manifest,
)
from launcher_lib.styles.style import _translate
from launcher_lib.core.logger import log_info, log_error, log_warning
from launcher_lib.core.performance_diagnostics import slow_stage

_DOWNLOAD_PROGRESS_END = 70
_INSTALL_PROGRESS_START = 70


class _GameDownloadWorker(QThread):
    progress = pyqtSignal(int)
    status = pyqtSignal(str)

    def __init__(self, urls, basepath, version, expected_sizes, completed_size, total_size):
        super().__init__()
        self.urls = urls
        self.basepath = basepath
        self.version = version
        self.expected_sizes = expected_sizes
        self.completed_size = completed_size
        self.total_size = max(total_size, 1)
        self.cancel_requested = False
        self.error = None
        self.downloaded_size = 0

    def run(self):
        import asyncio
        try:
            asyncio.run(self._download_all())
        except BaseException as exc:
            self.error = exc


    async def _download_all(self):
        import asyncio
        from aiohttp import ClientSession, ClientTimeout

        mirrors = {}
        for url in self.urls:
            mirrors.setdefault(url.rsplit('/', 1)[-1], []).append(url)
        for name in mirrors:
            expected = self.expected_sizes.get(name)
            part = os.path.join(self.basepath, f'{name}_{self.version}.part')
            if expected is not None and os.path.isfile(part):
                self.downloaded_size += min(os.path.getsize(part), expected)
        self._report_progress()

        async with ClientSession(timeout=ClientTimeout(connect=15, sock_read=45)) as session:
            semaphore = asyncio.Semaphore(5)

            async def one_file(name, addresses):
                last_error = None
                for url in addresses:
                    try:
                        async with semaphore:
                            result = await self._download_file(session, url, name)
                        if result:
                            return
                    except asyncio.CancelledError:
                        raise
                    except Exception as exc:
                        last_error = exc
                        logging.warning('download mirror failed %s: %s', url, exc)
                raise last_error or IOError(f'{name}: no download address')

            results = await asyncio.gather(
                *(one_file(name, addresses) for name, addresses in mirrors.items()),
                return_exceptions=True)
            failed = [name for name, result in zip(mirrors, results)
                      if isinstance(result, BaseException)]
            if failed:
                raise IOError('下载未完成: ' + ', '.join(failed))

    async def _download_file(self, session, url, name):
        import asyncio
        filename = os.path.join(self.basepath, f'{name}_{self.version}')
        part = filename + '.part'
        expected = self.expected_sizes.get(name)
        if os.path.isfile(filename) and (expected is None or os.path.getsize(filename) == expected):
            return True
        existing = os.path.getsize(part) if os.path.isfile(part) else 0
        if expected is not None and existing == expected:
            os.replace(part, filename)
            return True
        if expected is not None and existing > expected:
            self.downloaded_size -= min(existing, expected)
            existing = 0
        headers = {'Range': f'bytes={existing}-'} if existing else {}
        async with session.get(url, headers=headers, ssl=False) as response:
            if response.status not in (200, 206):
                return False
            content_type = response.headers.get('Content-Type', '')
            if 'application/json' in content_type or 'text/html' in content_type:
                return False
            if response.status == 206:
                content_range = response.headers.get('Content-Range', '')
                if not content_range.startswith(f'bytes {existing}-'):
                    raise IOError(f'{name}: invalid Content-Range {content_range}')
            skip = existing if response.status == 200 else 0
            if skip:
                self.status.emit('正在恢复下载，请稍候...')
            mode = 'ab' if existing and (response.status == 206 or skip) else 'wb'
            last_report = time.monotonic()
            with open(part, mode) as output:
                while True:
                    if self.cancel_requested:
                        raise asyncio.CancelledError()
                    chunk = await response.content.read(1 << 18)
                    if not chunk:
                        break
                    if skip:
                        discard = min(skip, len(chunk))
                        skip -= discard
                        chunk = chunk[discard:]
                        if not chunk:
                            continue
                        self.status.emit('正在下载文件...')
                    output.write(chunk)
                    self.downloaded_size += len(chunk)
                    if time.monotonic() - last_report >= 0.3:
                        self._report_progress()
                        last_report = time.monotonic()
        if expected is not None and os.path.getsize(part) != expected:
            raise IOError(f'{name}: downloaded {os.path.getsize(part)} bytes, expected {expected}')
        os.replace(part, filename)
        self._report_progress()
        return True

    def _report_progress(self):
        value = int((self.completed_size + self.downloaded_size)
                    / self.total_size * _DOWNLOAD_PROGRESS_END)
        self.progress.emit(min(value, _DOWNLOAD_PROGRESS_END))


class _GameUpdateInstallWorker(QThread):
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    music_mix_updated = pyqtSignal()

    def __init__(self, owner, all_names, temp_path, version, copy_func):
        super().__init__()
        self.owner = owner
        self.all_names = list(all_names)
        self.temp_path = temp_path
        self.version = version
        self.copy_func = copy_func
        self.error = None
        self.music_mix_updated.connect(owner._enable_music_after_mix_update)

    def run(self):
        try:
            self.owner._game_update_install_files_sync(
                self.all_names,
                self.temp_path,
                self.version,
                self.progress.emit,
                self.status.emit,
                self.copy_func,
            )
        except BaseException as exc:
            self.error = exc


class _GameUpdateFileWorker(QThread):
    finished_result = pyqtSignal(object)

    def __init__(self, operation, *args):
        super().__init__()
        self.operation = operation
        self.args = args
        self.result = None
        self.error = None

    def run(self):
        try:
            self.result = self.operation(*self.args)
        except BaseException as exc:
            self.error = exc
        self.finished_result.emit(self.result)

class GameUpdateMixin:
    """游戏更新相关方法的 Mixin，直接内嵌在主窗口 tab 中运行"""

    # ------------------------------------------------------------------
    # UI 初始化（由 init_mixin 在创建 tab 后调用）
    # ------------------------------------------------------------------

    def _init_game_update_tab(self, parent_widget):
        """在已有游戏更新 UI（由 init_mixin 创建）基础上完成信号绑定和状态初始化。
        调用方需要在主窗口 tabWidget 中插入此 widget 作为新 tab。
        """
        # 注意：update_game_ui 已在 init_mixin._init_ui_components 中通过
        # create_embeddable_widget() 创建，此处不再重复创建，直接使用即可。

        # ---- 初始化下载状态变量 ----
        self._game_update_inner_people_list = []
        self._game_update_downloading = False
        self._game_update_cancel_requested = False
        self._game_update_temp_chunk = 0
        self._game_update_all_size = 1
        self._game_update_has_size = 0
        self._game_update_is_inner = False
        self._game_update_user_name = os.getlogin()
        self._game_update_state = getattr(self, '_game_update_state', [])
        self._pending_test_list = getattr(self, '_pending_test_list', None)
        self._pending_inner_authenticated = getattr(self, '_pending_inner_authenticated', False)
        self._game_update_preload_scheduled = False
        self._pending_update_window_open = getattr(self, '_pending_update_window_open', False)

        ui = self.update_game_ui

        # ---- 隐藏初始状态下不需要的元素 ----
        ui.label_5.close()
        ui.progressBar.close()
        ui.label_8.close()
        ui.progressBar_2.close()
        ui.label_12.close()
        ui.label_13.setText(
            _translate("MainWindow", '最新版启动器需要通过"StartGame.exe"运行，故原"启动游戏.exe"的快捷方式将失效')
        )
        ui.progressBar_3.close()

        # ---- 信号绑定 ----
        ui.pushButton.clicked.connect(self.update_games)
        ui.pushButton_2.clicked.connect(self._game_update_inner_test_validate)
        ui.pushButton_3.clicked.connect(self.first_runing_download)
        ui.pushButton_import_old.clicked.connect(self._import_from_old_launcher)
        ui.pushButton_4.clicked.connect(self.switch_version)
        ui.pushButton_5.clicked.connect(self._game_update_open_update_exe)

        pending_test_list = getattr(self, '_pending_test_list', None) or getattr(self, 'test_list', None)
        if pending_test_list:
            self.update_inner_people_list(pending_test_list)
        if getattr(self, '_pending_inner_authenticated', False) or getattr(self, 'is_inner', False):
            ui.label_4.setText(_translate("MainWindow", "<html><head/><body><p>您已成功认证</p></body></html>"))
            ui.label_3.close()
            ui.lineEdit.close()
            ui.pushButton_2.close()
            ui.label_2.close()
            ui.lineEdit_2.close()

    # ------------------------------------------------------------------
    # 供外部调用的统一入口（兼容旧 update_window 惰性初始化模式）
    # ------------------------------------------------------------------

    def _ensure_game_update_ready(self):
        """确保游戏更新 UI 已创建并完成信号绑定。
        返回 (widget, ui) 元组。
        """
        if not hasattr(self, 'update_game_ui') or self.update_game_ui is None:
            return self._create_game_update_page()
        return self.update_game_ui

    def refresh_inner_auth_state(self):
        """Refresh inner-test auth UI after async init has loaded the member list."""
        if not hasattr(self, 'update_game_ui') or self.update_game_ui is None:
            return
        pending_test_list = getattr(self, '_pending_test_list', None) or getattr(self, 'test_list', None)
        if pending_test_list:
            self.update_inner_people_list(pending_test_list)
        if not getattr(self, 'is_inner', False):
            return

        ui = self.update_game_ui
        ui.label_4.setText(_translate("MainWindow", "<html><head/><body><p>您已成功认证</p></body></html>"))
        ui.label_3.close()
        ui.lineEdit.close()
        ui.pushButton_2.close()
        ui.label_2.close()
        ui.lineEdit_2.close()
        required_version_attrs = (
            'current_version',
            'release_version',
            'test_version',
            'release_version_history',
            'test_version_history',
        )
        if not all(hasattr(self, attr) for attr in required_version_attrs):
            return
        self.control_version()
        self.modify_switch_version(self.current_version)
        self.check_launcher_version(self.paths.launcher_version)

    def _cache_update_window_call(self, method_name, *args):
        """缓存对更新窗口的方法调用（兼容旧接口）。
        如果 UI 尚未创建则暂存，创建后重放。
        """
        if not hasattr(self, 'update_game_ui') or self.update_game_ui is None:
            if not hasattr(self, '_game_update_state'):
                self._game_update_state = []
            self._game_update_state.append((method_name, args))
            return
        getattr(self, method_name)(*args)

    def _apply_pending_game_update_calls(self):
        """在 UI 创建后，重放所有缓存的调用"""
        if getattr(self, 'update_game_ui', None) is None:
            return
        if not hasattr(self, '_game_update_state'):
            return
        for method_name, args in self._game_update_state:
            try:
                getattr(self, method_name)(*args)
            except Exception as e:
                log_warning(f'[game_update_mixin.py] 重放缓存调用失败 {method_name}: {e}')
        self._game_update_state.clear()

    def _preload_game_update(self):
        """主窗口首帧之后预创建游戏更新 UI，避免首次点击承担构造开销。"""
        if hasattr(self, 'update_game_ui') and self.update_game_ui is not None:
            return
        if self._game_update_preload_scheduled:
            return
        self._game_update_preload_scheduled = True
        try:
            ui = self._ensure_game_update_ready()
            if ui is not None:
                log_info('[game_update_mixin.py] 游戏更新 UI 预加载完成')
        except Exception as exc:
            log_warning(f'[game_update_mixin.py] 游戏更新 UI 预加载失败，将在首次点击时重试: {exc}')

    # ------------------------------------------------------------------
    # 文件读取辅助
    # ------------------------------------------------------------------

    def _game_update_read_file(self, filename, single=False):
        """尝试多种编码读取文本文件，返回内容或 None"""
        encodings = ['utf-8', 'gbk', 'windows-1252']
        for enc in encodings:
            try:
                with open(filename, 'r', encoding=enc, errors='strict') as f:
                    return f.readline() if single else f.readlines()
            except (UnicodeDecodeError, LookupError):
                logging.warning(f'编码 {enc} 读取 {filename} 失败，尝试下一种编码...')
            except FileNotFoundError:
                # Remote launcher metadata is optional until the first
                # successful update check.
                return None
            except Exception as e:
                logging.error(f'读取文件 {filename} 出错: {repr(e)}')
                return None
        logging.error(f'所有编码均无法读取文件: {filename}')
        return None

    # ------------------------------------------------------------------
    # 同步下载（用于小文件）
    # ------------------------------------------------------------------

    def _game_update_get_url(self, url, basepath, index, step, prog_type):
        ui = self.update_game_ui

        def report(count, blockSize, totalSize):
            percent = count * blockSize / totalSize
            lens = int((index * step + percent * step) * _DOWNLOAD_PROGRESS_END / 100)
            if prog_type == 2:
                ui.progressBar_2.setProperty("value", lens)
            elif prog_type == 1:
                ui.progressBar.setProperty("value", lens)
            else:
                ui.progressBar_3.setProperty("value", lens)
            QApplication.processEvents()

        out_name = url.split('/')[-1]
        out_path = os.path.join(basepath, out_name)
        from urllib.request import urlretrieve
        urlretrieve(url, out_path, reporthook=report)

    # ------------------------------------------------------------------
    # 异步并发下载（用于批量文件）
    # ------------------------------------------------------------------

    async def _game_update_download(
        self, url, session, semaphore, chunk_size=1 << 18,
        basepath=None, prog_type=2, version=None, expected_size=None,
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

            headers = {}
            final_filename = filename
            part_filename = filename + '.part'
            existing_size = 0
            if os.path.exists(final_filename) and (expected_size is None or os.path.getsize(final_filename) == expected_size):
                logging.info('already downloaded %s', name)
                return final_filename, ('cached', ())
            if os.path.exists(part_filename):
                existing_size = os.path.getsize(part_filename)
                if expected_size is not None and existing_size == expected_size:
                    os.replace(part_filename, final_filename)
                    return final_filename, ('cached', ())
                if expected_size is not None and existing_size > expected_size:
                    existing_size = 0
                if existing_size > 0:
                    headers['Range'] = f'bytes={existing_size}-'

            async with session.get(url, headers=headers, ssl=False) as response:
                if response.status not in (200, 206):
                    logging.error("skip %s: HTTP %s", url, response.status)
                    return None
                content_type = response.headers.get("Content-Type", "")
                if "application/json" in content_type or "text/html" in content_type:
                    logging.error("skip %s: invalid content-type %s", url, content_type)
                    return None

                ui = self.update_game_ui
                skip_bytes = 0
                if response.status == 206:
                    content_range = response.headers.get('Content-Range', '')
                    if not content_range.startswith(f'bytes {existing_size}-'):
                        raise IOError(f'{name}: invalid Content-Range {content_range}')
                    file_mode = 'ab'
                elif existing_size > 0:
                    # 服务器忽略 Range 时返回完整响应。丢弃本地已有长度，
                    # 避免把完整文件重复追加到 .part 尾部。
                    file_mode = 'ab'
                    skip_bytes = existing_size
                    existing_size = 0
                    status_label = ui.label_8 if prog_type == 2 else ui.label_5
                    status_label.setText('正在恢复下载，请稍候...')
                    QApplication.processEvents()
                else:
                    file_mode = 'wb'
                    existing_size = 0

                last_ui_update = time.monotonic()
                with open(part_filename, file_mode) as file:
                    remaining_skip = skip_bytes
                    last_skip_update = time.monotonic()
                    while True:
                        if self._game_update_cancel_requested:
                            logging.info('download cancelled: %s', name)
                            raise asyncio.CancelledError()
                        chunk = await response.content.read(chunk_size)
                        if not chunk:
                            break
                        if remaining_skip:
                            if len(chunk) <= remaining_skip:
                                remaining_skip -= len(chunk)
                                now = time.monotonic()
                                if now - last_skip_update >= 0.3:
                                    QApplication.processEvents()
                                    last_skip_update = now
                                continue
                            chunk = chunk[remaining_skip:]
                            remaining_skip = 0
                            status_label.setText('正在下载文件...')
                        self._game_update_temp_chunk += len(chunk)
                        file.write(chunk)
                        now = time.monotonic()
                        if now - last_ui_update >= 0.3:
                            progress = (
                                (self._game_update_temp_chunk + self._game_update_has_size)
                                / self._game_update_all_size
                            ) * _DOWNLOAD_PROGRESS_END
                            if prog_type == 2:
                                ui.progressBar_2.setProperty("value", progress)
                            else:
                                ui.progressBar.setProperty("value", progress)
                            QApplication.processEvents()
                            last_ui_update = now
            if skip_bytes:
                logging.info('server ignored Range for %s; resumed by discarding %d bytes', name, skip_bytes)
            actual_size = os.path.getsize(part_filename)
            if expected_size is not None and actual_size != expected_size:
                raise IOError(f'{name}: downloaded {actual_size} bytes, expected {expected_size}')
            os.replace(part_filename, final_filename)
            logging.info('done %s', name)
            return final_filename, (response.status, tuple(response.headers.items()))

    @slow_stage('launcher.update_download_wait')
    def _game_update_downloading_files(self, urls, basepath, version, prog_type=2, expected_sizes=None):
        if not urls:
            return
        expected_sizes = expected_sizes or {}
        completed = self._game_update_has_size
        worker = _GameDownloadWorker(
            urls, basepath, version, expected_sizes, completed,
            self._game_update_all_size)
        bar = self.update_game_ui.progressBar_2 if prog_type == 2 else self.update_game_ui.progressBar
        status_label = self.update_game_ui.label_8 if prog_type == 2 else self.update_game_ui.label_5
        worker.progress.connect(lambda value: bar.setProperty('value', value))
        worker.status.connect(status_label.setText)
        self._game_update_worker = worker
        self._game_update_downloading = True
        self._game_update_cancel_requested = False
        worker.start()
        loop = QEventLoop()
        worker.finished.connect(loop.quit)
        loop.exec_()
        self._game_update_downloading = False
        self._game_update_worker = None
        error = worker.error
        worker.deleteLater()
        if error:
            raise error

    def _game_update_downloading_files_legacy(self, urls, basepath, version, prog_type=2, expected_sizes=None):
        import asyncio
        if not urls:
            return
        expected_sizes = expected_sizes or {}
        mirrors = {}
        for url in urls:
            mirrors.setdefault(url.rsplit('/', 1)[-1], []).append(url)
        self._game_update_temp_chunk = 0
        for name in mirrors:
            expected = expected_sizes.get(name)
            part_path = os.path.join(basepath, f'{name}_{version}.part')
            if expected is not None and os.path.isfile(part_path):
                size = os.path.getsize(part_path)
                if size <= expected:
                    self._game_update_temp_chunk += size
        progress = int((self._game_update_has_size + self._game_update_temp_chunk)
                       / max(self._game_update_all_size, 1) * _DOWNLOAD_PROGRESS_END)
        bar = self.update_game_ui.progressBar_2 if prog_type == 2 else self.update_game_ui.progressBar
        bar.setProperty('value', progress)
        QApplication.processEvents()
        self._game_update_downloading = True
        self._game_update_cancel_requested = False

        async def _run_downloads():
            from aiohttp import ClientSession, ClientTimeout
            async with ClientSession(timeout=ClientTimeout(connect=15, sock_read=45)) as session:
                semaphore = asyncio.Semaphore(5)
                async def download_with_mirrors(name, addresses):
                    last_error = None
                    for url in addresses:
                        try:
                            result = await self._game_update_download(
                                url, session, semaphore, chunk_size=1 << 18,
                                basepath=basepath, prog_type=prog_type, version=version,
                                expected_size=expected_sizes.get(name),
                            )
                            if result is not None:
                                return result
                            last_error = IOError(f'{name}: mirror returned no file: {url}')
                        except asyncio.CancelledError:
                            raise
                        except Exception as exc:
                            last_error = exc
                            logging.warning('download mirror failed %s: %s', url, exc)
                    raise last_error or IOError(f'{name}: no download address')

                tasks = [download_with_mirrors(name, addresses) for name, addresses in mirrors.items()]
                results = await asyncio.gather(*tasks, return_exceptions=True)
            failed = []
            for name, result in zip(mirrors, results):
                if isinstance(result, asyncio.CancelledError):
                    failed.append(name)
                elif isinstance(result, Exception):
                    logging.error('下载失败 %s: %s', name, result)
                    failed.append(name)
                elif result is None:
                    failed.append(name)
            if failed:
                raise IOError('下载未完成: ' + ', '.join(failed))
            return results

        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(_run_downloads())
            finally:
                loop.close()
        finally:
            self._game_update_downloading = False

    # ------------------------------------------------------------------
    # 文件清单解析和安装辅助
    # ------------------------------------------------------------------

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

    @staticmethod
    def _game_update_unzip_error_text(exc):
        """把解压/安装阶段的异常转换为带具体原因的提示文本。

        旧版对所有解压失败都只弹固定的 _UNZIP_ERROR_MSG，无法区分
        文件损坏、权限不足、磁盘已满、加密压缩包等不同原因，也不写日志。
        这里先按异常类型给出具体原因，再附上通用处理建议。
        """
        import errno
        reason = f'异常类型: {type(exc).__name__}\n异常信息: {exc}'
        # 多数解压错误是 raise ... from exc 重抛的，具体原因在异常链上，
        # 例如 IOError -> BadZipFile。沿链优先取最具体的压缩包类异常。
        specific_head = None
        candidate = exc
        seen = set()
        while candidate is not None and id(candidate) not in seen:
            seen.add(id(candidate))
            if isinstance(candidate, zipfile.BadZipFile):
                specific_head = '压缩包文件已损坏（下载不完整、写入中断或服务器文件异常）'
            elif isinstance(candidate, zipfile.LargeZipFile):
                specific_head = '压缩包超出 ZIP64 支持上限，无法打开'
            elif isinstance(candidate, RuntimeError):
                specific_head = '压缩包成员无法解压（可能加密，或使用了不支持的压缩方式）'
            candidate = candidate.__cause__

        if specific_head is not None:
            head = specific_head
        elif isinstance(exc, PermissionError):
            head = ('文件写入/复制被拒绝（文件可能被游戏进程占用，'
                    '或被杀毒软件/安全软件拦截）')
        elif isinstance(exc, OSError):
            errno_value = getattr(exc, 'errno', None)
            if errno_value == errno.ENOSPC:
                head = '磁盘空间不足，无法写入文件'
            elif errno_value == errno.ENAMETOOLONG:
                head = '文件名过长或路径无效，无法写入'
            else:
                head = f'文件读写失败（系统错误码 errno={errno_value}）'
        else:
            head = f'解压/安装过程发生未知错误（{type(exc).__name__}）'
        return (
            f'遇到问题，{head}。\n\n'
            f'具体原因：\n{reason}\n\n'
            '请尝试以下操作：\n'
            '1. 重启启动器重新下载（会自动断点续传）\n'
            '2. 请在杀毒软件中将游戏安装目录设为信任路径，'
            '并确认没有游戏进程正在运行\n'
            '3. 若仍然无法解决，请通过群文件中的导航页，阅读相关说明再尝试'
        )

    def _game_update_parse_list(self, data_lines, temp_path, version):
        """解析 update_list.txt，返回 (all_names, names_to_download)"""
        names = []
        all_names = []
        self._game_update_all_size = 0
        self._game_update_has_size = 0
        self._game_update_expected_sizes = {}
        for line in data_lines:
            n, s = line.split(' ')
            try:
                s = int(s)
            except Exception as e:
                logging.error('_game_update_parse_list int error')
                logging.error(e)
                continue
            self._game_update_all_size += s
            all_names.append(n)
            self._game_update_expected_sizes[n] = s
            cached_file = os.path.join(temp_path, n + '_' + version)
            if os.path.exists(cached_file):
                stats = os.stat(cached_file)
                if stats.st_size == s:
                    self._game_update_has_size += s
                    continue
                try:
                    os.remove(cached_file)
                except OSError:
                    logging.warning('无法删除尺寸不匹配的缓存文件: %s', cached_file)
            names.append(n)
        return all_names, names

    @staticmethod
    @slow_stage('launcher.update_file_check')
    def _game_update_check_files(all_names, expected_sizes, temp_path, version):
        if not all_names:
            raise IOError('更新清单为空')
        incomplete = []
        for name in all_names:
            path = os.path.join(temp_path, f'{name}_{version}')
            expected = expected_sizes.get(name)
            if expected is None or not os.path.isfile(path) or os.path.getsize(path) != expected:
                incomplete.append(name)
        if incomplete:
            raise IOError('文件未下载完整: ' + ', '.join(incomplete))

    @staticmethod
    def _game_update_is_updated_music_mix(source, destination):
        if os.path.normcase(os.path.normpath(destination)) != os.path.normcase('expandmd93.mix'):
            return False
        return not os.path.isfile(destination) or not filecmp.cmp(source, destination, shallow=False)

    def _game_update_install_files(self, all_names, temp_path, version, progress_bar, status_label, copy_func=None):
        if (QApplication.instance() is None
                or getattr(self, '_run_update_file_work_synchronously', False)):
            return self._game_update_install_files_sync(
                all_names, temp_path, version,
                progress_bar.setProperty, status_label.setText, copy_func)
        worker = _GameUpdateInstallWorker(self, all_names, temp_path, version, copy_func)
        worker.progress.connect(lambda value: progress_bar.setProperty('value', value))
        worker.status.connect(status_label.setText)
        self._game_update_install_worker = worker
        worker.start()
        loop = QEventLoop()
        worker.finished.connect(loop.quit)
        loop.exec_()
        error = worker.error
        worker.deleteLater()
        self._game_update_install_worker = None
        if error:
            raise error

    def _game_update_run_file_operation(self, operation, *args):
        """Run blocking update-file work on the update I/O worker."""
        if (QApplication.instance() is None
                or getattr(self, '_run_update_file_work_synchronously', False)):
            return operation(*args)
        worker = _GameUpdateFileWorker(operation, *args)
        loop = QEventLoop()
        worker.finished_result.connect(loop.quit)
        worker.start()
        loop.exec_()
        error = worker.error
        result = worker.result
        worker.deleteLater()
        if error:
            raise error
        return result

    @slow_stage('launcher.update_install')
    def _game_update_install_files_sync(self, all_names, temp_path, version,
                                        progress_callback, status_callback,
                                        copy_func=None):
        if copy_func is None:
            copy_func = copyfile_force
        music_mix_updated = False
        manifest_names = list(all_names)

        flag = []
        total = len(all_names) + 1
        index = 0
        progress_callback(_INSTALL_PROGRESS_START)
        status_callback(_translate(
            "MainWindow", "<html><head/><body><p>正在解压文件...</p></body></html>"))

        logging.info('开始安装游戏文件 version=%s temp_path=%s 共 %d 个文件',
                     version, temp_path, len(all_names))
        for n in all_names:
            src_file = os.path.join(temp_path, f"{n}_{version}")
            src_size = os.path.getsize(src_file) if os.path.isfile(src_file) else -1
            logging.info('安装文件 %d/%d: %s（缓存大小=%d）',
                         index + 1, len(all_names), n, src_size)
            if '.mix' in n and '_' not in n:
                music_mix_updated |= self._game_update_is_updated_music_mix(src_file, n)
                root_parent = os.path.dirname(n)
                if root_parent and not os.path.exists(root_parent):
                    os.makedirs(root_parent)
                try:
                    copy_func(src_file, n)
                    copyfile_force(src_file, os.path.join(temp_path, n))
                except PermissionError as exc:
                    raise PermissionError(
                        f'复制文件被拒绝: {n}（{exc}）。'
                        '文件可能被游戏进程占用或被杀毒软件拦截，'
                        '请关闭游戏并在杀毒软件中将游戏目录设为信任路径') from exc
                except OSError as exc:
                    raise OSError(f'复制文件失败: {n}（{exc}）') from exc
            elif '.zip' in n:
                if not zipfile.is_zipfile(src_file):
                    raise IOError(
                        f'无效的压缩文件: {n}（缓存文件 {src_file} 不是有效的 ZIP，'
                        f'实际大小={src_size}。可能是下载不完整或服务器文件损坏，'
                        '请重启启动器重新下载）')
                fz = None
                member_label = n
                new_path = src_file
                try:
                    fz = zipfile.ZipFile(src_file, 'r')
                    for file in fz.namelist():
                        try:
                            decoded_name = file.encode('cp437').decode('gbk')
                        except (UnicodeDecodeError, UnicodeEncodeError):
                            decoded_name = file
                        new_path = os.path.join(temp_path, decoded_name)
                        member_label = f'压缩包 {n} 内的 {file}'
                        try:
                            file_info = fz.getinfo(file)
                        except KeyError:
                            logging.warning('%s 在压缩包索引中不存在，跳过', member_label)
                            continue
                        if file_info.file_size > 0:
                            parent_dir = os.path.dirname(new_path)
                            if parent_dir and not os.path.exists(parent_dir):
                                os.makedirs(parent_dir)
                            with open(new_path, 'wb') as f:
                                f.write(fz.read(file))
                            music_mix_updated |= self._game_update_is_updated_music_mix(new_path, decoded_name)
                            root_parent = os.path.dirname(decoded_name)
                            if root_parent and not os.path.exists(root_parent):
                                os.makedirs(root_parent)
                            copy_func(new_path, decoded_name)
                            # ZIP itself is only a download container. Cache
                            # each materialized root file under the target
                            # version so switching can restore it later.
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
                        logging.info('解压完成 %s -> %s', member_label, new_path)
                except zipfile.BadZipFile as exc:
                    raise IOError(
                        f'解压时发现压缩包已损坏: {member_label}（{exc}）。'
                        '可能是下载不完整或写入中断，请重启启动器重新下载') from exc
                except zipfile.LargeZipFile as exc:
                    raise IOError(
                        f'压缩包超出 ZIP64 支持上限，无法打开: {member_label}（{exc}）') from exc
                except RuntimeError as exc:
                    raise IOError(
                        f'压缩包成员无法解压: {member_label}（{exc}，'
                        '可能加密或使用了不支持的压缩方式）') from exc
                except PermissionError as exc:
                    raise PermissionError(
                        f'写入文件被拒绝: {member_label} -> {new_path}（{exc}）。'
                        '可能被游戏进程占用或被杀毒软件拦截，'
                        '请关闭游戏并在杀毒软件中将游戏目录设为信任路径') from exc
                except OSError as exc:
                    raise OSError(
                        f'写入文件失败: {member_label} -> {new_path}（{exc}）') from exc
                finally:
                    if fz is not None:
                        fz.close()
            elif '.mix' in n and '_' in n:
                flag_label = n.split('_')[0]
                if flag_label not in flag:
                    flag.append(flag_label)
            else:
                root_parent = os.path.dirname(n)
                if root_parent and not os.path.exists(root_parent):
                    os.makedirs(root_parent)
                try:
                    copy_func(src_file, n)
                    copyfile_force(src_file, os.path.join(temp_path, n))
                except PermissionError as exc:
                    raise PermissionError(
                        f'复制文件被拒绝: {n}（{exc}）。'
                        '文件可能被游戏进程占用或被杀毒软件拦截，'
                        '请关闭游戏并在杀毒软件中将游戏目录设为信任路径') from exc
                except OSError as exc:
                    raise OSError(f'复制文件失败: {n}（{exc}）') from exc
            index += 1
            progress_callback(
                _INSTALL_PROGRESS_START +
                int((100 - _INSTALL_PROGRESS_START) * index / total))

        flag = list(set(flag))
        # Keep the materialized MIX in the version cache as well as in the
        # game root.  Split downloads (expandmd99_1.mix, ...) are not
        # switchable files themselves, so the merged output must be recorded
        # explicitly for version switching and manifest verification.
        if flag:
            for f in flag:
                try:
                    mergeFile(temp_path, f, version)
                except Exception as exc:
                    raise IOError(f'MIX 分片合并失败: {f}（{exc}）') from exc
                new_name = f'{f}.mix'
                merged_path = os.path.join(temp_path, new_name)
                versioned_merged_path = os.path.join(temp_path, f'{new_name}_{version}')
                if not os.path.isfile(merged_path):
                    raise IOError(f'MIX 分片合并失败: {new_name}（合并后文件不存在）')
                copyfile_force(merged_path, versioned_merged_path)
                music_mix_updated |= self._game_update_is_updated_music_mix(
                    merged_path, new_name)
                try:
                    copy_func(merged_path, new_name)
                except PermissionError as exc:
                    raise PermissionError(
                        f'复制文件被拒绝: {new_name}（{exc}）。'
                        '文件可能被游戏进程占用或被杀毒软件拦截，'
                        '请关闭游戏并在杀毒软件中将游戏目录设为信任路径') from exc
                except OSError as exc:
                    raise OSError(f'复制文件失败: {new_name}（{exc}）') from exc
                if new_name not in manifest_names:
                    manifest_names.append(new_name)

        progress_callback(100)
        save_manifest(temp_path, manifest_names, version)
        if music_mix_updated:
            worker = getattr(self, '_game_update_install_worker', None)
            if worker is not None:
                worker.music_mix_updated.emit()

    def _game_update_remove_extra(self, all_names, temp_path, version):
        exists_files = os.listdir(temp_path)
        for n in all_names:
            for name in exists_files:
                if n in name and '_' not in name and version not in name:
                    os.remove(os.path.join(temp_path, name))

    def _game_update_delete_old(self, base_path, version):
        def is_bigger(v1, v2):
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

    def _game_update_get_all_list(self, label, current_version, test_version):
        lines = self._game_update_read_file(
            os.path.join(self.paths.temp_dir, f'{label}/{self.paths.update_list_filename}')
        )
        if not lines:
            return {}

        sections = []
        current_section = None
        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith('#'):
                current_section = {'version': line[1:], 'files': []}
                sections.append(current_section)
                continue
            if current_section is None:
                continue
            fields = line.split()
            if len(fields) != 2:
                logging.warning('忽略格式错误的更新清单行: %s', line)
                continue
            name, size_text = fields
            try:
                size = int(size_text)
            except ValueError:
                logging.warning('忽略大小无效的更新清单行: %s', line)
                continue
            current_section['files'].append((name, size))

        versions = [section['version'] for section in sections]
        try:
            start = versions.index(current_version) + 1
        except ValueError:
            logging.warning('更新清单中找不到当前版本 %s', current_version)
            return {}

        selected_sections = []
        target_found = False
        for section in sections[start:]:
            selected_sections.append(section)
            if section['version'] == test_version:
                target_found = True
                break
        if not target_found:
            logging.warning('更新清单中找不到目标版本 %s', test_version)
            return {}

        # Update sections are deltas. Keep the latest entry for ordinary files,
        # and replace an older expandmdN MIX representation as a unit when a
        # later section changes between ZIP, whole MIX, and split MIX formats.
        files = {}
        mix_group_seen_in_section = set()
        for section in selected_sections:
            mix_group_seen_in_section.clear()
            for name, size in section['files']:
                match = re.fullmatch(r'(expandmd\d+)(?:_(\d+))?\.(mix|zip)', name, re.IGNORECASE)
                if match:
                    group = match.group(1).casefold()
                    if group not in mix_group_seen_in_section:
                        mix_group_seen_in_section.add(group)
                        for old_name in list(files):
                            old_match = re.fullmatch(
                                r'(expandmd\d+)(?:_\d+)?\.(?:mix|zip)',
                                old_name, re.IGNORECASE)
                            if old_match and old_match.group(1).casefold() == group:
                                del files[old_name]
                files[name] = size

        logging.info(
            '更新清单范围 current=%s target=%s sections=%s files=%d',
            current_version, test_version,
            [section['version'] for section in selected_sections], len(files))
        return files

    # ------------------------------------------------------------------
    # 下载版本切换辅助文件
    # ------------------------------------------------------------------

    def _game_update_download_single(self, cversion):
        """下载单个版本的增量补丁文件"""
        music_mix_updated = False

        def place_file(base_path, name):
            nonlocal music_mix_updated
            if '.' in name:
                source = os.path.join(base_path, name)
                changed_music_mix = self._game_update_is_updated_music_mix(source, name)
                move(source, name)
                music_mix_updated |= changed_music_mix
            else:
                names = os.listdir(os.path.join(base_path, name))
                if not os.path.exists(name):
                    os.mkdir(name)
                for n in names:
                    place_file(base_path, os.path.join(name, n))

        temp_path = self.paths.temp_dir + '/'
        url = f'{self.paths.url_base_patch}1.9/{cversion}.zip'
        ui = self.update_game_ui
        ui.label_13.setText(_translate("MainWindow", f"正在下载{cversion}相关文件..."))
        ui.progressBar_3.setProperty("value", 0)
        try:
            step = 100
            index = 0
            self._game_update_get_url(url, temp_path, index, step, 3)
            index += 1
            QApplication.processEvents()
        except Exception as e:
            logging.error(f'_game_update_download_single 下载出错: {e}')
            return

        temp_dir = self.paths.temp_dir
        zip_path = os.path.join(temp_dir, f'{cversion}.zip')
        if os.path.exists(zip_path):
            r = zipfile.is_zipfile(zip_path)
            if r:
                try:
                    fz = zipfile.ZipFile(zip_path, 'r')
                except (zipfile.BadZipFile, zipfile.LargeZipFile) as exc:
                    logging.error('启动器补丁压缩包损坏，无法打开: %s（%s）', zip_path, exc)
                    fz = None
                if fz is not None:
                    try:
                        for file in fz.namelist():
                            try:
                                file_size = fz.getinfo(file).file_size
                            except KeyError:
                                continue
                            try:
                                new_name = file.encode('cp437').decode('gbk')
                            except (UnicodeDecodeError, UnicodeEncodeError):
                                new_name = file
                            new_path = os.path.join(temp_path, new_name)
                            if file_size > 0:
                                pathsplit = new_path.split('/')
                                root_path = '/'.join(pathsplit[:-1])
                                if not os.path.exists(root_path):
                                    os.makedirs(root_path)
                                try:
                                    with open(new_path, 'wb') as f:
                                        f.write(fz.read(file))
                                except (zipfile.BadZipFile, RuntimeError) as exc:
                                    logging.error('启动器补丁解压失败: %s 内 %s（%s）',
                                                  zip_path, file, exc)
                                    break
                                except OSError as exc:
                                    logging.error('启动器补丁写入失败: %s -> %s（%s）',
                                                  zip_path, new_path, exc)
                                    break
                            else:
                                if not os.path.exists(new_path):
                                    os.makedirs(new_path)
                    finally:
                        fz.close()
            names = os.listdir(os.path.join(temp_dir, cversion))
            for name in names:
                if name in ('delete.list', 'rename.list', 'move.list'):
                    continue
                try:
                    place_file(os.path.join(temp_dir, cversion), name)
                except Exception:
                    pass
        self._game_update_process_list_file(temp_dir, cversion, 'delete.list', self._game_update_handle_delete)
        self._game_update_process_list_file(temp_dir, cversion, 'rename.list', self._game_update_handle_rename)
        self._game_update_process_list_file(temp_dir, cversion, 'move.list', self._game_update_handle_move)
        if music_mix_updated:
            self._enable_music_after_mix_update()
        try:
            os.remove(zip_path)
        except Exception:
            pass
        try:
            rmtree(os.path.join(temp_dir, cversion))
        except Exception:
            pass

    def _game_update_process_list_file(self, temp_dir, cversion, filename, handler):
        path = os.path.join(temp_dir, f'{cversion}/{filename}')
        if not os.path.exists(path):
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                lines = [l.strip('\n') for l in lines]
            for line in lines:
                handler(line)
        except Exception as e:
            logging.info(f'{filename} 处理失败: {e}')

    def _game_update_handle_delete(self, d):
        logging.info(f'delete: {d}')
        try:
            os.remove(d)
        except Exception:
            pass

    def _game_update_handle_rename(self, d):
        logging.info(f'rename: {d}')
        try:
            oldname, newname = d.split(' ')
            os.rename(oldname, newname)
        except Exception:
            pass

    def _game_update_handle_move(self, d):
        logging.info(f'move: {d}')
        try:
            oldname, newname = d.split(' ')
            move(oldname, newname)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # 启动器更新
    # ------------------------------------------------------------------

    def _game_update_open_update_exe(self):
        log_info('[game_update_mixin.py] 开始更新启动器', force=True)

        def get_version_time(ov, nv):
            v1list = ov.split('.')
            v2list = nv.split('.')
            return int(v2list[1]) - int(v1list[1])

        had_cn_name = os.path.exists(self.paths.start_game_cn_exe)
        final_name = self.paths.start_game_exe
        tmp_name = final_name + '.tmp'
        internal_name = '_internal'
        internal_old_name = '_internal_old'
        internal_renamed = False
        if os.path.isdir(internal_old_name):
            try:
                rmtree(internal_old_name)
            except OSError as exc:
                logging.warning('清理旧启动器依赖目录失败: %s', exc)
        if os.path.isdir(internal_name):
            try:
                os.rename(internal_name, internal_old_name)
                internal_renamed = True
            except OSError as exc:
                logging.warning('重命名启动器依赖目录失败，将继续更新 EXE: %s', exc)

        def restore_internal():
            if internal_renamed and not os.path.exists(internal_name) and os.path.exists(internal_old_name):
                try:
                    os.rename(internal_old_name, internal_name)
                except OSError as exc:
                    logging.error('恢复启动器依赖目录失败: %s', exc)

        possible_old_names = list(self.paths.possible_old_exe_names)
        for name in possible_old_names:
            if os.path.exists(name):
                if os.path.exists(tmp_name):
                    os.remove(tmp_name)
                os.rename(name, tmp_name)

        ui = self.update_game_ui
        temp_path = self.paths.temp_dir + '/'
        ui.pushButton_5.setDisabled(True)
        ui.label_12.show()
        ui.label_13.show()
        ui.progressBar_3.show()
        ui.progressBar_3.setProperty("value", 0)
        ui.label_13.setText(_translate("MainWindow", "正在更新启动器"))

        try:
            step = 100
            self._game_update_get_url(self.paths.url_run_game, temp_path, 0, step, 3)
        except Exception as e:
            logging.error(f'启动器下载失败: {e}')
            ui.progressBar_3.close()
            ui.label_12.close()
            ui.label_13.setText(_translate("MainWindow", "更新启动器失败，可能是由于网络原因，请重启启动器重新更新"))
            if not os.path.exists(tmp_name):
                os.rename(tmp_name, final_name)
            restore_internal()
            return

        new_exe_path = os.path.join(temp_path, os.path.basename(self.paths.url_run_game))
        if not os.path.exists(new_exe_path):
            ui.progressBar_3.close()
            ui.label_12.close()
            ui.label_13.setText(_translate("MainWindow", "更新启动器失败，可能是由于网络原因，请重启启动器重新更新"))
            if os.path.exists(tmp_name):
                os.rename(tmp_name, final_name)
            restore_internal()
            return

        if os.path.exists(final_name):
            os.remove(final_name)
        move(new_exe_path, final_name)

        if had_cn_name:
            copyfile_force(final_name, self.paths.start_game_cn_exe)

        ov = self.paths.launcher_version
        nv = self.latest_launcher_version
        try:
            times = get_version_time(ov, nv)
            ov = str(ov)
            left, right = ov.split('.')
            right = int(right)
        except Exception:
            logging.error('检测更新迭代次数失败')
            ui.progressBar_3.close()
            ui.label_12.close()
            ui.label_13.setText(_translate("MainWindow", "检测更新迭代次数失败，可能是由于文件错误，请重启启动器重新更新"))
            if os.path.exists(tmp_name):
                os.rename(tmp_name, final_name)
            restore_internal()
            return

        for i in range(times):
            cversion = f'{left}.{int(right + (i + 1))}'
            self._game_update_download_single(cversion)

        logging.info('启动器更新完成')
        log_info('[game_update_mixin.py] 启动器更新完成', force=True)
        ui.label_12.close()
        ui.label_13.close()
        ui.progressBar_3.close()
        ui.pushButton_5.close()
        ui.label_11.setText(_translate(
            "MainWindow",
            f"<html><head/><body><p>您的启动器为最新版{self.latest_launcher_version}</p></body></html>"))
        QMessageBox.information(self, "更新成功", "启动器版本更新成功, 请重启启动器查看更新")

    # ------------------------------------------------------------------
    # 游戏下载 / 更新
    # ------------------------------------------------------------------

    def _import_from_old_launcher(self):
        from launcher_lib.core.legacy_import import SAVES
        from launcher_lib.ui.legacy_import_dialog import LegacyImportDialog
        from launcher_lib.utils.game_process import is_game_process_running
        if (getattr(self, '_game_update_downloading', False)
                or getattr(self, '_game_update_install_worker', None) is not None):
            QMessageBox.information(self, '暂时无法导入', '正在下载或安装游戏，请完成后再导入。')
            return
        if is_game_process_running():
            QMessageBox.information(self, '暂时无法导入', '请先退出正在运行的游戏，再导入旧数据。')
            return
        dialog = LegacyImportDialog(
            os.getcwd(), self.user_config, is_inner=getattr(self, 'is_inner', False),
            game_installed=getattr(self, 'first_run', '0') == '0', parent=self)
        if dialog.exec_() != dialog.Accepted:
            return
        notes = ''.join(f'\n· {note}' for note in dialog.notes)
        if dialog.imported == {SAVES}:
            QMessageBox.information(self, '导入完成', '存档已导入。' + notes)
            return
        QMessageBox.information(
            self, '导入完成', '旧数据已导入，启动器即将关闭，请重新打开后使用。' + notes)
        self.close()

    def first_runing_download(self):
        log_info('[game_update_mixin.py] 开始首次下载', force=True)
        ui = self.update_game_ui
        self._game_update_temp_chunk = 0
        input_content = ui.lineEdit_3.text().replace(' ', '')
        if input_content != self.paths.download_password.replace(' ', ''):
            QMessageBox.critical(self, "密码错误",
                '请在启动器右边菜单栏中找到\u201c游戏说明\u201d按钮，仔细阅读\u201c安装说明\u201d以获取密码，密码输入不正确无法下载')
            return

        logging.info('密码正确，开始下载')
        # Version data is loaded asynchronously during startup. The first-run
        # button can be clicked before that task creates ``newest_version``.
        newest_version = getattr(self, 'newest_version', None)
        if not newest_version:
            release_version = getattr(self, 'release_version', None)
            if not release_version and hasattr(self, '_load_cached_version_info'):
                try:
                    self._load_cached_version_info()
                    release_version = getattr(self, 'release_version', None)
                    newest_version = getattr(self, 'newest_version', None)
                except Exception as exc:
                    log_warning(f'[game_update_mixin.py] Failed to load cached version: {exc}')
            newest_version = newest_version or release_version
            if not newest_version:
                QMessageBox.information(self, "版本信息未就绪", "正在获取最新版本信息，请稍后再试。")
                return
            self.newest_version = newest_version
        ui.label_8.show()
        ui.progressBar_2.show()
        ui.progressBar_2.setProperty("value", 0)

        temp_path = self.paths.release_dir + '/'
        try:
            self._game_update_run_file_operation(
                helpers_get_url, self.paths.url_release_update_list, temp_path)
        except Exception:
            logging.error('网络未连接，请稍后再试...')
            QMessageBox.information(self, "网络无法连接", self._NETWORK_ERROR_MSG)
            ui.label_8.close()
            ui.progressBar_2.close()
            return

        data = self._game_update_read_file(
            os.path.join(self.paths.release_dir, self.paths.update_list_filename))
        data = [n.strip('\n') for n in data]
        all_names, names = self._game_update_parse_list(data, temp_path, newest_version)

        urls = []
        extra = getattr(self, 'extra_info', {})
        for n in names:
            if 'release_address' not in extra:
                urls.append(self.paths.url_release_download_base + n)
            else:
                for address in extra['release_address']:
                    urls.append(address + n)
        ui.pushButton_3.setDisabled(True)
        stage = 'download'
        try:
            self._game_update_downloading_files(urls, temp_path, newest_version, prog_type=2,
                                                expected_sizes=self._game_update_expected_sizes)
            self._game_update_run_file_operation(
                self._game_update_check_files, all_names,
                self._game_update_expected_sizes, temp_path, newest_version)
            ui.progressBar_2.setProperty("value", _DOWNLOAD_PROGRESS_END)
            QApplication.processEvents()
            stage = 'unzip'
            self._game_update_install_files(
                all_names, temp_path, newest_version,
                progress_bar=ui.progressBar_2,
                status_label=ui.label_8,
                copy_func=copyfile_force,
            )
            stage = 'post'
            QMessageBox.information(self, "下载成功", "您已完成下载，现在可正常运行游戏了")
            log_info('[game_update_mixin.py] 首次下载完成', force=True)
            ui.label_6.setText(_translate(
                "MainWindow", "<html><head/><body><p align=\"center\">您已完成首次下载</p></body></html>"))
            ui.label_6.setMinimumWidth(0)
            ui.label_6.setWordWrap(True)
            ui.label_6.setAlignment(Qt.AlignCenter)
            ui.label_7.close()
            ui.label_8.close()
            ui.lineEdit_3.close()
            ui.pushButton_3.close()
            ui.progressBar_2.close()
            ui.tab.setDisabled(False)
            ui.tab_2.setDisabled(False)

            # ---- post-download 逻辑（原在 VersionMixin 中）----
            with open(self.paths.first_run_cc, 'w') as f:
                f.write('0')
                self.first_run = '0'
            self.ui.pushButton_singleplayer.setText(_translate("MainWindow", "单人游戏"))
            self.ui.pushButton_singleplayer.show()
            log_info('[game_update_mixin.py] 首次下载成功，热重载 mix 数据', force=True)
            self._reload_mix_after_download()
            with open(self.paths.release_version_history_lst, 'w') as f:
                f.write(self.newest_version)
            self.user_config.set('release_version_history', self.newest_version)
            self.user_config.save_if_dirty()
            logging.info('写入release history version成功')
            self.release_version_history = self.newest_version
        except Exception as exc:
            if stage == 'download':
                logging.exception('首次下载未完成')
                QMessageBox.warning(self, "下载未完成", f"游戏文件尚未下载完整，请重试。\n{exc}")
            elif stage == 'unzip':
                logging.exception('首次下载解压/安装失败')
                detail = self._game_update_unzip_error_text(exc)
                QMessageBox.warning(self, "解压失败", detail)
            else:
                logging.exception('首次下载后处理失败')
                QMessageBox.warning(
                    self, "安装未完成",
                    f"游戏文件已下载，但安装完成后处理出现问题。\n{exc}")
            ui.label_8.close()
            ui.progressBar_2.close()
            ui.pushButton_3.setDisabled(False)

    def update_games_offical(self, version):
        log_info(f'[game_update_mixin.py] 开始正式版更新 version={version}', force=True)
        ui = self.update_game_ui
        temp_path = self.paths.release_dir + '/'
        try:
            self._game_update_run_file_operation(
                helpers_get_url, self.paths.url_release_update_list, temp_path)
        except Exception:
            QMessageBox.information(self, "网络无法连接", self._NETWORK_ERROR_MSG)
            ui.label_5.close()
            ui.progressBar.close()
            return False

        data = self._game_update_read_file(
            os.path.join(self.paths.release_dir, self.paths.update_list_filename))
        data = [n.strip('\n') for n in data]
        all_names, names = self._game_update_parse_list(data, temp_path, version)

        urls = []
        extra = getattr(self, 'extra_info', {})
        for n in names:
            if 'release_address' not in extra:
                urls.append(self.paths.url_release_download_base + n)
            else:
                for address in extra['release_address']:
                    urls.append(address + n)
        ui.pushButton.setDisabled(True)
        stage = 'download'
        try:
            self._game_update_downloading_files(urls, temp_path, version, prog_type=1,
                                                expected_sizes=self._game_update_expected_sizes)
            self._game_update_run_file_operation(
                self._game_update_check_files, all_names,
                self._game_update_expected_sizes, temp_path, version)
            ui.progressBar.setProperty("value", _DOWNLOAD_PROGRESS_END)
            QApplication.processEvents()
            stage = 'unzip'
            self._game_update_install_files(
                all_names, temp_path, version,
                progress_bar=ui.progressBar,
                status_label=ui.label_5,
                copy_func=copyfile_force,
            )
            stage = 'remove file'
            try:
                self._game_update_run_file_operation(
                    self._game_update_remove_extra, all_names, temp_path, version)
            except Exception:
                pass
            QMessageBox.information(self, "更新成功", "您已经更新为最新版了")
            log_info(f'[game_update_mixin.py] 正式版更新成功 version={version}', force=True)
            ui.label.setText(_translate("MainWindow", f"<html><head/><body><p align='center'>您的版本已是最新版本</p></body></html>"))
            ui.label_2.close()
            ui.label_5.close()
            ui.lineEdit_2.close()
            ui.pushButton.close()
            ui.progressBar.close()
            ui.label_9.setText(_translate("MainWindow", f"<html><head/><body><p>您现在为正式服版本{version}</p></body></html>"))
            copyfile_force(
                os.path.join(self.paths.release_dir, self.paths.version_filename),
                self.paths.version_filename)
            return True
        except Exception as exc:
            if stage == 'download':
                logging.exception('正式版游戏下载未完成')
                QMessageBox.warning(self, "下载未完成", f"游戏文件尚未下载完整，请重试。\n{exc}")
            elif stage == 'unzip':
                logging.exception('正式服更新解压/安装失败 version=%s', version)
                detail = self._game_update_unzip_error_text(exc)
                QMessageBox.information(self, "解压失败", detail)
            else:
                QMessageBox.information(self, "清理缓存失败", "可能是未知的错误，请重新尝试")
            ui.label_5.close()
            ui.progressBar.close()
            ui.pushButton.setDisabled(False)
            return False

    def update_games(self):
        log_info('[game_update_mixin.py] 开始更新游戏', force=True)
        ui = self.update_game_ui
        input_content = ui.lineEdit_2.text()
        quns = self._game_update_read_file(self.paths.qun_lst)
        quns = [q.strip('\n') for q in quns]
        inner = getattr(self, 'is_inner', False)
        if not input_content and not inner:
            QMessageBox.critical(self, "输入错误", "您还未输入您所在的群号，无法下载")
            return False
        elif input_content not in quns and not inner:
            QMessageBox.critical(self, "输入错误", "您输入的群号无效")
            return False

        logging.info('群号正确或内测成员可下载更新')
        ui.label_5.show()
        ui.progressBar.show()
        ui.progressBar.setProperty("value", 0)

        tv = self.test_version_history
        if tv is None:
            tv = self.current_version
        else:
            if (
                '_test' in self.newest_version and '_test' not in self.current_version
                or '_test' not in self.newest_version and '_test' in self.current_version
            ):
                self.switch_version()

        if '_test' in self.newest_version:
            temp_path = self.paths.test_dir + '/'
            label = 'test'
        else:
            temp_path = self.paths.release_dir + '/'
            label = 'release'

        if label == 'release':
            is_update = self.update_games_offical(self.newest_version)
            return is_update

        url = f'{self.paths.url_test_download_base}{label}/{self.paths.update_list_filename}'
        try:
            self._game_update_run_file_operation(helpers_get_url, url, temp_path)
        except Exception:
            QMessageBox.information(self, "网络无法连接", self._NETWORK_ERROR_MSG)
            ui.label_5.close()
            ui.progressBar.close()
            return False
        logging.info('获取更新名单')

        ui.pushButton.setDisabled(True)
        names_keys = self._game_update_get_all_list(label, tv, self.newest_version)

        names = []
        all_names = []
        expected_sizes = {}
        self._game_update_all_size = 0
        self._game_update_has_size = 0
        for n in names_keys:
            s = names_keys[n]
            try:
                s = int(s)
            except Exception:
                continue
            self._game_update_all_size += s
            all_names.append(n)
            expected_sizes[n] = s
            cached = os.path.join(temp_path, n + '_' + self.newest_version)
            if os.path.exists(cached):
                if os.stat(cached).st_size == s:
                    self._game_update_has_size += s
                    continue
            names.append(n)

        urls = []
        extra = getattr(self, 'extra_info', {})
        for key in names:
            if 'release_address' not in extra:
                urls.append(f'{self.paths.url_test_download_base}{label}/' + key)
            else:
                for address in extra['test_address']:
                    urls.append(address + key)

        stage = 'download'
        try:
            self._game_update_downloading_files(urls, temp_path, self.newest_version, prog_type=1,
                                                expected_sizes=expected_sizes)
            self._game_update_run_file_operation(
                self._game_update_check_files, all_names, expected_sizes,
                temp_path, self.newest_version)
            ui.progressBar.setProperty("value", _DOWNLOAD_PROGRESS_END)
            QApplication.processEvents()
            stage = 'unzip'
            self._game_update_install_files(
                all_names, temp_path, self.newest_version,
                progress_bar=ui.progressBar,
                status_label=ui.label_5,
                copy_func=copyfile_force_after_save,
            )
            QMessageBox.information(self, "更新成功", "您已经更新为最新版了")
            log_info(f'[game_update_mixin.py] 更新成功 version={self.newest_version}', force=True)
            ui.label.setText(_translate("MainWindow", f"<html><head/><body><p align='center'>您的版本已是最新版本</p></body></html>"))
            ui.label_2.close()
            ui.label_5.close()
            ui.lineEdit_2.close()
            ui.pushButton.close()
            ui.progressBar.close()
            if label == 'test':
                ui.tab_4.setDisabled(False)
                ui.label_9.setText(_translate(
                    "MainWindow", f"<html><head/><body><p>您现在为内测服版本{self.newest_version}</p></body></html>"))
            else:
                ui.label_9.setText(_translate(
                    "MainWindow", f"<html><head/><body><p>您现在为正式服版本{self.newest_version}</p></body></html>"))
            copyfile_force_after_save(
                os.path.join(self.paths.temp_dir, f'{label}/{self.paths.version_filename}'),
                self.paths.version_filename)
            try:
                self._game_update_run_file_operation(
                    self._game_update_delete_old, temp_path, self.newest_version)
            except Exception:
                pass

            # ---- post-update 逻辑（原在 VersionMixin 中）----
            from launcher_lib.core.version_mixin import game_version_label
            self.ui.label_78.setText(game_version_label(self.newest_version))
            self.current_version = self.newest_version
            logging.info('更新成功')
            if '_test' in self.newest_version:
                with open(self.paths.test_version_history_lst, 'w') as f:
                    f.write(self.newest_version)
                logging.info('写入test history version成功')
                self.test_version_history = self.newest_version
                self.user_config.set('test_version_history', self.newest_version)
            else:
                with open(self.paths.release_version_history_lst, 'w') as f:
                    f.write(self.newest_version)
                logging.info('写入release history version成功')
                self.release_version_history = self.newest_version
                self.user_config.set('release_version_history', self.newest_version)
            self.user_config.save_if_dirty()
            return True
        except Exception as exc:
            if stage == 'download':
                logging.exception('%s服游戏下载未完成', label)
                QMessageBox.warning(self, "下载未完成", f"游戏文件尚未下载完整，请重试。\n{exc}")
            elif stage == 'unzip':
                logging.exception('%s服更新解压/安装失败 version=%s', label, self.newest_version)
                detail = self._game_update_unzip_error_text(exc)
                QMessageBox.information(self, "解压失败", detail)
            else:
                QMessageBox.information(self, "清理缓存失败", "可能是未知的错误，请重新尝试")
            ui.label_5.close()
            ui.progressBar.close()
            ui.pushButton.setDisabled(False)
            return False

    # ------------------------------------------------------------------
    # 内测认证
    # ------------------------------------------------------------------

    def _game_update_inner_test_validate(self):
        log_info('[game_update_mixin.py] 开始内测认证')
        logging.info('开始内测认证')
        ui = self.update_game_ui
        save_path = self.paths.inner_member_lst
        input_content = ui.lineEdit.text().strip().lstrip('\ufeff')
        pending_test_list = getattr(self, '_pending_test_list', None) or getattr(self, 'test_list', None)
        if pending_test_list:
            self.update_inner_people_list(pending_test_list)
        inner_people = {str(code).strip().lstrip('\ufeff') for code in self._game_update_inner_people_list if str(code).strip()}

        def apply_inner_authenticated_state():
            self.is_inner = True
            self._game_update_is_inner = True
            self._pending_inner_authenticated = True
            ui.label_4.setText(_translate("MainWindow", "<html><head/><body><p>您已成功认证</p></body></html>"))
            ui.label_3.close()
            ui.lineEdit.close()
            ui.pushButton_2.close()
            ui.label_2.close()
            ui.lineEdit_2.close()
            required_version_attrs = (
                'current_version',
                'release_version',
                'test_version',
                'release_version_history',
                'test_version_history',
            )
            if not all(hasattr(self, attr) for attr in required_version_attrs):
                return
            self.control_version()
            self.modify_switch_version(self.current_version)
            self.check_launcher_version(self.paths.launcher_version)

        if not input_content:
            QMessageBox.critical(self, "认证失败", "您还未输入内测认证码")
        elif input_content not in inner_people:
            QMessageBox.critical(self, "认证失败", "您的内测认证码无效")
        else:
            if not os.path.exists(save_path):
                with open(save_path, 'w', encoding='utf-8') as f:
                    f.write(input_content + '#' + self._game_update_user_name)
                apply_inner_authenticated_state()
                QMessageBox.information(self, "认证成功", "您已认证成功，即可查看内测更新。")
            else:
                with open(save_path, 'r', encoding='utf-8') as f:
                    data = f.readline()
                data = data.strip('\n')
                code, name = data.split('#')
                code = code.strip().lstrip('\ufeff')
                name = name.strip()
                if name == self._game_update_user_name and input_content == code:
                    QMessageBox.information(self, "温馨提示", "您已成功认证内测，无需重复认证")
                    apply_inner_authenticated_state()
                elif name == self._game_update_user_name and input_content != code:
                    QMessageBox.critical(self, "认证异常", "请勿使用他人的内测认证码，本次认证无效")
                else:
                    QMessageBox.critical(
                        self, "认证异常",
                        "检测到当前内测用户环境异常，认证失败！请联系我爱二次元FM")

    # ------------------------------------------------------------------
    # 内测人员管理
    # ------------------------------------------------------------------

    def update_inner_people_list(self, lst):
        for l in lst:
            code = str(l).strip().lstrip('\ufeff')
            if code and code not in self._game_update_inner_people_list:
                self._game_update_inner_people_list.append(code)
        self._game_update_init_is_inner()

    def _game_update_init_is_inner(self):
        path = self.paths.inner_member_lst
        if not os.path.exists(path):
            return
        true1 = False
        true2 = False
        try:
            with open(path, 'r') as f:
                data = f.readline()
            code, name = data.split('#')
            code = code.strip().lstrip('\ufeff')
            name = name.strip()
            if code in self._game_update_inner_people_list and name == self._game_update_user_name:
                true1 = True
        except Exception:
            pass
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = f.readline()
            code, name = data.split('#')
            code = code.strip().lstrip('\ufeff')
            name = name.strip()
            if code in self._game_update_inner_people_list and name == self._game_update_user_name:
                true2 = True
        except Exception:
            pass

        if true1 or true2:
            ui = self.update_game_ui
            ui.label_4.setText(_translate("MainWindow", "<html><head/><body><p>您已成功认证</p></body></html>"))
            self.is_inner = True
            self._game_update_is_inner = True
            logging.info('检测是否是内测')

    # ------------------------------------------------------------------
    # UI 状态修改方法（供 version_mixin 调用）
    # ------------------------------------------------------------------

    def _request_game_update_visual_refresh(self):
        dispatcher = getattr(self, '_game_update_dispatcher', None)
        if dispatcher is not None:
            dispatcher.request_refresh()

    def modify_update_game(self, state, newest_version, current_version,
                           test_version_history=None, release_verion_history=None):
        """state == 0 不需要更新"""
        ui = self.update_game_ui
        ui.label.setWordWrap(True)
        ui.label.setMaximumWidth(16777215)
        inner = getattr(self, 'is_inner', False)
        if inner:
            ui.label_2.close()
            ui.lineEdit_2.close()
            if not state:
                ui.label.setText(_translate(
                    "MainWindow", f"<html><head/><body><p align='center'>您的版本已是最新版本{current_version}</p></body></html>"))
                ui.label_2.close()
                ui.lineEdit_2.close()
                ui.pushButton.close()
                if test_version_history is None:
                    ui.tab_4.setDisabled(True)
            else:
                if '_test' in newest_version:
                    if test_version_history is None:
                        ui.tab_4.setDisabled(True)
                        ui.label.setText(_translate(
                            "MainWindow",
                            f"<html><head/><body><p align='center'>您的版本落后于最新版本{newest_version}，请及时更新。（当前版本{current_version}）</p></body></html>"))
                        ui.pushButton.show()
                    elif test_version_history == newest_version:
                        ui.label.setText(_translate(
                            "MainWindow", f"<p align='center'>您已下载最新版本{newest_version}，当前版本{current_version}</p>"))
                        ui.pushButton.close()
                    else:
                        ui.label.setText(_translate(
                            "MainWindow",
                            f"<html><head/><body><p align='center'>您的版本落后于最新版本{newest_version}，请及时更新。（当前已有测试版本{test_version_history}， 当前版本{current_version}）</p></body></html>"))
                        ui.pushButton.show()
                else:
                    if release_verion_history == newest_version:
                        ui.label.setText(_translate(
                            "MainWindow", f"<p align='center'>您已下载最新版本{newest_version}，当前版本{current_version}</p>"))
                        ui.pushButton.close()
                    else:
                        ui.label.setText(_translate(
                            "MainWindow",
                            f"<html><head/><body><p align='center'>您的版本落后于最新正式版{newest_version}，请及时更新。（当前已有测试版本{test_version_history}， 当前版本{current_version}）</p></body></html>"))
                        ui.pushButton.show()
        else:
            if not state:
                ui.label.setText(_translate(
                    "MainWindow", f"<html><head/><body><p align='center'>您的版本已是最新版本{current_version}</p></body></html>"))
                ui.label_2.close()
                ui.lineEdit_2.close()
                ui.pushButton.close()
                ui.tab_4.setDisabled(True)
            else:
                ui.tab_4.setDisabled(True)
                ui.label.setText(_translate(
                    "MainWindow",
                    f"<html><head/><body><p align='center'>您的版本落后于最新版本{newest_version}，请及时更新。（当前版本{current_version}）</p></body></html>"))
        self._request_game_update_visual_refresh()

    def modify_first_run(self, state):
        ui = self.update_game_ui
        if not state:
            ui.label_6.setText(_translate(
                "MainWindow", "<html><head/><body><p align=\"center\">您已完成首次下载</p></body></html>"))
            ui.label_6.setMinimumWidth(0)
            ui.label_6.setWordWrap(True)
            ui.label_6.setAlignment(Qt.AlignCenter)
            ui.label_7.close()
            ui.lineEdit_3.close()
            ui.pushButton_3.close()
        else:
            ui.label_6.setMinimumWidth(0)
            ui.label_6.setWordWrap(True)
            ui.label_6.setAlignment(Qt.AlignCenter)
            ui.tab.setDisabled(True)
            ui.tab_2.setDisabled(True)
            ui.tab_4.setDisabled(True)
        self._request_game_update_visual_refresh()

    def modify_switch_version(self, cv):
        ui = self.update_game_ui
        if '_test' in cv:
            ui.label_9.setText(_translate(
                "MainWindow", f"<html><head/><body><p>您现在为内测服版本{cv}</p></body></html>"))
        else:
            ui.label_9.setText(_translate(
                "MainWindow", f"<html><head/><body><p>您现在为正式服版本{cv}</p></body></html>"))

    def check_launcher_version(self, local_launcher_version):
        inner = getattr(self, 'is_inner', False)
        if inner:
            version_file = self.paths.launcher_version_beta
        else:
            version_file = self.paths.launcher_version_new

        try:
            new_version = self._game_update_read_file(version_file, single=True)
            if new_version:
                new_version = new_version.strip('\n')
            else:
                new_version = local_launcher_version
        except Exception:
            new_version = local_launcher_version
            logging.error('检测启动器最新版失败')

        ui = self.update_game_ui
        try:
            update_available = not self._version_at_least(local_launcher_version, new_version)
        except (AttributeError, ValueError):
            logging.error('启动器版本比较失败: local=%r remote=%r', local_launcher_version, new_version)
            update_available = False
        if update_available:
            ui.label_11.setText(_translate(
                "MainWindow",
                f"<html><head/><body><p>您的启动器版本落后于最新版本{new_version}，请及时更新。（当前版本{local_launcher_version}）</p></body></html>"))
        else:
            ui.label_11.setText(_translate(
                "MainWindow",
                f"<html><head/><body><p>您的启动器为最新版{local_launcher_version}</p></body></html>"))
            ui.pushButton_5.close()
        self.local_launcher_version = local_launcher_version
        self.latest_launcher_version = new_version

    # ------------------------------------------------------------------
    # 关闭时清理（由主窗口 closeEvent 调用）
    # ------------------------------------------------------------------

    def _game_update_closing_cleanup(self):
        """在主窗口关闭时检查是否有下载任务进行中"""
        install_worker = getattr(self, '_game_update_install_worker', None)
        if install_worker is not None and install_worker.isRunning():
            log_info('[game_update_mixin.py] 文件安装进行中，拒绝关闭启动器', force=True)
            return False
        if getattr(self, '_game_update_downloading', False):
            reply = QMessageBox.question(
                self, '温馨提示',
                '您正有下载任务进行中，确定要关闭窗口吗?\n选择"是"将取消当前下载（已下载部分会保留，下次可断点续传）',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if reply == QMessageBox.Yes:
                self._game_update_cancel_requested = True
                worker = getattr(self, '_game_update_worker', None)
                if worker is not None:
                    worker.cancel_requested = True
                return True
            else:
                return False
        return True
