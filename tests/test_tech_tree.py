import os
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtWidgets
import pytest

from launcher_lib.ui.tech_tree_model import country_tree


def test_country_limits_and_prerequisite_reachability():
    rules = {'countries': {'0': 'usa', '1': 'russia'},
             'sides': {'gdi': 'usa', 'nod': 'russia'},
             'general': {'prerequisitefactory': 'afactory,sfactory'},
             'buildingtypes': {str(i): uid for i, uid in enumerate(
                 ('ayard', 'syard', 'afactory', 'sfactory', 'cycle1', 'cycle2'))},
             'vehicletypes': {str(i): uid for i, uid in enumerate(
                 ('common', 'exclusive', 'forbidden', 'enemy', 'locked'))}}
    rules.update({uid: {'owner': 'usa,russia', 'techlevel': '1'}
                  for kind in ('buildingtypes', 'vehicletypes') for uid in rules[kind].values()})
    rules['ayard'].update(owner='usa', techlevel='-1', constructionyard='yes')
    rules['syard'].update(owner='russia', techlevel='-1', constructionyard='yes')
    rules['afactory']['prerequisite'] = 'ayard'
    rules['sfactory']['prerequisite'] = 'syard'
    rules['common']['prerequisite'] = 'factory'
    rules['exclusive']['requiredhouses'] = 'russia'
    rules['forbidden']['forbiddenhouses'] = 'usa'
    rules['enemy']['prerequisite'] = 'sfactory'
    rules['locked']['prerequisite'] = 'unitlock'
    rules['cycle1']['prerequisite'] = 'cycle2'
    rules['cycle2']['prerequisite'] = 'cycle1'
    ids = {uid for uid, _, _ in country_tree(rules, 'usa')}
    assert ids == {'afactory', 'common'}
    rules['common']['deploysinto'] = 'sfactory'
    assert 'enemy' in {uid for uid, _, _ in country_tree(rules, 'usa')}


def test_tech_levels_are_shared_and_include_fractional_building_tiers():
    from launcher_lib.ui.waw_database import WAWDatabaseWindow, UnitAttributeCard

    rules = {'general': {
        'prerequisitepower': 'gapowr',
        'prerequisiteradar': 'gaairc',
        'prerequisitetech': 'gatech',
    }}
    context = SimpleNamespace(rulesmd_value=rules)
    tiers = WAWDatabaseWindow._build_tech_level_map(context)

    assert tiers['gapowr'] == 'T1'
    assert tiers['garefn'] == 'T1'
    assert tiers['gadept'] == 'T1.5'
    assert tiers['gaairc'] == 'T2'
    assert tiers['gatech'] == 'T3'
    assert tiers['gaspysat'] == 'T3'
    assert tiers['garobo'] == 'T3.5'
    assert tiers['gaorep'] == 'T5'
    assert tiers['gahigh'] == 'T5'
    assert tiers['natemp'] == 'T5'
    assert UnitAttributeCard._compute_unit_tech_level('gatech', {'techlevel': '1'}, rules, tiers) == 'T3'
    assert UnitAttributeCard._compute_unit_tech_level('unit', {'prerequisite': 'gadept,gatech'}, rules, tiers) == 'T3'


def test_country_specific_tech_level_overrides():
    from tools.tech_tree_viewer import tech_levels_for_country

    rules = {'general': {}, 'buildingtypes': {}}
    assert tech_levels_for_country(rules, 'russians')['naradr'] == 'T2'
    assert tech_levels_for_country(rules, 'alliance')['gadeptjp'] == 'T1'
    assert tech_levels_for_country(rules, 'alliance')['nanos'] == 'T1.5'
    assert tech_levels_for_country(rules, 'australasia')['gadept'] == 'T1.5'
    assert tech_levels_for_country(rules, 'americans')['gadept'] == 'T1.5'


