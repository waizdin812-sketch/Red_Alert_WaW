# -*- coding: utf-8 -*-
"""初始化与杂项 Mixin

包含 _init_mix_data、_init_paths_and_mappings、_init_base_config、
_init_ui_components、_init_event_bindings、_init_data_and_threads 等初始化方法，
以及 sand_email、upload_except_files、upload_sync_files 等杂项方法。

启动优化：将 demo128、MixReader、Second、ResolutionSetting、线程类等
重型导入改为懒加载（仅在对应方法首次调用时才 import），
减少模块导入时间约 0.2-0.3s。
"""
import os
import datetime
import logging
import traceback
import threading
import time
from types import SimpleNamespace


from PyQt5 import QtCore, QtWidgets
from PyQt5.QtCore import Qt

from launcher_lib.core.helpers import (
    error_msg,
    error_msg2,
    get_heros_info,
    ensure_base_manifest,
    set_context,
)
from launcher_lib.core.user_config import UserConfig
from launcher_lib.core.logger import log_info, log_error, log_warning
from launcher_lib.core.config import UPDATE_GAME_TAB_BASE_WIDTH, UPDATE_GAME_TAB_BASE_HEIGHT

_translate = QtCore.QCoreApplication.translate



def record_elapsed(timings, key, started_at, ended_at=None):
    """Store one monotonic interval and return its end for the next interval."""
    if ended_at is None:
        ended_at = time.perf_counter()
    timings[key] = ended_at - started_at
    return ended_at


