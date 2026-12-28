import struct
import sys
from unittest.mock import Mock

import pytest

from launcher_lib.core import dev_rules, game_launch


def test_animation_source_tags_share_restore_guard(tmp_path):
    from launcher_lib.utils.basereader import MixReader
    mix = tmp_path / 'expandmd99.mix'
    data = struct.pack('<IHIIII', 0, 1, 3, 0x8218f9f4, 0, 3) + b'old'
    art_key = MixReader(data).filename_to_key('artmd.ini')
    data = struct.pack('<IHI6I', 0, 2, 6, 0x8218f9f4, 0, 3, art_key, 3, 3) + b'oldart'
    mix.write_bytes(data)
    (tmp_path / 'rulesmd.ini').write_bytes(b'old')
    art = tmp_path / 'artmd.ini'
    art.write_bytes(b'[TBOMBS]\n;AnimeFromWarhead=yes')
    assert not dev_rules.prepare_rules(tmp_path, True)
    art.write_bytes(b'[TBOMBS]\nAnimeFromWarhead=yes')
    assert not dev_rules.prepare_rules(tmp_path, False)
    assert dev_rules.prepare_rules(tmp_path, True)
    assert mix.read_bytes().endswith(art.read_bytes())
    dev_rules.restore_rules(tmp_path)
    assert mix.read_bytes() == data


@pytest.fixture
def files(tmp_path):
    mix = tmp_path / 'expandmd99.mix'
    data = struct.pack('<IHIIII', 0, 1, 3, 0x8218f9f4, 0, 3) + b'old'
    mix.write_bytes(data)
    (tmp_path / 'rulesmd.ini').write_bytes(b'local')
    return mix, data


def test_interrupted_source_game_recovered_before_network(tmp_path, files):
    mix, data = files
    original_id = mix.stat().st_ino
    assert dev_rules.prepare_rules(tmp_path, True)
    assert mix.read_bytes() == struct.pack('<IHIIII', 0, 1, 8, 0x8218f9f4, 3, 5) + b'oldlocal'
    assert not dev_rules.prepare_rules(tmp_path, False)
    assert mix.read_bytes() == data
    assert mix.stat().st_ino == original_id


def test_no_override_for_release_network_or_missing_ini(tmp_path, files, monkeypatch):
    mix, data = files
    assert not dev_rules.prepare_rules(tmp_path, False)
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    assert not dev_rules.prepare_rules(tmp_path, True)
    monkeypatch.setattr(sys, 'frozen', False)
    (tmp_path / 'rulesmd.ini').unlink()
    assert not dev_rules.prepare_rules(tmp_path, True)
    assert mix.read_bytes() == data


def test_failed_spawn_restores_mix(tmp_path, files, monkeypatch):
    mix, data = files
    monkeypatch.setattr(game_launch, 'is_game_process_running', lambda **kw: False)
    monkeypatch.setattr('launcher_lib.core.display_mode.prepare_game_display', lambda root: None)
    monkeypatch.setattr(game_launch.subprocess, 'Popen', Mock(side_effect=OSError('failed')))
    with pytest.raises(OSError, match='failed'):
        game_launch.launch_syringe(tmp_path, 'command', singleplayer=True)
    assert mix.read_bytes() == data
    assert not list(tmp_path.glob('.waw-rules-*'))


def test_external_update_never_overwritten(tmp_path, files):
    mix, data = files
    assert dev_rules.prepare_rules(tmp_path, True)
    mix.write_bytes(b'updated')
    with pytest.raises(RuntimeError):
        dev_rules.restore_rules(tmp_path)
    assert mix.read_bytes() == b'updated'
    assert next(tmp_path.glob('.waw-rules-*')).read_bytes() == data


def test_swap_restarts_only_local_renderer(tmp_path, files, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from launcher_lib.core import mix_access
    mix, original = files
    entered, released = Event(), Event()
    first, second = Mock(), Mock()
    for proc in (first, second):
        proc.__enter__ = Mock(return_value=proc)
        proc.__exit__ = Mock(return_value=False)
    def busy(**kwargs):
        entered.set()
        assert released.wait(4)
        return b'', b''
    first.communicate.side_effect = busy
    first.poll.return_value = None
    first.terminate.side_effect = released.set
    second.returncode = 0
    second.communicate.return_value = (b'ok', b'')
    monkeypatch.setattr(mix_access.subprocess, 'Popen', Mock(side_effect=[first, second]))
    with ThreadPoolExecutor() as pool:
        job = pool.submit(mix_access.run_renderer, ['renderer', '-m', str(tmp_path)])
        assert entered.wait(2)
        with mix_access.switching_mix(tmp_path / 'other'):
            first.terminate.assert_not_called()
        assert dev_rules.prepare_rules(tmp_path, True)
        assert job.result(timeout=4).stdout == b'ok'
    first.terminate.assert_called_once()
    assert not mix_access._renderers
    dev_rules.restore_rules(tmp_path)
    assert mix.read_bytes() == original
