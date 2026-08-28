
# -*- coding: utf-8 -*-
"""战绩摘要上传管理器

方案A：只上传关键摘要字段（约 0.3~0.5 KB/条），500MB 可用约 55 年。

功能：
  1. 从完整的 game_summary 中提取精简摘要
  2. 尝试上传到 Supabase；若失败则缓存到本地 pending_uploads.json
  3. 启动器启动时自动重试上传缓存中的数据
"""
import os
import json
import logging
import threading
from launcher_lib.core.logger import log_info, log_error, log_warning


# 缓存文件名（存放在 src 目录下）
PENDING_UPLOADS_FILENAME = 'pending_uploads.json'


def extract_summary(game_summary, player_id=None, app_version=None):
    """从完整的 game_summary 中提取精简摘要字段

    Args:
        game_summary: GameDetectThread 中收集的完整对局数据字典
        player_id: 玩家ID（从主窗口获取）
        app_version: 启动器版本号（从主窗口获取）

    Returns:
        dict: 精简摘要字典，约 0.3~0.5 KB
    """
    if game_summary is None:
        return None

    # 计算游戏时长（帧数）
    start_frame = game_summary.get('start_time', 0) or 0
    end_frame = game_summary.get('end_time', 0) or 0
    duration_frames = end_frame - start_frame

    # 计算总收入（金钱趋势的最大值）
    money_trend = game_summary.get('money_trend', [])
    total_money_earned = 0
    if money_trend:
        total_money_earned = max(m[1] for m in money_trend) if money_trend else 0

    # 计算总造兵数（各类型单位的实例总数，包括已死亡的）
    total_units_built = 0
    for category in ('infantry', 'vehicle', 'aircraft', 'building'):
        cat_data = game_summary.get(category, {})
        for unit_id, unit_data in cat_data.items():
            all_keys = unit_data.get('all_keys', {})
            total_units_built += len(all_keys)

    # 提取结算信息中的分数
    gameover_info = game_summary.get('gameover_player_info', {})
    player_score = 0
    if gameover_info:
        for key in gameover_info:
            player_score = gameover_info[key].get('score', 0)
            break  # 只取第一个玩家（即自己）

    summary = {
        'player_id': player_id or 'unknown',
        'app_version': app_version or 'unknown',
        'country': game_summary.get('country', ''),
        'ai_country': json.dumps(game_summary.get('ai_country', []), ensure_ascii=False),
        'game_mode': game_summary.get('game_mode', ''),
        'map_index': game_summary.get('map_index', ''),
        # Stable map identity captured at game setup.  ScenIndex is only an
        # engine-local ordinal and can differ between map/mode lists.
        'map_name': game_summary.get('map_name', ''),
        'map_section': game_summary.get('map_section', ''),
        'start_money': game_summary.get('start_money', ''),
        'game_speed': game_summary.get('game_speed', ''),
        'start_unitcount': game_summary.get('start_unitcount', ''),
        'enemy_country_mode': game_summary.get('enemy_country_mode', ''),
        'start_game_time': game_summary.get('start_game_time', ''),
        'end_game_time': game_summary.get('end_game_time', ''),
        'victory_label': game_summary.get('victory_label', False),
        'duration_frames': duration_frames,
        'total_money_earned': total_money_earned,
        'total_units_built': total_units_built,
        'player_score': player_score,
    }
    return summary


class BattleUploader:
    """战绩摘要上传管理器

    使用方式：
        uploader = BattleUploader(src_dir='./src')
        uploader.upload_summary(game_summary, player_id, app_version)  # 游戏结束时调用
        uploader.retry_pending()  # 启动器启动时调用
    """

    def __init__(self, src_dir='./src'):
        """
        Args:
            src_dir: 缓存文件存放目录（与 user_config.json 同级）
        """
        self._src_dir = src_dir
        self._pending_path = os.path.join(src_dir, PENDING_UPLOADS_FILENAME)
        self._lock = threading.Lock()  # 线程安全锁

    def upload_summary(self, game_summary, player_id=None, app_version=None):
        """提取摘要并尝试上传，失败则缓存到本地

        此方法应在后台线程中调用，不会阻塞 UI。

        Args:
            game_summary: 完整的对局数据字典
            player_id: 玩家ID
            app_version: 启动器版本号
        """
        log_info('[battle_upload.py] BattleUploader.upload_summary: 开始提取战绩摘要并尝试上传')
        print('提取总结')
        summary = extract_summary(game_summary, player_id, app_version)
        if summary is None:
            log_warning('[battle_upload.py] BattleUploader.upload_summary: 摘要提取失败，跳过上传')
            logging.warning("[BattleUploader] 摘要提取失败，跳过上传")
            return

        # 尝试上传
        print('上传战报')
        success = self._try_upload(summary)
        if not success:
            # 上传失败，缓存到本地
            self._save_to_pending(summary)
            log_warning('[battle_upload.py] BattleUploader.upload_summary: 上传失败，已缓存到本地等待重试')
            logging.info("[BattleUploader] 上传失败，已缓存到本地等待重试")
        else:
            log_info('[battle_upload.py] BattleUploader.upload_summary: 战绩上传成功', force=True)

    def retry_pending(self):
        """重试上传所有缓存中的战绩摘要

        此方法应在启动器启动时（后台线程中）调用。
        成功上传的记录会从缓存中移除。
        """
        log_info('[battle_upload.py] BattleUploader.retry_pending: 开始重试上传缓存战绩')
        pending = self._load_pending()
        if not pending:
            return

        logging.info(f"[BattleUploader] 发现 {len(pending)} 条待上传的战绩缓存，开始重试...")
        log_info(f'[battle_upload.py] BattleUploader.retry_pending: 发现 {len(pending)} 条待上传战绩缓存')

        remaining = []
        success_count = 0
        for summary in pending:
            if self._try_upload(summary):
                success_count += 1
            else:
                remaining.append(summary)
                # 一旦有一条失败，说明网络不通，后面的也不用试了
                remaining.extend(pending[pending.index(summary) + 1:])
                break

        # 更新缓存文件
        self._write_pending(remaining)

        if success_count > 0:
            log_info(f'[battle_upload.py] BattleUploader.retry_pending: 成功上传 {success_count} 条缓存战绩', force=True)
            logging.info(f"[BattleUploader] 成功上传 {success_count} 条缓存战绩")
        if remaining:
            logging.info(f"[BattleUploader] 仍有 {len(remaining)} 条待上传")

    def _try_upload(self, summary):
        """尝试上传一条摘要到 Supabase

        Returns:
            bool: 是否上传成功
        """
        try:
            from launcher_lib.core.supabase_client import send_battle_summary
            return send_battle_summary(summary)
        except Exception as e:
            logging.error(f"[BattleUploader] 上传异常: {e}")
            return False

    def _save_to_pending(self, summary):
        """将一条摘要追加到缓存文件"""
        with self._lock:
            pending = self._load_pending()
            pending.append(summary)
            self._write_pending(pending)

    def _load_pending(self):
        """读取缓存文件，返回摘要列表"""
        if not os.path.exists(self._pending_path):
            return []
        try:
            with open(self._pending_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, list):
                return data
            return []
        except Exception as e:
            logging.error(f"[BattleUploader] 读取缓存文件失败: {e}")
            return []

    def _write_pending(self, pending_list):
        """写入缓存文件"""
        try:
            os.makedirs(os.path.dirname(self._pending_path), exist_ok=True)
            with open(self._pending_path, 'w', encoding='utf-8') as f:
                json.dump(pending_list, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logging.error(f"[BattleUploader] 写入缓存文件失败: {e}")
