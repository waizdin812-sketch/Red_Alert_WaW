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


def test_infiltration_unlocks_are_not_normal_tech_tree_entries():
    rules = {
        'infantrytypes': {
            '0': 'normal', '1': 'infiltrator', '2': 'ccomand',
            '3': 'civan', '4': 'cyuri',
        },
        'normal': {'owner': 'usa', 'techlevel': '1'},
        'infiltrator': {'owner': 'usa', 'techlevel': '1', 'infiltrate': 'yes'},
        'ccomand': {'owner': 'usa', 'techlevel': '1', 'requiresstolenalliedtech': 'yes'},
        'civan': {'owner': 'usa', 'techlevel': '1', 'requiresstolensoviettech': 'yes'},
        'cyuri': {'owner': 'usa', 'techlevel': '1', 'requiresstolenthirdtech': 'yes'},
    }

    assert {uid for uid, _, _ in country_tree(rules, 'usa')} == {'normal'}


def test_armored_katyusha_is_not_a_soviet_production_entry():
    rules = {
        'vehicletypes': {'0': 'pzkts', '1': 'pzktsat', '2': 'katyusha'},
        'pzkts': {'owner': 'russians', 'techlevel': '6'},
        'pzktsat': {'owner': 'russians', 'techlevel': '6',
                    'prerequisite': 'unitlock'},
        'katyusha': {'owner': 'russians', 'techlevel': '6'},
    }
    assert {uid for uid, _, _ in country_tree(rules, 'russians')} == {'katyusha'}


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
    assert UnitAttributeCard._compute_unit_tech_level(
        'gaorep', {'prerequisite': 'alliedcalab,gacnst', 'techlevel': '10'}, rules, tiers
    ) == 'T5'


def test_shared_pdf_tiers_are_global_not_country_overrides():
    from launcher_lib.ui.tech_tree_viewer import tech_levels_for_country

    rules = {'general': {}, 'buildingtypes': {}}
    assert tech_levels_for_country(rules, 'russians')['naradr'] == 'T2'
    assert tech_levels_for_country(rules, 'alliance')['gadeptjp'] == 'T1.5'
    assert tech_levels_for_country(rules, 'alliance')['nanos'] == 'T1.5'


def test_known_fractional_and_corrected_technology_tiers():
    from launcher_lib.ui.tech_tree_viewer import tech_levels_for_country
    tiers = tech_levels_for_country({'general': {}, 'buildingtypes': {}}, 'russia')
    assert tiers['naairc'] == 'T2.5'
    assert tiers['napsis'] == 'T3.5'
    assert all(tiers[uid] == 'T3.5' for uid in ('napara', 'napara1', 'napara2', 'napara3',
                                                  'napara4', 'napara5', 'napara6', 'napara7',
                                                  'napara8', 'napara9'))
    assert tiers['gaorep'] == 'T5'
    assert tiers['latflag'] == 'T5'
    assert tiers['gainc'] == 'T5'
    assert tiers['gacamp'] == 'T5'
    assert tiers['ukrflag'] == 'T2'
    assert tiers['nakash'] == 'T5'
    assert tiers['nakash2'] == 'T5'
    assert tiers['nakash3'] == 'T5'


def test_latin_missile_silo_is_t5_in_the_country_tree():
    from launcher_lib.ui.tech_tree_viewer import build_tree, load_game_resources

    root = Path(__file__).resolve().parents[1]
    if not (root / 'expandmd99.mix').exists():
        pytest.skip('Game MIX assets not installed')
    rules, csf, *_ = load_game_resources(root)
    tree = build_tree(rules, 'confederation', csf)
    assert any(uid == 'nakash'
               for column in tree['T5'] for uid, _, _ in column)


def test_pdf_gate_tiers_for_special_capstones():
    from launcher_lib.ui.tech_tree_viewer import tech_levels_for_country
    rules = {'general': {}, 'buildingtypes': {}}
    us = tech_levels_for_country(rules, 'americans')
    assert us['gatech'] == 'T3'
    assert us['garobo'] == 'T3.5'
    assert us['alliedcalab'] == 'T4'
    assert us['gaorep'] == 'T5'
    assert tech_levels_for_country(rules, 'caucasus')['narepair'] == 'T5'
    assert tech_levels_for_country(rules, 'yurimoon')['yrcc'] == 'T5'
    assert tech_levels_for_country(rules, 'russians')['naab'] == 'T2.5'
    assert tech_levels_for_country(rules, 'germans')['gatnksch1'] == 'T5'


