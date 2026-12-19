import ast
from pathlib import Path
from types import SimpleNamespace

from launcher_lib.utils.battle_record_identity import (
    is_participant, settlement_by_player, local_player_score, format_score,
)


def extracted_methods(path, names):
    tree = ast.parse(Path(path).read_text(encoding='utf-8-sig'))
    namespace = {}
    for cls in tree.body:
        if isinstance(cls, ast.ClassDef):
            for node in cls.body:
                if isinstance(node, ast.FunctionDef) and node.name in names:
                    node.decorator_list = []
                    exec(compile(ast.Module(body=[node], type_ignores=[]), path, 'exec'), namespace)
    return namespace


def test_human_identity_overrides_house_display_type_and_excludes_spectators():
    assert is_participant({'is_human': True, 'player_type': 'CC', 'country': 'Americans'})
    assert is_participant({'is_current_player_controlled': True, 'player_type': ''})
    assert not is_participant({'is_human': True, 'is_spectator': True})
    assert not is_participant({'player_type': 'Computer', 'country': 'Special'})


def test_duplicate_ai_names_never_share_a_settlement():
    data = {'player_records': {'a': {'player_name': 'AI'}, 'b': {'player_name': 'AI'}},
            'gameover_player_info': {'AI': {'score': 900}}}
    assert settlement_by_player(data) == {}
    data['gameover_player_info']['AI#2'] = {'player_name': 'AI', 'score': 100}
    assert settlement_by_player(data) == {}


def test_own_score_does_not_use_first_row_or_replace_zero():
    data = {'player_records': {'me': {'player_name': 'Me', 'is_current_player_controlled': True,
                                     'score_trend': [[1, 77]]}},
            'gameover_player_info': {'AI': {'score': 9999}, 'Me': {'score': 0}}}
    assert local_player_score(data) == 0
    del data['gameover_player_info']['Me']
    assert local_player_score(data) == 77


def test_display_includes_humans_and_does_not_duplicate_ai_counts():
    methods = extracted_methods('launcher_lib/ui/playerinfo_system.py',
                                {'_build_player_score_rows', '_last_trend_value'})
    ui = SimpleNamespace(base_types=('vehicle',), _country_display_name=lambda x: x,
                         _unit_cost_from_rules=lambda x: 100,
                         _last_trend_value=methods['_last_trend_value'])
    data = {'player_records': {
        'me': {'is_human': True, 'is_current_player_controlled': True,
               'player_type': 'CC', 'player_name': 'Me', 'score_trend': [[10, 50]]},
        'peer': {'is_human': True, 'player_type': 'Friend', 'player_name': 'Friend'},
        'ai1': {'player_type': 'Computer', 'player_name': 'AI', 'country': 'French',
                'score_trend': [[10, 200]]},
        'ai2': {'player_type': 'Computer', 'player_name': 'AI', 'country': 'Russians',
                'score_trend': [[10, 400]]}},
        'gameover_player_info': {'AI': {'score': 999, 'build_num': 10}, 'Me': {'score': 0}}}
    rows = methods['_build_player_score_rows'](ui, data)
    assert [r['role'] for r in rows] == ['玩家自己', '其他玩家', 'AI', 'AI']
    assert rows[0]['total_score'] == 0
    assert [r['total_score'] for r in rows[2:]] == [200, 400]
    assert all(r['build_num'] is None for r in rows[2:])
    assert rows[0]['mining_score'] is None
    assert format_score(None) == '—'
    assert format_score(0) == '0'


def test_utf16_player_name_is_decoded_without_ansi_corruption():
    method = extracted_methods('launcher_lib/utils/jizhiduqu3.py', {'get_player_name'})['get_player_name']
    raw = '上将·玩家'.encode('utf-16-le') + b'\x00\x00'
    reader = SimpleNamespace(_check_pymem=lambda: True,
                             pm=SimpleNamespace(read_bytes=lambda addr, count: raw[addr:addr + count]))
    assert method(reader, 0) == '上将·玩家'


def test_settlement_collection_preserves_all_duplicate_names():
    method = extracted_methods('launcher_lib/utils/jizhiduqu3.py',
                                {'get_gameover_player_info'})['get_gameover_player_info']
    base = 0x68D1FC
    reader = SimpleNamespace(_check_pymem=lambda: True,
        get_player_name=lambda addr: 'AI',
        pm=SimpleNamespace(base_address=0,
                           read_int=lambda addr: (addr - base) // 0x70 * 100 + (addr - base) % 0x70))
    rows = method(reader, 2)
    assert len(rows) == 2
    assert {r['player_name'] for r in rows.values()} == {'AI'}
    assert rows['AI']['score'] != rows['AI#2']['score']


def test_invalid_house_slot_does_not_hide_later_players():
    method = extracted_methods('launcher_lib/utils/jizhiduqu3.py',
                                {'get_player_AI_address'})['get_player_AI_address']
    def house(address):
        if address == 0x20000:
            raise RuntimeError('stale house')
        return True, True, False, 0, 0x40000, 'Americans', 'Player', 1, 'Me'
    pointers = {0: 0x20000, 4: 0, 8: 0x30000}
    reader = SimpleNamespace(_check_pymem=lambda: True,
        address_list={'object': 0}, get_value_by_pointer_chain=lambda *args: 0,
        get_current_player_country=house,
        pm=SimpleNamespace(base_address=0, read_int=lambda addr: pointers.get(addr, 0)))
    assert list(method(reader)) == [0x30000]


def test_missing_scores_render_as_unknown_without_format_errors():
    methods = extracted_methods('launcher_lib/ui/playerinfo_system.py', {'_render_player_score_rows'})
    render = methods['_render_player_score_rows']
    render.__globals__['format_score'] = format_score
    row = dict.fromkeys(('build_num', 'lost_num', 'destroy_num', 'build_value', 'loss_value',
                         'kill_score', 'mining_score', 'total_score'))
    row.update(name='Me', role='玩家自己')
    html = render(None, [row])
    assert html.count('—') == 8
    assert '玩家自己' in html
