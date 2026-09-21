# -*- coding: utf-8 -*-
"""Supabase REST API 客户端

仅使用 urllib 标准库，无需安装额外依赖。
用于向 Supabase 数据库上报启动器事件、战绩数据等。
"""
import json
import logging

# ============================================================
# Supabase 项目配置
# ============================================================
SUPABASE_URL = "https://gbstntcxtzmbpehpypio.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imdic3RudGN4dHptYnBlaHB5cGlvIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzU1NTgxMzEsImV4cCI6MjA5MTEzNDEzMX0.X5hUgFFI8gCFCmDvG1HNHrQ-msCM8AzR8uBuD5h9Eoo"

# API 请求超时时间（秒），避免网络不好时卡住线程
REQUEST_TIMEOUT = 10

# 重试配置：最多重试次数，指数退避（1s → 2s → 4s）
_REQUEST_MAX_RETRIES = 2
_REQUEST_RETRY_BACKOFF = 1.0

def _make_request(method, endpoint, data=None, params=None):
    """发送 HTTP 请求到 Supabase REST API（PostgREST），支持自动重试

    Args:
        method: HTTP 方法 ('GET', 'POST' 等)
        endpoint: API 端点路径 (如 '/rest/v1/battle_records_slim')
        data: POST 请求的 JSON 数据 (dict)
        params: GET 请求的查询参数 (str, 已编码的查询字符串)

    Returns:
        dict/list: 解析后的 JSON 响应，失败返回 None
    """
    import urllib.request, urllib.error, time as _time
    url = f"{SUPABASE_URL}{endpoint}"
    if params:
        url = f"{url}?{params}"

    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
    }

    body = None
    if data is not None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        headers["Prefer"] = "return=representation"

    last_error = None
    for attempt in range(_REQUEST_MAX_RETRIES + 1):
        if attempt > 0:
            wait = _REQUEST_RETRY_BACKOFF * (2 ** (attempt - 1))
            _time.sleep(wait)
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
                resp_data = resp.read().decode("utf-8")
                if resp_data:
                    return json.loads(resp_data)
                return None
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            # 4xx 客户端错误不重试（如 409 冲突、422 校验失败）
            if 400 <= e.code < 500:
                logging.error(f"Supabase HTTP 客户端错误 {e.code}: {error_body}")
                return None
            last_error = f"HTTP {e.code}: {error_body}"
        except urllib.error.URLError as e:
            last_error = f"网络错误: {e.reason}"
        except Exception as e:
            last_error = f"异常: {repr(e)}"

    logging.error(f"Supabase 请求失败（{_REQUEST_MAX_RETRIES + 1}次尝试）: {last_error}")
    return None
    


# ============================================================
# 留言板接口
# ============================================================

def send_bulletin_message(player_id, content):
    """发送一条留言板消息

    Args:
        player_id: 发送者玩家ID
        content: 留言内容

    Returns:
        dict: 插入的记录（含 id、created_at），失败返回 None
    """
    data = {
        "player_id": player_id,
        "content": content,
        "approved": False,
    }
    result = _make_request("POST", "/rest/v1/bulletin_messages", data=data)
    if result:
        logging.info(f"留言板消息发送成功")
        return result[0] if isinstance(result, list) else result
    logging.warning("留言板消息发送失败")
    return None


def query_bulletin_messages(limit=200, include_unapproved=False):
    """查询留言板消息（按时间倒序）

    Args:
        limit: 最多返回条数，默认200

    Returns:
        list: 消息列表，每条包含 id/player_id/content/created_at
    """
    status_filter = '' if include_unapproved else '&approved=eq.true'
    params = f"select=*&order=created_at.desc&limit={limit}{status_filter}"
    result = _make_request("GET", "/rest/v1/bulletin_messages", params=params)
    return result if result else []


def approve_bulletin_message(msg_id):
    """标记留言为已审核。仅内测客户端展示此操作入口。"""
    result = _make_request(
        "PATCH", "/rest/v1/bulletin_messages",
        data={"approved": True},
        params=f"id=eq.{int(msg_id)}",
    )
    return bool(result)