def test_north_african_efficiency_amplifier_is_t4():
    from launcher_lib.ui.tech_tree_viewer import build_tree

    rules = {
        'buildingtypes': {
            '0': 'nacnst', '1': 'natech', '2': 'naplus',
        },
        'nacnst': {
            'owner': 'africans', 'constructionyard': 'yes', 'uiname': 'name:gacnst',
        },
        'natech': {
            'owner': 'africans', 'prerequisite': 'nacnst', 'techlevel': '1',
            'uiname': 'name:natech',
        },
        'naplus': {
            'owner': 'africans', 'prerequisite': 'natech,nacnst',
            'techlevel': '10', 'uiname': 'name:naplus',
        },
    }

    tree = build_tree(rules, 'africans', {})
    assert any(uid == 'naplus' for column in tree['T4'] for uid, _, _ in column)
    assert not any(uid == 'naplus' for column in tree['T5'] for uid, _, _ in column)


def test_requested_shared_gate_tiers_and_t6():
    from launcher_lib.ui.tech_tree_viewer import tech_levels_for_country
    rules = {'general': {}, 'buildingtypes': {}}
    levels = tech_levels_for_country(rules, 'americans')
    assert levels == tech_levels_for_country(rules, 'ukraine')
    assert levels['gadeptjp'] == 'T1.5'
    assert all(levels['gatnksch' + str(i)] == 'T5' for i in range(1, 6))
    assert levels['gaauto'] == 'T5'
    assert levels['gatimef'] == 'T6'
    assert levels['eahosp'] == 'T3.5'
    assert levels['herofree'] == levels['herorevo'] == 'T4'
    assert all(levels[uid] == 'T2.5' for uid in ('naab', 'mk', 'mka', 'mkb'))
    assert levels['naplus'] == 'T4'
    assert levels['naindp'] == 'T5'
    assert levels['naindplt'] == 'T5'
    assert levels['jumpjet'] == 'T3'


def test_tech_tree_top_controls_are_compact_and_use_crisp_arrow():
    from launcher_lib.ui.tech_tree_viewer import (SETTINGS_COMBO_STYLE,
                                        SETTINGS_SEARCH_STYLE,
                                        TechTreeComboBox)

    assert 'min-height: 30px' in SETTINGS_COMBO_STYLE
    assert 'min-height: 30px' in SETTINGS_SEARCH_STYLE
    assert 'image: url' not in SETTINGS_COMBO_STYLE
    assert 'QComboBox::down-arrow' in SETTINGS_COMBO_STYLE
    assert 'image: none' in SETTINGS_COMBO_STYLE
    assert TechTreeComboBox.paintEvent is not QtWidgets.QComboBox.paintEvent


def test_tech_tree_tier_rows_have_decorative_separators():
    from launcher_lib.ui.tech_tree_viewer import LEVELS, TechTreeWindow, TIER_SEPARATOR_BEFORE

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    separators = [TechTreeWindow._make_tier_separator(level)
                  for level in LEVELS[1:]]

    assert TIER_SEPARATOR_BEFORE == frozenset(LEVELS[1:])
    assert [line.property('beforeTier') for line in separators] == list(LEVELS[1:])
    assert all(line.objectName() == 'TechTierSeparator' for line in separators)
    assert all(line.height() == 2 for line in separators)
    assert all('qlineargradient' in line.styleSheet() for line in separators)


