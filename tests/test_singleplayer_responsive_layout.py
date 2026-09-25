import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtCore, QtGui, QtWidgets, QtTest

from launcher_lib.ui.singleplayer_window import SinglePlayerWindow
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale


@pytest.fixture
def page(monkeypatch):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    font_path = os.environ.get('WAW_TEST_FONT')
    if font_path:
        font_id = QtGui.QFontDatabase.addApplicationFont(font_path)
        family = QtGui.QFontDatabase.applicationFontFamilies(font_id)[0]
        QtGui.QFont.insertSubstitution('SimSun', family)
        app.setFont(QtGui.QFont(family))
    # Audio and disk saves are unrelated to layout and have external effects.
    monkeypatch.setattr('launcher_lib.ui.singleplayer_window.create_qt_sound_pools',
                        lambda *args, **kwargs: ([], []))
    widget = SinglePlayerWindow(preloading=True, country_mapping={
        '美国': {'id': 0}, '拉丁革命联盟': {'id': 7}, '尤里': {'id': 9},
    })
    widget.set_embedded_mode(True)
    yield app, widget
    widget.close()
    widget.deleteLater()
    app.processEvents()


@pytest.mark.parametrize('width,height', [(580, 340), (740, 440), (1000, 620), (1600, 960)])
def test_configuration_fits_and_reserves_half_for_preview(page, width, height):
    app, widget = page
    widget.resize(width, height)
    widget.apply_visual_metrics(ThemeMetrics(VisualScale(720, 96, 1.5)))
    widget.relayout_for_size(QtCore.QSize(width, height))
    widget.show()
    for _ in range(5):
        app.processEvents()
    assert widget.size() == QtCore.QSize(width, height)
    scroll = widget._configuration_scroll
    assert scroll.horizontalScrollBar().maximum() == 0
    assert scroll.verticalScrollBar().maximum() == 0
    splitter = widget._configuration_splitter
    assert splitter.orientation() == QtCore.Qt.Horizontal
    left, right = splitter.sizes()
    assert left / (left + right) == pytest.approx(.25, abs=.015)
    preview = widget.map_preview_label.parentWidget().parentWidget()
    assert widget._config_group.height() / (widget._config_group.height() + preview.height()) == pytest.approx(.5, abs=.015)
    bounds = widget._config_group.rect()
    controls = widget._config_group.findChildren(QtWidgets.QComboBox)
    controls += list(widget.option_checkboxes.values())
    controls += [widget.speed_slider, widget.funds_slider, widget.troops_slider]
    for control in controls:
        if not control.isVisible():
            continue
        rect = QtCore.QRect(control.mapTo(widget._config_group, QtCore.QPoint()), control.size())
        assert bounds.contains(rect), (type(control).__name__, rect, bounds)
        assert control.height() >= control.fontMetrics().height()
    for row in range(widget.participant_grid.rowCount()):
        cell = widget.participant_grid.cellRect(row, 0)
        assert cell.height() > 0
        if row:
            assert cell.top() > widget.participant_grid.cellRect(row - 1, 0).bottom()
    for control in controls:
        if not control.isVisible():
            continue
        if isinstance(control, QtWidgets.QComboBox):
            option = QtWidgets.QStyleOptionComboBox()
            control.initStyleOption(option)
            text_rect = control.style().subControlRect(
                QtWidgets.QStyle.CC_ComboBox, option,
                QtWidgets.QStyle.SC_ComboBoxEditField, control)
            assert control.fontMetrics().horizontalAdvance(control.currentText()) <= text_rect.width(), (control.currentText(), text_rect, control.font().pixelSize())
    capture = os.environ.get('WAW_LAYOUT_CAPTURE')
    if capture:
        widget.grab().save(os.path.join(capture, f'singleplayer-{width}x{height}.png'))


def test_resize_restores_control_metrics_and_configurable_ratios(page, monkeypatch):
    from launcher_lib.core import config
    app, widget = page
    widget.resize(740, 440)
    widget.show()
    for _ in range(5):
        app.processEvents()
    small = widget.player_country_combo.size(), widget.player_country_combo.font().pixelSize()
    for width, height in ((1600, 960), (740, 440)):
        widget.resize(width, height)
        for _ in range(5):
            app.processEvents()
        if width == 1600:
            assert widget.player_country_combo.height() > small[0].height()
            assert widget.player_country_combo.font().pixelSize() > small[1]
    assert (widget.player_country_combo.size(), widget.player_country_combo.font().pixelSize()) == small
    monkeypatch.setattr(config, 'SINGLEPLAYER_MAP_WIDTH_RATIO', .30)
    monkeypatch.setattr(config, 'SINGLEPLAYER_SETTINGS_HEIGHT_RATIO', .60)
    widget.relayout_for_size(widget.size())
    for _ in range(5):
        app.processEvents()
    left, right = widget._configuration_splitter.sizes()
    assert left / (left + right) == pytest.approx(.30, abs=.015)
    assert widget._config_group.height() / (widget._config_group.height() + widget._preview_group.height()) == pytest.approx(.60, abs=.015)