class InitMixin:
    def _init_mix_placeholders(self):
        """建立首屏所需的 MIX 占位属性；此方法不访问任何 MIX 文件。"""
        self.rulesmd_value = None
        self.artmd_value = None
        self.csf_value = None
        self.map_value = None
        self.allheros_info = {}
        self.mix95 = None
        self.mix99 = None
        self.mix_cameo = None
        self.mix_cameomd = None
        self.mix_lang = None
        self._mix_ready = False
        self._mix_loading = False
        self._mix_load_error = None

    def _start_deferred_mix_loading(self):
        """窗口显示后后台加载 MIX，完成后的 UI 初始化回到 Qt 主线程。"""
        from launcher_lib.core.config import GLOBAL_MIX_DATABASE_URL
        from launcher_lib.utils.mix.names import (
            ensure_global_mix_database_in_background,
        )
        ensure_global_mix_database_in_background(
            os.path.join(self.realpath, self.paths.global_mix_database),
            GLOBAL_MIX_DATABASE_URL,
            log_info=log_info,
            log_warning=log_warning,
        )
        if self._mix_ready or self._mix_loading:
            return
        self._mix_loading = True

        def worker():
            try:
                self._init_mix_data()
                # Reading ra2md.mix and decoding its PCX controls must never
                # happen as a side effect of constructing the lobby on Qt's
                # main thread. Prepare data, not widgets, in this worker.
                if self.rulesmd_value is not None:
                    self._prepare_multiplayer_assets()
            except Exception as exc:
                self._mix_load_error = exc
                log_error(f'[init_mixin.py] 后台加载 mix 失败 - {exc}')
            finally:
                self._mix_ready = self.rulesmd_value is not None
                self._mix_loading = False
                QtCore.QMetaObject.invokeMethod(
                    self, '_finish_deferred_mix_loading', QtCore.Qt.QueuedConnection)

        threading.Thread(target=worker, name='MixDataLoader', daemon=True).start()

    @QtCore.pyqtSlot()
    def _finish_deferred_mix_loading(self):
        """在主线程处理后台 MIX 加载结果。"""
        if self._mix_ready:
            set_context(cameo_pal=self.cameo_pal)
            # Queue the lightweight lobby first; character decoding is async.
            self._schedule_multiplayer_warmup()
            if not getattr(self, '_kanbanniang_initialized', False):
                self._init_kanbanniang()
                self._kanbanniang_initialized = True
            elif (not getattr(self, 'kbn_total_frames', 0)
                  and not getattr(self, '_kbn_frames_loading', False)):
                self._reinit_kbn_after_download()
            # 单人窗口包含地图索引、预览图和大量控件，构造过程会在 Qt
            # 主线程执行并长时间阻塞所有输入（表现为下拉框点击也卡顿）。
            # 只在用户真正点击“单人游戏”时按需创建，避免启动后后台预加载
            # 抢占主线程。
            # A multiplayer click can arrive while MIX is loading. Retry the
            # deferred page construction after the worker has completed rather
            # than making the click handler spin the UI thread.
            if (getattr(self, '_multiplayer_mount_pending', False)
                    and getattr(self.ui, 'tabWidget', None) is not None
                    and self.ui.tabWidget.currentIndex() == 3):
                QtCore.QTimer.singleShot(0, self._finish_multiplayer_mount)
        else:
            self._multiplayer_mount_pending = False
            log_warning('[init_mixin.py] MIX 未就绪，看板娘初始化将等待首次有效点击或重新下载')

    def _ensure_mix_data_ready(self):
        """功能窗口使用 MIX 前同步确保数据可用。"""
        if self._mix_ready:
            return True
        if self._mix_loading:
            log_info('[init_mixin.py] 用户提前点击，后台 MIX 仍在加载，稍后重试')
            return False
        if not self._mix_ready:
            try:
                self._init_mix_data()
                self._mix_ready = self.rulesmd_value is not None
                if self._mix_ready:
                    set_context(cameo_pal=self.cameo_pal)
            except Exception as exc:
                log_error(f'[init_mixin.py] 按需加载 mix 失败 - {exc}')
        return self._mix_ready

    """初始化与杂项相关方法的 Mixin"""

    def _init_mix_data(self):
        """初始化 Mix 文件数据（规则、美术、CSF、地图等）
        
        优化策略：将 findini/findcsf 的解析结果缓存为 pickle 文件，
        后续启动直接反序列化，避免每次都做纯 Python 逐行解析。
        当 mix 文件更新时（通过文件修改时间判断），自动重新解析并更新缓存。
        """
        log_info('[init_mixin.py] InitMixin._init_mix_data: 开始读取 Mix 数据文件', force=True)
        import pickle
        from launcher_lib.utils.basereader import MixReader
        mixfile = self.paths.mixfile
        langfile = self.paths.langfile
        mix95file = self.paths.mix95file
        cache_dir = self.paths.temp_dir
        cache_path = self.paths.cache_file

        # Loose files in the game root override the corresponding MIX entry.
        # They are commonly used by testers to inspect modified rules, art,
        # language strings and AI triggers without rebuilding a MIX archive.
        self._root_ini_overrides = {}
        self._root_ai_rules = None
        try:
            from launcher_lib.utils.formats.ini import parse_ini
            from launcher_lib.utils.formats.csf import parse_csf
            root = getattr(self, 'realpath', None) or os.getcwd()
            override_specs = (
                ('rulesmd.ini', 'rulesmd_value', parse_ini),
                ('artmd.ini', 'artmd_value', parse_ini),
                ('ra2md.csf', 'csf_value', parse_csf),
            )
            for filename, attr, parser in override_specs:
                path = os.path.join(root, filename)
                if not os.path.isfile(path):
                    continue
                try:
                    value = parser(open(path, 'rb').read())
                    if value:
                        setattr(self, attr, value)
                        self._root_ini_overrides[filename] = path
                        log_info(f'[init_mixin.py] 根目录覆盖 MIX 文件: {filename}', force=True)
                except Exception as exc:
                    logging.warning('读取根目录覆盖文件失败 %s: %s', path, exc)
            ai_path = os.path.join(root, 'aimd.ini')
            if os.path.isfile(ai_path):
                from launcher_lib.ui.ai_trigger_model import parse_ai_ini
                self._root_ai_rules = parse_ai_ini(open(ai_path, 'rb').read())
                self._root_ini_overrides['aimd.ini'] = ai_path
                log_info('[init_mixin.py] 根目录覆盖 MIX 文件: aimd.ini', force=True)
        except Exception as exc:
            logging.warning('加载根目录 MIX 覆盖文件失败: %s', exc)

        if os.path.exists(mixfile):
            # 检查缓存是否有效（mix文件未被修改过）
            cache_valid = False
            if os.path.exists(cache_path):
                try:
                    cache_mtime = os.path.getmtime(cache_path)
                    mix_mtime = os.path.getmtime(mixfile)
                    lang_mtime = os.path.getmtime(langfile)
                    # 缓存比所有源文件都新，说明缓存有效
                    if cache_mtime > mix_mtime and cache_mtime > lang_mtime:
                        cache_valid = True
                except Exception:
                    cache_valid = False

            if cache_valid:
                # 从缓存加载（极快）
                try:
                    with open(cache_path, 'rb') as f:
                        cached = pickle.load(f)
                    self.rulesmd_value = cached['rulesmd']
                    self.artmd_value = cached['artmd']
                    self.csf_value = cached['csf']
                    self.map_value = cached['map']
                    log_info('[init_mixin.py] InitMixin._init_mix_data: 已从缓存加载 mix 数据（快速启动）')
                except Exception:
                    cache_valid = False  # 缓存损坏，重新解析

            if not cache_valid:
                # 首次运行或缓存失效：从 mix 文件解析
                log_info('[init_mixin.py] InitMixin._init_mix_data: 缓存无效，开始解析 mix 文件（首次启动较慢）')
                mix = MixReader(open(mixfile, "rb").read())
                self.rulesmd_value = mix.findini(self.paths.mix_rulesmd_ini)
                self.artmd_value = mix.findini(self.paths.mix_artmd_ini)
                mix_lang = MixReader(open(langfile, "rb").read())
                self.csf_value = mix_lang.findcsf(self.paths.mix_ra2md_csf)
                self.map_value = mix_lang.findini(self.paths.mix_missionsmd_pkt)
                # 写入缓存
                try:
                    os.makedirs(cache_dir, exist_ok=True)
                    with open(cache_path, 'wb') as f:
                        pickle.dump({
                            'rulesmd': self.rulesmd_value,
                            'artmd': self.artmd_value,
                            'csf': self.csf_value,
                            'map': self.map_value,
                        }, f, protocol=pickle.HIGHEST_PROTOCOL)
                    logging.info('已缓存 mix 解析数据')
                    log_info('[init_mixin.py] InitMixin._init_mix_data: mix 解析数据已写入缓存')
                except Exception as e:
                    logging.error(f'缓存 mix 数据失败: {e}')

            # ---- mix95 / mix_cameo / mix_cameomd：带索引缓存的加载 ----
            # 缓存策略：只缓存 hash_map（索引），MixReader 对象仍持有完整 data
            # 这样避免每次启动都重新 parse()，同时保持按需读取文件内容的能力
            mix95_cache_path = os.path.join(cache_dir, 'mix95_index.pkl')
            language_mix_cache_path = os.path.join(cache_dir, 'language_mix_index.pkl')
            mix_cameomd_cache_path = os.path.join(cache_dir, 'mix_cameomd_index.pkl')

            def _load_mix_with_cache(mix_file_path, cache_pkl_path, label):
                """加载 MixReader，优先从缓存恢复 hash_map，避免重复 parse()"""
                data = open(mix_file_path, "rb").read()
                mix_obj = MixReader.__new__(MixReader)
                mix_obj.data = data
                mix_obj.entries = []
                mix_obj.hash_map = {}

                cache_ok = False
                if os.path.exists(cache_pkl_path):
                    try:
                        cache_mtime = os.path.getmtime(cache_pkl_path)
                        file_mtime = os.path.getmtime(mix_file_path)
                        if cache_mtime > file_mtime:
                            with open(cache_pkl_path, 'rb') as cf:
                                cached_index = pickle.load(cf)
                            mix_obj.entries = cached_index['entries']
                            mix_obj.hash_map = cached_index['hash_map']
                            cache_ok = True
                            log_info(f'[init_mixin.py] _init_mix_data: {label} 索引从缓存加载（快速）')
                    except Exception:
                        cache_ok = False

                if not cache_ok:
                    log_info(f'[init_mixin.py] _init_mix_data: {label} 缓存无效，重新 parse()')
                    mix_obj.parse()
                    try:
                        os.makedirs(cache_dir, exist_ok=True)
                        with open(cache_pkl_path, 'wb') as cf:
                            pickle.dump({
                                'entries': mix_obj.entries,
                                'hash_map': mix_obj.hash_map,
                            }, cf, protocol=pickle.HIGHEST_PROTOCOL)
                        log_info(f'[init_mixin.py] _init_mix_data: {label} 索引已写入缓存')
                    except Exception as e:
                        logging.warning(f'{label} 索引缓存写入失败: {e}')
                return mix_obj

            self.mix95 = _load_mix_with_cache(mix95file, mix95_cache_path, 'mix95')

            # 加载 expandmd99.mix（主规则MIX），供单人游戏窗口读取 mpmodesmd.ini 等
            mix99_cache_path = os.path.join(cache_dir, 'mix99_index.pkl')
            self.mix99 = _load_mix_with_cache(mixfile, mix99_cache_path, 'mix99')

            # 从 language.mix 中提取 cameo.mix 子 MIX（包含原版图标如 tanyicon.shp）
            self.mix_cameo = None
            try:
                langmix_path = self.paths.language_mix
                if os.path.exists(langmix_path):
                    language_mix = _load_mix_with_cache(langmix_path, language_mix_cache_path, 'language.mix')
                    self.mix_cameo = language_mix.findmix(self.paths.mix_cameo)
                    if self.mix_cameo:
                        logging.info('已加载 language.mix -> cameo.mix')
                    else:
                        logging.warning('language.mix 中未找到 cameo.mix')
            except Exception as e:
                logging.error(f'加载 language.mix 中的 cameo.mix 失败: {e}')

            # 从 langmd.mix 中提取 cameomd.mix 子 MIX（包含 MOD 新增图标）
            # 优化：cache_valid=False 时 mix_lang 已在上方解析过，直接复用，避免重复 IO
            #       cache_valid=True  时 mix_lang 未创建，通过带缓存的方式单独加载索引
            self.mix_cameomd = None
            self.mix_lang = None  # 保存 langmd.mix 的 MixReader，供地图预览提取使用
            try:
                if os.path.exists(langfile):
                    if not cache_valid:
                        # mix_lang 在 not cache_valid 分支中已创建，直接复用
                        langmd_mix_for_cameo = mix_lang
                    else:
                        # cache_valid 时 mix_lang 未创建，带缓存加载（只需索引，极快）
                        langmd_mix_for_cameo = _load_mix_with_cache(langfile, mix_cameomd_cache_path, 'langmd.mix(cameomd)')
                    self.mix_lang = langmd_mix_for_cameo  # 保存引用供地图预览使用
                    self.mix_cameomd = langmd_mix_for_cameo.findmix(self.paths.mix_cameomd)
                    if self.mix_cameomd:
                        logging.info('已加载 langmd.mix -> cameomd.mix')
                    else:
                        logging.warning('langmd.mix 中未找到 cameomd.mix')
            except Exception as e:
                logging.error(f'加载 langmd.mix 中的 cameomd.mix 失败: {e}')

            # ---- ra2.mix / ra2md.mix：懒加载，首次访问时才加载 ----
            # 这两个 mix 仅用于 WAWDatabaseWindow 的 VXL 模型渲染，
            # 而 WAWDatabaseWindow 本身已是懒加载，无需启动时提前加载。
            self._mix_local_loaded = False
            self._mix_local = None
            self._mix_localmd_loaded = False
            self._mix_localmd = None
            self._mix_conquer_loaded = False
            self._mix_conquer = None
            self._mix_conqmd_loaded = False
            self._mix_conqmd = None
            # ---- ra2.mix -> cache.mix：懒加载，用于提取 unittem.pal / cameo.pal 调色板 ----
            self._mix_cache_loaded = False
            self._mix_cache = None
            self._unittem_pal = None
            self._cameo_pal = None
            self._voxels_vpl = None
        else:
            self.rulesmd_value = None
            self.artmd_value = None
            self.csf_value = None
            self.map_value = None
            self.mix95 = None
            self.mix99 = None
            self.mix_cameo = None
            self.mix_cameomd = None
            self.mix_lang = None
            self._mix_local_loaded = True   # 标记为已尝试（文件不存在，直接跳过）
            self._mix_local = None
            self._mix_localmd_loaded = True
            self._mix_localmd = None
            self._mix_conquer_loaded = True
            self._mix_conquer = None
            self._mix_conqmd_loaded = True
            self._mix_conqmd = None
            self._mix_cache_loaded = True
            self._mix_cache = None
            self._unittem_pal = None
            self._cameo_pal = None
            self._voxels_vpl = None
        # Reapply loose files after MIX/cache loading so they always win.
        try:
            from launcher_lib.utils.formats.ini import parse_ini
            from launcher_lib.utils.formats.csf import parse_csf
            root = getattr(self, 'realpath', None) or os.getcwd()
            for filename, attr, parser in (
                ('rulesmd.ini', 'rulesmd_value', parse_ini),
                ('artmd.ini', 'artmd_value', parse_ini),
                ('ra2md.csf', 'csf_value', parse_csf),
            ):
                path = os.path.join(root, filename)
                if os.path.isfile(path):
                    with open(path, 'rb') as source:
                        value = parser(source.read())
                    if value:
                        setattr(self, attr, value)
                        self._root_ini_overrides[filename] = path
            ai_path = os.path.join(root, 'aimd.ini')
            if os.path.isfile(ai_path):
                from launcher_lib.ui.ai_trigger_model import parse_ai_ini
                with open(ai_path, 'rb') as source:
                    self._root_ai_rules = parse_ai_ini(source.read())
                self._root_ini_overrides['aimd.ini'] = ai_path
        except Exception as exc:
            logging.warning('failed to apply root MIX overrides: %s', exc)
        self.allheros_info = get_heros_info(self.rulesmd_value, self.artmd_value, self.csf_value)
        log_info(f'[init_mixin.py] InitMixin._init_mix_data: Mix 数据加载完成，英雄信息共 {len(self.allheros_info) if self.allheros_info else 0} 条', force=True)

    def _reload_mix_after_download(self):
        """首次下载完成后热重载 mix 数据，避免重启启动器。
        
        下载前游戏文件不存在，_init_mix_data 将所有 mix 相关属性设为 None
        并将懒加载标记 _xx_loaded 设为 True（跳过加载）。下载完成后需要：
        1. 重置所有懒加载标记
        2. 清空所有缓存 mix 对象引用
        3. 重新调用 _init_mix_data 解析新下载的 mix 文件
        4. 更新 GameDetectThread（旧的 thread 持有 None 值）
        """
        log_info('[init_mixin.py] InitMixin._reload_mix_after_download: 开始热重载 mix 数据', force=True)
        # 重置所有懒加载标记和缓存（清空第一运行时设的 "已尝试加载" 标记）
        self._mix_local_loaded = False
        self._mix_local = None
        self._mix_localmd_loaded = False
        self._mix_localmd = None
        self._mix_conquer_loaded = False
        self._mix_conquer = None
        self._mix_conqmd_loaded = False
        self._mix_conqmd = None
        self._mix_cache_loaded = False
        self._mix_cache = None
        self._unittem_pal = None
        self._cameo_pal = None
        self._voxels_vpl = None

        # 清空 WAW 数据库窗口缓存（下次访问时用新数据重建）
        self._waw_database_window = None

        # 重新加载 mix 数据
        try:
            self._init_mix_data()
            # 图标渲染通过 helpers 的全局上下文读取 cameo.pal。
            # 首次下载前该上下文为空，热重载后必须同步新加载的调色板，
            # 否则数据库只能在重启启动器后显示科技树图标。
            set_context(cameo_pal=self.cameo_pal)
            log_info('[init_mixin.py] InitMixin._reload_mix_after_download: mix 数据热重载成功', force=True)
        except Exception as e:
            log_error(f'[init_mixin.py] _reload_mix_after_download: 热重载失败 - {e}')
            logging.critical(traceback.format_exc())
            return

        # 更新 GameDetectThread（旧线程持有 rulesmd_value=None）
        if hasattr(self, 'game_thread') and self.game_thread is not None:
            try:
                self.game_thread.stop()
            except Exception:
                pass
            from launcher_lib.core.threads import GameDetectThread
            self.game_thread = GameDetectThread(self.rulesmd_value, self.csf_value)
            log_info('[init_mixin.py] InitMixin._reload_mix_after_download: GameDetectThread 已用新数据重建', force=True)
        log_info('[init_mixin.py] InitMixin._reload_mix_after_download: 热重载完成', force=True)

    def _deferred_mix_write(self):
        """延迟执行的 mix 文件写入操作（在后台线程中调用）"""
        if self._mix_write_objects is not None:
            mix, mix_lang = self._mix_write_objects
            try:
                mix.findini_write('rulesmd.ini')
                mix.findini_write('artmd.ini')
                mix_lang.findini_write('ra2md.csf')
            except Exception as e:
                logging.error(f'延迟写入mix文件失败: {e}')
            finally:
                self._mix_write_objects = None  # 释放引用

    def _init_paths_and_mappings(self):
        """初始化文件路径和国家映射表"""
        log_info('[init_mixin.py] InitMixin._init_paths_and_mappings: 开始初始化路径和映射表')
        self.temp_path = self.paths.temp_dir
        if not os.path.exists(self.temp_path):
            os.mkdir(self.temp_path)
        self.release_path = self.paths.release_dir
        os.path.exists(self.release_path) or os.mkdir(self.release_path)
        self.test_path = self.paths.test_dir
        os.path.exists(self.test_path) or os.mkdir(self.test_path)
        ensure_base_manifest(
            os.path.join('src', 'base_files.txt'),
            '.',
            os.path.join(self.temp_path, 'base'),
        )
        self.inner_path = self.paths.inner_member_lst
        self.is_inner = False # 默认不是内测
        self.inifile_path = self.paths.inifile
        self.logfile_path = self.paths.logfile
        self.country_mapping = self.paths.country_mapping
        self.id2counttry_mapping = {}
        self.map_mapping = {}
        self.map_mapping_reverse = {}
        for key in self.country_mapping:
            self.id2counttry_mapping[self.country_mapping[key]['id']] = [key, self.country_mapping[key]['eng']]
        self.bad_ids = []

        # ---- 统一用户配置（一次性加载所有 .lst 配置） ----
        self.user_config = UserConfig(self.paths)
        self.user_config.load()
        log_info('[init_mixin.py] InitMixin._init_paths_and_mappings: 统一用户配置已加载')
        log_info('[init_mixin.py] InitMixin._init_paths_and_mappings: 路径和映射表初始化完成')

    def _init_base_config(self):
        """初始化基础配置信息（从统一配置中读取）"""
        log_info('[init_mixin.py] InitMixin._init_base_config: 开始读取基础配置')
        # 兼容旧代码：base_lst_path 仍然保留，用于 update_basefile
        self.base_lst_path = self.paths.base_lst
        # 从统一配置中获取 base_info
        self.base_info = self.user_config.get_base_info()

        # tap 提示信息
        self.tap_tishi = self.user_config.get('tap_tishi', 1024)
        log_info('[init_mixin.py] InitMixin._init_base_config: 基础配置读取完成')

    def _init_ui_components(self):
        """初始化UI组件和子窗口"""
        timings = getattr(self, '_timings', None)
        started_at = time.perf_counter()

        def record(key, step_started_at):
            target = timings if timings is not None else {}
            ended_at = record_elapsed(target, key, step_started_at)
            return target[key], ended_at

        log_info('[init_mixin.py] InitMixin._init_ui_components: 开始创建 UI 组件')
        step_started_at = time.perf_counter()
        from launcher_lib.ui import demo128 as demo
        record('5a_demo128_import', step_started_at)
        # ResolutionSetting 只在用户选择“自定义分辨率”时需要，首屏不创建。
        step_started_at = time.perf_counter()
        self.ui = demo.Ui_MainWindow()
        record('5b_ui_instance', step_started_at)
        step_started_at = time.perf_counter()
        # Building the generated widget tree touches thousands of child
        # widgets. Suppress intermediate paints and perform one paint after
        # setup completes; this keeps startup work off the visible frame.
        self.setUpdatesEnabled(False)
        try:
            self.ui.setupUi(self)
        finally:
            self.setUpdatesEnabled(True)
        record('5c_setup_ui', step_started_at)
        if timings is not None:
            timings.update(getattr(self.ui, '_setup_timings', {}))

        step_started_at = time.perf_counter()
        self._game_help_loaded = False
        self._game_help_loading = False
        self._game_help_tab_index = self.ui.tabWidget.indexOf(self.ui.tab_3)
        self._multiplayer_page_attached = False
        self._settings_page_attached = False
        record('5d_lazy_page_state', step_started_at)
        log_info('[init_mixin.py] InitMixin._init_ui_components: UI setupUi 完成')

        # setupUi now creates the splitter and spacers with their final policies.
        # Keep the compatibility hook timed so packaged-startup logs can confirm
        # that no expensive post-construction relayout returns.
        step_started_at = time.perf_counter()
        self._fix_layout_scaling()
        record('5e_layout_scaling', step_started_at)

        self._native_page_controllers_ready = set()
        self.ui.tabWidget.currentChanged.connect(self._ensure_native_page_controller)
        if timings is not None:
            timings['5f_page_controllers'] = 0.0

        step_started_at = time.perf_counter()
        self.update_window = None  # 保留兼容（独立窗口方式已弃用，嵌入主窗口tab）
        self._update_window_state = []
        self._pending_test_list = None
        self._pending_inner_authenticated = False
        self._update_window_preload_scheduled = False
        self._pending_update_window_open = False
        self.resolusion_setting_window = None
        self._record_system_window = None
        self._waw_database_window = None
        self._kanbanniang_style_window = None
        self._style_change_window = None
        record('5g_child_window_state', step_started_at)

        step_started_at = time.perf_counter()
        self.update_game_ui = None
        self._game_update_state = []
        self._game_update_downloading = False
        self._game_update_preload_scheduled = False
        self._game_update_placeholder = QtWidgets.QWidget()
        self._game_update_placeholder.setObjectName('game_update_placeholder')
        layout = QtWidgets.QVBoxLayout(self._game_update_placeholder)
        layout.setContentsMargins(0, 0, 0, 0)
        self._game_update_tab_index = self.ui.tabWidget.count()
        self.ui.tabWidget.addTab(self._game_update_placeholder, "游戏更新")
        record('5h_update_page', step_started_at)

        log_info(
            '[init_mixin.py] InitMixin._init_ui_components: '
            'update_window = None，resolusion_setting_window = None（窗口启用懒加载）',
            force=True,
        )
        total_elapsed, _ = record('5_internal_total', started_at)
        log_info('[init_mixin.py] InitMixin._init_ui_components: 所有 UI 子窗口创建完成（record/waw_database/kanbanniang_style/style_change 懒加载）')
        measured = timings or {}
        log_info(
            '[init_mixin.py] InitMixin._init_ui_components: 内部计时 '
            f'总计={total_elapsed:.4f}s, import={measured.get("5a_demo128_import", 0):.4f}s, '
            f'实例化={measured.get("5b_ui_instance", 0):.4f}s, '
            f'setupUi={measured.get("5c_setup_ui", 0):.4f}s, '
            f'懒加载状态={measured.get("5d_lazy_page_state", 0):.4f}s, '
            f'布局修复={measured.get("5e_layout_scaling", 0):.4f}s, '
            f'页面控制器={measured.get("5f_page_controllers", 0):.4f}s, '
            f'子窗口状态={measured.get("5g_child_window_state", 0):.4f}s, '
            f'游戏更新页={measured.get("5h_update_page", 0):.4f}s',
            force=True,
        )

    def _create_game_update_page(self):
        """Fill the fixed-index update placeholder without disturbing other tabs."""
        if self.update_game_ui is not None:
            return self.update_game_ui
        started_at = time.perf_counter()
        from launcher_lib.ui.page_contract import PageHostDispatcher
        from launcher_lib.ui.update_game import create_embeddable_widget
        game_update_container, self.update_game_ui = create_embeddable_widget(self._game_update_placeholder)
        self.update_game_ui.tabWidget.setStyleSheet(
            self.update_game_ui.tabWidget.styleSheet() +  # 保留原有按钮样式
            "\n#tabWidget_update::pane{ background-color: rgba(0,0,0,0); }"  # 透明背景
        )
        self._game_update_placeholder.layout().addWidget(game_update_container)
        self.update_game_ui.set_embedded_mode(True)
        game_update_container.setProperty('responsivePageManaged', True)
        self._game_update_dispatcher = PageHostDispatcher(
            game_update_container, self.update_game_ui)
        game_update_container.visual_dispatcher = self._game_update_dispatcher
        metrics = getattr(self, '_theme_metrics', None)
        if metrics is not None:
            self._game_update_dispatcher.set_metrics(metrics)
        # 初始化 Mixin 中的状态变量和信号绑定
        self._init_game_update_tab(game_update_container)
        self._apply_game_update_initial_style()
        self.update_game_ui.tabWidget.setCurrentIndex(0)
        log_info('[init_mixin.py] 游戏更新 tab 已创建并嵌入主窗口', force=True)
        self._apply_pending_game_update_calls()
        refresh = getattr(self, 'style_change', None)
        if refresh is not None:
            refresh()
        self._refresh_screen_height_page_visual_scaling()
        elapsed = time.perf_counter() - started_at
        self._timings['lazy_game_update_page'] = elapsed
        log_info(f'[LazyPage] page=game_update create={elapsed:.4f}s', force=True)
        return self.update_game_ui

    def _ensure_native_page_controller(self, index):
        """Attach hidden native pages only on navigation, using current metrics."""
        page = self.ui.tabWidget.widget(index)
        name = page.objectName() if page is not None else ''
        if name == 'game_update_placeholder':
            self._ensure_game_update_ready()
            return
        if name not in ('tab_7', 'tab_4', 'tab_5', 'tab_6'):
            return
        if name in self._native_page_controllers_ready:
            return
        started_at = time.perf_counter()
        from launcher_lib.ui.page_contract import PageHostDispatcher
        metrics = getattr(self, '_theme_metrics', None)
        if name == 'tab_7':
            from launcher_lib.ui.settings_page import SettingsPageController
            self._settings_page_controller = SettingsPageController(self)
            self._settings_page_dispatcher = PageHostDispatcher(
                self.ui.scrollAreaWidgetContents_3,
                self._settings_page_controller)
            self.ui.scrollAreaWidgetContents_3.visual_dispatcher = (
                self._settings_page_dispatcher)
            self._settings_page_dispatcher.watch(
                self.ui.scrollArea_3.viewport())
            metrics = getattr(self, '_theme_metrics', None)
            if metrics is not None:
                self._settings_page_dispatcher.set_metrics(metrics)
            self._ensure_settings_page_attached()
        elif name == 'tab_4':
            from launcher_lib.ui.today_page import TodayPageController
            self._today_page_controller = TodayPageController(self.ui)
            self._today_page_dispatcher = PageHostDispatcher(
                self.ui.tab_4, self._today_page_controller)
            self.ui.tab_4.visual_dispatcher = self._today_page_dispatcher
            if metrics is not None:
                self._today_page_dispatcher.set_metrics(metrics)
        elif name == 'tab_5':
            from launcher_lib.ui.multiplayer_landing_page import (
                MultiplayerLandingPageController,
            )
            self._multiplayer_landing_controller = (
                MultiplayerLandingPageController(self.ui))
            self._multiplayer_landing_dispatcher = PageHostDispatcher(
                self.ui.scrollAreaWidgetContents_2,
                self._multiplayer_landing_controller)
            self.ui.scrollAreaWidgetContents_2.visual_dispatcher = (
                self._multiplayer_landing_dispatcher)
            for control in (self.ui.comboBox_2, self.ui.pushButton_8,
                            self.ui.pushButton_9, self.ui.pushButton_59):
                self._multiplayer_landing_dispatcher.watch(control)
            # The native multiplayer form lives inside a QScrollArea.  Its
            # contents can receive the design-time width before the splitter has
            # assigned the final left-pane width, so watch the actual viewport and
            # refresh when that width changes.
            self._multiplayer_landing_dispatcher.watch(
                self.ui.scrollArea_2.viewport())
            if metrics is not None:
                self._multiplayer_landing_dispatcher.set_metrics(metrics)
            self._ensure_multiplayer_page_attached()
        else:
            from launcher_lib.ui.sponsor_page import SponsorPageController
            self._sponsor_page_controller = SponsorPageController(self.ui)
            self._sponsor_page_dispatcher = PageHostDispatcher(
                self.ui.tab_6, self._sponsor_page_controller)
            self.ui.tab_6.visual_dispatcher = self._sponsor_page_dispatcher
            if metrics is not None:
                self._sponsor_page_dispatcher.set_metrics(metrics)
        self._native_page_controllers_ready.add(name)
        self._refresh_screen_height_page_visual_scaling()
        elapsed = time.perf_counter() - started_at
        self._timings['lazy_controller_' + name] = elapsed
        log_info(f'[LazyPage] page={name} controller_and_attach={elapsed:.4f}s', force=True)

    def _ensure_update_window(self):
        """兼容旧接口：返回 None（不再使用独立窗口方式）。
        实际更新 UI 已嵌入主窗口 tab 中，通过 GameUpdateMixin 的方法操作。
        """
        return None

    def _preload_update_window(self):
        """主窗口首帧之后预创建游戏更新 UI，避免首次点击承担构造开销。"""
        if hasattr(self, 'update_game_ui') and self.update_game_ui is not None:
            return
        if self._update_window_preload_scheduled:
            return
        self._update_window_preload_scheduled = True
        try:
            # 预加载已经通过 _preload_game_update 完成（调用 game_update_mixin）
            self._preload_game_update()
        except Exception as exc:
            log_warning(f'[init_mixin.py] 更新游戏窗口预加载失败: {exc}')

    def _on_update_data_thread_finished(self):
        """云端版本数据线程完成后的主线程收尾。"""
        self.update_over = True
        log_info('[init_mixin.py] 云端更新数据线程已完成')
        # 重放缓存的 UI 状态调用到已创建的 game_update UI
        self._apply_pending_game_update_calls()
        if self._pending_update_window_open:
            self._pending_update_window_open = False
            self._show_update_window()

    def _cache_update_window_call(self, method_name, *args):
        """缓存对游戏更新 UI 的方法调用（委托给 GameUpdateMixin 的实现）"""
        # 直接使用 GameUpdateMixin 的缓存/调用逻辑，避免递归
        if not hasattr(self, 'update_game_ui') or self.update_game_ui is None:
            if not hasattr(self, '_game_update_state'):
                self._game_update_state = []
            self._game_update_state.append((method_name, args))
            return
        getattr(self, method_name)(*args)

    def _apply_game_update_initial_style(self):
        """应用游戏更新 tab 的初始默认样式"""
        ui = self.update_game_ui
        # 设置 container 背景色与"游戏说明" tab_3 一致
        ui.tabWidget.parent().setStyleSheet('background-color: rgb(85, 0, 0);')
        # 覆盖主窗口级联下来的 QTabBar::tab 隐藏样式（height:0; color:transparent）
        # 使更新页面的子 tab 按钮（首次下载/更新游戏/内测认证/版本切换/更新启动器）可见
        # 样式与"游戏说明"页面 tab（安装说明/详细介绍）完全一致
        # pane 添加灰白色边框线和内边距，top-padding 拉开 tab 按钮与内容的距离
        ui.tabWidget.setStyleSheet(
            ui.tabWidget.styleSheet() +
            "\n#tabWidget_update::pane{"
            " border: 1px solid rgb(180, 180, 180);"
            " padding: 16px 6px 6px 6px;"
            " color: white;"
            "}"
            "\nQTabBar::tab{"
            " font: 12pt \"微软雅黑\";"
            f" min-width: {UPDATE_GAME_TAB_BASE_WIDTH}px;"
            f" min-height: {UPDATE_GAME_TAB_BASE_HEIGHT}px;"
            " height: auto;"
            " border: 2px solid rgb(133, 143, 149);"
            " background-color: rgba(33, 17, 19, 0);"
            " color: white;"
            "}"
            "\nQTabBar::tab:selected{"
            " font: 14pt \"微软雅黑\";"
            " background-color: rgba(133, 17, 19, 0);"
            " border-bottom: 2px solid rgb(133, 143, 149);"
            " }"
        )

    def _ensure_resolution_setting_window(self):
        """首次使用自定义分辨率时创建设置对话框。"""
        if self.resolusion_setting_window is None:
            log_info(
                '[init_mixin.py] InitMixin._ensure_resolution_setting_window: '
                '检测到用户使用自定义分辨率，开始加载 resolusion_setting_window',
                force=True,
            )
            try:
                from launcher_lib.ui.dialog import ResolutionSetting
                self.resolusion_setting_window = ResolutionSetting()
                self.resolusion_setting_window.ui.pushButton.clicked.connect(
                    self.modify_resolusion)
                log_info(
                    '[init_mixin.py] InitMixin._ensure_resolution_setting_window: '
                    'resolusion_setting_window 加载完成',
                    force=True,
                )
            except Exception as exc:
                log_error(
                    '[init_mixin.py] InitMixin._ensure_resolution_setting_window: '
                    f'加载 resolusion_setting_window 失败 - {exc}'
                )
                raise
        else:
            log_info(
                '[init_mixin.py] InitMixin._ensure_resolution_setting_window: '
                '复用已加载的 resolusion_setting_window'
            )
        return self.resolusion_setting_window

    def _fix_layout_scaling(self):
        """Compatibility hook; setupUi installs the final layout policies."""

    def _init_event_bindings(self):
        """初始化按钮点击事件绑定"""
        log_info('[init_mixin.py] InitMixin._init_event_bindings: 开始绑定 UI 事件')
        self.ui.pushButton.clicked.connect(self.button1)  # 运行设置
        self.ui.pushButton_3.clicked.connect(self.button2)  # 游戏说明
        self.ui.pushButton_4.clicked.connect(self.button3) # 今日推荐
        self.ui.pushButton_5.clicked.connect(self.button4)  # 多人联机
        self.ui.pushButton_6.clicked.connect(self.button5)  # 赞助作者

        self.ui.pushButton_singleplayer.clicked.connect(self.start_singleplayer)  # 单人游戏按钮
        # 多人大厅在联机成功后由 OnlineThread.connected 自动嵌入主页面。
        self.ui.pushButton_8.clicked.connect(self.button7)  # 
        self.ui.pushButton_9.clicked.connect(self.button9)  # 重装网卡
        self.ui.pushButton_12.clicked.connect(self.update_game)  # 主界面检查更新

        self.ui.pushButton_13.clicked.connect(self.button13)  # 全屏
        self.ui.pushButton_2.clicked.connect(
            self.set_windowed)  # 窗口化
        # self.ui.pushButton_49.clicked.connect(self.button49)  # 开启轮核
        self.ui.pushButton_50.clicked.connect(self.button50)  # 返回首页
        self.ui.pushButton_51.clicked.connect(self.button51)  # 更换首页
        self.ui.pushButton_53.clicked.connect(self.button53)  # 使用默认首页
        self.ui.pushButton_54.clicked.connect(self.button54)  # 今日推荐的立即体验
        self.ui.pushButton_55.clicked.connect(self.button55)  # 画面调整选项
        self.ui.pushButton_57.clicked.connect(self.button57)  # 画面调整选项恢复默认
        self.ui.pushButton_58.clicked.connect(self.button58)  # 恢复出厂设置
        self.ui.pushButton_59.clicked.connect(self.button59)  # 序列号替换
        self._install_release_network_button()
        self.ui.pushButton_60.clicked.connect(self.button60)  # 看板娘选择
        self.ui.pushButton_61.clicked.connect(self.button61) # 小贴士选择
        self.ui.pushButton_62.clicked.connect(self.button62) # 看板娘显示模式切换
        # self.ui.textBrowser_2.setOpenExternalLinks(True)
        # Game Help controls are created lazily; their link policy is applied by
        # GameMixin._ensure_game_help_loaded after successful construction.
        # self.ui.textBrowser_12.setOpenExternalLinks(True)
        self.update_over = False
        log_info('[init_mixin.py] InitMixin._init_event_bindings: UI 事件绑定完成')

    def _install_release_network_button(self):
        """Add the global virtual-network reset action beside the serial button."""
        if hasattr(self.ui, 'pushButton_release_network'):
            return
        button = QtWidgets.QPushButton(self.ui.scrollAreaWidgetContents_2)
        button.setObjectName('pushButton_release_network')
        # Keep this action visually identical to the adjacent virtual-network
        # reinstall action.  In particular, do not use pushButton_59 (the
        # serial-number action) as its baseline: its layout/font constraints
        # differ and produced a visibly smaller button after scaling.
        network_button = self.ui.pushButton_9
        button.setMinimumSize(network_button.minimumSize())
        button.setMaximumSize(network_button.maximumSize())
        button.setSizePolicy(network_button.sizePolicy())
        button.setBaseSize(network_button.baseSize())
        network_button_style = network_button.styleSheet()
        button.setStyleSheet(
            network_button_style.replace(
                '#pushButton_9',
                '#pushButton_release_network',
            )
        )
        button.setText('解除占用网卡')
        button.setToolTip('停止本机 WAW 联机服务并重置全部虚拟网卡')
        button.clicked.connect(self.release_all_virtual_network_adapters)
        self.ui.pushButton_release_network = button
        dispatcher = getattr(self, '_multiplayer_landing_dispatcher', None)
        if dispatcher is not None:
            dispatcher.watch(button)
            dispatcher.request_refresh()
        serial_button_index = self.ui.horizontalLayout_35.indexOf(self.ui.pushButton_59)
        self.ui.horizontalLayout_35.insertWidget(serial_button_index + 1, button)

    @property
    def mix_local(self):
        """懒加载：ra2.mix -> local.mix（含原版 VXL 模型），首次访问时才加载"""
        if not self._mix_local_loaded:
            self._mix_local_loaded = True
            import pickle
            try:
                ra2_mix_path = self.paths.ra2_mix
                cache_dir = self.paths.temp_dir
                ra2_local_cache_path = os.path.join(cache_dir, 'ra2_local_index.pkl')
                if os.path.exists(ra2_mix_path):
                    from launcher_lib.utils.basereader import MixReader
                    data = open(ra2_mix_path, 'rb').read()
                    mix_obj = MixReader.__new__(MixReader)
                    mix_obj.data = data
                    mix_obj.entries = []
                    mix_obj.hash_map = {}
                    cache_ok = False
                    if os.path.exists(ra2_local_cache_path):
                        try:
                            if os.path.getmtime(ra2_local_cache_path) > os.path.getmtime(ra2_mix_path):
                                with open(ra2_local_cache_path, 'rb') as cf:
                                    cached = pickle.load(cf)
                                mix_obj.entries = cached['entries']
                                mix_obj.hash_map = cached['hash_map']
                                cache_ok = True
                        except Exception:
                            cache_ok = False
                    if not cache_ok:
                        mix_obj.parse()
                        try:
                            os.makedirs(cache_dir, exist_ok=True)
                            with open(ra2_local_cache_path, 'wb') as cf:
                                pickle.dump({'entries': mix_obj.entries, 'hash_map': mix_obj.hash_map}, cf, protocol=pickle.HIGHEST_PROTOCOL)
                        except Exception as e:
                            logging.warning(f'ra2.mix 索引缓存写入失败: {e}')
                    self._mix_local = mix_obj.findmix(self.paths.mix_local)
                    if self._mix_local:
                        logging.info('已懒加载 ra2.mix -> local.mix')
                    else:
                        logging.warning('ra2.mix 中未找到 local.mix')
                else:
                    logging.warning('ra2.mix 不存在，跳过加载 local.mix')
            except Exception as e:
                logging.error(f'懒加载 ra2.mix 中的 local.mix 失败: {e}')
        return self._mix_local

    @property
    def mix_cache(self):
        """懒加载：ra2.mix -> cache.mix（含 unittem.pal 等调色板），首次访问时才加载"""
        if not self._mix_cache_loaded:
            self._mix_cache_loaded = True
            import pickle
            try:
                ra2_mix_path = self.paths.ra2_mix
                cache_dir = self.paths.temp_dir
                ra2_cache_index_path = os.path.join(cache_dir, 'ra2_cache_index.pkl')
                if os.path.exists(ra2_mix_path):
                    from launcher_lib.utils.basereader import MixReader
                    data = open(ra2_mix_path, 'rb').read()
                    mix_obj = MixReader.__new__(MixReader)
                    mix_obj.data = data
                    mix_obj.entries = []
                    mix_obj.hash_map = {}
                    cache_ok = False
                    if os.path.exists(ra2_cache_index_path):
                        try:
                            if os.path.getmtime(ra2_cache_index_path) > os.path.getmtime(ra2_mix_path):
                                with open(ra2_cache_index_path, 'rb') as cf:
                                    cached = pickle.load(cf)
                                mix_obj.entries = cached['entries']
                                mix_obj.hash_map = cached['hash_map']
                                cache_ok = True
                        except Exception:
                            cache_ok = False
                    if not cache_ok:
                        mix_obj.parse()
                        try:
                            os.makedirs(cache_dir, exist_ok=True)
                            with open(ra2_cache_index_path, 'wb') as cf:
                                pickle.dump({'entries': mix_obj.entries, 'hash_map': mix_obj.hash_map}, cf, protocol=pickle.HIGHEST_PROTOCOL)
                        except Exception as e:
                            logging.warning(f'ra2.mix(cache) 索引缓存写入失败: {e}')
                    self._mix_cache = mix_obj.findmix(self.paths.mix_cache)
                    if self._mix_cache:
                        logging.info('已懒加载 ra2.mix -> cache.mix')
                    else:
                        logging.warning('ra2.mix 中未找到 cache.mix')
                else:
                    logging.warning('ra2.mix 不存在，跳过加载 cache.mix')
            except Exception as e:
                logging.error(f'懒加载 ra2.mix 中的 cache.mix 失败: {e}')
        return self._mix_cache

    @property
    def unittem_pal(self):
        """懒加载：从 ra2.mix -> cache.mix 中读取 unittem.pal 调色板，返回长度768的扁平列表"""
        if self._unittem_pal is None:
            try:
                mix_cache = self.mix_cache
                if mix_cache is not None:
                    key = mix_cache.filename_to_key('unittem.pal')
                    entry = mix_cache.hash_map.get(key)
                    if entry:
                        pal_data = mix_cache.data[entry.offset: entry.offset + entry.size]
                        if len(pal_data) == 768:
                            self._unittem_pal = [(v & 63) << 2 for v in pal_data]
                            logging.info('已从 cache.mix 加载 unittem.pal')
                        else:
                            logging.warning(f'unittem.pal 大小异常: {len(pal_data)} 字节，期望 768')
                    else:
                        logging.warning('cache.mix 中未找到 unittem.pal')
                else:
                    logging.warning('cache.mix 不可用，无法加载 unittem.pal')
            except Exception as e:
                logging.error(f'加载 unittem.pal 失败: {e}')
        return self._unittem_pal

    @property
    def cameo_pal(self):
        """懒加载：从 ra2.mix -> cache.mix 中读取 cameo.pal 调色板，返回长度768的扁平列表"""
        if self._cameo_pal is None:
            try:
                mix_cache = self.mix_cache
                if mix_cache is not None:
                    key = mix_cache.filename_to_key('cameo.pal')
                    entry = mix_cache.hash_map.get(key)
                    if entry:
                        pal_data = mix_cache.data[entry.offset: entry.offset + entry.size]
                        if len(pal_data) == 768:
                            self._cameo_pal = [(v & 63) << 2 for v in pal_data]
                            logging.info('已从 cache.mix 加载 cameo.pal')
                        else:
                            logging.warning(f'cameo.pal 大小异常: {len(pal_data)} 字节，期望 768')
                    else:
                        logging.warning('cache.mix 中未找到 cameo.pal')
                else:
                    logging.warning('cache.mix 不可用，无法加载 cameo.pal')
            except Exception as e:
                logging.error(f'加载 cameo.pal 失败: {e}')
        return self._cameo_pal

    @property
    def voxels_vpl(self):
        """懒加载：从 ra2.mix -> local.mix 中读取 voxels.vpl，返回已解析的 vpl dict"""
        if self._voxels_vpl is None:
            try:
                from launcher_lib.utils.basereader import load_vpl_from_bytes
                mix_local = self.mix_local
                if mix_local is not None:
                    key = mix_local.filename_to_key('voxels.vpl')
                    entry = mix_local.hash_map.get(key)
                    if entry:
                        vpl_bytes = mix_local.data[entry.offset: entry.offset + entry.size]
                        self._voxels_vpl = load_vpl_from_bytes(vpl_bytes)
                        logging.info('已从 local.mix 加载 voxels.vpl')
                    else:
                        logging.warning('local.mix 中未找到 voxels.vpl')
                else:
                    logging.warning('local.mix 不可用，无法加载 voxels.vpl')
            except Exception as e:
                logging.error(f'加载 voxels.vpl 失败: {e}')
        return self._voxels_vpl

    @property
    def mix_localmd(self):
        """懒加载：ra2md.mix -> localmd.mix（含 MOD VXL 模型），首次访问时才加载"""
        if not self._mix_localmd_loaded:
            self._mix_localmd_loaded = True
            import pickle
            try:
                ra2md_mix_path = self.paths.ra2md_mix
                cache_dir = self.paths.temp_dir
                ra2md_local_cache_path = os.path.join(cache_dir, 'ra2md_localmd_index.pkl')
                if os.path.exists(ra2md_mix_path):
                    from launcher_lib.utils.basereader import MixReader
                    data = open(ra2md_mix_path, 'rb').read()
                    mix_obj = MixReader.__new__(MixReader)
                    mix_obj.data = data
                    mix_obj.entries = []
                    mix_obj.hash_map = {}
                    cache_ok = False
                    if os.path.exists(ra2md_local_cache_path):
                        try:
                            if os.path.getmtime(ra2md_local_cache_path) > os.path.getmtime(ra2md_mix_path):
                                with open(ra2md_local_cache_path, 'rb') as cf:
                                    cached = pickle.load(cf)
                                mix_obj.entries = cached['entries']
                                mix_obj.hash_map = cached['hash_map']
                                cache_ok = True
                        except Exception:
                            cache_ok = False
                    if not cache_ok:
                        mix_obj.parse()
                        try:
                            os.makedirs(cache_dir, exist_ok=True)
                            with open(ra2md_local_cache_path, 'wb') as cf:
                                pickle.dump({'entries': mix_obj.entries, 'hash_map': mix_obj.hash_map}, cf, protocol=pickle.HIGHEST_PROTOCOL)
                        except Exception as e:
                            logging.warning(f'ra2md.mix 索引缓存写入失败: {e}')
                    self._mix_localmd = mix_obj.findmix(self.paths.mix_localmd)
                    if self._mix_localmd:
                        logging.info('已懒加载 ra2md.mix -> localmd.mix')
                    else:
                        logging.warning('ra2md.mix 中未找到 localmd.mix')
                else:
                    logging.warning('ra2md.mix 不存在，跳过加载 localmd.mix')
            except Exception as e:
                logging.error(f'懒加载 ra2md.mix 中的 localmd.mix 失败: {e}')
        return self._mix_localmd

    @property
    def mix_conquer(self):
        """懒加载：ra2.mix -> conquer.mix（含原版 SHP 步兵/建筑图像），首次访问时才加载"""
        if not self._mix_conquer_loaded:
            self._mix_conquer_loaded = True
            import pickle
            try:
                ra2_mix_path = self.paths.ra2_mix
                cache_dir = self.paths.temp_dir
                ra2_conquer_cache_path = os.path.join(cache_dir, 'ra2_conquer_index.pkl')
                if os.path.exists(ra2_mix_path):
                    from launcher_lib.utils.basereader import MixReader
                    data = open(ra2_mix_path, 'rb').read()
                    mix_obj = MixReader.__new__(MixReader)
                    mix_obj.data = data
                    mix_obj.entries = []
                    mix_obj.hash_map = {}
                    cache_ok = False
                    if os.path.exists(ra2_conquer_cache_path):
                        try:
                            if os.path.getmtime(ra2_conquer_cache_path) > os.path.getmtime(ra2_mix_path):
                                with open(ra2_conquer_cache_path, 'rb') as cf:
                                    cached = pickle.load(cf)
                                mix_obj.entries = cached['entries']
                                mix_obj.hash_map = cached['hash_map']
                                cache_ok = True
                        except Exception:
                            cache_ok = False
                    if not cache_ok:
                        mix_obj.parse()
                        try:
                            os.makedirs(cache_dir, exist_ok=True)
                            with open(ra2_conquer_cache_path, 'wb') as cf:
                                pickle.dump({'entries': mix_obj.entries, 'hash_map': mix_obj.hash_map}, cf, protocol=pickle.HIGHEST_PROTOCOL)
                        except Exception as e:
                            logging.warning(f'ra2.mix 索引缓存写入失败: {e}')
                    self._mix_conquer = mix_obj.findmix(self.paths.mix_conquer)
                    if self._mix_conquer:
                        logging.info('已懒加载 ra2.mix -> conquer.mix')
                    else:
                        logging.warning('ra2.mix 中未找到 conquer.mix')
                else:
                    logging.warning('ra2.mix 不存在，跳过加载 conquer.mix')
            except Exception as e:
                logging.error(f'懒加载 ra2.mix 中的 conquer.mix 失败: {e}')
        return self._mix_conquer

    @property
    def mix_conqmd(self):
        """懒加载：ra2md.mix -> conqmd.mix（含 MOD SHP 步兵/建筑图像），首次访问时才加载"""
        if not self._mix_conqmd_loaded:
            self._mix_conqmd_loaded = True
            import pickle
            try:
                ra2md_mix_path = self.paths.ra2md_mix
                cache_dir = self.paths.temp_dir
                ra2md_conqmd_cache_path = os.path.join(cache_dir, 'ra2md_conqmd_index.pkl')
                if os.path.exists(ra2md_mix_path):
                    from launcher_lib.utils.basereader import MixReader
                    data = open(ra2md_mix_path, 'rb').read()
                    mix_obj = MixReader.__new__(MixReader)
                    mix_obj.data = data
                    mix_obj.entries = []
                    mix_obj.hash_map = {}
                    cache_ok = False
                    if os.path.exists(ra2md_conqmd_cache_path):
                        try:
                            if os.path.getmtime(ra2md_conqmd_cache_path) > os.path.getmtime(ra2md_mix_path):
                                with open(ra2md_conqmd_cache_path, 'rb') as cf:
                                    cached = pickle.load(cf)
                                mix_obj.entries = cached['entries']
                                mix_obj.hash_map = cached['hash_map']
                                cache_ok = True
                        except Exception:
                            cache_ok = False
                    if not cache_ok:
                        mix_obj.parse()
                        try:
                            os.makedirs(cache_dir, exist_ok=True)
                            with open(ra2md_conqmd_cache_path, 'wb') as cf:
                                pickle.dump({'entries': mix_obj.entries, 'hash_map': mix_obj.hash_map}, cf, protocol=pickle.HIGHEST_PROTOCOL)
                        except Exception as e:
                            logging.warning(f'ra2md.mix 索引缓存写入失败: {e}')
                    self._mix_conqmd = mix_obj.findmix(self.paths.mix_conqmd)
                    if self._mix_conqmd:
                        logging.info('已懒加载 ra2md.mix -> conqmd.mix')
                    else:
                        logging.warning('ra2md.mix 中未找到 conqmd.mix')
                else:
                    logging.warning('ra2md.mix 不存在，跳过加载 conqmd.mix')
            except Exception as e:
                logging.error(f'懒加载 ra2md.mix 中的 conqmd.mix 失败: {e}')
        return self._mix_conqmd

    @property
    def kanbanniang_style_window(self):
        """懒加载：首次访问时才创建 KanbanniangStyle"""
        if self._kanbanniang_style_window is None:
            from launcher_lib.ui.dialog import KanbanniangStyle
            log_info('[init_mixin.py] InitMixin.kanbanniang_style_window: 首次访问，开始创建 KanbanniangStyle', force=True)
            self._kanbanniang_style_window = KanbanniangStyle(
                embedded_page=getattr(self, '_kbn_style_embed_page', None))
            log_info('[init_mixin.py] InitMixin.kanbanniang_style_window: KanbanniangStyle 创建完成', force=True)
        return self._kanbanniang_style_window

    @property
    def style_change_window(self):
        """懒加载：首次访问时才创建 StyleChangeSystem"""
        if self._style_change_window is None:
            from launcher_lib.ui.style import MainWindow as StyleChangeSystem
            log_info('[init_mixin.py] InitMixin.style_change_window: 首次访问，开始创建 StyleChangeSystem', force=True)
            self._style_change_window = StyleChangeSystem()
            log_info('[init_mixin.py] InitMixin.style_change_window: StyleChangeSystem 创建完成', force=True)
        return self._style_change_window

    @property
    def record_system_window(self):
        """懒加载：首次访问时才创建 PlayinfoSystem"""
        if self.rulesmd_value is None:
            # mix 未就绪时尝试热加载（首次下载完成后无需重启即可使用）
            try:
                self._init_mix_data()
            except Exception:
                pass
        if self.rulesmd_value is None:
            return None  # 仍未就绪，静默返回 None，由调用方决定是否提示
        if self._record_system_window is None:
            try:
                from launcher_lib.ui.playerinfo_system import PlayinfoSystem
                log_info('[init_mixin.py] InitMixin.record_system_window: 首次访问，开始创建 PlayinfoSystem', force=True)
                self._record_system_window = PlayinfoSystem(
                    self.rulesmd_value, self.csf_value, self.artmd_value, self.map_value,
                    mix95=self.mix95, mix_cameo=self.mix_cameo, mix_cameomd=self.mix_cameomd,
                    sign_in_days=getattr(self, 'sign_in_days', 0),
                    rewards_url=self.paths.url_rewards_json,
                    info_data=getattr(self, 'extra_info', {}),
                    user_config=self.user_config,
                    user_code=self.user_config.get('user_code', ''),
                    commander_window=self,
                )
                log_info('[init_mixin.py] InitMixin.record_system_window: PlayinfoSystem 创建完成', force=True)
            except Exception as e:
                log_error(f'[init_mixin.py] record_system_window: 创建 PlayinfoSystem 失败 - {e}')
                logging.critical(traceback.format_exc())
                return None
        return self._record_system_window

    @property
    def waw_database_window(self):
        """懒加载：首次访问时创建科技树版 WAW 数据库。"""
        if self.rulesmd_value is None:
            # mix 未就绪时尝试热加载（首次下载完成后无需重启即可使用）
            try:
                self._init_mix_data()
            except Exception:
                pass
        if self.rulesmd_value is None:
            return None  # 仍未就绪，静默返回 None，由调用方决定是否提示
        if self._waw_database_window is None:
            try:
                from launcher_lib.ui.waw_database import WAWDatabaseWindow
                from launcher_lib.ui.tech_tree_viewer import TechTreeWindow

                log_info('[init_mixin.py] InitMixin.waw_database_window: 首次访问，开始创建科技树数据库', force=True)
                sequence = [m for m in [
                    self.mix95, self.mix_cameo, self.mix_cameomd,
                    self.mix_local, self.mix_localmd,
                    self.mix_conquer, self.mix_conqmd
                ] if m is not None]
                context = SimpleNamespace(
                    rulesmd_value=self.rulesmd_value,
                    csf_value=self.csf_value,
                    artmd_value=self.artmd_value,
                    mix95=self.mix95,
                    mix_cameo=self.mix_cameo,
                    mix_cameomd=self.mix_cameomd,
                    mix_sequence_list=sequence,
                    unittem_pal=self.unittem_pal,
                    voxels_vpl=self.voxels_vpl,
                    _icon_cache={},
                    _model_cache={},
                )
                try:
                    from launcher_lib.utils.mix_resources import get_mix_audio_library
                    if self.mix_lang is None:
                        raise RuntimeError('langmd.mix 尚未加载')
                    context.audio_library = get_mix_audio_library(self.mix_lang)
                    context.sound_rules = self.mix99.findini('soundmd.ini') if self.mix99 else {}
                except Exception as audio_error:
                    context.audio_library = None
                    context.sound_rules = {}
                    log_warning(f'[init_mixin.py] 科技树音频资源不可用: {audio_error}')

                self._waw_database_window = TechTreeWindow(
                    self.rulesmd_value,
                    self.csf_value,
                    icon_loader=lambda uid: WAWDatabaseWindow._get_unit_icon(context, uid),
                    database_context=context,
                    game_root=getattr(self, 'realpath', os.getcwd()),
                    ai_rules=getattr(self, '_root_ai_rules', None),
                )
                log_info('[init_mixin.py] InitMixin.waw_database_window: 科技树数据库创建完成', force=True)
            except Exception as e:
                log_error(f'[init_mixin.py] waw_database_window: 创建科技树数据库失败 - {e}')
                logging.critical(traceback.format_exc())
                return None
        return self._waw_database_window

    def _init_data_and_threads(self):
        """初始化单位数据、线程和玩家信息"""
        log_info('[init_mixin.py] InitMixin._init_data_and_threads: 开始加载单位数据和启动后台线程', force=True)
        from launcher_lib.core.threads import (
            InitThread, OnlineDetectThread, OnlineThread,
            GameDetectThread, MyThread,
        )
        # 加载所有单位的字典
        with open(self.paths.country_details_list, 'r', encoding='utf-8') as f:
            datas = f.readlines()
            datas = [d.strip('\n') for d in datas]
        self.unit_dict = {}
        cr_c = None
        for d in datas:
            if d.startswith('*'):  # 国家名称
                cr_c = d.strip('*')
                self.unit_dict[cr_c] = {}
            elif d.startswith('#'):  # 单位名称
                u_c = d.strip('#')
                self.unit_dict[cr_c][u_c] = {}
            else:
                key, value = d.split('@')
                self.unit_dict[cr_c][u_c][key] = value

        logging.info('同步更新服务器消息')
        log_info('[init_mixin.py] InitMixin._init_data_and_threads: 单位数据加载完成，开始初始化后台线程')
        self.my_thread = MyThread()  # 创建更新线程
        self.my_thread_message = self.my_thread.signal.connect(self.box)
        self.my_thread.finished_signal.connect(self._on_update_data_thread_finished)

        self.game_thread = GameDetectThread(self.rulesmd_value, self.csf_value)
        # game_thread 在启动器初始化完成后延迟3秒自动启动（见 _start_game_detect_thread）
        # self.detect_thread = MusicDetectThread()
        self.online_thread = OnlineThread()
        self.online_thread.signal.connect(error_msg)
        self.online_thread.signal2.connect(error_msg2)
        self.online_thread.connected.connect(self.start_game)
        self.online_thread.connected.connect(self._on_multiplayer_network_connected)
        self.init_thread = InitThread()
        self.init_thread.finished.connect(self.refresh_inner_auth_state)
        self.detect_online_thread = OnlineDetectThread()
        self.detect_online_thread.signal.connect(error_msg)
        self.detect_online_thread.disconnect_requested.connect(self.break_connection)
        # self.click_thread = ClickDetectThread()
        # self.click_thread.signal.connect(error_msg)

        self.get_player_id()

        # 所有初始化完成后，启动后台线程
        self.my_thread.start()
        self.init_thread.start()
        # game_thread 不再自动启动，改为在玩家点击"开始游戏"时按需以一次性模式启动
        # 游戏结束后线程自动退出，避免长期后台轮询浪费 CPU。
        # 旧代码：QTimer.singleShot(3000, self._start_game_detect_thread)
        log_info('[init_mixin.py] InitMixin._init_data_and_threads: 后台线程已启动', force=True)

    def _start_game_detect_thread(self):
        """延迟启动游戏检测线程（由 QTimer 在启动器初始化完成后调用）"""
        if not self.game_thread.isRunning():
            self.game_thread.start()
            log_info('[init_mixin.py] InitMixin._start_game_detect_thread: 游戏检测线程已启动', force=True)

    def sand_email(self):
        from smtplib import SMTP
        from email.mime.text import MIMEText
        from email.header import Header
        current_date = datetime.date.today()
        email_time = [current_date.year, current_date.month, current_date.day]
        if self.is_inner and (email_time[0] > self.email_time[0] or \
            email_time[1] > self.email_time[1] or \
            email_time[2] - self.email_time[2] >= 1):
            success = False
            encodes = ['utf-8', 'gbk', 'gb2312']
            for ec in encodes:
                try:
                    data = self.read_file(self.paths.inner_member_lst, single=True)
                    data = data.strip('\n')
                    # with open('src/inner_test_member.lst', 'r') as f:
                    #     data = f.readline().strip('\n')
                    message = MIMEText(data,'plain',ec)     
                    message['Subject'] = Header(data, ec) 
                    message['From'] = self.email_sender      
                    message['To'] = self.email_receiver[0]  
                    smtpObj = SMTP() 
                    smtpObj.connect(self.mail_host,25)
                    smtpObj.login(self.mail_user, self.mail_pass) 
                    smtpObj.sendmail(
                        self.email_sender, self.email_receiver, message.as_string()) 
                    smtpObj.quit() 
                    success = True
                # except smtplib.SMTPException as e:
                except Exception as e:
                    logging.critical(repr(e))
                    logging.debug('!!!!-----------请将此错误截图给内测群----------!!!!')
                    success = False
                if success:
                    logging.debug(f'using encoding {ec} successfully!!!')
                    break
            if success:
                email_str = f"{current_date.year}:{current_date.month}:{current_date.day}"
                with open(self.email_time_path, 'w') as f:
                    f.write(email_str)
                self.user_config.set('email_time', email_str)
                self.user_config.save_if_dirty()
        else:
            pass

    def upload_except_files(self):
        pass
        # filename = 'except.txt'
        # if not os.path.exists(filename):
        #     logging.info('no except.txt')
        #     return
        # data = self.read_file(filename)
        # # with open(filename, 'r') as f:
        # # data = f.readlines()
        # data = ''.join(data)
        # url = 'http://chenchao19.pythonanywhere.com/upload'
        # params = {'text': data}
        # r = requests.post(url=url, data=params)
        # if 'ok' in r.text:
        #     logging.info('except.txt uploaded successfully')
        #     if os.path.exists('except_old.txt'):
        #         os.remove('except_old.txt')
        #     os.rename('except.txt', 'except_old.txt')
        # else:
        #     logging.info('except.txt upload failed')
    
    def upload_sync_files(self):
        pass
        # for i in range(4):
        #     filename = f'SYNC{i}.TXT'
        #     if not os.path.exists(filename):
        #         continue
        #     with open(filename, 'rb') as f:
        #         data = f.read()
        #     url = 'http://chenchao19.pythonanywhere.com/upload_sync'
        #     params = {'text': data}
        #     r = requests.post(url=url, data=params)
        #     if 'ok' in r.text:
        #         logging.info(f'{filename} uploaded successfully')
        #         if os.path.exists(filename + '_old'):
        #             os.remove(filename + '_old')
        #         os.rename(filename, filename + '_old')
        #     else:
        #         logging.info(f'{filename} upload failed')