def test_detail_prerequisites_deduplicate_same_name_and_prefer_buildable():
    from launcher_lib.ui.tech_tree_viewer import _buildable_prerequisite_options

    rules = {
        'fakefactory': {'techlevel': '-1', 'uiname': 'name:factory'},
        'realfactory': {'techlevel': '2', 'uiname': 'name:factory'},
        'other': {'techlevel': '1', 'uiname': 'name:other'},
    }
    csf = {'name:factory': {'text': '盟军战车工厂'},
           'name:other': {'text': '其他建筑'}}

    assert _buildable_prerequisite_options(
        ['fakefactory', 'realfactory', 'other'], rules, csf
    ) == ['realfactory', 'other']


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
    from launcher_lib.ui.tech_tree_viewer import load_game_resources, build_tree, TechTreeWindow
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
    assert not media.static_preview.source.isNull()
    assert window.detail.card._model_container.isHidden()
    assert abs(viewer.width() - media.audio_controls.width()) <= 1
    original = viewer.pixmap.toImage()
    QTest.mousePress(viewer, QtCore.Qt.LeftButton, pos=QtCore.QPoint(100, 100))
    initial_yaw = viewer.yaw
    event = QtGui.QMouseEvent(QtCore.QEvent.MouseMove, QtCore.QPointF(170, 130),
                             QtCore.Qt.NoButton, QtCore.Qt.LeftButton, QtCore.Qt.NoModifier)
    app.sendEvent(viewer, event)
    QTest.mouseRelease(viewer, QtCore.Qt.LeftButton, pos=QtCore.QPoint(170, 130))
    QTest.qWait(100)
    assert viewer.yaw == pytest.approx((initial_yaw - 49) % 360)
    assert viewer.pitch == -15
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
    from launcher_lib.ui.tech_tree_media import sequence_frames, sequence_facings
    assert sequence_frames('8,6,6', 2, 100) == list(range(20, 26))
    assert sequence_frames('8,6,6', 2, 22) == []
    assert sequence_frames('0,0,0', 0, 100) == []
    assert sequence_frames('bad', 0, 100) == []
    assert sequence_facings('8,6,6') == 8
    assert sequence_facings('0,1,1') == 8
    assert sequence_facings('56,15,0,s') == 1
    assert sequence_frames('8,6,6', 6, 100) == list(range(44, 50))
    assert sequence_frames('8,6,6', 7, 100) == list(range(50, 56))


def test_single_facing_keeps_the_same_unit_scale():
    from launcher_lib.ui.tech_tree_media import UnitMediaPanel
    from PyQt5 import QtCore

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    media = UnitMediaPanel()
    frame = {'x': 2, 'y': 2, 'width': 2, 'height': 2, 'pixels': bytes([1] * 4)}
    media.shp = {'canvas_width': 8, 'canvas_height': 8, 'frames': [frame] * 9}
    media.context = SimpleNamespace(unittem_pal=[0, 0, 0, 255, 0, 0] + [0] * 762)
    media.actions = {'ready': '0,1,1', 'idle1': '8,1,0'}
    media.preview.resize(240, 240)
    media.select_action('ready')
    assert len(media.frames) == 8
    source_size = media.preview.source.size()
    displayed_size = media.preview.pixmap().size()
    media.select_action('idle1')
    assert len(media.frames) == 1
    assert media.preview.source.size() == source_size
    assert media.preview.pixmap().size() == displayed_size
    image = media.preview.source.toImage()
    assert image.pixelColor(0, 0).alpha() == 0
    assert image.pixelColor(2, 2) == QtCore.Qt.red
    media.stop()
    media.deleteLater()
    app.processEvents()


def test_media_panel_uses_preview_row_above_animation_and_audio():
    from launcher_lib.ui.tech_tree_media import UnitMediaPanel

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    media = UnitMediaPanel()

    assert media.top_layout.indexOf(media.static_frame) >= 0
    assert media.static_preview.parentWidget() is media.static_frame
    assert media.bottom_layout.indexOf(media.vxl_view) >= 0
    assert media.bottom_layout.indexOf(media.animation_controls) >= 0
    assert media.bottom_layout.indexOf(media.audio_controls) >= 0
    assert media.top_row.parentWidget() is media.display_row
    assert media.bottom_row.parentWidget() is media.display_row
    assert media.display_row.layout().stretch(0) == media.display_row.layout().stretch(1)
    media.resize(800, 600)
    media._apply_media_orientation()
    assert media.display_row.minimumHeight() == 450
    assert media.preview.parentWidget() is media.animation_controls
    assert media.action_scroll.parentWidget() is media.animation_controls

    media.vxl_view.hide()
    media.show()
    for width in (1000, 640):
        media.resize(width, 680)
        app.processEvents()
        assert media.static_preview.width() == media.static_preview.height()
        assert abs(media.static_preview.geometry().center().x()
                   - media.static_frame.rect().center().x()) <= 1
        assert abs(media.animation_controls.width() - media.audio_controls.width()) <= 1
    media.close()

    media.deleteLater()
    app.processEvents()