def test_observer_long_names_and_native_controls_remain_usable(page):
    app, widget = page
    widget.resize(740, 440)
    widget.show()
    widget.player_country_combo.setCurrentText('拉丁革命联盟')
    for _ in range(5):
        app.processEvents()
    checkbox = widget.option_checkboxes['观察者']
    QtTest.QTest.mouseClick(checkbox, QtCore.Qt.LeftButton)
    for _ in range(5):
        app.processEvents()
    assert widget._observer_mode_active
    assert widget.first_slot_stack.currentWidget() is widget.first_ai_slot_combo
    for row in widget.ai_rows:
        for control in row.values():
            rect = QtCore.QRect(control.mapTo(widget._config_group, QtCore.QPoint()), control.size())
            assert widget._config_group.rect().contains(rect)
    for slider, label in ((widget.speed_slider, widget.speed_value_label),
                          (widget.funds_slider, widget.funds_value_label),
                          (widget.troops_slider, widget.troops_value_label)):
        QtTest.QTest.mouseClick(slider, QtCore.Qt.LeftButton,
                               pos=QtCore.QPoint(slider.width() - 1, slider.height() // 2))
        assert slider.value() == slider.maximum()
        assert label.fontMetrics().horizontalAdvance(label.text()) <= label.contentsRect().width()
    widget._settings_btn.click()
    assert widget._root_stack.currentWidget() is widget._random_settings
    widget._random_settings.close_requested.emit()
    assert widget._root_stack.currentIndex() == 0


def test_fixed_random_map_mode_syncs_filter_and_participant_capacity(page):
    _app, widget = page
    widget._get_map_preview = lambda _section: None
    widget.map_list = [
        {'section': 'six', 'name': 'Six', 'minplayers': 6, 'maxplayers': 6,
         'gamemodes': []},
        {'section': 'eight', 'name': 'Eight', 'minplayers': 8, 'maxplayers': 8,
         'gamemodes': []},
    ]
    widget._populate_map_list_widget(None, None)
    widget.map_list_widget.setCurrentRow(1)
    widget._on_map_selected(1)

    widget._random_settings.map_random_mode = '6'
    widget._on_map_random_toggled(QtCore.Qt.Checked)

    assert widget.player_filter_combo.currentData() == 6
    assert not widget.player_filter_combo.isEnabled()
    assert [entry['section'] for entry in widget.filtered_maps] == ['six']
    assert sum(row['slot'].isEnabled() for row in widget.ai_rows) == 5
    assert widget._current_maxplayers == 6


def test_unrestricted_random_maps_use_configured_player_count(page, monkeypatch):
    _app, widget = page
    widget._get_map_preview = lambda _section: None
    widget.map_list = [
        {'section': 'two', 'name': 'Two', 'minplayers': 2, 'maxplayers': 2,
         'gamemodes': []},
        {'section': 'four', 'name': 'Four', 'minplayers': 4, 'maxplayers': 4,
         'gamemodes': []},
        {'section': 'eight', 'name': 'Eight', 'minplayers': 8, 'maxplayers': 8,
         'gamemodes': []},
    ]
    widget._populate_map_list_widget(None, None)
    widget._random_settings.map_random_mode = 'all'
    widget._on_map_random_toggled(QtCore.Qt.Checked)

    assert widget.player_filter_combo.currentData() is None
    assert not widget.player_filter_combo.isEnabled()
    assert [entry['section'] for entry in widget.filtered_maps] == [
        'two', 'four', 'eight']
    assert sum(row['slot'].isEnabled() for row in widget.ai_rows) == 7
    for row in widget.ai_rows[:3]:
        row['slot'].setCurrentIndex(1)
    assert widget._random_map_required_players() == 4

    candidate_sections = []

    def choose(candidates):
        candidate_sections.extend(entry['section'] for entry in candidates)
        return candidates[0]

    monkeypatch.setattr('random.choice', choose)
    assert widget._pick_random_map()
    assert candidate_sections == ['four', 'eight']
    assert widget.filtered_maps[widget.map_list_widget.currentRow()]['section'] == 'four'


@pytest.mark.parametrize('physical_width,physical_height,dpr', [
    (1920, 1080, 1.5), (2560, 1600, 1.5), (1366, 768, 1),
    (1920, 1080, 2), (3840, 2160, 2), (2560, 1080, 1.25),
])
def test_real_embedding_in_default_half_area_window(page, physical_width, physical_height, dpr):
    from WAWlauncher import Window
    from launcher_lib.core.game_mixin import GameMixin

    app, widget = page

    class Screen:
        def availableGeometry(self):
            return QtCore.QRect(0, 0, round(physical_width / dpr), round(physical_height / dpr) - 32)

    class Host(QtWidgets.QWidget, GameMixin):
        def screen(self):
            return Screen()

    host = Host()
    Window._apply_fixed_screen_size(host)
    initial = host.size()
    host._singleplayer_window = widget
    host._embedded_singleplayer = False
    host._singleplayer_embed_page = QtWidgets.QWidget()
    host._singleplayer_embed_layout = QtWidgets.QVBoxLayout(host._singleplayer_embed_page)
    host._singleplayer_embed_layout.setContentsMargins(0, 0, 0, 0)
    host._main_stack = QtWidgets.QStackedWidget()
    host._main_stack.addWidget(QtWidgets.QWidget())
    host._main_stack.addWidget(host._singleplayer_embed_page)
    layout = QtWidgets.QVBoxLayout(host)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(host._main_stack)
    host._embed_singleplayer()
    host.show()
    for _ in range(5):
        app.processEvents()
    assert host.size() == initial
    available = host.screen().availableGeometry().size()
    assert initial.width() * initial.height() / (available.width() * available.height()) == pytest.approx(.5, abs=.005)
    assert widget._configuration_page.size() == widget._configuration_scroll.viewport().size()
    assert widget._preview_group.height() >= widget._config_group.height() - 2
    assert widget._configuration_scroll.verticalScrollBar().maximum() == 0
    assert widget._configuration_scroll.horizontalScrollBar().maximum() == 0
    host.close()
    widget.setParent(None)
    host.deleteLater()
