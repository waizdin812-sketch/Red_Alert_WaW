"""Current character catalog and flat RGB/mask download layout."""
import hashlib
import json
import os
from pathlib import Path
import re
import threading
import time
import urllib.request

DEFAULT_SELECTION = ['heros', 'idle_breath', 'tany']
CHARACTERS = {'tany': '谭雅', 'ldml': '柳德米拉', 'yuripr': '尤里'}
UNAVAILABLE_PACKAGES = frozenset({'yuripr'})
_download_lock = threading.Lock()
_clip_locks = {}
_failed_downloads = {}


def validate_catalog(data):
    if not isinstance(data, dict) or set(data) != {'heros'}:
        raise ValueError('需要新版 heros 清单')
    heroes = data['heros']
    if not isinstance(heroes, dict) or set(heroes) != set(CHARACTERS):
        raise ValueError('看板娘角色必须为 tany、ldml、yuripr')
    for hero, animations in heroes.items():
        if hero in UNAVAILABLE_PACKAGES:
            heroes[hero] = {}
            continue
        if not isinstance(animations, dict) or 'idle_breath' not in animations:
            raise ValueError('角色缺少 idle_breath')
        for key, info in animations.items():
            if not re.fullmatch(r'[a-z][a-z0-9_]*', key) or not isinstance(info, dict):
                raise ValueError('无效动画名称')
            for kind in ('rgb', 'mask'):
                expected = f'https://gitee.com/ccworld/waw_assets/releases/download/{hero}/{key}_{kind}.mp4'
                if info.get(f'{kind}_url') != expected:
                    raise ValueError('动画地址不符合角色 ID 下载规则')
                if not re.fullmatch(r'[a-f0-9]{64}', info.get(f'{kind}_sha256', '')):
                    raise ValueError('动画缺少 SHA256')
    return data


def clip_base(root, hero, animation):
    if hero not in CHARACTERS or not re.fullmatch(r'[a-z][a-z0-9_]*', animation):
        raise ValueError('无效看板娘选择')
    return Path(root) / hero / animation


def file_valid(path, digest):
    if not path.is_file():
        return False
    return hashlib.sha256(path.read_bytes()).hexdigest() == digest


def ensure_clip(root, hero, animation, info):
    """Download missing/corrupt files atomically, serialized per clip."""
    base = clip_base(root, hero, animation)
    with _download_lock:
        lock = _clip_locks.setdefault(base, threading.Lock())
    with lock:
        base.parent.mkdir(parents=True, exist_ok=True)
        for kind in ('rgb', 'mask'):
            path = Path(str(base) + f'_{kind}.mp4')
            digest = info[f'{kind}_sha256']
            if file_valid(path, digest):
                _failed_downloads.pop(path, None)
                continue
            failed_digest, retry_at = _failed_downloads.get(path, (None, 0))
            if digest == failed_digest and time.monotonic() < retry_at:
                raise ValueError(f'动画下载失败，稍后重试: {path.name}')
            part = Path(str(path) + '.part')
            try:
                request = urllib.request.Request(info[f'{kind}_url'],
                                                 headers={'User-Agent': 'WAWLauncher/1.0'})
                with urllib.request.urlopen(request, timeout=60) as response, part.open('wb') as out:
                    while True:
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        out.write(chunk)
                if not file_valid(part, digest):
                    raise ValueError(f'动画 SHA256 校验失败: {path.name}')
                os.replace(part, path)
                _failed_downloads.pop(path, None)
            except (OSError, ValueError):
                _failed_downloads[path] = (digest, time.monotonic() + 120)
                raise
            finally:
                part.unlink(missing_ok=True)
    return str(base)


def fetch_catalog(url, local_path):
    request = urllib.request.Request(url, headers={'User-Agent': 'WAWLauncher/1.0',
                                                  'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = validate_catalog(json.loads(response.read().decode('utf-8')))
    path = Path(local_path)
    # Locally edited playback preferences take precedence over downloaded defaults.
    if path.is_file():
        try:
            local = validate_catalog(json.loads(path.read_text(encoding='utf-8')))
        except (ValueError, OSError):
            local = {}
        for hero, animations in data['heros'].items():
            for key, info in animations.items():
                old = local.get('heros', {}).get(hero, {}).get(key, {})
                for field in ('trigger', 'weight'):
                    if field in old:
                        info[field] = old[field]
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix('.json.part')
    part.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(part, path)
    return data