def test_pdf_gate_tiers_for_special_capstones():
    from tools.tech_tree_viewer import tech_levels_for_country
    rules = {'general': {}, 'buildingtypes': {}}
    us = tech_levels_for_country(rules, 'americans')
    assert us['gatech'] == 'T3'
    assert us['garobo'] == 'T3.5'
    assert us['alliedcalab'] == 'T4'
    assert us['gaorep'] == 'T5'
    assert tech_levels_for_country(rules, 'caucasus')['narepair'] == 'T5'
    assert tech_levels_for_country(rules, 'yurimoon')['yrcc'] == 'T5'
    assert tech_levels_for_country(rules, 'russians')['naab'] == 'T2'
    german = tech_levels_for_country(rules, 'germans')
    assert german['gatnksch1'] == 'T4'
    assert german['htnkd'] == 'T5'
    british = tech_levels_for_country(rules, 'british')
    assert british['ukltnkf'] == 'T1'
    assert british['ukhtnkf'] == 'T2'
    assert british['ukmtnkf'] == 'T3'
    assert tech_levels_for_country(rules, 'russians')['tesla'] == 'T2'
    assert tech_levels_for_country(rules, 'arabs')['jihad'] == 'T2'
    assert tech_levels_for_country(rules, 'confederation')['aate'] == 'T3'
    assert tech_levels_for_country(rules, 'confederation')['nakash'] == 'T3.5'


def test_west_pacific_repair_branch_keeps_support_vehicle_fractional_tier():
    from tools.tech_tree_viewer import tech_levels_for_country
    levels = tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'alliance')
    assert levels['gadeptjp'] == 'T1'
    assert levels['nanos'] == 'T1.5'


def test_canadian_copy_factory_is_pdf_t5():
    from tools.tech_tree_viewer import tech_levels_for_country
    assert tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'canadians')['gaauto'] == 'T5'
    assert tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'canadians')['ccomand'] == 'T2'


def test_brasil_and_danube_capstones_follow_pdf():
    from tools.tech_tree_viewer import tech_levels_for_country
    rules = {'general': {}, 'buildingtypes': {}}
    assert tech_levels_for_country(rules, 'brasil')['gacamp'] == 'T5'
    assert tech_levels_for_country(rules, 'brasil')['engineer'] == 'T2'
    assert tech_levels_for_country(rules, 'danube')['gainc'] == 'T5'
    dan = tech_levels_for_country(rules, 'danube')
    assert dan['gareina2'] == dan['gareinl2'] == 'T1'
    assert dan['gareinh2'] == 'T2' and dan['gareink2'] == 'T3' and dan['gareinf2'] == 'T4'


def test_ukraine_special_airbase_and_flag_follow_pdf():
    from tools.tech_tree_viewer import tech_levels_for_country
    levels = tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'ukraine')
    assert levels['ukrflag'] == 'T2'
    assert levels['naab'] == 'T4'
    assert levels['ats'] == levels['ukf'] == levels['zepukr'] == 'T2'
    assert levels['kuby'] == 'T3'
    assert levels['naplus'] == 'T3' and levels['naindp'] == 'T4'
    assert levels['namisl'] == levels['ldml'] == levels['zepcarrier'] == 'T4'


def test_australasia_air_and_robot_variants_follow_pdf():
    from tools.tech_tree_viewer import tech_levels_for_country
    levels = tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'australasia')
    assert levels['jumpjet'] == 'T2'
    assert levels['aarobon'] == levels['robo2n'] == 'T1'
    assert levels['serobon'] == 'T3'


def test_nordic_sboat_is_pdf_t3():
    from tools.tech_tree_viewer import tech_levels_for_country
    assert tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'nordiceurope')['sboat'] == 'T3'
    assert tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'demoafrica')['prisba'] == 'T3'
    lap = tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'laplata')
    assert lap['svship'] == 'T3' and lap['naindp'] == 'T4'
    siam = tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'siam')
    assert siam['napowrup'] == 'T3.5' and siam['shk'] == 'T4' and siam['nanrct'] == 'T3'


def test_free_europe_variants_follow_pdf():
    from tools.tech_tree_viewer import tech_levels_for_country
    levels = tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'freeeuro')
    assert levels['asshp2'] == 'T2'
    assert levels['gatekefr'] == levels['autofv'] == 'T4'
    arash = tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'arash')
    assert arash['aaweap'] == arash['cdk'] == arash['dredara'] == 'T4'
    assert tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'caucasus')['natnkbnkb'] == 'T1'
    levels = tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'asians')
    assert levels['nanrct'] == 'T3'
    assert levels['cbtr90'] == 'T1'
    assert levels['cdog'] == 'T3.5'
    assert levels['naautok'] == levels['naautom'] == levels['naautov'] == 'T3.5'
    assert levels['naauto'] == levels['naautoall'] == 'T5'