def delete_bulletin_message(msg_id):
    """删除一条留言板消息

    Args:
        msg_id: 消息的 id（整数）

    Returns:
        bool: 是否删除成功
    """
    import urllib.request, urllib.error
    # 使用独立请求，DELETE 成功时 HTTP 204 无响应体
    url = f"{SUPABASE_URL}/rest/v1/bulletin_messages?id=eq.{msg_id}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
    }
    req = urllib.request.Request(url, headers=headers, method="DELETE")
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            return resp.status in (200, 204)
    except urllib.error.HTTPError as e:
        logging.error(f"删除留言失败 HTTP {e.code}: {e.read().decode('utf-8', errors='replace')}")
        return False
    except Exception as e:
        logging.error(f"删除留言异常: {repr(e)}")
        return False


# ============================================================
# 用户码 & 进度云备份接口
# ============================================================

def register_user_code(user_code: str, qq_number: str, display_name: str = '') -> bool:
    """注册一个新的用户码（首次创建时调用）

    Args:
        user_code: 用户码，格式 QQ号_XXXXX（五位随机数字）
        qq_number: 玩家的 QQ 号
        display_name: 玩家昵称（可选）

    Returns:
        bool: 注册成功返回 True，用户码已存在或失败返回 False
    """
    # 先检查是否已存在
    existing = _make_request(
        "GET", "/rest/v1/user_profiles",
        params=f"user_code=eq.{user_code}&select=user_code"
    )
    if existing:
        logging.warning(f"用户码 {user_code} 已存在，无需重复注册")
        return False

    data = {
        "user_code": user_code,
        "qq_number": qq_number,
    }
    if display_name:
        data["display_name"] = display_name
    result = _make_request("POST", "/rest/v1/user_profiles", data=data)
    if result is not None:
        logging.info(f"用户码 {user_code} 注册成功")
        return True
    logging.warning(f"用户码 {user_code} 注册失败")
    return False


def check_user_code_exists(user_code: str) -> bool:
    """检查用户码是否存在于服务器

    Args:
        user_code: 用户码

    Returns:
        bool: 存在返回 True，不存在或网络失败返回 False
    """
    result = _make_request(
        "GET", "/rest/v1/user_profiles",
        params=f"user_code=eq.{user_code}&select=user_code"
    )
    return bool(result)


def upload_user_progress(user_code: str, sign_in_days: int,
                         total_games: int, total_wins: int,
                         max_score: int,
                         last_sign_date: str = None) -> bool:
    """上传/更新用户进度（签到天数 + 战绩统计）

    使用 upsert（有则更新，无则插入）。

    Args:
        user_code: 用户码
        sign_in_days: 累计签到天数
        total_games: 累计对局数
        total_wins: 累计胜场数
        max_score: 历史最高单局评分
        last_sign_date: 最后签到日期，格式 'YYYY-MM-DD'（可选）

    Returns:
        bool: 是否成功
    """
    import urllib.request, urllib.error
    data = {
        "user_code": user_code,
        "sign_in_days": sign_in_days,
        "total_games": total_games,
        "total_wins": total_wins,
        "max_score": max_score,
    }
    if last_sign_date is not None:
        data["last_sign_date"] = last_sign_date
    url = f"{SUPABASE_URL}/rest/v1/user_progress"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            logging.info(f"用户进度上传成功: {user_code}")
            return True
    except urllib.error.HTTPError as e:
        logging.error(f"用户进度上传失败 HTTP {e.code}: {e.read().decode('utf-8', errors='replace')}")
        return False
    except Exception as e:
        logging.error(f"用户进度上传异常: {repr(e)}")
        return False


def download_user_progress(user_code: str) -> dict:
    """从服务器拉取用户进度

    Args:
        user_code: 用户码

    Returns:
        dict: 包含 sign_in_days/total_games/total_wins/max_score/last_sign_date，
              找不到或失败返回 None
    """
    result = _make_request(
        "GET", "/rest/v1/user_progress",
        params=f"user_code=eq.{user_code}&select=sign_in_days,total_games,total_wins,max_score,last_sign_date"
    )
    if result and len(result) > 0:
        return result[0]
    return None


def query_today_signed(user_code: str) -> bool:
    """仅查询云端该用户今日是否已签到，不做任何写入。

    Returns:
        True  - 今日已签到
        False - 今日未签到
        None  - 网络失败，无法判断
    """
    import datetime
    today_str = datetime.date.today().isoformat()
    try:
        progress = download_user_progress(user_code)
        if progress is None:
            return None
        cloud_last_sign = progress.get('last_sign_date') or ''
        return cloud_last_sign == today_str
    except Exception as e:
        logging.error(f"[supabase_client] query_today_signed: 异常 {repr(e)}")
        return None


