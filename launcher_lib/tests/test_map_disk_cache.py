import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from concurrent.futures import ThreadPoolExecutor
import sqlite3
import threading

from PyQt5.QtGui import QImage, QColor

from launcher_lib.utils import map_cache
from launcher_lib.utils import map_preview

DATA = b'[Preview]\nSize=0,0,20,10\n[Map]\nSize=0,0,20,20\n'


def test_lossless_roundtrip_and_invalidation(tmp_path):
    calls = []
    def render(*args):
        calls.append(args)
        image = QImage(40, 20, QImage.Format_RGBA8888)
        image.fill(QColor(13, 57, 91, 190))
        return image, map_preview.parse_map_data(args[0])
    def load(data=DATA):
        return map_cache.cached_preview(data, '.yrm', 'map-a', (20, 10),
                                        str(tmp_path), '', render)
    first, info = load()
    second, again = load()
    assert len(calls) == 1
    assert second.size() == first.size()
    assert second.pixelColor(10, 10) == first.pixelColor(10, 10)
    assert info == again
    load(DATA + b';changed')
    assert len(calls) == 2
    (tmp_path / 'terrain.mix').write_bytes(b'updated terrain')
    load(DATA + b';changed')
    assert len(calls) == 2
    with sqlite3.connect(tmp_path / '.temp/maps/previews.sqlite3') as db:
        assert db.execute('SELECT count(*) FROM previews').fetchone()[0] == 1
        db.execute('UPDATE previews SET image=?', (b'corrupt',))
    load(DATA + b';changed')
    assert len(calls) == 3


def test_concurrent_requests_render_once(tmp_path):
    calls = []
    def render(*args):
        calls.append(1)
        image = QImage(40, 20, QImage.Format_RGB32)
        image.fill(QColor('green'))
        return image, {}
    def load(_):
        return map_cache.cached_preview(DATA, '.yrm', 'map-a', (20, 10),
                                        str(tmp_path), '', render)[0]
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(load, range(4)))
    assert len(calls) == 1
    assert all(not image.isNull() for image in results)


def test_warmer_runs_once_per_installation(monkeypatch, tmp_path):
    started = threading.Event()
    release = threading.Event()
    calls = []
    def warm(*args):
        calls.append(args)
        started.set()
        assert release.wait(5)
    monkeypatch.setattr(map_cache, 'warm_previews', warm)
    first = map_cache.start_map_cache(tmp_path, [{'section': 'a'}])
    try:
        assert started.wait(5)
        assert map_cache.start_map_cache(tmp_path, [{'section': 'a'}]) is first
    finally:
        release.set()
        first.join(5)
    second = map_cache.start_map_cache(tmp_path, [{'section': 'a'}])
    assert second is first
    assert len(calls) == 1


def test_failed_render_is_not_cached(monkeypatch, tmp_path):
    def fail(*args):
        raise RuntimeError('renderer failed')
    import pytest
    with pytest.raises(RuntimeError):
        map_cache.cached_preview(DATA, '.yrm', 'a', (20, 10), str(tmp_path), '', fail)
    with sqlite3.connect(tmp_path / '.temp/maps/previews.sqlite3') as db:
        assert db.execute('SELECT count(*) FROM previews').fetchone()[0] == 0


def test_embedded_preview_cached_after_renderer_failure(monkeypatch, tmp_path):
    calls = []
    def fail(*args):
        calls.append(1)
        raise RuntimeError('OutOfMemoryException')
    def embedded(size, lines, as_image):
        assert as_image
        image = QImage(*size, QImage.Format_RGB32)
        image.fill(QColor('blue'))
        return image
    monkeypatch.setattr(map_preview, 'build_preview_pixmap', embedded)
    for _ in range(2):
        image, _ = map_cache.cached_preview(DATA, '.map', 'large', (20, 10),
                                             tmp_path, '', fail)
        assert image.pixelColor(0, 0) == QColor('blue')
    assert calls == [1]


def test_local_map_warming_without_archives(monkeypatch, tmp_path):
    (tmp_path / 'custom.yrm').write_bytes(DATA)
    calls = []
    monkeypatch.setattr(map_preview, 'render_map_thumbnail',
                        lambda *args: calls.append(args))
    stats = map_cache.warm_previews(str(tmp_path), ['missing', 'custom', 'custom'])
    assert stats == {'total': 2, 'ready': 1, 'failed': ['missing']}
    assert len(calls) == 1
    assert calls[0][2] == 'custom'
    assert calls[0][3] == (20, 10)


def test_cache_write_failure_still_returns_preview(monkeypatch, tmp_path):
    from contextlib import contextmanager
    @contextmanager
    def unavailable(root):
        raise sqlite3.OperationalError('read only')
        yield
    monkeypatch.setattr(map_cache, '_connect', unavailable)
    image = QImage(40, 20, QImage.Format_RGB32)
    image.fill(QColor('blue'))
    result, _ = map_cache.cached_preview(
        DATA, '.yrm', 'a', (20, 10), str(tmp_path), '',
        lambda *args: (image, {}))
    assert result.pixelColor(0, 0) == QColor('blue')


def test_saved_preview_can_be_displayed_before_signature_refresh(tmp_path):
    image = QImage(40, 20, QImage.Format_RGB32)
    image.fill(QColor('orange'))
    with map_cache._connect(tmp_path) as db:
        db.execute('INSERT INTO previews VALUES (?, ?, ?)',
                   ('map-a', 'old-signature', map_cache._encode(image)))

    cached = map_cache.read_cached_preview(tmp_path, 'map-a')

    assert cached is not None
    assert cached.pixelColor(0, 0) == QColor('orange')
