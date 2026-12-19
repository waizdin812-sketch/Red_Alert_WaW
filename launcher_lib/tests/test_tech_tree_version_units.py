"""Disabled release definitions must not leak into the version unit search."""
from pathlib import Path
import pytest

from launcher_lib.ui.tech_tree_viewer import build_unit_index, build_tree
from launcher_lib.ui.tech_tree_tiers import build_tech_level_map


def test_search_excludes_disabled_and_missing_techlevel_definitions():
    rules = {'vehicletypes': {'0': 'mdrk', '1': 'mdaa', '2': 'invalid', '3': 'missing'},
             'mdrk': {'uiname': 'name:mdrk', 'techlevel': '-1'},
             'mdaa': {'uiname': 'name:mdaa', 'techlevel': '2'},
             'invalid': {'uiname': 'name:invalid', 'techlevel': 'bad'},
             'missing': {'uiname': 'name:missing'}}
    assert [uid for uid, _, _ in build_unit_index(rules, {})] == ['mdaa']


def test_yuri_psychic_sensor_is_t2_for_all_yuri_countries():
    tiers = build_tech_level_map({})
    assert tiers['napsis'] == 'T2'
    for unit_id in ('yapsyt', 'yapsyt2', 'yapsyt3'):
        assert tiers[unit_id] == 'T2'


def test_country_upgrade_variant_replaces_base_rhino_node():
    from launcher_lib.ui.tech_tree_model import country_tree

    rules = {
        'buildingtypes': {'0': 'yard', '1': 'naupcent1'},
        'vehicletypes': {'0': 'htnk', '1': 'htnkup'},
        'yard': {'constructionyard': 'yes', 'owner': 'laplata,other'},
        'naupcent1': {'constructionyard': 'yes', 'owner': 'laplata,other'},
        'htnk': {
            'name': 'rhino heavy tank', 'uiname': 'name:htnk',
            'owner': 'laplata,other', 'techlevel': '2',
            'prerequisite': 'yard', 'negativeprerequisite': 'naupcent1',
        },
        'htnkup': {
            'name': 'rhino heavy tank', 'uiname': 'name:htnk',
            'owner': 'laplata,other', 'requiredhouses': 'laplata',
            'techlevel': '2', 'prerequisite': 'yard,naupcent1',
        },
    }

    laplata_units = {uid for uid, _, _ in country_tree(rules, 'laplata')}
    other_units = {uid for uid, _, _ in country_tree(rules, 'other')}

    assert 'htnk' not in laplata_units
    assert 'htnkup' in laplata_units
    assert 'htnk' in other_units
    assert 'htnkup' not in other_units


@pytest.mark.parametrize('channel,version,enabled', [
    ('test', '1.9.4.5_test', True), ('release', '1.9.4.1', False)])
def test_local_version_mix_snapshot_ignores_stale_root_rules(channel, version, enabled):
    """Exercise both installed version archives without switching any game files."""
    from launcher_lib.core.config import PathConfig
    from launcher_lib.ui.versioned_tech_tree import load_database_snapshot
    root = Path(__file__).resolve().parents[1]
    cache = root / '.temp' / channel
    if not (cache / 'version.txt').exists():
        pytest.skip('Local version archive not available')
    if (cache / 'version.txt').read_text().strip() != version:
        pytest.skip('Local archive is a different version')
    paths = PathConfig()
    paths.mixfile = str(cache / 'expandmd99.mix')
    paths.langfile = str(cache / 'langmd.mix')
    context, _ = load_database_snapshot(root, paths)
    rules = context.rulesmd_value
    assert (int(rules['mdrk']['techlevel']) >= 0) == enabled
    assert (int(rules['mdaa']['techlevel']) >= 0) == enabled
    search = {uid for uid, _, _ in build_unit_index(rules, context.csf_value)}
    tree = build_tree(rules, 'confederation', context.csf_value)
    rendered = {uid for columns in tree.values() for column in columns for uid, _, _ in column}
    for uid in ('mdrk', 'mdaa'):
        assert (uid in search) == enabled
        assert (uid in rendered) == enabled
