import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtWidgets, QtGui

from launcher_lib.core import config as launcher_config
from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
from launcher_lib.ui.playerinfo_system import PlayinfoSystem
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale
from launcher_lib.ui.responsive_sections import ResponsiveSections
from launcher_lib.ui.record_layout import ResponsiveScoreTable


@pytest.fixture(scope='module')
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def room(app, monkeypatch):
    monkeypatch.setattr(MultiPlayerWindow, '_start_room_discovery', lambda self: None)
    monkeypatch.setattr(MultiPlayerWindow, '_check_audio_allow', lambda self: False)
    monkeypatch.setattr('launcher_lib.ui.multiplayer_window.create_qt_sound_pools',
                        lambda *a, **k: ([], []))
    page = MultiPlayerWindow()
    monkeypatch.setattr(MultiPlayerWindow, 'showEvent', lambda self, event: QtWidgets.QWidget.showEvent(self, event))
    monkeypatch.setattr(MultiPlayerWindow, '_start_ping_timer', lambda self: None)
    monkeypatch.setattr(MultiPlayerWindow, '_run_cpu_benchmark', lambda self: None)
    page._net_check_timer.stop()
    page._stacked.setCurrentWidget(page._room_page)
    page._is_host = True
    page._is_in_room = True
    page._refresh_player_grid()
    yield page
    page.hide()
    page.deleteLater()


@pytest.fixture
def records(app, monkeypatch):
    monkeypatch.setattr(PlayinfoSystem, 'try_auto_load', lambda self: None)
    page = PlayinfoSystem({'countries': {}, 'sides': {}}, {}, {}, {'multimaps': {}})
    yield page
    page.hide()
    page.deleteLater()


@pytest.mark.parametrize('kind', ['room', 'records'])
def test_production_pages_geometry(app, request, kind):
    page = request.getfixturevalue(kind)
    for width, height in ((700, 550), (1400, 900), (700, 550)):
        page.resize(width, height)
        page.apply_visual_metrics(ThemeMetrics(VisualScale(768, page.logicalDpiY())))
        page.show()
        for _ in range(4):
            page.relayout_for_size(page.size())
            app.processEvents()
        assert page.width() == width
        assert page.height() == height
        assert_content_contained(page)
        if kind == 'room':
            assert len({label.width() for label in (
                page._speed_label, page._funds_label, page._troops_label)}) == 1
        if os.environ.get('WAW_RESPONSIVE_SCREENSHOTS'):
            page.grab().save(os.path.join(os.environ['WAW_RESPONSIVE_SCREENSHOTS'],
                                         '%s-%s.png' % (kind, width)))


def assert_content_contained(page):
    failures = []
    for widget in page.findChildren(QtWidgets.QWidget):
        if not widget.isVisible() or widget.isWindow():
            continue
        if isinstance(widget, (QtWidgets.QSplitterHandle, QtWidgets.QScrollBar)):
            continue
        parent = widget.parentWidget()
        if parent and parent.objectName() == 'qt_scrollarea_viewport':
            continue
        if widget.width() <= 0 or widget.height() <= 0:
            continue
        if parent and not parent.rect().adjusted(-1, -1, 1, 1).contains(widget.geometry()):
            failures.append((type(widget).__name__, widget.objectName(),
                             getattr(widget, 'text', lambda: '')(), widget.geometry(), parent.size()))
    assert not failures, failures[:15]


@pytest.mark.parametrize('kind', ['room', 'records'])
@pytest.mark.parametrize('resolution', [(1024, 768), (1366, 768), (1920, 1080), (2560, 1440)])
@pytest.mark.parametrize('dpr', [1, 1.25, 1.5, 1.75, 2])
def test_screen_matrix(app, request, kind, resolution, dpr):
    page = request.getfixturevalue(kind)
    host = QtWidgets.QWidget()
    page.setParent(host)
    host.show()
    metrics = ThemeMetrics(VisualScale(resolution[1] / dpr, page.logicalDpiY(), dpr))
    page.apply_visual_metrics(metrics)
    width, height = round(resolution[0] / dpr * .75), round(resolution[1] / dpr * .8)
    page.resize(width, height)
    page.show()
    for _ in range(5):
        page.relayout_for_size(page.size())
        app.processEvents()
    assert page.size().width() == width
    assert page.size().height() == height
    assert_content_contained(page)
    # Visit every compact module, not only its initially selected tab.
    for sections in page.findChildren(ResponsiveSections):
        if sections._compact:
            for index in range(sections._tabs.count()):
                sections._tabs.setCurrentIndex(index)
                app.processEvents()
                assert_content_contained(page)
    page.hide()
    page.setParent(None)
    host.close()


