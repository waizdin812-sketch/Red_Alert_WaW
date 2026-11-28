# -*- coding: utf-8 -*-
"""统一用户配置管理器

将原来分散在多个 .lst 文件中的用户配置合并为一个 JSON 文件，
实现一次读取、一次写入，减少 IO 开销。

兼容策略：
  1. 启动时优先读取 user_config.json
  2. 如果 JSON 不存在，则从旧 .lst 文件迁移数据
  3. 迁移完成后旧 .lst 文件保留不删除（作为备份）
  4. 后续所有读写操作都通过 UserConfig 进行
"""
import os
import json
import logging
from launcher_lib.core.logger import log_info, log_error, log_warning


# 默认配置值
_DEFAULTS = {
    # ---- base.lst ----
    'sign_in_days': 0,                    # 签到天数（云端权威，本地仅作缓存）
    'have_signed': '',                     # 签到日期 "year month day 0/1"（本地记录今日是否已签到）

    # ---- kbn.lst ----
    'kbn_type': 'heros',                   # 看板娘类型
    'kbn_animation': 'idle_breath',         # 看板娘动画key
    'kbn_catalog_version': 1113,
    'kbn_hero': 'tany',                    # 看板娘英雄名
    'kbn_show': 1,                         # 看板娘显示状态 0/1
    'tips_show': 1,                        # 小贴士显示状态 0/1
    'kbn_windowset': 0,                    # 看板娘窗口模式 0=桌面 1=窗口内
    'glm_api_key': 'a254c00adb9d4ca39fb16799dcfe1d93.AjOWIJH4qWZ4fqhN',                     # 智谱 GLM-4-Flash API Key
    'kbn_system_prompt': '',                       # 看板娘系统提示词（空时使用内置默认值，可由 info.json 远程下发）

    # ---- ui.lst ----
    'ui_state': 0,                         # UI主题状态

    # ---- music.lst ----
    'music_state': 1,                      # 音乐播放状态 0/1

    # ---- single-player random settings ----
    'singleplayer_random_map_mode': 'all',
    'singleplayer_random_country_mode': 'all',
    'singleplayer_random_country_pool': [],
    # ---- last multiplayer room rules (never includes player/AI slots) ----
    'multiplayer_last_room_settings': {},
    'multiplayer_last_identity': {'country': '随机', 'color': '随机'},

    # ---- screen.lst ----
    'resolution_user_selected': False,     # Explicit game resolution preference
    'screen_set': False,                   # 是否已设置过全屏/窗口化（原来是文件存在性判断）

    # ---- dpi.lst ----
    'dpi_hint': 1024,                      # DPI缩放提示标记

    # ---- force_window.lst ----
    'force_windowed': 0,                   # 强制窗口化 0/1
    'auto_clean_non_waw_files': 1,         # 自动清理非WAW文件 0/1
    'score_breakdown_overlay': 0,           # 实时计分覆盖层 0/1

    # ---- window_theme ----
'window_theme': 0,                     # 窗口风格主题 0=系统默认(原生窗口栏) 1=经典红警 2=暗夜科技 3=冰蓝极简 4=暖金复古

    # ---- multicpu.lst ----
    'multicpu': 1,                         # 多核/轮核设置 0/1

    # ---- page.lst ----
    'page_path': '',                       # 首页自定义路径

    # ---- seed.lst ----
    'seed': '',                            # 随机种子

    # ---- tap.lst ----
    'tap_tishi': 1024,                     # 提示信息

    # ---- last_time.lst ----
    'email_time': '',                      # 邮件发送时间 "year:month:day"

    # ---- test_version_history.lst ----
    'test_version_history': '',            # 测试版本号

    # ---- release_version_history.lst ----
    'release_version_history': '',         # 正式版本号

    # ---- frameless_window.lst ----
        'enable_frameless_window': 0,          # 无边框窗口和自定义标题栏 0=禁用 1=启用

    # ---- logging_level ----
    'logging_level': 'simple',             # 日志详细程度 'simple'=简略 'detailed'=详细

    # ---- 看板娘解锁状态 ----
    'kbn_unlocked': {},                    # 已解锁的看板娘动画 {"kbn_type|hero_name|animation_key": true}
    'max_battle_score': 0,                 # 历史最高单局评分（云端权威，本地仅作缓存）
    'total_battle_wins': 0,                # 累计胜场数（云端权威，本地仅作缓存）
    'total_battle_games': 0,               # 累计对局数（云端权威，本地仅作缓存）

    # ---- 用户码（云端进度同步身份标识）----
    'user_code': '',                       # 用户码，格式 QQ号_XXXXX，内测用户直接用内测码
    'known_user_codes': [],                # 本机曾注册/登录过的用户码列表，最多1个
    'display_name': '',                    # 当前登录用户的昵称（云端权威，本地缓存）

    # ---- 多用户本地缓存（按用户码隔离）----
    # 格式：{ user_code: { 'display_name': str, 'avatar_jpeg': str,
    #                      'sign_in_days': int, 'max_battle_score': int,
    #                      'total_battle_wins': int, 'total_battle_games': int } }
    'user_profiles_cache': {},

    # ---- gamemd.exe 补丁选择 ----
    'patch_list': ['jump', 'fix_rng', 'ini_auto_loading'], # , 'animation_damage_record', 'fix_invisible', 'ai_trigger_modify', 'infantry_mobile_deploy', 'sensor_separation', 'ai_ignore_neutral', 'ai_superweapon_targeting', 'animation_infantry_owner', 'equivalent_prerequisites', 'country_hunter_seeker', 'infantry_Shield', 'tesla_transport', 'build_limit_bonus', 'stale_ai_candidate_guard', 'psychic_sensor_line_guard'],    # 启动前按名称选择要写入 gamemd.exe 的补丁
    'stretch_background_max_size': 1000000,  # StretchBackgroundLabel 最大尺寸上限

    # ---- WIKI 同步（编辑者侧 Gitee 令牌，用户名写死在 config）----
    'wiki_gitee_token': '',               # 编辑者 Gitee 私人令牌（作为 push 密码，普通用户留空）
}


