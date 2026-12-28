"""Shared, lossless on-disk map previews and background catalog warming.

Only QImages cross worker boundaries. SQLite transactions publish complete blobs;
neither partial renders nor animated waypoint overlays are stored.
"""

import hashlib
from contextlib import contextmanager
import io
import logging
import os
from pathlib import Path
import sqlite3
import subprocess
import threading

from PIL import Image, features
from PyQt5.QtGui import QImage

DEFAULT_RENDERER_URL = 'https://gitee.com/ccworld/maprander/releases/download/cc/CNCMaps.Renderer.zip'
_render_condition = threading.Condition()
_rendering = False
_foreground_waiters = 0
_worker_state = threading.local()
_warm_lock = threading.Lock()
_warm_threads = {}


@contextmanager
def _connect(root):
    folder = Path(root) / '.temp' / 'maps'
    folder.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(str(folder / 'previews.sqlite3'), timeout=30)
    try:
        db.execute('CREATE TABLE IF NOT EXISTS previews ('
                   'section TEXT PRIMARY KEY, signature TEXT NOT NULL, image BLOB NOT NULL)')
        with db:
            yield db
    finally:
        db.close()


def _signature(root, data, preview_size):
    digest = hashlib.sha256(b'waw-preview-v1:scale=2:lossless:base-only')
    digest.update(data)
    digest.update(repr(preview_size).encode())
    return digest.hexdigest()


def _decode_image(blob, section):
    # Pillow decodes WebP even on Qt installations without the WebP plugin.
    try:
        with Image.open(io.BytesIO(blob)) as decoded:
            rgba = decoded.convert('RGBA')
            return QImage(rgba.tobytes(), rgba.width, rgba.height,
                          rgba.width * 4, QImage.Format_RGBA8888).copy()
    except (OSError, ValueError):
        logging.warning('[MapCache] 缓存损坏，重新生成: %s', section)
        return None


def read_cached_preview(root, section):
    """Return a saved image immediately, regardless of its old signature."""
    try:
        with _connect(root) as db:
            row = db.execute('SELECT image FROM previews WHERE section=?',
                             (section,)).fetchone()
        return _decode_image(row[0], section) if row else None
    except (OSError, sqlite3.Error):
        logging.exception('[MapCache] 读取已有预览失败: %s', section)
        return None


def _read(root, section, signature):
    with _connect(root) as db:
        row = db.execute('SELECT image FROM previews WHERE section=? AND signature=?',
                         (section, signature)).fetchone()
    return _decode_image(row[0], section) if row else None

def _encode(image):
    rgba = image.convertToFormat(QImage.Format_RGBA8888)
    bits = rgba.constBits()
    bits.setsize(rgba.byteCount())
    pil = Image.frombytes('RGBA', (rgba.width(), rgba.height()), bytes(bits),
                          'raw', 'RGBA', rgba.bytesPerLine())
    if pil.getextrema()[3] == (255, 255):
        pil = pil.convert('RGB')
    png = io.BytesIO()
    pil.save(png, format='PNG', optimize=True, compress_level=9)
    candidates = [png.getvalue()]
    if features.check('webp'):
        webp = io.BytesIO()
        pil.save(webp, format='WEBP', lossless=True, quality=100, method=6, exact=True)
        candidates.append(webp.getvalue())
    return min(candidates, key=len)