def test_revolution_europe_variants_follow_pdf():
    from tools.tech_tree_viewer import tech_levels_for_country
    levels = tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'revoeuro')
    assert levels['tnkhtk'] == levels['ssshp2'] == 'T2'
    assert levels['mshtk'] == 'T1'
    assert levels['eashop'] == levels['naoild'] == levels['natek'] == levels['autohtk'] == 'T4'
    assert levels['herorevo'] == 'T5'


def test_south_africa_upgrade_tiers_follow_pdf():
    from tools.tech_tree_viewer import tech_levels_for_country
    levels = tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'africans')
    assert levels['dtruckup'] == 'T1'
    assert levels['daatnkup'] == 'T2'
    assert levels['rocketlup'] == 'T3'


def test_exported_tree_and_detail_tiers_are_identical():
    import json
    path = Path(__file__).resolve().parents[1] / '.tmp' / 'tech-tree-audit' / 'current_countries.json'
    if not path.exists():
        pytest.skip('audit export not generated')
    countries = json.loads(path.read_text(encoding='utf-8'))
    mismatches = [(c['id'], e['id'], e['tree_tier'], e['detail_tier'])
                  for c in countries for e in c['entries']
                  if e['tree_tier'] != e['detail_tier']]
    assert not mismatches


def test_real_game_icons_countries_and_database_details(tmp_path, caplog):
    from tools.tech_tree_viewer import load_game_resources, build_tree, TechTreeWindow
    from launcher_lib.ui.waw_database import WAWDatabaseWindow, UnitAttributeCard
    root = Path(__file__).resolve().parents[1]
    if not (root / 'expandmd99.mix').exists():
        pytest.skip('Game MIX assets not installed')
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    rules, csf, art, mix95, cameo, cameomd, lang, sequence, pal, vpl = load_game_resources(root)
    context = SimpleNamespace(rulesmd_value=rules, csf_value=csf, artmd_value=art,
        mix95=mix95, mix_cameo=cameo, mix_cameomd=cameomd, mix_sequence_list=sequence,
        unittem_pal=pal, voxels_vpl=vpl, _icon_cache={}, _model_cache={})
    from launcher_lib.utils.basereader import MixReader
    from launcher_lib.utils.mix_resources import MixAudioLibrary
    context.sound_rules = MixReader((root / 'expandmd99.mix').read_bytes()).findini('soundmd.ini')
    context.audio_library = MixAudioLibrary(lang)
    loader = lambda uid: WAWDatabaseWindow._get_unit_icon(context, uid)
    countries = {}
    for country in rules['countries'].values():
        if country in ('neutral', 'special'):
            continue
        tree = build_tree(rules, country, csf)
        countries[country] = {uid for row in tree.values() for cell in row for uid, _, _ in cell}
        assert countries[country], country
        for uid in countries[country]:
            info = rules[uid]
            assert country not in info.get('forbiddenhouses', '').split(',')
            assert not info.get('requiredhouses') or country in info['requiredhouses'].split(',')
    assert countries['americans'] != countries['russians']
    assert 'gapowr' in countries['americans']
    assert 'napowr' not in countries['americans']
    assert loader('gapowr') is not None
    window = TechTreeWindow(rules, csf, flags=str(root / 'image/flag'),
                            icon_loader=loader, database_context=context)
    window.show()
    app.processEvents()
    window.grab().save(str(tmp_path / 'tree.png'))
    window.open_detail('gapowr')
    app.processEvents()
    assert isinstance(window.detail.card, UnitAttributeCard)
    assert window.pages.currentWidget() is window.detail
    window.grab().save(str(tmp_path / 'detail.png'))
    window.open_detail('ae1')
    app.processEvents()
    media = window.detail.media
    assert 'walk' in media.actions
    from launcher_lib.ui.tech_tree_media import EXCLUDED_ACTIONS
    assert not EXCLUDED_ACTIONS.intersection(media.actions)
    assert len(media.action_buttons) == len(media.actions)
    assert not media.findChildren(QtWidgets.QComboBox)
    media.action_buttons['walk'].click()
    assert len(media.frames) == 8
    assert all(len(frames) == 6 for frames in media.frames)
    assert media.frames[1][0] == media.frames[0][0] + 6
    media.advance()
    assert media.frame_number == 1
    for _ in range(5):
        media.advance()
    assert media.frame_number == 0
    assert not media.preview.pixmap().isNull()
    assert not media.static_preview.pixmap().isNull()
    assert len(media.sound_buttons) > 1
    sample, sound_button = media.sound_buttons[0]
    assert context.audio_library.wav_bytes(sample).startswith(b'RIFF')
    sound_button.click()
    assert Path(media.buffer.fileName()).read_bytes().startswith(b'RIFF')
    from PyQt5.QtTest import QTest
    from PyQt5.QtMultimedia import QMediaPlayer
    QTest.qWait(400)
    assert media.player.error() == QMediaPlayer.NoError, media.player.errorString()
    assert media.player.duration() > 0
    assert media.timer.isActive()
    media.action_buttons['fireup'].click()
    assert media.action_buttons['fireup'].isChecked()
    assert not media.action_buttons['walk'].isChecked()
    assert media.frame_number == 0
    assert window.detail.card.findChildren(QtWidgets.QTableWidget)
    window.grab().save(str(tmp_path / 'infantry.png'))
    window.resize(760, 600)
    app.processEvents()
    window.grab().save(str(tmp_path / 'narrow.png'))
    window.country.setCurrentIndex(8)
    assert window.pages.currentWidget() is window.tree_page
    assert not media.timer.isActive()
    window.open_detail('atg')
    app.processEvents()
    from PyQt5 import QtCore, QtGui
    viewer = media.vxl_view
    assert media.has_vxl
    assert not media.animation_controls.isVisible()
    assert not viewer.pixmap.isNull()
    original = viewer.pixmap.toImage()
    QTest.mousePress(viewer, QtCore.Qt.LeftButton, pos=QtCore.QPoint(100, 100))
    event = QtGui.QMouseEvent(QtCore.QEvent.MouseMove, QtCore.QPointF(170, 130),
                             QtCore.Qt.NoButton, QtCore.Qt.LeftButton, QtCore.Qt.NoModifier)
    app.sendEvent(viewer, event)
    QTest.mouseRelease(viewer, QtCore.Qt.LeftButton, pos=QtCore.QPoint(170, 130))
    QTest.qWait(100)
    assert viewer.yaw == 49
    assert viewer.pitch == 15
    assert viewer.pixmap.toImage() != original
    wheel = QtGui.QWheelEvent(QtCore.QPointF(100, 100), QtCore.QPointF(100, 100),
        QtCore.QPoint(), QtCore.QPoint(0, 120), QtCore.Qt.NoButton,
        QtCore.Qt.NoModifier, QtCore.Qt.NoScrollPhase, False)
    app.sendEvent(viewer, wheel)
    assert viewer.zoom > 1
    window.grab().save(str(tmp_path / 'vxl-narrow.png'))
    window.resize(1180, 760)
    app.processEvents()
    window.grab().save(str(tmp_path / 'vxl.png'))
    QTest.mouseDClick(viewer, QtCore.Qt.LeftButton)
    assert viewer.yaw == viewer.pitch == 0
    assert viewer.zoom == 1
    window.open_detail('ae1')
    assert not viewer.isVisible()
    assert media.animation_controls.isVisible()
    window.close()
    assert 'cameo.pal 未加载' not in caplog.text
    assert "has no attribute 'render_vxl'" not in caplog.text


def test_vxl_facade_delegates_to_renderer(monkeypatch):
    from launcher_lib.utils.basereader import MixReader
    from launcher_lib.utils.render.vxl_render import VxlRenderer
    assert callable(VxlRenderer.render_vxl)
    assert callable(VxlRenderer.render_vxl_fast)
    assert callable(VxlRenderer.preload_vxl_files)
    sentinel = object()
    monkeypatch.setattr(VxlRenderer, 'render_vxl', staticmethod(lambda *a, **k: sentinel))
    assert MixReader.render_vxl({}) is sentinel


def test_shp_sequence_bounds():
    from launcher_lib.ui.tech_tree_media import sequence_frames
    assert sequence_frames('8,6,6', 2, 100) == list(range(20, 26))
    assert sequence_frames('8,6,6', 2, 22) == []
    assert sequence_frames('0,0,0', 0, 100) == []
    assert sequence_frames('bad', 0, 100) == []