def check_and_sign_in_cloud(user_code: str) -> str:
    """云端签到去重：检查今日是否已签到，未签到则更新 last_sign_date + sign_in_days 并返回结果。

    Args:
        user_code: 用户码

    Returns:
        str: 'already_signed' - 今日云端已签到（重复签到）
             'signed'         - 签到成功，云端已更新
             'network_error'  - 网络失败，无法判断（本地逻辑兜底）
    """
    import datetime, urllib.request, urllib.error
    today_str = datetime.date.today().isoformat()  # 'YYYY-MM-DD'
    try:
        progress = download_user_progress(user_code)
        if progress is None:
            # 云端无记录（网络失败或未注册），无法判断，返回网络错误
            logging.warning(f"[supabase_client] check_and_sign_in_cloud: 拉取进度失败 {user_code}")
            return 'network_error'
        cloud_last_sign = progress.get('last_sign_date') or ''
        if cloud_last_sign == today_str:
            logging.info(f"[supabase_client] check_and_sign_in_cloud: 今日已签到 {user_code}")
            return 'already_signed'
        # 同时更新 last_sign_date 和 sign_in_days（cloud值+1），一次 PATCH 完成
        cloud_days = progress.get('sign_in_days', 0) or 0
        new_days = cloud_days + 1
        url = f"{SUPABASE_URL}/rest/v1/user_progress?user_code=eq.{user_code}"
        headers = {
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
            "Content-Type": "application/json",
            "Prefer": "return=minimal",
        }
        body = json.dumps({"last_sign_date": today_str, "sign_in_days": new_days}, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="PATCH")
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            logging.info(f"[supabase_client] check_and_sign_in_cloud: 签到成功 {user_code} date={today_str} sign_in_days={new_days}")
            return f'signed:{new_days}'
    except urllib.error.HTTPError as e:
        logging.error(f"[supabase_client] check_and_sign_in_cloud: HTTP错误 {e.code}")
        return 'network_error'
    except Exception as e:
        logging.error(f"[supabase_client] check_and_sign_in_cloud: 异常 {repr(e)}")
        return 'network_error'


def get_or_init_user_progress(user_code: str) -> dict:
    """检查用户进度是否存在，存在则拉取，不存在则写入默认值（全0）并返回。

    首次打开个人中心时调用，保证云端有该用户的进度记录。

    Args:
        user_code: 用户码

    Returns:
        dict: 包含 sign_in_days/total_games/total_wins/max_score，
              网络失败返回 None
    """
    # 先尝试拉取
    existing = download_user_progress(user_code)
    if existing is not None:
        logging.info(f"[supabase_client] 用户 {user_code} 进度已存在，直接返回")
        return existing

    # 不存在则初始化写入默认0
    logging.info(f"[supabase_client] 用户 {user_code} 进度不存在，初始化写入默认值")
    ok = upload_user_progress(
        user_code=user_code,
        sign_in_days=0,
        total_games=0,
        total_wins=0,
        max_score=0,
    )
    if ok:
        return {"sign_in_days": 0, "total_games": 0, "total_wins": 0, "max_score": 0}
    return None


def upload_battle_record_slim(user_code: str, record: dict) -> bool:
    """上传一条简略战绩记录

    简略格式（约 500 字节/条）：
        t   - 开始时间 (start_game_time)
        c   - 玩家国家 (country)
        m   - 地图索引 (map_index)
        v   - 胜负 (victory_label, bool)
        s   - 评分 (score, int)
        d   - 时长秒数 (duration_seconds, int)
        tl  - 总损失单位数 (total_loss, int)
        tk  - 总击杀单位数 (total_kill, int)
        st  - 游戏开始帧数 (start_time, int)
        gm  - 游戏模式/地图难度 (game_mode: "3"=简单/"4"=中等/"5"=困难/"23"=比赛模式)
        ecm - AI难度 (enemy_country_mode: "6"=初出茅庐/"5"=久经沙场/"4"=冷酷凶残)
        il  - 是否联机 (is_lan, bool)

    Args:
        user_code: 用户码
        record: 简略战绩字典（已按上述格式整理好）

    Returns:
        bool: 是否成功
    """
    data = {
        "user_code": user_code,
        "record": json.dumps(record, ensure_ascii=False),
    }
    result = _make_request("POST", "/rest/v1/battle_records_slim", data=data)
    if result is not None:
        logging.info(f"简略战绩上传成功: {user_code}")
        return True
    logging.warning(f"简略战绩上传失败: {user_code}")
    return False