def test_dynamic_scores_and_timeline(app, records):
    page = records
    page.resize(700, 550)
    metrics = ThemeMetrics(VisualScale(768, page.logicalDpiY()))
    page.apply_visual_metrics(metrics)
    page.show()
    rows = [dict(name='Long Player Name %d' % i, role='AI', build_num=10000,
                 lost_num=1000, destroy_num=500, mining_score=12345678,
                 build_value=3456789, loss_value=123456, kill_score=2345678,
                 total_score=9999999) for i in range(8)]
    page._clear_score_display()
    table = page._create_score_table(rows)
    page._score_display_layout.addWidget(table)
    for _ in range(5):
        app.processEvents()
    assert isinstance(table, ResponsiveScoreTable)
    assert table._compact
    assert all(label.property('recordFontBaseline') is not None for row in table._cells for label in row)
    assert page._score_display_scroll.horizontalScrollBar().maximum() == 0
    assert_content_contained(page)
    page._page_stack.setCurrentWidget(page._timeline_page)
    page._timeline_page.set_battle({}, 'Long battle name')
    page.apply_visual_metrics(metrics)
    for _ in range(4):
        app.processEvents()
    assert_content_contained(page)


def test_room_style_transitions_preserve_inputs_and_metrics(app, room):
    page = room
    metrics = ThemeMetrics(VisualScale(768, page.logicalDpiY()))
    page.resize(700, 550)
    page.show()
    page.apply_visual_metrics(metrics)
    page._chat_input.setText('Unsent chat')
    page._funds_slider.setValue(3)
    original_ids = [id(row['slot_combo']) for row in page._slot_rows]
    for readonly in (True, False, True, False):
        page._set_room_controls_readonly(readonly)
        page._set_ready_button_style(readonly)
        for width in (700, 1400, 700):
            page.resize(width, 550)
            page.relayout_for_size(page.size())
            app.processEvents()
            assert len({label.width() for label in (
                page._speed_label, page._funds_label, page._troops_label)}) == 1
            assert page._chat_input.text() == 'Unsent chat'
            assert page._funds_slider.value() == 3
            assert [id(row['slot_combo']) for row in page._slot_rows] == original_ids


def test_room_combo_height_and_right_split_follow_room_allocation(app, room):
    page = room
    page._stacked.setCurrentWidget(page._room_page)
    page.show()
    app.processEvents()
    metrics = ThemeMetrics(VisualScale(900, page.logicalDpiY()))
    heights = []
    for size in ((1000, 600), (1400, 900), (1000, 600)):
        page.resize(*size)
        page.apply_visual_metrics(metrics)
        for _ in range(4):
            page.relayout_for_size(page.size())
            app.processEvents()
        heights.append(page._slot_rows[0]['country_combo'].height())
        actual = page._room_right_splitter._splitter.sizes()
        assert actual[0] / sum(actual) == pytest.approx(.55, abs=.015)
    assert heights[1] > heights[0]
    assert heights[2] == heights[0]


@pytest.mark.parametrize('size', [(1000, 600), (1400, 900)])
def test_room_selection_refresh_preserves_allocated_geometry(app, room, size):
    room.resize(*size)
    room.show()
    room.apply_visual_metrics(ThemeMetrics(VisualScale(900, room.logicalDpiY())))
    for _ in range(4):
        room.relayout_for_size(room.size())
        app.processEvents()

    def geometry():
        return (room._slot_rows[0]['country_combo'].height(),
                room._player_area_widget.height(),
                room._room_right_splitter._splitter.sizes())

    before = geometry()
    for _ in range(3):
        room._on_my_config_changed()
        assert geometry() == before
        app.processEvents()
        assert geometry() == before


def test_room_page_uses_independent_column_top_margins(app, room):
    page = room
    page.resize(1000, 600)
    app.processEvents()

    panes = page._room_splitter._panes
    assert page._room_page.layout().contentsMargins().top() == 0
    assert panes[0].layout().contentsMargins().top() == (
        launcher_config.MULTIPLAYER_ROOM_LEFT_TOP_MARGIN)
    assert panes[1].layout().contentsMargins().top() == (
        launcher_config.MULTIPLAYER_ROOM_RIGHT_TOP_MARGIN)
    assert launcher_config.MULTIPLAYER_ROOM_RIGHT_TOP_MARGIN < (
        launcher_config.MULTIPLAYER_ROOM_LEFT_TOP_MARGIN)
    assert panes[1].layout().contentsMargins().bottom() == (
        launcher_config.MULTIPLAYER_ROOM_LEFT_TOP_MARGIN
        - launcher_config.MULTIPLAYER_ROOM_RIGHT_TOP_MARGIN)


def test_record_baselines_recover_after_theme_and_scale_changes(app, records):
    page = records
    label = QtWidgets.QLabel('<span style="font-size:14pt">75%</span>')
    icon = QtWidgets.QLabel()
    pixmap = QtGui.QPixmap(48, 32)
    pixmap.fill(QtGui.QColor('red'))
    icon.setPixmap(pixmap)
    icon.setFixedSize(48, 32)
    page.loss_box.content_layout.addWidget(label)
    page.loss_box.content_layout.addWidget(icon)
    original = None
    for screen_height in (768, 1080, 768):
        metrics = ThemeMetrics(VisualScale(screen_height, page.logicalDpiY()))
        for _ in range(2):
            page.apply_visual_metrics(metrics)
            page.apply_style()
            app.processEvents()
        assert icon.width() == metrics.scaled_size(48)
        assert icon.height() == metrics.scaled_size(32)
        state = (label.text(), icon.size(), page.country_combo.font().pointSizeF())
        if original is None:
            original = state
        elif screen_height == 768:
            assert state == original
