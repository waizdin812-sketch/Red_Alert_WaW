import json
from types import SimpleNamespace
from launcher_lib.core.user_config import UserConfig,_DEFAULTS
from launcher_lib.core.patch.patch_exe import DEFAULT_PATCH_LIST

def test_existing_config_migrates_and_persists_once(tmp_path):
    p=tmp_path/'user_config.json'
    old=['jump','fix_rng','ini_auto_loading','animation_damage_record']
    p.write_text(json.dumps(dict(patch_list=old,kbn_catalog_version=1113,custom_value=42)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    expected=old+['fix_invisible','ai_trigger_modify','infantry_mobile_deploy','sensor_separation','ai_ignore_neutral','ai_superweapon_targeting','animation_infantry_owner','equivalent_prerequisites','country_hunter_seeker','infantry_Shield','tesla_transport','build_limit_bonus','stale_ai_candidate_guard']
    assert c.get('patch_list')==expected
    saved=json.loads(p.read_text());assert saved['patch_list']==expected;assert saved['custom_value']==42
    c.set('patch_list',old);c.save_if_dirty()
    d=UserConfig(SimpleNamespace(src_dir=str(tmp_path)));d.load()
    assert d.get('patch_list')==old

def test_defaults_match_and_migration_does_not_duplicate(tmp_path):
    assert _DEFAULTS['patch_list']==DEFAULT_PATCH_LIST
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    c._migrate_default_patches();c._migrate_default_patches()
    assert c.get('patch_list')==DEFAULT_PATCH_LIST


def test_legacy_ai_sell_patch_name_migrates_to_root_cause_name(tmp_path):
    p=tmp_path/'user_config.json'
    p.write_text(json.dumps(dict(patch_list=['jump','ai_sell_ie_guard'],default_patch_revision=12)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==['jump','stale_ai_candidate_guard']


def test_revision_one_adds_mobile_only_and_preserves_old_opt_outs(tmp_path):
    p=tmp_path/'user_config.json'
    old=['jump','fix_rng']
    p.write_text(json.dumps(dict(patch_list=old,default_patch_revision=1,kbn_catalog_version=1113)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==old+['infantry_mobile_deploy','sensor_separation','ai_ignore_neutral','ai_superweapon_targeting','animation_infantry_owner','equivalent_prerequisites','country_hunter_seeker','infantry_Shield','tesla_transport','build_limit_bonus','stale_ai_candidate_guard']
    assert c.get('default_patch_revision')==12
    c.set('patch_list',old);c.save_if_dirty()
    d=UserConfig(SimpleNamespace(src_dir=str(tmp_path)));d.load()
    assert d.get('patch_list')==old


def test_revision_two_enables_new_defaults_once(tmp_path):
    p=tmp_path/'user_config.json'
    old=['jump','fix_rng']
    p.write_text(json.dumps(dict(patch_list=old,default_patch_revision=2,kbn_catalog_version=1113)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==old+['sensor_separation','ai_ignore_neutral','ai_superweapon_targeting','animation_infantry_owner','equivalent_prerequisites','country_hunter_seeker','infantry_Shield','tesla_transport','build_limit_bonus','stale_ai_candidate_guard']
    assert c.get('default_patch_revision')==12
    c.set('patch_list',old);c.save_if_dirty()
    d=UserConfig(SimpleNamespace(src_dir=str(tmp_path)));d.load()
    assert d.get('patch_list')==old

def test_revision_three_enables_superweapon_once_and_preserves_opt_outs(tmp_path):
    p=tmp_path/'user_config.json'
    old=['jump','fix_rng']
    p.write_text(json.dumps(dict(patch_list=old,default_patch_revision=3,kbn_catalog_version=1113)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==old+['ai_superweapon_targeting','animation_infantry_owner','equivalent_prerequisites','country_hunter_seeker','infantry_Shield','tesla_transport','build_limit_bonus','stale_ai_candidate_guard']
    assert c.get('default_patch_revision')==12
    c.set('patch_list',old);c.save_if_dirty()
    d=UserConfig(SimpleNamespace(src_dir=str(tmp_path)));d.load()
    assert d.get('patch_list')==old


def test_revision_four_enables_animation_infantry_owner_once(tmp_path):
    p=tmp_path/'user_config.json'
    old=['jump','fix_rng','animation_infantry_owner']
    p.write_text(json.dumps(dict(patch_list=old,default_patch_revision=4,kbn_catalog_version=1113)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==old+['equivalent_prerequisites','country_hunter_seeker','infantry_Shield','tesla_transport','build_limit_bonus','stale_ai_candidate_guard']
    assert c.get('default_patch_revision')==12
    c.set('patch_list',['jump']);c.save_if_dirty()
    d=UserConfig(SimpleNamespace(src_dir=str(tmp_path)));d.load()
    assert d.get('patch_list')==['jump']


def test_revision_four_adds_missing_owner_patch(tmp_path):
    p=tmp_path/'user_config.json'
    p.write_text(json.dumps(dict(patch_list=['jump'],default_patch_revision=4,kbn_catalog_version=1113)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==['jump','animation_infantry_owner','equivalent_prerequisites','country_hunter_seeker','infantry_Shield','tesla_transport','build_limit_bonus','stale_ai_candidate_guard']


def test_revision_five_adds_equivalent_prerequisites_once_and_preserves_opt_out(tmp_path):
    p=tmp_path/'user_config.json'
    p.write_text(json.dumps(dict(patch_list=['jump'],default_patch_revision=5,kbn_catalog_version=1113)))
    c=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert c.load()
    assert c.get('patch_list')==['jump','animation_infantry_owner','equivalent_prerequisites','country_hunter_seeker','infantry_Shield','tesla_transport','build_limit_bonus','stale_ai_candidate_guard']
    assert c.get('default_patch_revision')==12
    c.set('patch_list',['jump']);c.save_if_dirty()
    d=UserConfig(SimpleNamespace(src_dir=str(tmp_path)));d.load()
    assert d.get('patch_list')==['jump']