def download_battle_records_slim(user_code: str, limit: int = 500) -> list:
    """从服务器拉取指定用户的简略战绩列表

    Args:
        user_code: 用户码
        limit: 最多拉取条数，默认 500

    Returns:
        list: 简略战绩字典列表（每条含 t/c/m/v/s/d/tl/tk），失败返回空列表
    """
    result = _make_request(
        "GET", "/rest/v1/battle_records_slim",
        params=f"user_code=eq.{user_code}&select=record,created_at&order=created_at.asc&limit={limit}"
    )
    if not result:
        return []
    records = []
    for row in result:
        try:
            rec = json.loads(row["record"])
            records.append(rec)
        except Exception:
            pass
    return records

# 简略战绩上传失败时的本地缓存文件
PENDING_SLIM_FILENAME = 'pending_slim_records.json'

def upload_battle_record_slim_safe(user_code: str, record: dict) -> bool:
    """安全上传一条简略战绩：失败时缓存到本地 pending_slim_records.json

    比 upload_battle_record_slim 多一层保护：网络故障时不会丢失战绩，
    下次启动器启动时由 retry_pending_slim_records 补传到云端。

    Args:
        user_code: 用户码
        record: 简略战绩字典

    Returns:
        bool: 上传成功返回 True，失败（已缓存）返回 False
    """
    ok = upload_battle_record_slim(user_code, record)
    if ok:
        return True
    # 上传失败，缓存到本地
    try:
        import threading, os as _os
        _lock = getattr(upload_battle_record_slim_safe, '_lock', None)
        if _lock is None:
            _lock = threading.Lock()
            upload_battle_record_slim_safe._lock = _lock
        with _lock:
            pending_path = PENDING_SLIM_FILENAME
            pending = []
            if _os.path.exists(pending_path):
                try:
                    with open(pending_path, 'r', encoding='utf-8') as f:
                        pending = json.load(f)
                except Exception:
                    pending = []
            pending.append({'user_code': user_code, 'record': record})
            with open(pending_path, 'w', encoding='utf-8') as f:
                json.dump(pending, f, ensure_ascii=False)
            logging.info(f"[supabase_client] 简略战绩已缓存到本地（共{len(pending)}条待补传）")
        return False
    except Exception as e:
        logging.error(f"[supabase_client] 简略战绩缓存失败: {e}")
        return False

def retry_pending_slim_records() -> int:
    """重试上传所有本地缓存的简略战绩（启动时调用）

    Returns:
        int: 成功上传的条数
    """
    import os as _os
    pending_path = PENDING_SLIM_FILENAME
    if not _os.path.exists(pending_path):
        return 0
    try:
        with open(pending_path, 'r', encoding='utf-8') as f:
            pending = json.load(f)
    except Exception:
        return 0
    if not pending:
        return 0

    remaining = []
    success_count = 0
    for item in pending:
        if upload_battle_record_slim(item['user_code'], item['record']):
            success_count += 1
        else:
            remaining.append(item)
            # 一条失败说明网络不通，后面的也不试了
            idx = pending.index(item)
            remaining.extend(pending[idx + 1:])
            break

    try:
        with open(pending_path, 'w', encoding='utf-8') as f:
            json.dump(remaining, f, ensure_ascii=False)
    except Exception:
        pass

    if success_count > 0:
        logging.info(f"[supabase_client] 补传简略战绩成功 {success_count} 条，剩余 {len(remaining)} 条")
    return success_count


def download_all_battle_records_slim(limit: int = 2000) -> list:
    """从服务器拉取所有用户的简略战绩列表（用于 WAW 总体数据统计）

    Args:
        limit: 最多拉取条数，默认 2000

    Returns:
        list: 简略战绩字典列表（每条含 t/c/m/v/s/d/tl/tk），失败返回空列表
    """
    result = _make_request(
        "GET", "/rest/v1/battle_records_slim",
        params=f"select=record,created_at&order=created_at.desc&limit={limit}"
    )
    if not result:
        return []
    records = []
    for row in result:
        try:
            rec = json.loads(row["record"])
            records.append(rec)
        except Exception:
            pass
    return records


