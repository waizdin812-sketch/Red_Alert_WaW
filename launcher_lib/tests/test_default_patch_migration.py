import json
from types import SimpleNamespace

from launcher_lib.core.user_config import UserConfig, _DEFAULTS


def test_legacy_settings_are_inert(tmp_path):
    path = tmp_path / 'user_config.json'
    old = dict(patch_list=['ai_sell_ie_guard'], default_patch_revision=1,
               kbn_catalog_version=1113, custom_value=42)
    path.write_text(json.dumps(old))
    config = UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert config.load()
    assert json.loads(path.read_text()) == old


def test_new_configs_have_no_patch_settings(tmp_path):
    config = UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    config._migrate_from_lst = lambda: None
    config.load()
    saved = json.loads((tmp_path / 'user_config.json').read_text())
    for key in ('patch_list', 'default_patch_revision'):
        assert key not in _DEFAULTS
        assert key not in saved
