import os
import shutil
from unittest.mock import patch
from PyQt5.QtGui import QImage
from launcher_lib.utils.map_cache import _connect, _encode, cached_preview
from launcher_lib.utils.map_cache import _signature


def test_signature_ignores_install_path_and_timestamps(tmp_path):
    first, second = tmp_path / 'one', tmp_path / 'two'
    for root in (first, second):
        root.mkdir()
        (root / 'terrain.mix').write_bytes(b'same terrain')
    os.utime(second / 'terrain.mix', (100, 100))
    assert _signature(first, b'map', (100, 200)) == _signature(second, b'map', (100, 200))
    (second / 'terrain.mix').write_bytes(b'new! terrain')
    assert _signature(first, b'map', (100, 200)) == _signature(second, b'map', (100, 200))
    assert _signature(first, b'changed map', (100, 200)) != _signature(second, b'map', (100, 200))


def test_copied_database_reads_without_rendering(tmp_path, caplog):
    first, second = tmp_path / 'source', tmp_path / 'installed'
    for root in (first, second):
        renderer = root / '.temp' / 'renderer'
        renderer.mkdir(parents=True)
        (renderer / 'CNCMaps.Renderer.exe').write_bytes(b'renderer')
    (first / 'terrain.mix').write_bytes(b'old packaging')
    (second / 'terrain.mix').write_bytes(b'different packaging')
    image = QImage(8, 6, QImage.Format_RGB32)
    image.fill(0xff336699)
    data, size = b'map bytes', (4, 3)
    with _connect(first) as db:
        db.execute('INSERT INTO previews VALUES (?, ?, ?)',
                   ('sample', _signature(first, data, size), _encode(image)))
    folder = second / '.temp' / 'maps'
    folder.mkdir()
    shutil.copy2(first / '.temp/maps/previews.sqlite3', folder / 'previews.sqlite3')
    before = (folder / 'previews.sqlite3').read_bytes()
    def forbidden(*args):
        raise AssertionError('A copied valid cache must not render')
    with patch('launcher_lib.utils.map_preview.parse_map_data', return_value={}), \
            caplog.at_level('INFO'):
        result, _ = cached_preview(data, '.map', 'sample', size, second, '', forbidden)
    assert result.size() == image.size()
    assert result.pixel(0, 0) == image.pixel(0, 0)
    assert (folder / 'previews.sqlite3').read_bytes() == before
    assert '[MapCache] HIT map=sample' in caplog.text