# ============================================================
# 用户头像接口
# ============================================================

def upload_user_avatar(user_code: str, avatar_b64: str) -> bool:
    """上传/更新用户头像（32×32 JPEG Base64）到 user_profiles 表

    使用 POST upsert（merge-duplicates），有则更新 avatar，无则插入。
    user_code 格式为 QQ号_XXXXX，从中提取 qq_number 一并传入，
    避免触发 qq_number NOT NULL 约束。

    Args:
        user_code: 用户码（格式：QQ号_XXXXX）
        avatar_b64: Base64 编码的 JPEG 字节串（约 1~2 KB）

    Returns:
        bool: 是否成功
    """
    import urllib.request, urllib.error
    # 从 user_code 中提取 qq_number（格式：QQ号_XXXXX，取下划线前的部分）
    qq_number = user_code.rsplit('_', 1)[0] if '_' in user_code else user_code

    url = f"{SUPABASE_URL}/rest/v1/user_profiles"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }
    data = {"user_code": user_code, "qq_number": qq_number, "avatar": avatar_b64}
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            logging.info(f"用户头像上传成功: {user_code}，大小={len(avatar_b64)}字节")
            return True
    except urllib.error.HTTPError as e:
        logging.error(f"用户头像上传失败 HTTP {e.code}: {e.read().decode('utf-8', errors='replace')}")
        return False
    except Exception as e:
        logging.error(f"用户头像上传异常: {repr(e)}")
        return False


def download_user_avatar(user_code: str) -> str:
    """从服务器拉取用户头像（Base64 JPEG 字符串）

    Args:
        user_code: 用户码

    Returns:
        str: Base64 编码的 JPEG 字符串，未设置或失败返回空字符串
    """
    result = _make_request(
        "GET", "/rest/v1/user_profiles",
        params=f"user_code=eq.{user_code}&select=avatar"
    )
    if result and len(result) > 0:
        return result[0].get("avatar") or ""
    return ""


def upload_user_display_name(user_code: str, display_name: str) -> bool:
    """上传/更新用户昵称到 user_profiles 表

    Args:
        user_code: 用户码
        display_name: 昵称

    Returns:
        bool: 是否成功
    """
    import urllib.request, urllib.error
    qq_number = user_code.rsplit('_', 1)[0] if '_' in user_code else user_code
    url = f"{SUPABASE_URL}/rest/v1/user_profiles"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }
    data = {"user_code": user_code, "qq_number": qq_number, "display_name": display_name}
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            logging.info(f"用户昵称上传成功: {user_code}")
            return True
    except urllib.error.HTTPError as e:
        logging.error(f"用户昵称上传失败 HTTP {e.code}: {e.read().decode('utf-8', errors='replace')}")
        return False
    except Exception as e:
        logging.error(f"用户昵称上传异常: {repr(e)}")
        return False


def download_user_display_name(user_code: str) -> str:
    """从服务器拉取用户昵称

    Args:
        user_code: 用户码

    Returns:
        str: 昵称字符串，未设置或失败返回空字符串
    """
    result = _make_request(
        "GET", "/rest/v1/user_profiles",
        params=f"user_code=eq.{user_code}&select=display_name"
    )
    if result and len(result) > 0:
        return result[0].get("display_name") or ""
    return ""

def download_user_profile(user_code: str) -> dict:
    """一次请求同时拉取用户昵称 + 头像（减少网络请求次数）

    在切换用户码且本地无缓存时调用，避免分两次请求同一张表。

    Args:
        user_code: 用户码

    Returns:
        dict: {'display_name': str, 'avatar_jpeg': str}
              网络失败时返回 {'display_name': '', 'avatar_jpeg': ''}
    """
    result = _make_request(
        "GET", "/rest/v1/user_profiles",
        params=f"user_code=eq.{user_code}&select=display_name,avatar"
    )
    if result and len(result) > 0:
        return {
            'display_name': result[0].get('display_name') or '',
            'avatar_jpeg': result[0].get('avatar') or '',
        }
    return {'display_name': '', 'avatar_jpeg': ''}


