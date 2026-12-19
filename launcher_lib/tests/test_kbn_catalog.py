import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from launcher_lib.core import kbn_catalog as catalog
from launcher_lib.core.user_config import UserConfig


def test_manifest_has_only_current_characters_and_checksums():
    data = catalog.validate_catalog(json.loads(Path('image/kbn/kbn_data_1113.json').read_text(encoding='utf-8')))
    assert sum(map(len, data['heros'].values())) == 16
    assert data['heros']['yuripr'] == {}
    for hero, entries in data['heros'].items():
        for key, info in entries.items():
            for kind in ('rgb', 'mask'):
                path = Path('image/kbn') / hero / f'{key}_{kind}.mp4'
                assert catalog.file_valid(path, info[f'{kind}_sha256'])
    with pytest.raises(ValueError):
        catalog.validate_catalog({'heros': {'old': {}}})


def test_empty_install_downloads_and_repairs_atomically(tmp_path, monkeypatch):
    payload = b'video-content'
    digest = hashlib.sha256(payload).hexdigest()
    info = {f'{kind}_{field}': value for kind in ('rgb', 'mask')
            for field, value in [('url', f'https://example/{kind}'), ('sha256', digest)]}
    requests = []
    def download(request, timeout):
        requests.append(request.full_url)
        return io.BytesIO(payload)
    monkeypatch.setattr(catalog.urllib.request, 'urlopen', download)
    base = catalog.ensure_clip(tmp_path, 'tany', 'angry', info)
    assert Path(base + '_rgb.mp4').read_bytes() == payload
    catalog.ensure_clip(tmp_path, 'tany', 'angry', info)
    assert len(requests) == 2
    Path(base + '_mask.mp4').write_bytes(b'corrupt')
    catalog.ensure_clip(tmp_path, 'tany', 'angry', info)
    assert len(requests) == 3
    assert not list(tmp_path.rglob('*.part'))
    bad = dict(info, mask_sha256='0' * 64)
    with pytest.raises(ValueError):
        catalog.ensure_clip(tmp_path, 'tany', 'angry', bad)
    assert not list(tmp_path.rglob('*.part'))


def test_catalog_downloads_each_launch_and_preserves_valid_cache(tmp_path, monkeypatch):
    data = json.loads(Path('image/kbn/kbn_data_1113.json').read_text(encoding='utf-8'))
    requests = []
    def download(request, timeout):
        requests.append(request)
        return io.BytesIO(json.dumps(data).encode())
    monkeypatch.setattr(catalog.urllib.request, 'urlopen', download)
    path = tmp_path / 'list.json'
    assert catalog.fetch_catalog('https://example/list', path) == data
    catalog.fetch_catalog('https://example/list', path)
    assert len(requests) == 2
    monkeypatch.setattr(catalog.urllib.request, 'urlopen', lambda *a, **kw: io.BytesIO(b'{}'))
    with pytest.raises(ValueError):
        catalog.fetch_catalog('https://example/list', path)
    assert json.loads(path.read_text(encoding='utf-8')) == data


def test_download_preserves_local_playback_weights(tmp_path, monkeypatch):
    data = json.loads(Path('image/kbn/kbn_data_1113.json').read_text(encoding='utf-8'))
    path = tmp_path / 'list.json'
    path.write_text(json.dumps(data), encoding='utf-8')
    remote = json.loads(json.dumps(data))
    remote['heros']['ldml']['talk']['weight'] = 1
    remote['heros']['ldml']['happy']['trigger'] = None
    monkeypatch.setattr(catalog.urllib.request, 'urlopen',
                        lambda *a, **kw: io.BytesIO(json.dumps(remote).encode()))
    result = catalog.fetch_catalog('https://example/list', path)
    assert result['heros']['ldml']['talk']['weight'] == 0
    assert result['heros']['ldml']['happy']['trigger'] == 'click_top'


def test_old_user_selection_is_discarded_without_touching_other_settings(tmp_path):
    path = tmp_path / 'user_config.json'
    path.write_text(json.dumps({'kbn_hero': 'old', 'kbn_animation': 'oldhash',
                                'kbn_unlocked': {'old': True}, 'music_state': 0}))
    config = UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    config.load()
    assert config.get_kbn_selected() == catalog.DEFAULT_SELECTION
    assert config.get('kbn_unlocked') == {}
    assert config.get('music_state') == 0
    config.set_kbn_selected('heros', 'happy', 'ldml')
    config.save()
    config.load()
    assert config.get_kbn_selected() == ['heros', 'happy', 'ldml']