class UserConfig:
    """统一用户配置管理器
    
    使用方式：
        config = UserConfig(paths)
        config.load()                    # 启动时一次性加载
        val = config.get('ui_state')     # 读取
        config.set('ui_state', 3)        # 修改（自动标记脏位）
        config.save()                    # 保存到磁盘
        config.save_if_dirty()           # 仅在有修改时保存
    """

    def __init__(self, paths):
        """
        参数:
            paths: PathConfig 实例，用于获取文件路径
        """
        self._paths = paths
        self._data = dict(_DEFAULTS)  # 当前配置数据（深拷贝默认值）
        self._dirty = False           # 是否有未保存的修改
        self._json_path = os.path.join(paths.src_dir, 'user_config.json')

    @property
    def json_path(self):
        return self._json_path

    def get(self, key, default=None):
        """获取配置值"""
        if default is not None:
            return self._data.get(key, default)
        return self._data.get(key, _DEFAULTS.get(key))

    def set(self, key, value):
        """设置配置值（自动标记脏位）"""
        if self._data.get(key) != value:
            self._data[key] = value
            self._dirty = True

    def __getitem__(self, key):
        return self.get(key)

    def __setitem__(self, key, value):
        self.set(key, value)

    def load(self):
        """加载配置（优先 JSON，否则从旧 LST 迁移）
        
        返回:
            bool: True 表示从 JSON 加载成功，False 表示从 LST 迁移
        """
        log_info('[user_config.py] UserConfig.load: 开始加载用户配置')
        if os.path.exists(self._json_path):
            result = self._load_from_json()
            self._migrate_default_patches()
            if self._data.get('kbn_catalog_version') != 1113:
                self.set_kbn_selected('heros', 'idle_breath', 'tany')
                self.set('kbn_unlocked', {})
                self.set('kbn_catalog_version', 1113)
                self.save_if_dirty()
            self.save_if_dirty()
            return result
        else:
            self._migrate_from_lst()
            self._migrate_default_patches()
            self.save()  # 迁移后立即保存 JSON
            return False

    def _migrate_default_patches(self):
        """Add newly default patches once; preserve later explicit opt-outs."""
        revision = self._data.get('default_patch_revision', 0)
        names = self._data.get('patch_list')
        names = list(names) if isinstance(names, (list, tuple)) else list(_DEFAULTS['patch_list'])
        migrated_names = ['stale_ai_candidate_guard' if name == 'ai_sell_ie_guard' else name for name in names]
        if migrated_names != names:
            self.set('patch_list', migrated_names)
        names = migrated_names
        if revision >= 13:
            return
        additions = (('fix_invisible', 'ai_trigger_modify') if revision < 1 else ()) + (('infantry_mobile_deploy',) if revision < 2 else ()) + (('sensor_separation', 'ai_ignore_neutral') if revision < 3 else ()) + (('ai_superweapon_targeting',) if revision < 4 else ()) + (('animation_infantry_owner',) if revision < 6 else ()) + (('equivalent_prerequisites',) if revision < 6 else ()) + (('country_hunter_seeker',) if revision < 7 else ()) + (('infantry_Shield',) if revision < 8 else ()) + (('tesla_transport',) if revision < 9 else ()) + (('build_limit_bonus',) if revision < 10 else ()) + (('stale_ai_candidate_guard',) if revision < 12 else ()) + (('psychic_sensor_line_guard',) if revision < 13 else ())
        for name in additions:
            if name not in names:
                names.append(name)
        self.set('patch_list', names)
        self.set('default_patch_revision', 13)

    def save(self):
        """保存配置到 JSON 文件"""
        try:
            os.makedirs(os.path.dirname(self._json_path), exist_ok=True)
            with open(self._json_path, 'w', encoding='utf-8') as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2)
            self._dirty = False
            log_info('[user_config.py] UserConfig.save: 用户配置已保存到 user_config.json')
            logging.info('用户配置已保存到 user_config.json')
        except Exception as e:
            log_error(f'[user_config.py] UserConfig.save: 保存用户配置失败 - {e}')
            logging.error(f'保存用户配置失败: {e}')

    def save_if_dirty(self):
        """仅在有修改时保存"""
        if self._dirty:
            self.save()

    def _load_from_json(self):
        """从 JSON 文件加载配置"""
        try:
            with open(self._json_path, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
            loaded.setdefault('kbn_catalog_version', 0)
            # 合并：已有的默认值 + 文件中的值（文件优先）
            for key in _DEFAULTS:
                if key in loaded:
                    self._data[key] = loaded[key]
            # 保留文件中可能存在的额外键（向前兼容）
            for key in loaded:
                if key not in self._data:
                    self._data[key] = loaded[key]
            self._dirty = False
            log_info('[user_config.py] UserConfig._load_from_json: 已从 user_config.json 加载用户配置')
            logging.info('已从 user_config.json 加载用户配置')
            return True
        except Exception as e:
            log_error(f'[user_config.py] UserConfig._load_from_json: 读取 user_config.json 失败 - {e}')
            logging.error(f'读取 user_config.json 失败: {e}，将从 LST 迁移')
            self._migrate_from_lst()
            self.save()
            return False

    def _migrate_from_lst(self):
        """从旧的 .lst 文件迁移数据到内存"""
        log_info('[user_config.py] UserConfig._migrate_from_lst: 开始从旧 .lst 文件迁移用户配置', force=True)
        logging.info('开始从旧 .lst 文件迁移用户配置...')
        p = self._paths

        # ---- base.lst ----
        self._migrate_base_lst(p.base_lst)

        # ---- kbn.lst ----
        # Old character selections and unlock records are no longer imported.

        # ---- ui.lst ----
        self._migrate_single_value(p.ui_lst, 'ui_state', int, 0)

        # ---- music.lst ----
        self._migrate_single_value(p.music_lst, 'music_state', int, 1)

        # ---- screen.lst ----
        if os.path.exists(p.screen_lst):
            self._data['screen_set'] = True
        else:
            self._data['screen_set'] = False

        # ---- dpi.lst ----
        self._migrate_single_value(p.dpi_lst, 'dpi_hint', int, 1024)

        # ---- force_window.lst ----
        self._migrate_single_value(p.force_window_lst, 'force_windowed', int, 0)

        # ---- multicpu.lst ----
        self._migrate_single_value(p.multicpu_lst, 'multicpu', int, 1)

        # ---- page.lst ----
        self._migrate_single_value(p.page_lst, 'page_path', str, '')

        # ---- seed.lst ----
        self._migrate_single_value(p.seed_lst, 'seed', str, '')

        # ---- tap.lst ----
        self._migrate_single_value(p.tap_lst, 'tap_tishi', int, 1024)

        # ---- last_time.lst ----
        self._migrate_single_value(p.email_time_lst, 'email_time', str, '')

        # ---- version history ----
        self._migrate_single_value(p.test_version_history_lst, 'test_version_history', str, '')
        self._migrate_single_value(p.release_version_history_lst, 'release_version_history', str, '')

        self._dirty = True
        log_info('[user_config.py] UserConfig._migrate_from_lst: 旧 .lst 文件迁移完成', force=True)
        logging.info('旧 .lst 文件迁移完成')

    def _migrate_base_lst(self, path):
        """迁移 base.lst（签到天数 + 签到日期）"""
        if not os.path.exists(path):
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            lines = [l.strip('\n') for l in lines]
            if len(lines) >= 1 and lines[0]:
                self._data['sign_in_days'] = int(lines[0])
            if len(lines) >= 2 and lines[1]:
                self._data['have_signed'] = lines[1]
        except Exception as e:
            logging.error(f'迁移 base.lst 失败: {e}')

    def _migrate_single_value(self, path, key, type_fn, default):
        """迁移单值 .lst 文件"""
        if not os.path.exists(path):
            self._data[key] = default
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                raw = f.readline().strip('\n').strip()
            if raw:
                if type_fn == int:
                    self._data[key] = int(raw)
                elif type_fn == str:
                    self._data[key] = raw
                else:
                    self._data[key] = type_fn(raw)
            else:
                self._data[key] = default
        except Exception as e:
            logging.error(f'迁移 {path} 失败: {e}')
            self._data[key] = default

    # ============================================================
    # 便捷方法：兼容旧代码中对特定配置的读写
    # ============================================================

    def get_kbn_selected(self):
        """获取看板娘选择信息 [type, animation, hero]"""
        return [
            self._data['kbn_type'],
            self._data['kbn_animation'],
            self._data['kbn_hero'],
        ]

    def set_kbn_selected(self, kbn_type, animation, hero):
        """设置看板娘选择信息"""
        self.set('kbn_type', kbn_type)
        self.set('kbn_animation', animation)
        self.set('kbn_hero', hero)

    def get_base_info(self):
        """获取基础信息（兼容旧 base_info 格式）
        
        返回:
            list 或 None: [sign_in_days_str, have_signed_str] 或 None
        """
        days = self._data.get('sign_in_days', 0)
        signed = self._data.get('have_signed', '')
        if days == 0 and not signed:
            return None
        return [str(days), signed]

    def mark_screen_set(self):
        """标记已设置过全屏/窗口化"""
        self.set('screen_set', True)

    # ============================================================
    # 看板娘解锁状态管理
    # ============================================================

    def is_kbn_unlocked(self, kbn_type, hero_name, animation_key):
        """检查指定看板娘动画是否已解锁

        参数:
            kbn_type: 看板娘类型（如 'heros'）
            hero_name: 英雄名
            animation_key: 动画key

        返回:
            bool: 是否已解锁
        """
        key = f"{kbn_type}|{hero_name}|{animation_key}"
        unlocked = self._data.get('kbn_unlocked', {})
        return unlocked.get(key, False)

    def set_kbn_unlocked(self, kbn_type, hero_name, animation_key):
        """标记指定看板娘动画为已解锁"""
        unlocked = dict(self._data.get('kbn_unlocked', {}))
        key = f"{kbn_type}|{hero_name}|{animation_key}"
        if not unlocked.get(key, False):
            unlocked[key] = True
            self.set('kbn_unlocked', unlocked)

    # ============================================================
    # 多用户本地缓存（按用户码隔离）
    # ============================================================

    def get_user_profile_cache(self, user_code: str) -> dict:
        """获取指定用户码的本地缓存 profile，不存在则返回 None"""
        cache = self._data.get('user_profiles_cache', {})
        return cache.get(user_code, None)

    def set_user_profile_cache(self, user_code: str, profile: dict):
        """覆盖写入指定用户码的本地缓存 profile"""
        cache = dict(self._data.get('user_profiles_cache', {}))
        cache[user_code] = dict(profile)
        self.set('user_profiles_cache', cache)

    def update_user_profile_cache(self, user_code: str, **kwargs):
        """部分更新指定用户码的本地缓存 profile（只更新传入的字段）

        写入任何字段时自动标记 pending_upload=True，
        表示该用户码有数据尚未同步到云端。
        """
        cache = dict(self._data.get('user_profiles_cache', {}))
        existing = dict(cache.get(user_code, {}))
        existing.update(kwargs)
        # 自动标记待上传（昵称/头像字段不需要补传，只有进度类字段才标记）
        _progress_keys = {'sign_in_days', 'max_battle_score', 'total_battle_wins', 'total_battle_games'}
        if _progress_keys & set(kwargs.keys()):
            existing['pending_upload'] = True
        cache[user_code] = existing
        self.set('user_profiles_cache', cache)

    def clear_pending_upload(self, user_code: str):
        """清除指定用户码的 pending_upload 标记（上传成功后调用）"""
        cache = dict(self._data.get('user_profiles_cache', {}))
        if user_code in cache:
            existing = dict(cache[user_code])
            existing.pop('pending_upload', None)
            cache[user_code] = existing
            self.set('user_profiles_cache', cache)

    def get_all_pending_upload(self) -> list:
        """返回所有有 pending_upload=True 的用户码列表"""
        cache = self._data.get('user_profiles_cache', {})
        return [uc for uc, profile in cache.items() if profile.get('pending_upload', False)]

    def clear_user_code_data(self, user_code: str):
        """清除本地所有与指定用户码相关的数据（注销时调用）

        清除范围：
          - user_code（当前登录用户码）
          - known_user_codes 中的该用户码
          - display_name、avatar_jpeg（当前登录用户的昵称/头像）
          - sign_in_days、have_signed（签到相关）
          - max_battle_score、total_battle_wins、total_battle_games（战绩统计）
          - user_profiles_cache 中该用户码的缓存
          - have_signed_{user_code} 独立签到记录
        """
        # 清除当前登录用户码
        if self._data.get('user_code', '') == user_code:
            self.set('user_code', '')
            self.set('display_name', '')
            self.set('avatar_jpeg', '')
            self.set('sign_in_days', 0)
            self.set('have_signed', '')
            self.set('max_battle_score', 0)
            self.set('total_battle_wins', 0)
            self.set('total_battle_games', 0)
        # 清除独立签到记录
        _hs_key = f'have_signed_{user_code}'
        if _hs_key in self._data:
            self._data.pop(_hs_key)
            self._dirty = True
        # 从 known_user_codes 中移除
        _known = list(self._data.get('known_user_codes', []) or [])
        if user_code in _known:
            _known.remove(user_code)
            self.set('known_user_codes', _known)
        # 从 user_profiles_cache 中移除
        cache = dict(self._data.get('user_profiles_cache', {}))
        if user_code in cache:
            cache.pop(user_code)
            self.set('user_profiles_cache', cache)
        self.save_if_dirty()
        log_info(f'[user_config.py] clear_user_code_data: 已清除用户码 {user_code} 的所有本地数据')

    def cleanup_kbn_unlocked(self, kbn_json):
        """清理 kbn_unlocked 中不再存在于 kbn_json 的废弃条目

        参数:
            kbn_json: 当前有效的看板娘 JSON 数据（格式：{kbn_type: {hero_name: {animation_key: ...}}}）

        返回:
            int: 清理掉的废弃条目数量
        """
        if not kbn_json:
            return 0
        unlocked = self._data.get('kbn_unlocked', {})
        if not unlocked:
            return 0

        # 构建所有有效 key 的集合
        valid_keys = set()
        for kbn_type, heroes in kbn_json.items():
            for hero_name, animations in heroes.items():
                for animation_key in animations:
                    valid_keys.add(f"{kbn_type}|{hero_name}|{animation_key}")

        # 找出废弃的 key
        stale_keys = [k for k in unlocked if k not in valid_keys]
        if not stale_keys:
            return 0

        # 清理废弃条目
        new_unlocked = {k: v for k, v in unlocked.items() if k in valid_keys}
        self.set('kbn_unlocked', new_unlocked)
        self.save_if_dirty()
        log_info(f'[user_config.py] cleanup_kbn_unlocked: 已清理 {len(stale_keys)} 条废弃解锁记录: {stale_keys}')
        return len(stale_keys)

    def get_battle_stats(self):
        """获取战绩统计数据

        返回:
            dict: {'max_score': int, 'total_wins': int, 'total_games': int}
        """
        return {
            'max_score': self._data.get('max_battle_score', 0),
            'total_wins': self._data.get('total_battle_wins', 0),
            'total_games': self._data.get('total_battle_games', 0),
        }

    def update_battle_stats(self, max_score=None, total_wins=None, total_games=None):
        """更新战绩统计数据（直接覆盖，云端为权威数据源）

        同时同步到 user_profiles_cache，确保 get_battle_stats() 和
        retry_pending_uploads() 两条上传路径使用同一数据源。
        标记 pending_upload=True，保证断开网络时数据能被补传。
        """
        if max_score is not None:
            self.set('max_battle_score', max_score)
        if total_wins is not None:
            self.set('total_battle_wins', total_wins)
        if total_games is not None:
            self.set('total_battle_games', total_games)
        # 同步更新 user_profiles_cache（补传路径使用此缓存）
        _uc = self._data.get('user_code', '')
        if _uc:
            _updates = {}
            if max_score is not None:
                _updates['max_battle_score'] = max_score
            if total_wins is not None:
                _updates['total_battle_wins'] = total_wins
            if total_games is not None:
                _updates['total_battle_games'] = total_games
            if _updates:
                self.update_user_profile_cache(_uc, **_updates)
