"""Agent abilities must not hide normally trainable units from country trees."""
from pathlib import Path

from launcher_lib.ui.tech_tree_model import country_tree
from launcher_lib.utils.basereader import MixReader


def test_infiltration_ability_is_not_a_stolen_tech_requirement():
    rules = {
        'buildingtypes': {'0': 'yard', '1': 'barracks'},
        'infantrytypes': {'0': 'agent', '1': 'stolen', '2': 'locked'},
        'yard': {'owner': 'russians', 'constructionyard': 'yes'},
        'barracks': {'owner': 'russians', 'techlevel': '1', 'prerequisite': 'yard'},
        'agent': {'owner': 'russians', 'techlevel': '8',
                  'prerequisite': 'barracks', 'infiltrate': 'yes'},
        'stolen': {'owner': 'russians', 'techlevel': '8',
                   'prerequisite': 'barracks', 'requiresstolenalliedtech': 'yes'},
        'locked': {'owner': 'russians', 'techlevel': '8',
                   'prerequisite': 'unitlock', 'infiltrate': 'yes'},
    }
    ids = {uid for uid, _, _ in country_tree(rules, 'russians')}
    assert 'agent' in ids
    assert not ids & {'stolen', 'locked'}


def test_alpha_team_actual_rules_and_rendered_country_trees():
    from launcher_lib.ui.tech_tree_viewer import build_tree
    root = Path(__file__).resolve().parents[1]
    rules = MixReader((root / 'expandmd99.mix').read_bytes()).findini('rulesmd.ini')
    alpha = rules['seala']
    forbidden = set(alpha['forbiddenhouses'].split(','))
    for country in alpha['owner'].split(','):
        entries = country_tree(rules, country)
        ids = {uid for uid, _, _ in entries}
        assert ('seala' in ids) == (country not in forbidden), country
        assert not ids & {'sealaai', 'sealaai2'}, country
        tree = build_tree(rules, country, {})
        rendered = {uid for columns in tree.values() for column in columns
                    for uid, _, _ in column}
        assert ('seala' in rendered) == (country not in forbidden), country
