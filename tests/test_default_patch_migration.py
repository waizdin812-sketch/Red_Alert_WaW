import json
from types import SimpleNamespace
from launcher_lib.core.user_config import UserConfig,_DEFAULTS
from launcher_lib.core.patch.patch_exe import DEFAULT_PATCH_LIST

def test_existing_config_does_not_receive_implicit_default_patches(tmp_path):
    p=tmp_path/'user_config.json'
    old=['jump','fix_rng','ini_auto_loading','animation_damage_record']
    p.write_text(json.dumps(dict(patch_list=old,kbn_catalog_version=1113,custom_value=42)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==old
    saved=json.loads(p.read_text());assert saved['patch_list']==old;assert saved['custom_value']==42
    c.set('patch_list',old);c.save_if_dirty()
    d=UserConfig(SimpleNamespace(src_dir=str(tmp_path)));d.load()
    assert d.get('patch_list')==old

def test_new_config_uses_patch_list_defaults_without_implicit_additions(tmp_path):
    assert _DEFAULTS['patch_list']==['jump','fix_rng','ini_auto_loading']
    assert _DEFAULTS['patch_list']==DEFAULT_PATCH_LIST
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    c._migrate_from_lst=lambda: None
    c.load()
    assert c.get('patch_list')==_DEFAULTS['patch_list']
    c._migrate_default_patches();c._migrate_default_patches()
    assert c.get('patch_list')==DEFAULT_PATCH_LIST


def test_legacy_ai_sell_patch_name_migrates_to_root_cause_name(tmp_path):
    p=tmp_path/'user_config.json'
    p.write_text(json.dumps(dict(patch_list=['jump','ai_sell_ie_guard'],default_patch_revision=12)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==['jump','stale_ai_candidate_guard']


def test_old_revision_does_not_add_patches_to_existing_selection(tmp_path):
    p=tmp_path/'user_config.json'
    old=['jump','fix_rng']
    p.write_text(json.dumps(dict(patch_list=old,default_patch_revision=1,kbn_catalog_version=1113)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==old
    assert c.get('default_patch_revision')==13
    c.set('patch_list',old);c.save_if_dirty()
    d=UserConfig(SimpleNamespace(src_dir=str(tmp_path)));d.load()
    assert d.get('patch_list')==old


def test_revision_two_preserves_existing_selection(tmp_path):
    p=tmp_path/'user_config.json'
    old=['jump','fix_rng']
    p.write_text(json.dumps(dict(patch_list=old,default_patch_revision=2,kbn_catalog_version=1113)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==old
    assert c.get('default_patch_revision')==13
    c.set('patch_list',old);c.save_if_dirty()
    d=UserConfig(SimpleNamespace(src_dir=str(tmp_path)));d.load()
    assert d.get('patch_list')==old

def test_revision_three_preserves_existing_selection(tmp_path):
    p=tmp_path/'user_config.json'
    old=['jump','fix_rng']
    p.write_text(json.dumps(dict(patch_list=old,default_patch_revision=3,kbn_catalog_version=1113)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==old
    assert c.get('default_patch_revision')==13
    c.set('patch_list',old);c.save_if_dirty()
    d=UserConfig(SimpleNamespace(src_dir=str(tmp_path)));d.load()
    assert d.get('patch_list')==old


def test_revision_four_preserves_existing_selection(tmp_path):
    p=tmp_path/'user_config.json'
    old=['jump','fix_rng','animation_infantry_owner']
    p.write_text(json.dumps(dict(patch_list=old,default_patch_revision=4,kbn_catalog_version=1113)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==old
    assert c.get('default_patch_revision')==13
    c.set('patch_list',['jump']);c.save_if_dirty()
    d=UserConfig(SimpleNamespace(src_dir=str(tmp_path)));d.load()
    assert d.get('patch_list')==['jump']


def test_revision_four_does_not_add_missing_owner_patch(tmp_path):
    p=tmp_path/'user_config.json'
    p.write_text(json.dumps(dict(patch_list=['jump'],default_patch_revision=4,kbn_catalog_version=1113)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==['jump']


def test_revision_five_does_not_add_equivalent_prerequisites(tmp_path):
    p=tmp_path/'user_config.json'
    p.write_text(json.dumps(dict(patch_list=['jump'],default_patch_revision=5,kbn_catalog_version=1113)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==['jump']
    assert c.get('default_patch_revision')==13
    c.set('patch_list',['jump']);c.save_if_dirty()
    d=UserConfig(SimpleNamespace(src_dir=str(tmp_path)));d.load()
    assert d.get('patch_list')==['jump']
