import os
import struct
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtCore, QtWidgets

from launcher_lib.ui.ai_trigger_model import AITriggerModel, parse_ai_ini, ACTIONS
from launcher_lib.ui.ai_trigger_page import AITriggerPage


def trigger(owner='usa', side=1, kind=1, team='team', support='<none>'):
    comparator = (struct.pack('<iI', 2, 3) + bytes(24)).hex()
    return f'Attack & defend,{team},{owner},4,{kind},tank,{comparator},70,10,100,1,0,{side},0,{support},1,0,1'


@pytest.fixture
def data():
    rules = {'countries': {'0': 'usa', '1': 'france', '2': 'ussr'},
             'sides': {'gdi': 'usa,france', 'nod': 'ussr'},
             'buildingtypes': {'10': 'power', '40': 'factory'},
             'tank': {'uiname': 'name:tank'}, 'power': {'name': 'Power'}, 'factory': {'name': 'Factory'}}
    ai = {'aitriggertypes': {'own': trigger(support='support'), 'shared': trigger('<all>'),
                           'other': trigger('ussr', 2), 'all': trigger('<all>', 0),
                           'disabled': trigger(), 'wrongside': trigger('usa', 2)},
          'aitriggertypesenable': {'disabled': 'no'},
          'team': {'name': 'Main', 'taskforce': 'force', 'script': 'script', 'max': '2'},
          'support': {'name': 'Support', 'taskforce': 'force', 'script': 'script'},
          'force': {'0': '3,TANK', 'group': '-1'},
          'script': {'name': 'Advance', '1': '49,0', '0': '58,196609'}}
    return ai, rules, {'name:tank': {'text': '坦克'}}


def test_country_shared_side_enable_and_conditions(data):
    model = AITriggerModel(*data)
    selected = model.for_country('USA')
    assert {t.id for t in selected} == {'own', 'shared', 'all', 'disabled', 'wrongside'}
    assert model.side_mismatch(next(t for t in selected if t.id == 'wrongside'))
    assert {t.id for t in model.for_country('france')} == {'shared', 'all'}
    assert {t.id for t in model.for_country('ussr')} == {'other', 'all'}
    assert model.condition(selected[0]) == '己方拥有 坦克 [tank] 数量 ≥ 2'
    selected[0].values[4] = '0'
    assert model.condition(selected[0]).startswith('敌方拥有')
    assert selected[0].active
    assert not next(t for t in selected if t.id == 'disabled').active
    assert selected[0].difficulties == '简单 / 困难'
    assert model.script_step('58,196609') == ('移动至友方指定建筑', 'Factory [factory]；最远')
    assert '坦克' in model.search_text(selected[0])
    assert '登记小队成功' in model.search_text(selected[0])


def test_parser_preserves_case_repeated_sections_and_legacy_chinese():
    raw = '[AITriggerTypes]\nABC=Mixed Case\n[AITriggerTypes]\nDEF=中文名称\n'
    ai = parse_ai_ini(raw.encode('gb18030'))
    assert ai['aitriggertypes'] == {'abc': 'Mixed Case', 'def': '中文名称'}


def test_page_filters_raw_links_and_missing_references(data):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    page = AITriggerPage(*data)
    page.set_country('usa')
    assert page.list.topLevelItemCount() == 5
    assert '支援小队' in page.details.toPlainText()
    assert '[support]' in page.raw.toPlainText()
    assert '3,TANK' in page.raw.toPlainText()
    page.difficulty.setCurrentIndex(2)
    assert page.list.topLevelItemCount() == 0
    page.difficulty.setCurrentIndex(0)
    page.state.setCurrentIndex(2)
    assert page.list.topLevelItemCount() == 1
    page.state.setCurrentIndex(0)
    page.set_query('坦克 最远')
    assert page.list.topLevelItemCount() == 5
    links = []
    page.unit_requested.connect(links.append)
    page._open_unit(QtCore.QUrl('unit:tank'))
    assert links == ['tank']
    page.set_query('no such trigger')
    assert page.list.topLevelItemCount() == 0
    assert page.current_trigger is None
    page.close()


def test_actual_mix_all_countries_and_trigger_chains():
    from launcher_lib.utils.basereader import MixReader
    root = Path(__file__).resolve().parents[1]
    if not (root / 'expandmd99.mix').exists():
        pytest.skip('Game MIX resources unavailable')
    mix = MixReader((root / 'expandmd99.mix').read_bytes())
    ai = parse_ai_ini(bytes(mix.read(mix.hash_map[mix.filename_to_key('aimd.ini')])))
    rules = mix.findini('rulesmd.ini')
    model = AITriggerModel(ai, rules, {})
    assert len(model.triggers) == len(ai['aitriggertypes'])
    covered = set()
    for country in rules['countries'].values():
        expected = {key for key, raw in ai['aitriggertypes'].items()
                    if raw.split(',')[2].strip().lower() == country.lower()
                    or (raw.split(',')[2].strip().lower() == '<all>'
                        and int(raw.split(',')[12]) in (0, model.side(country)))}
        actual = model.for_country(country)
        assert {t.id for t in actual} == expected
        covered.update(t.id for t in actual)
    assert covered == set(ai['aitriggertypes'])
    unknown = set()
    for t in model.triggers:
        assert len(t.values) == 18
        assert model.condition(t)
        assert len(bytes.fromhex(t.field(6))) == 32
        for team_id in (t.field(1), t.field(14)):
            if team_id.lower() == '<none>':
                continue
            team = model.section(team_id)
            assert team, (t.id, team_id)
            for field in ('taskforce', 'script'):
                assert model.section(team[field]), (t.id, field, team[field])
            for key, value in model.section(team['script']).items():
                if key.isdigit():
                    action, detail = model.script_step(value)
                    assert action and detail
                    if int(value.split(',')[0]) not in ACTIONS:
                        unknown.add(int(value.split(',')[0]))
    # Action 65 is a game extension with no verified public definition.
    # Keep its number and parameters visible, rather than invent semantics.
    assert unknown <= {65}


def test_window_modes_country_selection_and_return_navigation(data):
    from launcher_lib.ui.tech_tree_viewer import TechTreeWindow
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    ai, rules, csf = data
    window = TechTreeWindow(rules, csf, ai_rules=ai)
    window.resize(1280, 800)
    window.show()
    app.processEvents()
    assert window.mode.currentText() == '国家科技树'
    for combo in (window.ai_page.difficulty, window.ai_page.state):
        assert type(combo) is type(window.country)
        assert combo.styleSheet() == window.country.styleSheet()
        assert combo.height() == window.country.height()
    assert window.tree_page.layout().itemAt(0).layout().indexOf(window.mode) < window.tree_page.layout().itemAt(0).layout().indexOf(window.country)
    window.mode.setCurrentIndex(1)
    assert window.ai_page.isVisible() and not window.scroll.isVisible()
    assert window.ai_page.list.topLevelItemCount() == 5
    window.ai_page._open_unit(QtCore.QUrl('unit:tank'))
    assert window.pages.currentWidget() is window.detail
    window.detail.back_requested.emit()
    assert window.pages.currentWidget() is window.tree_page
    assert window.mode.currentIndex() == 1
    window.country.setCurrentIndex(1)
    assert window.ai_page.list.topLevelItemCount() == 2
    window.ai_search.setText('missing')
    assert window.ai_page.list.topLevelItemCount() == 0
    window.mode.setCurrentIndex(0)
    assert window.scroll.isVisible() and window.search.isVisible()
    assert not window.ai_search.isVisible()
    window.close()
