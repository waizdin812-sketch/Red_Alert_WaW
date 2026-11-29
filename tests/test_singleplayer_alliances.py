"""Exercise the launcher's actual alliance-writing block without Qt startup."""
import ast
import configparser
from pathlib import Path

import pytest

from launcher_lib.core.singleplayer_slots import (
    _ai_house_numbers, _singleplayer_ai_capacity,
)


def generate_alliances(ai_teams, player_team='', spectator=False):
    source = Path('launcher_lib/ui/singleplayer_window.py').read_text(encoding='utf-8-sig')
    tree = ast.parse(source)
    method = next(node for node in ast.walk(tree)
                  if isinstance(node, ast.FunctionDef) and node.name == '_generate_spawn_ini')
    body = next(node for node in method.body if isinstance(node, ast.Try)).body
    start = next(i for i, node in enumerate(body)
                 if isinstance(node, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == 'house_offset' for t in node.targets))
    end = next(i for i, node in enumerate(body)
               if isinstance(node, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == 'position_values' for t in node.targets))
    namespace = dict(
        ai_count=len(ai_teams), is_spectator=spectator,
        ai_house_numbers=_ai_house_numbers(len(ai_teams), spectator),
        ai_list=[{'team': team} for team in ai_teams],
        player={'team': player_team}, lines=[],
    )
    # The all-allied guard returns from the enclosing method. Preserve that scope.
    block = ast.FunctionDef(name='run', args=ast.arguments(
        posonlyargs=[], args=[], kwonlyargs=[], kw_defaults=[], defaults=[]),
        body=body[start:end] + [ast.Return(value=ast.Name(id='lines', ctx=ast.Load()))],
        decorator_list=[])
    exec(compile(ast.fix_missing_locations(ast.Module(body=[block], type_ignores=[])),
                 '<launcher alliances>', 'exec'), namespace)
    ini = configparser.ConfigParser()
    ini.read_string('\n'.join(namespace['run']()))
    return {int(section[5:-10]): {int(value) + 1 for value in ini[section].values()}
            for section in ini.sections() if section.endswith('_Alliances')}


@pytest.mark.parametrize('team', ['', '无', '随机'])
@pytest.mark.parametrize('count', [1, 4, 7])
def test_default_ai_alliances_include_last_house(team, count):
    allies = generate_alliances([team] * count)
    houses = set(range(2, count + 2))
    assert allies == ({h: houses - {h} for h in houses} if count > 1 else {})


def test_player_and_ai_alliances_are_reciprocal():
    assert generate_alliances(['A', 'B', 'B', 'B'], 'A') == {
        1: {2}, 2: {1}, 3: {4, 5}, 4: {3, 5}, 5: {3, 4}}


def test_observer_explicit_teams_use_actual_house_numbers():
    assert generate_alliances(['A', 'A', 'B', 'B'], spectator=True) == {
        2: {3}, 3: {2}, 4: {5}, 5: {4}}


def test_observer_default_is_free_for_all():
    assert generate_alliances(['无'] * 4, spectator=True) == {}


def test_observer_ai_starts_at_multi2_and_leaves_multi1_reserved():
    allies = generate_alliances(['A'] * 7, spectator=True)
    assert set(allies) == set(range(2, 9))
    assert allies[2] == {3, 4, 5, 6, 7, 8}
    assert _ai_house_numbers(8, True) == list(range(2, 9))
    assert _singleplayer_ai_capacity(8, True) == 7
