import os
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
