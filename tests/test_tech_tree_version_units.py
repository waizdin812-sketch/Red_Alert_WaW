"""Disabled release definitions must not leak into the version unit search."""
from pathlib import Path
import pytest

from launcher_lib.ui.tech_tree_viewer import build_unit_index, build_tree


def test_search_excludes_disabled_and_missing_techlevel_definitions():
    rules = {'vehicletypes': {'0': 'mdrk', '1': 'mdaa', '2': 'invalid', '3': 'missing'},
             'mdrk': {'uiname': 'name:mdrk', 'techlevel': '-1'},
             'mdaa': {'uiname': 'name:mdaa', 'techlevel': '2'},
             'invalid': {'uiname': 'name:invalid', 'techlevel': 'bad'},
             'missing': {'uiname': 'name:missing'}}
    assert [uid for uid, _, _ in build_unit_index(rules, {})] == ['mdaa']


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