def delete_user_all_data(user_code: str) -> bool:
    """删除云端该用户码的所有数据（注销时调用）

    删除范围：
      - user_profiles 表（昵称、头像）
      - user_progress 表（签到天数、战绩统计）
      - battle_records_slim 表（简略战绩记录）

    Args:
        user_code: 用户码

    Returns:
        bool: 三张表全部删除成功返回 True，任意一张失败返回 False
    """
    import urllib.request, urllib.error
    success = True

    # 删除 user_profiles
    url1 = f"{SUPABASE_URL}/rest/v1/user_profiles?user_code=eq.{user_code}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
    }
    req1 = urllib.request.Request(url1, headers=headers, method="DELETE")
    try:
        with urllib.request.urlopen(req1, timeout=REQUEST_TIMEOUT) as resp:
            if resp.status not in (200, 204):
                logging.error(f"删除 user_profiles 失败 HTTP {resp.status}")
                success = False
            else:
                logging.info(f"[supabase_client] delete_user_all_data: user_profiles 删除成功 {user_code}")
    except urllib.error.HTTPError as e:
        logging.error(f"删除 user_profiles HTTP 错误 {e.code}: {e.read().decode('utf-8', errors='replace')}")
        success = False
    except Exception as e:
        logging.error(f"删除 user_profiles 异常: {repr(e)}")
        success = False

    # 删除 user_progress
    url2 = f"{SUPABASE_URL}/rest/v1/user_progress?user_code=eq.{user_code}"
    req2 = urllib.request.Request(url2, headers=headers, method="DELETE")
    try:
        with urllib.request.urlopen(req2, timeout=REQUEST_TIMEOUT) as resp:
            if resp.status not in (200, 204):
                logging.error(f"删除 user_progress 失败 HTTP {resp.status}")
                success = False
            else:
                logging.info(f"[supabase_client] delete_user_all_data: user_progress 删除成功 {user_code}")
    except urllib.error.HTTPError as e:
        logging.error(f"删除 user_progress HTTP 错误 {e.code}: {e.read().decode('utf-8', errors='replace')}")
        success = False
    except Exception as e:
        logging.error(f"删除 user_progress 异常: {repr(e)}")
        success = False

    # 删除 battle_records_slim
    url3 = f"{SUPABASE_URL}/rest/v1/battle_records_slim?user_code=eq.{user_code}"
    req3 = urllib.request.Request(url3, headers=headers, method="DELETE")
    try:
        with urllib.request.urlopen(req3, timeout=REQUEST_TIMEOUT) as resp:
            if resp.status not in (200, 204):
                logging.error(f"删除 battle_records_slim 失败 HTTP {resp.status}")
                success = False
            else:
                logging.info(f"[supabase_client] delete_user_all_data: battle_records_slim 删除成功 {user_code}")
    except urllib.error.HTTPError as e:
        logging.error(f"删除 battle_records_slim HTTP 错误 {e.code}: {e.read().decode('utf-8', errors='replace')}")
        success = False
    except Exception as e:
        logging.error(f"删除 battle_records_slim 异常: {repr(e)}")
        success = False

    return success


def retry_pending_uploads(user_config) -> int:
    """检查并补传所有 pending_upload=True 的用户进度数据。

    在启动器联网后（InitThread 完成后）调用，将断网期间积累的本地数据
    一次性同步到云端。上传成功后清除对应用户码的 pending_upload 标记。

    由于云端使用 upsert（merge-duplicates），重复上传同样的数据是幂等的，
    不会产生副作用。

    Args:
        user_config: UserConfig 实例

    Returns:
        int: 成功补传的用户码数量
    """
    pending_codes = user_config.get_all_pending_upload()
    if not pending_codes:
        return 0

    success_count = 0
    for user_code in pending_codes:
        profile = user_config.get_user_profile_cache(user_code)
        if not profile:
            continue
        try:
            ok = upload_user_progress(
                user_code=user_code,
                sign_in_days=profile.get('sign_in_days', 0),
                total_games=profile.get('total_battle_games', 0),
                total_wins=profile.get('total_battle_wins', 0),
                max_score=profile.get('max_battle_score', 0),
            )
            if ok:
                user_config.clear_pending_upload(user_code)
                success_count += 1
                logging.info(f"[supabase_client] retry_pending_uploads: 补传成功 {user_code}")
            else:
                logging.warning(f"[supabase_client] retry_pending_uploads: 补传失败 {user_code}，下次启动再试")
        except Exception as e:
            logging.error(f"[supabase_client] retry_pending_uploads: 补传异常 {user_code} - {repr(e)}")

    if success_count > 0:
        user_config.save_if_dirty()
    return success_count
