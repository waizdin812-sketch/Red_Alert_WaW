# -*- coding: utf-8 -*-
"""版本控制与更新 Mixin

包含版本检查、更新下载、版本切换、首次运行下载等功能。
"""
import os
import re
import sys
import logging
import json
import subprocess
import traceback
import zipfile
import time
from concurrent.futures import ThreadPoolExecutor

from shutil import rmtree

from PyQt5 import QtCore
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import QObject, QEventLoop, pyqtSignal

from launcher_lib.core.helpers import (
    error_msg,
    get_url,
    file_sha256,
    copyfile_force,
    removefile_force,
    is_contain_chinese_space,
    is_game_process_running,
    subrun,
    load_manifest,
    mergeFile,
)
from launcher_lib.core.logger import log_info, log_error, log_warning
from launcher_lib.core.performance_diagnostics import slow_stage

_translate = QtCore.QCoreApplication.translate
_VERSION_IO_EXECUTOR = ThreadPoolExecutor(
    max_workers=1, thread_name_prefix='WAWVersionIO')


class _FutureNotifier(QObject):
    finished = pyqtSignal()
    progress = pyqtSignal(str, int, int)


class VersionMixin:
    """版本控制与更新相关方法的 Mixin"""

    @staticmethod
    def _run_file_operation(operation, *args, **kwargs):
        """Run blocking file work off the GUI thread while Qt keeps dispatching."""
        future = _VERSION_IO_EXECUTOR.submit(operation, *args, **kwargs)
        if future.done():
            return future.result()

        loop = QEventLoop()
        notifier = _FutureNotifier()
        notifier.finished.connect(loop.quit)
        future.add_done_callback(lambda _future: notifier.finished.emit())
        if not future.done():
            loop.exec_()
        return future.result()

    def _has_incomplete_current_install(self, version):
        manifest_path = os.path.join(self.paths.release_dir, 'manifest.json')
        list_path = os.path.join(self.paths.release_dir, self.paths.update_list_filename)
        if not os.path.isfile(list_path):
            return False
        try:
            release_version_path = os.path.join(self.paths.release_dir, self.paths.version_filename)
            if not os.path.isfile(release_version_path):
                return False
            with open(release_version_path, encoding='utf-8') as stream:
                if stream.read().strip() != version:
                    return False
            with open(list_path, encoding='utf-8') as stream:
                expected = {parts[0]: int(parts[1]) for line in stream
                            if len(parts := line.strip().split()) == 2}
            if not expected:
                return False
            missing = []
            if os.path.isfile(manifest_path):
                with open(manifest_path, encoding='utf-8') as stream:
                    manifest = json.load(stream)
                if manifest.get('version') == version:
                    files = manifest.get('files', {})
                    missing = [name for name in expected if name not in files]
            for name, size in expected.items():
                final_path = os.path.join(self.paths.release_dir, f'{name}_{version}')
                part_path = final_path + '.part'
                if (os.path.isfile(part_path) and
                        (not os.path.isfile(final_path) or os.path.getsize(final_path) != size)):
                    missing.append(name)
            if missing:
                logging.warning('当前版本安装文件不完整: %s', ', '.join(set(missing)))
            return bool(missing)
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            logging.warning('无法检查当前版本安装清单: %s', exc)
            return False

    @staticmethod
    def _parse_version(version):
        """Parse numeric launcher versions consistently across update paths."""
        normalized = str(version or '').strip().lower().replace('_test', '')
        match = re.fullmatch(r'v?(\d+(?:\.\d+)*)', normalized)
        if not match:
            raise ValueError(f'无效版本号: {version!r}')
        return tuple(int(part) for part in match.group(1).split('.'))

    @classmethod
    def _version_at_least(cls, current, required):
        left = cls._parse_version(current)
        right = cls._parse_version(required)
        length = max(len(left), len(right))
        return left + (0,) * (length - len(left)) >= right + (0,) * (length - len(right))

    def control_version(self):
        log_info('[version_mixin.py] VersionMixin.control_version: 开始检查版本状态')
        def validate_version_is_newest(v, cv):  # 判断本地是否是最新版
            try:
                return self._version_at_least(cv, v)
            except (AttributeError, ValueError) as e:
                logging.error(f'validate_version_is_newest parse error: {e}')
                return True
        
        if not self.is_inner:  # and '_test' in self.test_version: # 非内测，处理要方便很多
            self.newest_version = self.release_version
            # 检查本地是否是最新版，然后显示右上角对应的文字变化
            is_new = validate_version_is_newest(
                self.newest_version, self.current_version)

            if is_new:  # 如果本地是最新版，则不需要改变任何东西
                log_info(f'[version_mixin.py] VersionMixin.control_version: 当前版本 {self.current_version} 已是最新')
                self.ui.label_78.setText(_translate(
                    "MainWindow", f"<html><head/><body><p align=\"center\">{self.current_version}</p></body></html>"))
                self._cache_update_window_call('modify_update_game',
                    0, self.newest_version, self.current_version)  # 0表示不提示版本落后，没有更新按钮
            else:
                log_info(f'[version_mixin.py] VersionMixin.control_version: 发现新版本 {self.newest_version}，当前 {self.current_version}', force=True)
                self._cache_update_window_call('modify_update_game',
                    1, self.newest_version, self.current_version)  # 1表示需要更新
        else:
            if self.release_version_history is None:
                logging.info('内测玩家尚未首次安装')
                self.newest_version = self.release_version
                self.ui.label_78.setText(_translate(
                    "MainWindow", f"<html><head/><body><p align=\"center\">{self.current_version}</p></body></html>"))
                self._cache_update_window_call('modify_update_game',
                    0, self.newest_version, self.current_version, self.test_version_history)  # 0表示不提示版本落后，没有更新按钮
            elif self.release_version_history == self.release_version: # 说明玩家正式版本最新，只需要检查测试版了
                if self.test_version_history is None or self.test_version_history != self.test_version: # 玩家未更新过内测版或者内测版本更低，说明需要更新
                    self.newest_version = self.test_version
                    self._cache_update_window_call('modify_update_game',
                        1, self.newest_version, self.current_version, self.test_version_history) 
                else:
                    logging.info('内测玩家内测版本为最新版')
                    self.newest_version = self.test_version
                    self.ui.label_78.setText(_translate(
                        "MainWindow", f"<html><head/><body><p align=\"center\">{self.current_version}</p></body></html>"))
                    self._cache_update_window_call('modify_update_game',
                        0, self.newest_version, self.current_version, self.test_version_history)  # 0表示不提示版本落后，没有更新按钮
            else: # 说明玩家的正式版也没更新好
                self.newest_version = self.release_version # 当前需要先将正式版更新好
                # 这种情况下，内测玩家的current_version无论是正式还是内测都要比release_version低。【属于正式版刚发布的情形】
                self._cache_update_window_call('modify_update_game',
                    1, self.newest_version, self.current_version, self.test_version_history, self.release_version_history)  # 1表示需要更新

    def _find_cache_file(self, cache_dir, name, version=None):
        """在缓存目录中查找官方文件，优先不带版本后缀，其次带版本后缀。"""
        plain = os.path.join(cache_dir, name)
        if os.path.exists(plain) and os.path.isfile(plain):
            return plain
        if version:
            versioned = os.path.join(cache_dir, f'{name}_{version}')
            if os.path.exists(versioned) and os.path.isfile(versioned):
                return versioned
            # Older switch code passed the cache bucket name (``release`` or
            # ``test``) here, while downloaded files are suffixed with the
            # numeric version. Fall back to the only versioned cache entry so
            # ZIP members can still be discovered and restored.
            prefix = f'{name}_'
            candidates = [
                os.path.join(cache_dir, entry)
                for entry in os.listdir(cache_dir)
                if entry.startswith(prefix)
                and os.path.isfile(os.path.join(cache_dir, entry))
            ]
            if len(candidates) == 1:
                return candidates[0]
        return None

    @staticmethod
    def _decode_archive_member_name(name):
        """Decode legacy ZIP names and reject paths escaping the game root."""
        try:
            decoded = name.encode('cp437').decode('gbk')
        except (UnicodeDecodeError, UnicodeEncodeError):
            decoded = name
        normalized = os.path.normpath(decoded).replace('\\', '/')
        if normalized in {'', '.', '..'} or normalized.startswith('../'):
            return None
        return normalized

    @slow_stage('launcher.version_verify')
    def _verify_root_files(self, filenames, cache_dir, version, ignored_names=None, progress_callback=None):
        """校验根目录文件是否与缓存(.temp)官方文件一致。

        返回 (mismatched, missing_cache)：
        - mismatched: 根目录存在、缓存也存在，但两者 SHA256 不一致的文件名
        - missing_cache: 根目录存在，但缓存中找不到官方文件的文件名
        """
        mismatched = []
        missing_cache = []
        ignored_names = {str(name).replace('\\', '/').lower()
                         for name in (ignored_names or ())}
        candidates = [name for name in filenames
                      if str(name).replace('\\', '/').lower() not in ignored_names]
        total = len(candidates)
        completed = 0
        for name in candidates:
            if progress_callback:
                progress_callback(name, completed, total)
            if str(name).replace('\\', '/').lower() in ignored_names:
                continue
            root_file = f'./{name}'
            if not os.path.exists(root_file) or not os.path.isfile(root_file):
                # 根目录没有该文件，无需校验（切换时会从缓存复制）
                completed += 1
                if progress_callback:
                    progress_callback(name, completed, total)
                continue
            cache_file = self._find_cache_file(cache_dir, name, version)
            if cache_file is None:
                missing_cache.append(name)
                completed += 1
                if progress_callback:
                    progress_callback(name, completed, total)
                continue
            hash_started = time.perf_counter()
            root_sha = file_sha256(root_file)
            root_elapsed = time.perf_counter() - hash_started
            hash_started = time.perf_counter()
            cache_sha = file_sha256(cache_file)
            cache_elapsed = time.perf_counter() - hash_started
            logging.info(
                '[version_switch_timing] verify_file=%s root_elapsed=%.3f s cache_elapsed=%.3f s root_bytes=%d cache_bytes=%d match=%s',
                name, root_elapsed, cache_elapsed,
                os.path.getsize(root_file), os.path.getsize(cache_file),
                root_sha is not None and root_sha == cache_sha)
            if root_sha is None or cache_sha is None:
                missing_cache.append(name)
            elif root_sha != cache_sha:
                mismatched.append(name)
            completed += 1
            if progress_callback:
                progress_callback(name, completed, total)
        return mismatched, missing_cache

    def _rollback_switch(self, file_replaced, backup_dir):
        """用切换前备份恢复根目录文件，回退失败的切换。"""
        for fi in file_replaced:
            backup_file = os.path.join(backup_dir, fi)
            if os.path.exists(backup_file):
                copyfile_force(backup_file, fi)
            else:
                # 切换前根目录没有该文件，回退时应移除切换过程中可能写入的文件
                root_file = f'./{fi}'
                if os.path.exists(root_file):
                    removefile_force(root_file)

    @slow_stage('launcher.version_switch')
    def _switch_version(self, cv, rv, tv):
        timing_started = time.perf_counter()
        timing_stage = None
        stage_started = timing_started

        def mark_stage(name):
            nonlocal timing_stage, stage_started
            now = time.perf_counter()
            if timing_stage is not None:
                logging.info('[version_switch_timing] stage=%s elapsed=%.3f s',
                             timing_stage, now - stage_started)
            timing_stage, stage_started = name, now
            if name is not None:
                logging.info('[version_switch_timing] stage=%s started', name)

        def run_file_operation(operation, *args, **kwargs):
            started = time.perf_counter()
            try:
                return self._run_file_operation(operation, *args, **kwargs)
            finally:
                elapsed = time.perf_counter() - started
                if elapsed >= 1:
                    logging.info(
                        '[version_switch_timing] slow_operation=%s stage=%s file=%s elapsed=%.3f s',
                        getattr(operation, '__name__', type(operation).__name__),
                        timing_stage, str(args[0]) if args else '-', elapsed)

        mark_stage('读取文件清单')

        def verify_with_progress(filenames, cache_dir, version, ignored_names=None):
            notifier = _FutureNotifier()
            def update(name, completed, total):
                ui = getattr(self, 'update_game_ui', None)
                if ui is not None:
                    ui.switch_file_label.setText(f'正在校验（{completed}/{total}）：{name}')
                    ui.switch_progress_bar.setRange(0, max(total, 1))
                    ui.switch_progress_bar.setValue(completed)
            notifier.progress.connect(update, QtCore.Qt.QueuedConnection)
            update('准备文件清单…', 0, 0)
            result = run_file_operation(
                self._verify_root_files, filenames, cache_dir, version,
                ignored_names=ignored_names, progress_callback=notifier.progress.emit)
            QApplication.processEvents()
            return result

        def is_switchable_file(filename):
            """Return whether a cache entry is an installed root file.

            Update archives and split/versioned download chunks stay in the
            cache and must never be copied into the game root during a switch.
            """
            name = os.path.basename(str(filename)).replace('\\', '/')
            lower = name.lower()
            if (lower.endswith('.zip')
                    or lower in {'manifest.json', 'update_list.txt',
                                 'version.txt', 'delete.list',
                                 'rename.list', 'move.list'}):
                return False
            stem, _ = os.path.splitext(name)
            # Files such as expandmd98_1.mix / expandmd98_2.mix are split
            # download chunks, not independently installable files.
            if re.search(r'_\d+$', stem):
                return False
            return True

        def remove_files(version):
            base_path = os.path.join(self.temp_path, version)
            file_list = os.listdir(base_path)
            for filename in file_list:
                if '_' in filename or 'zip' in filename or 'version' in filename or 'manifest' in filename:
                    continue
                delete_path = f'./{filename}'
                if os.path.exists(delete_path):
                    removefile_force(delete_path)

        def get_files(version):
            manifest_files = load_manifest(os.path.join(self.temp_path, version))
            if manifest_files:
                output = [name for name in manifest_files if is_switchable_file(name)]
                # Older caches recorded only split MIX chunks. Reconstruct the
                # materialized MIX as a switchable file so those installations
                # can still be restored after changing versions.
                for name in manifest_files:
                    match = re.match(r'^(.+)_\d+\.mix$', str(name), re.I)
                    if match:
                        merged = f'{match.group(1)}.mix'
                        if merged not in output:
                            output.append(merged)
                # Older installations stored ZIP archives in the manifest
                # but not the files extracted from them. Include those files
                # so switching can restore them from the archive.
                for archive_name in manifest_files:
                    if not str(archive_name).lower().endswith('.zip'):
                        continue
                    archive_path = self._find_cache_file(
                        os.path.join(self.temp_path, version), archive_name, version)
                    if not archive_path or not zipfile.is_zipfile(archive_path):
                        continue
                    try:
                        with zipfile.ZipFile(archive_path) as archive:
                            for member in archive.infolist():
                                if member.is_dir():
                                    continue
                                decoded = self._decode_archive_member_name(member.filename)
                                if decoded and is_switchable_file(decoded) and decoded not in output:
                                    output.append(decoded)
                    except (OSError, zipfile.BadZipFile) as exc:
                        log_warning(f'[version_mixin.py] VersionMixin._switch_version: 无法读取缓存压缩包 {archive_name}: {exc}')
                return output
            base_path = os.path.join(self.temp_path, version)
            file_list = os.listdir(base_path)
            output = []
            for filename in file_list:
                if version == 'release':
                    if not is_switchable_file(filename):
                        continue
                    lens = len(filename.split('_'))
                    if lens > 2:
                        continue
                    if '_' in filename:
                        filename = filename.split('_')[0]
                else:
                    if not is_switchable_file(filename) or '_' in filename:
                        continue
                output.append(filename)
            output = list(set(output))
            return output

        def restore_archive_member(cache_dir, version, target_name):
            """Restore a file from an old cache ZIP that predates extracted manifests."""
            manifest_files = load_manifest(cache_dir)
            target_norm = os.path.normpath(str(target_name)).replace('\\', '/').lower()
            for archive_name in manifest_files:
                if not str(archive_name).lower().endswith('.zip'):
                    continue
                archive_path = self._find_cache_file(cache_dir, archive_name, version)
                if not archive_path or not zipfile.is_zipfile(archive_path):
                    continue
                try:
                    with zipfile.ZipFile(archive_path) as archive:
                        for member in archive.infolist():
                            if member.is_dir():
                                continue
                            decoded = self._decode_archive_member_name(member.filename)
                            if not decoded or os.path.normpath(decoded).replace('\\', '/').lower() != target_norm:
                                continue
                            parent = os.path.dirname(target_name)
                            if parent:
                                os.makedirs(parent, exist_ok=True)
                            with open(target_name, 'wb') as stream:
                                stream.write(archive.read(member))
                            return True
                except (OSError, zipfile.BadZipFile) as exc:
                    log_warning(f'[version_mixin.py] VersionMixin._switch_version: 压缩包恢复失败 {archive_name}: {exc}')
            return False

        log_info(f'[version_mixin.py] VersionMixin._switch_version: 开始切换版本 cv={cv} rv={rv} tv={tv}', force=True)
        logging.info('开始切换版本')

        test_files = run_file_operation(get_files, 'test')
        release_files = run_file_operation(get_files, 'release')
        base_files = list(run_file_operation(
            load_manifest, os.path.join(self.temp_path, 'base')))
        managed_files = sorted(set(base_files) | set(test_files) | set(release_files))
        logging.info('[version_switch_timing] managed_files=%d base=%d release=%d test=%d',
                     len(managed_files), len(base_files), len(release_files), len(test_files))

        if cv == rv:  # 如果当前版本是正式版
            # 正式 → 内测：只操作内测版涉及的文件（test_files），不涉及的文件留在根目录不动
            file_replaced = managed_files
            file_tobe_saved_path = os.path.join(self.temp_path, 'release') + '/'
            file_tobe_used_path = os.path.join(self.temp_path, 'test') + '/'
            file_tobe_used = tv
            label = 'test'
            current_cache_dir = file_tobe_saved_path
            current_cache_version = rv
            target_files = set(base_files) | set(test_files)
        else:  # 反之
            # 内测 → 正式：同样只操作内测版涉及的文件（test_files），恢复这些文件的正式版版本
            file_replaced = managed_files
            file_tobe_saved_path = os.path.join(self.temp_path, 'test') + '/'
            file_tobe_used_path = os.path.join(self.temp_path, 'release') + '/'
            file_tobe_used = rv
            label = 'release'
            current_cache_dir = file_tobe_saved_path
            current_cache_version = tv
            target_files = set(base_files) | set(release_files)

        if not file_replaced:
            mark_stage(None)
            log_warning('[version_mixin.py] VersionMixin._switch_version: 没有需要切换的文件，中止')
            return

        # ---------- 切换前校验：检测根目录文件是否被用户修改过 ----------
        mark_stage('切换前校验')
        mismatched, missing_cache = verify_with_progress(
            file_replaced, current_cache_dir, current_cache_version,
            # PatchExe intentionally modifies the installed executable after
            # each switch; its hash cannot match the clean cache copy.
            ignored_names={'gamemd.exe'})
        if missing_cache:
            log_warning(f'[version_mixin.py] VersionMixin._switch_version: 切换前缓存缺失文件（无法校验）：{missing_cache}')
        if mismatched:
            mark_stage('等待用户确认')
            shown = '、'.join(mismatched[:6])
            if len(mismatched) > 6:
                shown += f' 等 {len(mismatched)} 个文件'
            answer = QMessageBox.question(
                self,
                '版本切换确认',
                f'检测到根目录文件与缓存(.temp)不匹配，可能已被修改：\n{shown}\n\n'
                '是否以官方文件为准继续切换？',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                mark_stage(None)
                log_info('[version_mixin.py] VersionMixin._switch_version: 用户选择不以官方文件为准，停止切换', force=True)
                return

        # ---------- 切换前备份（用于失败回退） ----------
        mark_stage('准备备份目录')
        backup_dir = os.path.join(self.temp_path, 'switch_backup')
        if os.path.exists(backup_dir):
            run_file_operation(rmtree, backup_dir)
        run_file_operation(os.makedirs, backup_dir, exist_ok=True)

        # ---------- 进度条 ----------
        total_steps = len(file_replaced) * 3
        switch_ui = getattr(self, 'update_game_ui', None)
        progress = getattr(switch_ui, 'switch_progress_bar', None)
        file_label = getattr(switch_ui, 'switch_file_label', None)
        switch_button = getattr(switch_ui, 'pushButton_4', None)
        if progress is not None:
            progress.setRange(0, total_steps)
            progress.setValue(0)
            progress.show()
        if file_label is not None:
            file_label.setText('正在准备切换版本…')
            file_label.show()
        if switch_button is not None:
            switch_button.setEnabled(False)
        QApplication.processEvents()

        step = 0

        def _bump(value):
            if progress is not None:
                progress.setValue(value)
            QApplication.processEvents()

        def _status(text):
            if file_label is not None:
                file_label.setText(text)
            QApplication.processEvents()

        try:
            mark_stage('备份当前文件')
            # 1. 仅备份当前根目录，绝不把根目录内容反向写入版本缓存。
            for fi in file_replaced:
                _status(f'正在备份：{fi}')
                target_path = os.path.join(backup_dir, fi)
                if os.path.exists(fi) and os.path.isfile(fi):
                    run_file_operation(os.makedirs, os.path.dirname(target_path), exist_ok=True)
                    run_file_operation(copyfile_force, fi, target_path)
                step += 1
                _bump(step)

            # 2. 只删除 file_replaced 中涉及的文件，不涉及的文件留在根目录不动
            mark_stage('移除目标版本不需要的文件')
            for fi in file_replaced:
                _status(f'正在处理：{fi}')
                delete_path = f'./{fi}'
                if fi not in target_files and os.path.exists(delete_path):
                    run_file_operation(removefile_force, delete_path)
                step += 1
                _bump(step)

            # 3. 从目标缓存复制新版本文件，按切换文件数重新计数。
            mark_stage('复制目标版本文件')
            step = 0
            if progress is not None:
                progress.setRange(0, max(len(file_replaced), 1))
                progress.setValue(0)
            for n in file_replaced:
                _status(f'正在切换（{step}/{len(file_replaced)}）：{n}')
                src_path = os.path.join(file_tobe_used_path, n)
                src_path_versioned = os.path.join(file_tobe_used_path, n + '_' + file_tobe_used)
                if (not os.path.exists(src_path) and
                        not os.path.exists(src_path_versioned) and
                        re.match(r'^.+\.mix$', n, re.I)):
                    # Compatibility for caches created before merged MIX
                    # outputs were persisted in their manifests.
                    try:
                        mix_stem = os.path.splitext(n)[0]
                        chunk_prefix = f'{mix_stem}_'
                        has_chunks = any(
                            str(name).startswith(chunk_prefix) and
                            str(name).endswith(f'.mix_{file_tobe_used}')
                            for name in os.listdir(file_tobe_used_path)
                        )
                        if has_chunks:
                            run_file_operation(mergeFile, file_tobe_used_path,
                                               mix_stem, file_tobe_used)
                    except Exception as exc:
                        log_warning(f'[version_mixin.py] VersionMixin._switch_version: MIX 分片重建失败 {n}: {exc}')
                root_parent = os.path.dirname(n)
                if root_parent and not os.path.exists(root_parent):
                    run_file_operation(os.makedirs, root_parent, exist_ok=True)
                if os.path.exists(src_path):
                    run_file_operation(copyfile_force, src_path, n)
                elif os.path.exists(src_path_versioned):
                    run_file_operation(copyfile_force, src_path_versioned, n)
                elif n in base_files and os.path.exists(n):
                    # A 文件已经位于根目录，保持其原始内容。
                    pass
                elif run_file_operation(restore_archive_member,
                                        file_tobe_used_path, file_tobe_used, n):
                    log_info(f'[version_mixin.py] VersionMixin._switch_version: 从旧缓存压缩包恢复 {n}')
                else:
                    log_warning(f'[version_mixin.py] VersionMixin._switch_version: 切换时找不到文件 {n}，跳过')
                step += 1
                _bump(step)

            _bump(len(file_replaced))

            # ---------- 切换后校验 ----------
            mark_stage('切换后校验')
            post_mismatched, post_missing = verify_with_progress(
                file_replaced, file_tobe_used_path, file_tobe_used)
            if post_missing:
                log_warning(f'[version_mixin.py] VersionMixin._switch_version: 切换后缓存缺失文件：{post_missing}')
            if post_mismatched:
                mark_stage('校验失败回退')
                log_error(f'[version_mixin.py] VersionMixin._switch_version: 切换后校验失败，文件不一致：{post_mismatched}')
                run_file_operation(self._rollback_switch, file_replaced, backup_dir)
                _status('切换失败，已回退到切换前版本')
                mark_stage('等待失败提示关闭')
                QMessageBox.warning(
                    self,
                    '版本切换失败',
                    '切换后校验未通过，已回退到切换前的版本。\n请重新尝试或检查文件后重试。',
                )
                return

            _status('正在应用版本配置…')
            mark_stage('应用EXE补丁')

            # 原始版本文件校验完成后，再按 patch_list 注入当前版本的 gamemd.exe。
            game_exe = os.path.join(os.getcwd(), self.paths.gamemd_exe)
            from launcher_lib.core.patch import PatchExe
            if not PatchExe(game_exe, self.user_config, parent_widget=self).ensure():
                raise RuntimeError('目标版本 gamemd.exe 补丁应用失败')

            # 全部成功后再更新版本号，避免复制失败时版本号与文件不一致
            mark_stage('更新版本状态')
            self.current_version = file_tobe_used

            self.ui.label_78.setText(_translate(
                "MainWindow", f"<html><head/><body><p align=\"center\">{self.current_version}</p></body></html>"))

            if label == 'test':
                if hasattr(self, 'update_game_ui') and self.update_game_ui is not None:
                    self.update_game_ui.label_9.setText(_translate(
                        "MainWindow", f"您现在为内测服版本{self.current_version}"))
            else:
                if hasattr(self, 'update_game_ui') and self.update_game_ui is not None:
                    self.update_game_ui.label_9.setText(_translate(
                        "MainWindow", f"您现在为正式服版本{self.current_version}"))
            self.control_version()
            with open(self.paths.version_filename, 'w') as f:
                f.write(self.current_version)

            log_info('[version_mixin.py] VersionMixin._switch_version: 版本切换成功', force=True)
            logging.info('切换版本成功')
            _status('版本切换完成')
        except Exception as e:
            mark_stage('异常回退')
            log_error(f'[version_mixin.py] VersionMixin._switch_version: 切换异常 - {e}')
            logging.error(traceback.format_exc())
            run_file_operation(self._rollback_switch, file_replaced, backup_dir)
            _status('切换失败，已回退到切换前版本')
            mark_stage('等待失败提示关闭')
            QMessageBox.warning(
                self,
                '版本切换失败',
                f'切换过程中发生错误，已回退到切换前的版本。\n{e}',
            )
            return
        finally:
            # 清理临时备份目录
            mark_stage('清理临时备份')
            if progress is not None:
                progress.hide()
            if file_label is not None:
                file_label.hide()
            if switch_button is not None:
                switch_button.setEnabled(True)
            if os.path.exists(backup_dir):
                try:
                    run_file_operation(rmtree, backup_dir)
                except Exception:
                    pass
            mark_stage(None)
            logging.info('[version_switch_timing] total_elapsed=%.3f s (包含用户等待)',
                         time.perf_counter() - timing_started)

    def switch_version(self):
        log_info('[version_mixin.py] VersionMixin.switch_version: 用户触发版本切换', force=True)
        '''
            self.current_version: 玩家当前启动器的版本
            self.newest_version: 玩家理论上能达到的最新版本【正式玩家就是最新正式版，内测玩家就是内测版】= self.release_version or self.test_version
            self.release_version: 最新正式版
            self.test_version: 最新内测版
            self.test_version_history: 玩家本地下载好的最新内测版【版本号<=最新内测版】
        '''
        if getattr(self, '_version_switch_in_progress', False):
            log_warning('[version_mixin.py] VersionMixin.switch_version: 版本切换已在进行中，忽略重复触发')
            return
        self._version_switch_in_progress = True
        switch_ui = getattr(self, 'update_game_ui', None)
        if switch_ui is not None:
            switch_ui.switch_progress_bar.setRange(0, 100)
            switch_ui.switch_progress_bar.setValue(0)
            switch_ui.switch_file_label.setText('正在检查运行状态并准备文件清单…')
            switch_ui.switch_file_label.show()
            switch_ui.switch_progress_bar.show()
            switch_ui.pushButton_4.setEnabled(False)
        QApplication.processEvents()
        try:
            exe_running = is_game_process_running(
                ('gamemd.exe', 'YURI.exe', 'Ra2md.exe'))
            if exe_running is True:
                QMessageBox.warning(self, "版本切换警告", "游戏正在运行，请关闭游戏后再切换版本", QMessageBox.Ok)
                return

            self._switch_version(
                self.current_version, self.release_version_history, self.test_version_history)
        finally:
            self._version_switch_in_progress = False
            if switch_ui is not None:
                switch_ui.switch_progress_bar.hide()
                switch_ui.switch_file_label.hide()
                switch_ui.pushButton_4.setEnabled(True)

    def first_runing_download(self):
        """首次运行下载（委托给 GameUpdateMixin 实现）。
        由于 GameUpdateMixin 在 MRO 中位于 VersionMixin 之前，此方法实际上不会被调用。
        保留仅为向后兼容。
        """
        # 此方法已被 GameUpdateMixin.first_runing_download 覆盖
        # 如果意外到达此处，直接返回
        log_warning('[version_mixin.py] 检测到意外的 first_runing_download 调用，已跳过')
        return
        if is_download:
            with open(self.paths.first_run_cc, 'w') as f:
                f.write('0')
                self.first_run = '0'
            self.ui.pushButton_singleplayer.setText(_translate("MainWindow", "单人游戏"))
            self.ui.pushButton_singleplayer.show()
            # self.ui.label_76.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">启动游戏</p></body></html>"))
            log_info('[version_mixin.py] VersionMixin.first_runing_download: 首次下载成功', force=True)
            logging.info('下载成功')
            # 热重载 mix 数据：下载前文件不存在，所有 mix 属性为 None，下载后需要重新解析
            self._reload_mix_after_download()
            with open(self.paths.release_version_history_lst, 'w') as f:
                f.write(self.newest_version)
            self.user_config.set('release_version_history', self.newest_version)
            self.user_config.save_if_dirty()
            logging.info('写入release history version成功')
            self.release_version_history = self.newest_version
        else:
            log_error('[version_mixin.py] VersionMixin.first_runing_download: 首次下载失败')
            logging.error('下载失败')

    def update_games(self):
        log_info('[version_mixin.py] VersionMixin.update_games: 开始更新游戏', force=True)
        update_window = self._ensure_update_window()
        # self.update_window.ui.label_5.show()
        logging.info('开始更新游戏')
        tv = self.test_version_history
        if tv is None: # 正式版本玩家
            tv = self.current_version # tv是本地最高版本, self.newest_version是线上最高版本
        else:
            if '_test' in self.newest_version and '_test' not in self.current_version or \
                '_test' not in self.newest_version and '_test' in self.current_version: # 如果内测人员在更新时处于正式版/内测版，需要切换到内测版/正式版进行更新
                self.switch_version()
        is_update = update_window.update_games(self.newest_version, tv)
        if is_update:
            self.ui.label_78.setText(_translate(
                "MainWindow", f"<html><head/><body><p align=\"center\">{self.newest_version}</p></body></html>"))
            self.current_version = self.newest_version
            log_info('[version_mixin.py] VersionMixin.update_games: 游戏更新成功', force=True)
            logging.info('更新成功')
            # 记录本次更新下载的历史版本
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
        else:
            log_error('[version_mixin.py] VersionMixin.update_games: 游戏更新失败')
            logging.error('更新失败')

    def test_is_newest(self):
        def validate_version_is_newest(v, cv):  # 判断本地是否是最新版
            if '_test' in cv:
                cv = cv.replace('_test', '')
                cv = cv.split('.')
            if '_test' in v:
                v = v.replace('_test', '')
                v = v.split('.')
            for i in range(len(cv)):
                try:
                    if int(cv[i]) < int(v[i]):  # 云端版本号大于本地版本号，说明本地不是最新版
                        return False
                except Exception as e:
                    logging.error('validate_version_is_newest int error')
                    return True
            return True

        urls = [self.paths.url_test_version,
                self.paths.url_release_version,]

        # 下载内测版本更新信息
        if not os.path.exists(os.path.join(self.paths.test_dir, self.paths.version_filename)):
            try:
                get_url(urls[0], self.test_path)
                # 读取版本信息
                data = self.read_file(os.path.join(self.paths.test_dir, self.paths.version_filename), single=True)
                # with open('.temp/test/version.txt', 'r') as f:
                #     data = f.readline()
                version = data.strip('\n')
                self.connect_network = True
            except Exception as e:
                logging.critical(repr(e))
                logging.error('获取test_version失败....')
                version = self.current_version
                self.connect_network = False
        else:
            data = self.read_file(os.path.join(self.paths.test_dir, self.paths.version_filename), single=True)
            version = data.strip('\n')
        self.test_version = version
        logging.info('获取内测版本信息')

        # 下载正式版本更新信息
        if not os.path.exists(os.path.join(self.paths.release_dir, self.paths.version_filename)):
            try:
                get_url(urls[1], self.release_path)
                # 读取版本信息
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
        self.release_version = version
        logging.info('获取正式版本信息')

        self.control_version()

        # 检查是否是第一次打开启动器且缺少mix文件（完完全全的新手）
        if self.first_run == '0':
            self._cache_update_window_call('modify_first_run',
                False)  # 如果不是第一次运行，则不显示下载按钮和输入密码按钮
        else:
            self._cache_update_window_call('modify_first_run', True)  # 如果是第一次运行，则需要某些选项不显示

        # 检查版本切换
        self._cache_update_window_call('modify_switch_version', self.current_version)

        # 检查启动器更新
        self._cache_update_window_call('check_launcher_version', self.paths.launcher_version)

    def update_game(self):
        """打开游戏更新页面（切换到内嵌 tab 而非弹出独立窗口）"""
        log_info('[version_mixin.py] VersionMixin.update_game: 打开更新页面', force=True)
        try:
            self.sound_play()
            log_info('[version_mixin.py] VersionMixin.update_game: 检查游戏路径')
            logging.info('检查游戏路径')
            if is_contain_chinese_space(self.realpath):
                QMessageBox.critical(self, "运行错误", f"请将世界战火放置在不含中文的路径下")
                return
            if not self.update_over:
                self._pending_update_window_open = True
                # 先切换到 tab，显示"正在获取"提示
                if hasattr(self, '_game_update_tab_index'):
                    self.ui.tabWidget.setCurrentIndex(self._game_update_tab_index)
                    if self.first_run == '1' and self.update_game_ui is not None:
                        self.update_game_ui.tabWidget.setCurrentIndex(0)
                return
            self._show_update_window()
        except Exception as e:
            QMessageBox.critical(None, "启动器崩溃错误", f"请把当前弹窗截图发送给二老板或管理员\n{traceback.format_exc()}")
            logging.error(e)
            logging.error(traceback.format_exc())

    def _show_update_window(self):
        """切换到游戏更新 tab 并显示状态。"""
        self._ensure_game_update_ready()
        # 重放之前缓存的方法调用（如 modify_update_game 等）
        self._apply_pending_game_update_calls()
        # 读取缓存的版本信息并更新 UI 状态
        self._load_cached_version_info()
        # 切换到游戏更新 tab
        if hasattr(self, '_game_update_tab_index'):
            self.ui.tabWidget.setCurrentIndex(self._game_update_tab_index)
        if hasattr(self, 'first_run') and self.first_run == '1':
            self.update_game_ui.tabWidget.setCurrentIndex(0)  # 首次下载
        else:
            self.update_game_ui.tabWidget.setCurrentIndex(1)  # 更新游戏

    def _load_cached_version_info(self):
        """从 MyThread 下载的本地文件更新版本状态，不发起网络请求。"""
        def read_version(path, fallback):
            try:
                return self.read_file(path, single=True).strip('\n')
            except Exception:
                return fallback

        self.test_version = read_version(
            os.path.join(self.paths.test_dir, self.paths.version_filename),
            self.current_version)
        self.release_version = read_version(
            os.path.join(self.paths.release_dir, self.paths.version_filename),
            self.current_version)
        self.control_version()
        self._cache_update_window_call('modify_first_run', self.first_run != '0')
        self._cache_update_window_call('modify_switch_version', self.current_version)
        self._cache_update_window_call('check_launcher_version', self.paths.launcher_version)

    def get_newest_mix(self, name, path):
        def is_newest_version(v, cv):  # 判断本地是否是最新版
            if '_test' in cv:
                cv = cv.replace('_test', '')
                cv = cv.split('.')
            if '_test' in v:
                v = v.replace('_test', '')
                v = v.split('.')
            for i in range(len(cv)):
                try:
                    if int(cv[i]) > int(v[i]):
                        return True
                except Exception as e:
                    logging.error('is_newest_version int error')
                    logging.error(e)
                    return False
            return False
        prename = name.split('.')[0]
        files = os.listdir(path)
        versions = []
        num = 0
        for f in files:
            if prename in f:
                num += 1
                version = f.split('_')[-1]
                versions.append(version)
        versions = list(set(versions))
        if not versions:
            return
        newv = versions[0]
        for i in range(1, len(versions)):
            if is_newest_version(newv, versions[i]):
                newv = versions[i]
        if num == 1:
            newfilename = f'{prename}.mix_{newv}'
            try:
                copyfile_force(os.path.join(self.release_path, newfilename), os.path.join(self.release_path, f'{prename}.mix'))
            except Exception as e:
                logging.error('is_newest_version copyfile error')
                logging.error(e)
                pass
        else:
            pass

    def init_game_file(self):
        def version_to_list(version):
            """把版本号字符串转成数字列表"""
            return [int(x) for x in version.split('.')]
        
        def is_version_smaller(v1, v2):
            """比较 v1 是否小于 v2"""
            v1_list = version_to_list(v1)
            v2_list = version_to_list(v2)
            for a, b in zip(v1_list, v2_list):
                if a < b:
                    return True
                elif a > b:
                    return False
            return len(v1_list) < len(v2_list)

        filenames = self.paths.update_filenames
        for f in filenames:
            path = os.path.join(self.release_path, f)
            if os.path.exists(path):
                continue
            self.get_newest_mix(f, self.release_path)

        delete_filenames = list(self.paths.legacy_delete_filenames)
        # A successful launcher update leaves the previous PyInstaller
        # dependency directory here until the next process starts.
        delete_filenames.extend(['_internal_old', '_internal.tmp'])
        for name in self.paths.legacy_delete_temp_filenames:
            delete_filenames.append(os.path.join(self.temp_path, name))
        for i in range(15, 19):
            delete_filenames.append(os.path.join(self.temp_path, f'1.{i}.zip'))
        for name in delete_filenames:
            if os.path.exists(name):
                try:
                    if os.path.isdir(name):
                        rmtree(name)
                    else:
                        os.remove(name)
                except Exception as e:
                    logging.error(f'init_game_file delete {name} failed')
                    logging.error(e)
                    continue
        for i in range(15, 19):
            delete_dir = os.path.join(self.temp_path, f'1.{i}')
            if os.path.exists(delete_dir):
                try:
                    rmtree(delete_dir)
                except Exception as e:
                    logging.error(f'init_game_file rmtree {delete_dir} failed')
                    logging.error(e)
                    continue
        
        version_pattern = re.compile(r'\d+\.\d+\.\d+\.\d+$')
        for filename in os.listdir(self.release_path):
            filepath = os.path.join(self.release_path, filename)
            if not os.path.isfile(filepath):
                continue
            if '_' not in filename:
                continue
            base, possible_version = filename.rsplit('_', 1)
            if version_pattern.fullmatch(possible_version):
                if '_test' in self.current_version:
                    continue
                if is_version_smaller(possible_version, self.current_version):
                    try:
                        os.remove(filepath)
                    except Exception as e:
                        logging.error(f'init_game_file delete {filepath} failed')
                        logging.error(e)
                        continue

    def _init_version_and_resolution(self):
        """初始化版本信息、分辨率设置、全屏/窗口化"""
        log_info('[version_mixin.py] VersionMixin._init_version_and_resolution: 开始初始化版本和分辨率', force=True)
        # 当前目录的绝对路径
        path = sys.argv[0]
        path = path.replace('\\', '/')
        path_split = path.split('/')
        self.realpath = '/'.join(path_split[:-1])

        # 检测是否是第一次运行
        data = self.read_file(self.paths.first_run_cc, single=True)
        self.first_run = data[0]
        if self.first_run == '1':
            self.ui.pushButton_singleplayer.setText(_translate(
                "MainWindow", "安装游戏"))
            log_info('[version_mixin.py] VersionMixin._init_version_and_resolution: 检测到首次运行', force=True)
            logging.info('检测到是首次运行')
        else:
            self.ui.pushButton_singleplayer.show()
            self.ui.pushButton_singleplayer.setText(_translate(
                "MainWindow", "单人游戏"))
            log_info('[version_mixin.py] VersionMixin._init_version_and_resolution: 非首次运行')
            logging.info('检测到不是首次运行')

        # 读取本地版本信息
        logging.info('读取本地版本信息')
        if self.first_run == '1':
            url = self.paths.url_release_version
            try:
                get_url(url, self.release_path)
                copyfile_force(os.path.join(self.paths.release_dir, self.paths.version_filename), self.paths.version_filename)
                current_version = self.read_file(self.paths.version_filename, single=True)
                logging.info(f'下载最新正式版本信息')
            except Exception as e:
                current_version = self.read_file(self.paths.version_filename, single=True)
                self.connect_network = False
                logging.critical(repr(e))
                logging.error('读取本地版本信息：无法连接服务器，网络不佳...')
        else:
            current_version = self.read_file(self.paths.version_filename, single=True)
        current_version = current_version.strip('\n')
        self.current_version = current_version
        if self.first_run == '0' and self._has_incomplete_current_install(current_version):
            self.first_run = '1'
            with open(self.paths.first_run_cc, 'w') as stream:
                stream.write('1')
            self.ui.pushButton_singleplayer.setText(_translate("MainWindow", "安装游戏"))
        log_info(f'[version_mixin.py] VersionMixin._init_version_and_resolution: 当前版本 = {self.current_version}')
        self.ui.label_78.setText(_translate(
            "MainWindow", f"<html><head/><body><p align=\"center\">{self.current_version}</p></body></html>"))

        # 启动器版本由代码内置值表示；.temp 中只缓存云端最新版本文件。
        self.current_launcher_version = self.paths.launcher_version

        # 导入自定义分辨率
        logging.info('初始化分辨率')
        self.fixed_resolusion = list(self.paths.fixed_resolutions)
        data = self.read_file(self.inifile_path)
        rw, rh, rwi, rhi, data = self.get_screen_wh(data)
        self.screen_x = rw
        self.screen_y = rh
        reso = f'{rw}x{rh}'
        if reso not in self.fixed_resolusion:
            self.fixed_resolusion.append(reso)
            self.ui.comboBox.addItem(reso)
        reso_index = self.fixed_resolusion.index(reso)
        self.ui.comboBox.setCurrentIndex(reso_index)
        self.ui.comboBox.currentIndexChanged.connect(
            self.resolusion_indexChange)
        
        # 初始化设置全屏 or窗口化（从统一配置读取）
        self.screen_path = self.paths.screen_lst  # 保留兼容引用
        self.screen_set = 1 if self.user_config.get('screen_set', False) else 0        
        if not self.screen_set:
            data = self.read_file(self.inifile_path)
            if self.desktop_width > 1080 and self.desktop_height > 1080:
                logging.info('检测到分辨率大于1080，自动设置全屏')  
                self.button13(True)
                data[rwi] = f'ScreenWidth={rw}\n'
                data[rhi] = f'ScreenHeight={rh}\n'
                self.modify_resolusion(reso=f'{rw}x{rh}', from_selector=False)
            else:
                logging.info('检测到分辨率不大于1080，自动设置窗口化')
                self.set_windowed(True)
                data[rwi] = f'ScreenWidth={self.desktop_width}\n'
                data[rhi] = f'ScreenHeight={self.desktop_height}\n'
                self.modify_resolusion(reso=f'{self.desktop_width}x{self.desktop_height}', from_selector=False)
            with open(self.inifile_path, 'w') as f:
                for d in data:
                    f.write(d)