def cached_preview(map_data, map_ext, section_name, preview_size, mix_dir,
                   renderer_url, render):
    """Load a valid cache entry, otherwise render once and atomically store it."""
    from .map_preview import parse_map_data, build_preview_pixmap
    root = os.path.abspath(mix_dir)
    info = parse_map_data(map_data)
    try:
        signature = _signature(root, map_data, preview_size)
        image = _read(root, section_name, signature)
        if image is not None:
            # Catalog warming processes hundreds of entries in the background;
            # keep its routine cache hits out of the launcher log. Foreground
            # requests still retain this useful diagnostic.
            if not getattr(_worker_state, 'warming', False):
                logging.info('[MapCache] HIT map=%s db=%s', section_name,
                             Path(root) / '.temp' / 'maps' / 'previews.sqlite3')
            return image, info
        with _connect(root) as db:
            stored = db.execute('SELECT signature FROM previews WHERE section=?',
                                (section_name,)).fetchone()
        if not getattr(_worker_state, 'warming', False):
            logging.info('[MapCache] MISS map=%s reason=%s stored=%s expected=%s db=%s',
                         section_name, 'signature-or-image' if stored else 'absent',
                         stored[0] if stored else None, signature,
                         Path(root) / '.temp' / 'maps' / 'previews.sqlite3')
    except (OSError, sqlite3.Error):
        logging.exception('[MapCache] 读取缓存失败: %s', section_name)
        signature = None

    # Serialize renderer installation/execution, prioritizing selected maps over
    # the catalog warmer. Recheck after waiting to coalesce concurrent requests.
    global _rendering, _foreground_waiters
    background = getattr(_worker_state, 'warming', False)
    with _render_condition:
        if not background:
            _foreground_waiters += 1
        try:
            _render_condition.wait_for(lambda: not _rendering and
                                      (not background or not _foreground_waiters))
            _rendering = True
        finally:
            if not background:
                _foreground_waiters -= 1
    try:
        if signature is not None:
            try:
                image = _read(root, section_name, signature)
                if image is not None:
                    if not getattr(_worker_state, 'warming', False):
                        logging.info('[MapCache] HIT after-wait map=%s', section_name)
                    return image, info
            except (OSError, sqlite3.Error):
                logging.exception('[MapCache] 重新检查缓存失败: %s', section_name)
        if not getattr(_worker_state, 'warming', False):
            logging.info('[MapCache] RENDER map=%s', section_name)
        if preview_size:
            try:
                image, info = render(map_data, map_ext, section_name, preview_size,
                                     root, renderer_url)
            except (RuntimeError, subprocess.TimeoutExpired, ValueError) as exc:
                image = build_preview_pixmap(info['preview_size'],
                                             info['preview_pack_lines'], as_image=True)
                if image is None or image.isNull():
                    raise
                logging.warning('[MapCache] %s 使用地图内置预览，渲染失败: %s',
                                section_name, str(exc)[-500:])
        else:
            image = build_preview_pixmap(info['preview_size'],
                                         info['preview_pack_lines'], as_image=True)
        if image is None or image.isNull():
            raise ValueError(f'地图没有可用预览: {section_name}')
        try:
            # Installation may have just added the renderer to the signature.
            signature = _signature(root, map_data, preview_size)
            blob = _encode(image)
            with _connect(root) as db:
                db.execute('INSERT OR REPLACE INTO previews VALUES (?, ?, ?)',
                           (section_name, signature, blob))
        except (OSError, sqlite3.Error, ValueError):
            logging.exception('[MapCache] 保存缓存失败: %s', section_name)
        return image, info
    finally:
        with _render_condition:
            _rendering = False
            _render_condition.notify_all()


def warm_previews(root, sections, renderer_url=DEFAULT_RENDERER_URL, include_local=True):
    """Check the whole catalog using independent MIX readers in this thread."""
    from .basereader import MixReader
    from .local_maps import discover_local_yrm_maps, read_local_map
    from .map_preview import parse_map_data, render_map_thumbnail
    readers = []
    for name in ('expandmd96.mix', 'expandmd94.mix'):
        path = Path(root) / name
        if path.is_file():
            readers.append(MixReader(path.read_bytes()))
    local = {entry['section']: entry for entry in discover_local_yrm_maps(root)}
    names = list(dict.fromkeys(list(sections) + (list(local) if include_local else [])))
    stats = {'total': len(names), 'ready': 0, 'failed': []}
    missing = []
    logging.info('[MapCache] 开始检查地图缓存: 共%d张地图', len(names))
    _worker_state.warming = True
    try:
        for index, section in enumerate(names, 1):
            try:
                data, ext = None, '.yrm'
                if section in local:
                    data = read_local_map(local[section])
                    ext = local[section].get('map_ext', '.yrm')
                else:
                    for reader in readers:
                        for suffix in ('.yrm', '.map'):
                            key = reader.filename_to_key(section + suffix)
                            if key in reader.hash_map:
                                data, ext = reader.read(reader.hash_map[key]), suffix
                                break
                        if data:
                            break
                if not data:
                    missing.append(section)
                    stats['failed'].append(section)
                    continue
                info = parse_map_data(data)
                render_map_thumbnail(data, ext, section, info['preview_size'],
                                     root, renderer_url)
                stats['ready'] += 1
            except Exception:
                stats['failed'].append(section)
                logging.exception('[MapCache] 缓存失败: %s', section)
    finally:
        _worker_state.warming = False
    if missing:
        logging.warning('[MapCache] 目录有记录但未找到地图文件，跳过 %d 张: %s',
                        len(missing), ', '.join(missing))
    if len(stats['failed']) > len(missing):
        logging.warning('[MapCache] 地图缓存异常: %d/%d失败，正常%d张',
                        len(stats['failed']), stats['total'], stats['ready'])
    elif missing:
        logging.info('[MapCache] 已缓存全部可用地图 %d 张，缺少文件 %d 张',
                     stats['ready'], len(missing))
    else:
        logging.info('[MapCache] 地图缓存正常: %d/%d张已就绪',
                     stats['ready'], stats['total'])
    return stats


def start_map_cache(root, entries, renderer_url=DEFAULT_RENDERER_URL):
    """Start at most one daemon warmer per installation; never touch widgets."""
    root = os.path.abspath(root)
    sections = tuple(entry['section'] for entry in entries)
    with _warm_lock:
        thread = _warm_threads.get(root)
        if thread is not None:
            return thread
        def run():
            try:
                warm_previews(root, sections, renderer_url)
            except Exception:
                logging.exception('[MapCache] 后台缓存任务失败')
        thread = threading.Thread(target=run, name='WAWMapCache', daemon=True)
        _warm_threads[root] = thread
        thread.start()
        return thread
