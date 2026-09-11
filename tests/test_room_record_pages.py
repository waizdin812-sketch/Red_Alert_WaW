import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import re

import pytest
from PyQt5 import QtCore, QtWidgets, QtGui

from launcher_lib.core import config as launcher_config
from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
from launcher_lib.ui.playerinfo_system import PlayinfoSystem
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale
from launcher_lib.ui.responsive_sections import ResponsiveSections
from launcher_lib.ui.record_layout import ResponsiveScoreTable
from launcher_lib.core.config import (
    RECORD_LEFT_COLUMN_STRETCH, RECORD_RIGHT_COLUMN_STRETCH,
    RECORD_SIGNIN_MODULE_STRETCH, RECORD_STATS_MODULE_STRETCH,
    RECORD_DETAIL_HEADER_STRETCH, RECORD_DETAIL_CONTENT_STRETCH,
    RECORD_STATS_FONT_SIZE_INCREASE, RECORD_DETAIL_FONT_SIZE_INCREASE,
    RECORD_SIGNIN_BUTTON_FONT_SIZE, RECORD_COMBAT_VISIBLE_ROWS,
    RECORD_COMBAT_ROW_HEIGHT, RECORD_COMBAT_TITLE_HEIGHT,
    RECORD_COMBAT_VERTICAL_MARGINS,
    RECORD_FONT_SCREEN_SCALE_MIN, RECORD_FONT_LOCAL_SCALE_MIN,
    RECORD_COMBAT_ICON_WIDTH, RECORD_COMBAT_ICON_HEIGHT,
)


def _combo_arrow_height(combo):
    """Read the QComboBox::down-arrow height (px) from the combo's stylesheet."""
    match = re.search(
        r'QComboBox::down-arrow\s*{\s*width:\s*(\d+)px;\s*height:\s*(\d+)px',
        combo.styleSheet())
    return int(match.group(2)) if match else None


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
            expected = ThemeMetrics(
                VisualScale(768, page.logicalDpiY())).scaled_size(100)
            for button in (page._btn_create_room, page._btn_refresh,
                           page._btn_join_room):
                assert button.width() >= expected
                assert button.width() < page.width() // 2
                assert (button.sizePolicy().horizontalPolicy()
                        == QtWidgets.QSizePolicy.Fixed)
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
    if kind == 'room':
        # Map-filter combos must keep their arrows on the same baseline as
        # the country-config slot rows across resolutions and DPRs.
        country = page._slot_rows[0]['country_combo']
        for combo in (page._room_mode_combo, page._room_player_filter):
            assert combo.height() == country.height()
            assert combo.iconSize() == country.iconSize()
            assert _combo_arrow_height(combo) == _combo_arrow_height(country)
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


def test_timeline_scales_canvas_and_restores_geometry(app, records):
    page = records._timeline_page
    page.setParent(None)
    page.apply_visual_metrics(ThemeMetrics(VisualScale(1600 / 1.5, page.logicalDpiY())))
    page.set_battle({'start_time': 0, 'end_time': 600,
                     'vehicle': {'tank': {'name': 'Tank', 'all_keys': {
                         'a': {'health_trend': [[60, 100]], 'kill_trend': [[60, 0]]}}}}})
    page.show()
    snapshots = []
    for width, height in ((1000, 700), (1500, 1050), (675, 473), (1000, 700)):
        page.resize(width, height)
        app.processEvents()
        page.relayout_for_size(page.size())
        app.processEvents()
        assert not page.canvas.grab().isNull()
        assert page.player_combo.height() == page.zoom_in_btn.height()
        assert page.view_combo.height() == page.zoom_out_btn.height()
        axis = page.canvas.mapTo(page.scroll.viewport(), QtCore.QPoint(
            0, round(page.canvas._axis_y() * page.canvas._ui_scale)))
        assert abs(axis.y() - page.scroll.viewport().height() / 2) <= 2
        assert_content_contained(page)
        snapshots.append((page.canvas.size(), page.player_combo.height()))
        canvas = page.canvas
        assert canvas._frame_at_x(canvas._time_x(300)) == pytest.approx(300)
    assert snapshots[1][0].height() > snapshots[0][0].height()
    assert snapshots[1][1] > snapshots[0][1]
    assert snapshots[2][0].height() < snapshots[0][0].height()
    assert snapshots[3] == snapshots[0]
    page.close()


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


def test_record_action_buttons_have_text_independent_fixed_width(app, records):
    metrics = ThemeMetrics(VisualScale(1600 / 1.5, records.logicalDpiY()))
    buttons = (
        records.btn,
        records._signin_btn,
        records._refresh_btn,
        records.timeline_btn,
    )

    records.resize(1200, 800)
    records.apply_visual_metrics(metrics)
    records.show()
    for _ in range(3):
        app.processEvents()
    original_widths = [button.width() for button in buttons]
    assert records.btn.width() == records.timeline_btn.width()
    assert records.btn.width() == records._refresh_btn.width()
    assert all(button.minimumWidth() == button.maximumWidth()
               for button in buttons)

    for index, button in enumerate(buttons):
        button.setText('按钮' if index % 2 else '这是一个明显更长的按钮状态文字')
    records.apply_visual_metrics(metrics)
    for _ in range(2):
        app.processEvents()

    assert [button.width() for button in buttons] == original_widths


def test_record_dashboard_local_scaling_is_bounded_and_idempotent(app, records):
    metrics = ThemeMetrics(VisualScale(1600 / 1.5, records.logicalDpiY()))
    records.resize(1000, 700)
    records.apply_visual_metrics(metrics)
    records.show()
    for _ in range(3):
        app.processEvents()
    base_scale = records.property('recordLocalScale')
    base_avatar = records._avatar_label.width()
    base_button = records.btn.width()
    assert not records._record_page._compact

    records.resize(1500, 900)
    for _ in range(3):
        app.processEvents()
    assert base_scale < records.property('recordLocalScale') <= 1.25
    assert base_avatar < records._avatar_label.width() <= round(base_avatar * 1.25)
    assert base_button < records.btn.width() <= round(base_button * 1.25)

    records.resize(1000, 700)
    for _ in range(3):
        app.processEvents()
    assert records.property('recordLocalScale') == base_scale
    assert records._avatar_label.width() == base_avatar
    assert records.btn.width() == base_button


def test_load_record_button_is_right_of_detail_title(app, records):
    records.resize(1000, 700)
    records.apply_visual_metrics(
        ThemeMetrics(VisualScale(1080, records.logicalDpiY())))
    records.show()
    for _ in range(3):
        app.processEvents()

    title_rect = records.title.geometry()
    button_rect = records.btn.geometry()
    assert button_rect.left() > title_rect.left()
    assert button_rect.top() < title_rect.bottom()
    assert title_rect.top() < button_rect.bottom()
    assert records._record_hint_label.geometry().top() > max(
        title_rect.bottom(), button_rect.bottom())


def test_record_detail_controls_fill_toolbar_width(app, records):
    records.resize(1200, 800)
    records.apply_visual_metrics(
        ThemeMetrics(VisualScale(1080, records.logicalDpiY())))
    records.show()
    for _ in range(3):
        app.processEvents()

    row = records._record_detail_layout
    controls = (records.title2, records._record_game_label,
                records.combo, records.timeline_btn)
    occupied = sum(widget.width() for widget in controls)
    occupied += row.spacing() * (len(controls) - 1)
    assert occupied >= row.geometry().width() - 4
    assert records.combo.width() > records.combo.minimumWidth()


def test_record_dashboard_modules_align_and_keep_compact_signin(app, records):
    records.resize(1200, 800)
    records.apply_visual_metrics(
        ThemeMetrics(VisualScale(1080, records.logicalDpiY())))
    records.show()
    for _ in range(4):
        app.processEvents()

    profile = records.findChild(QtWidgets.QWidget, 'profilePanel')
    stats = records.findChild(QtWidgets.QWidget, 'statsPanel')
    top_bar = records.findChild(QtWidgets.QWidget, 'topBar')
    chart = records.findChild(QtWidgets.QWidget, 'chartContainer')
    assert abs(profile.mapTo(records, profile.rect().topLeft()).y()
               - top_bar.mapTo(records, top_bar.rect().topLeft()).y()) <= 2
    assert stats.height() >= profile.height() * 4
    assert chart.height() >= top_bar.height() * 5

    avatar_right = records._avatar_label.geometry().right()
    for widget in (records._days_label, records._signin_btn):
        assert widget.geometry().left() > avatar_right
    refresh_in_stats = records._refresh_btn.mapTo(stats, QtCore.QPoint(0, 0))
    assert refresh_in_stats.x() + records._refresh_btn.width() >= stats.width() - 20
    assert refresh_in_stats.y() < records.subtitle1.height() + 20
    font_before_signin = records._signin_btn.fontMetrics().height()
    records.set_signed_today()
    for _ in range(3):
        records.apply_visual_metrics(
            ThemeMetrics(VisualScale(1080, records.logicalDpiY())))
        app.processEvents()
    assert records._signin_btn.text() == '今日已签到'
    option = QtWidgets.QStyleOptionButton()
    option.initFrom(records._signin_btn)
    contents = records._signin_btn.style().subElementRect(
        QtWidgets.QStyle.SE_PushButtonContents, option, records._signin_btn)
    assert contents.height() >= records._signin_btn.fontMetrics().height()
    assert records._signin_btn.fontMetrics().height() == font_before_signin
    assert records._signin_btn.property('signedToday') is True
    assert 'border: none' in records._avatar_label.styleSheet()
    assert 'background: transparent' in records._avatar_label.styleSheet()


def test_record_dashboard_uses_configured_ratios_and_font_increases(app, records):
    metrics = ThemeMetrics(VisualScale(1080, records.logicalDpiY()))
    records.resize(1200, 800)
    records.apply_visual_metrics(metrics)
    records.show()
    for _ in range(3):
        app.processEvents()

    splitter_sizes = records._record_page._splitter.sizes()
    configured_left_ratio = (
        RECORD_LEFT_COLUMN_STRETCH /
        (RECORD_LEFT_COLUMN_STRETCH + RECORD_RIGHT_COLUMN_STRETCH))
    assert splitter_sizes[0] / sum(splitter_sizes) == pytest.approx(
        configured_left_ratio, abs=0.03)
    assert records._record_left_layout.stretch(0) == RECORD_SIGNIN_MODULE_STRETCH
    assert records._record_left_layout.stretch(1) == RECORD_STATS_MODULE_STRETCH
    assert records._record_right_layout.stretch(0) == RECORD_DETAIL_HEADER_STRETCH
    assert records._record_right_layout.stretch(1) == RECORD_DETAIL_CONTENT_STRETCH

    local_scale = records.property('recordLocalScale')
    font_scale = (max(metrics.scale.scale_factor, RECORD_FONT_SCREEN_SCALE_MIN)
                  * max(local_scale, RECORD_FONT_LOCAL_SCALE_MIN))
    for widget, increase in (
            (records.subtitle1, RECORD_STATS_FONT_SIZE_INCREASE),
            (records.country_combo, RECORD_STATS_FONT_SIZE_INCREASE),
            (records.title2, RECORD_DETAIL_FONT_SIZE_INCREASE),
            (records.combo, RECORD_DETAIL_FONT_SIZE_INCREASE),
            (records.timeline_btn, RECORD_DETAIL_FONT_SIZE_INCREASE)):
        expected = ((float(widget.property('recordFontBaseline')) + increase)
                    * font_scale * 96.0
                    / metrics.scale.logical_dpi)
        marker = widget.styleSheet().split(
            '/* record-local-layout */')[-1]
        rendered = float(re.search(r'font-size:\s*([\d.]+)pt', marker).group(1))
        assert rendered == pytest.approx(expected, abs=0.001)

    records.set_signed_today()
    records.apply_visual_metrics(metrics)
    app.processEvents()
    assert records._signin_btn.property('recordFontBaseline') == RECORD_SIGNIN_BUTTON_FONT_SIZE


def test_record_font_scale_has_low_resolution_floor_and_baseline_identity():
    baseline = VisualScale(1600 / 1.5, 96).scale_factor
    low_resolution = VisualScale(1080 / 1.5, 96).scale_factor
    assert baseline == pytest.approx(1.0)
    assert max(baseline, RECORD_FONT_SCREEN_SCALE_MIN) == pytest.approx(1.0)
    assert max(low_resolution, RECORD_FONT_SCREEN_SCALE_MIN) == pytest.approx(
        RECORD_FONT_SCREEN_SCALE_MIN)
    assert RECORD_FONT_SCREEN_SCALE_MIN > low_resolution


def test_combat_panels_scroll_at_five_rows_and_leave_score_space(app, records):
    metrics = ThemeMetrics(VisualScale(1080, records.logicalDpiY()))
    records.resize(1200, 800)
    records.apply_visual_metrics(metrics)
    records.show()
    for box in (records.loss_box, records.kill_box):
        for index in range(RECORD_COMBAT_VISIBLE_ROWS + 3):
            row = QtWidgets.QLabel('row %d' % index)
            row.setFixedHeight(metrics.scaled_size(RECORD_COMBAT_ROW_HEIGHT))
            box.content_layout.insertWidget(box.content_layout.count() - 1, row)
    records._loss_count = RECORD_COMBAT_VISIBLE_ROWS + 3
    records._kill_count = RECORD_COMBAT_VISIBLE_ROWS + 3
    records._sync_combat_scroll_content(
        records.loss_box, RECORD_COMBAT_VISIBLE_ROWS + 3)
    records._sync_combat_scroll_content(
        records.kill_box, RECORD_COMBAT_VISIBLE_ROWS + 3)
    records._update_combat_splitter_size()
    for _ in range(3):
        app.processEvents()

    assert records._expand_btn is None
    assert all(box.scroll.verticalScrollBar().maximum() > 0
               for box in (records.loss_box, records.kill_box))
    combat_height = records._combat_chart_splitter.widget(0).height()
    score_height = records._combat_chart_splitter.widget(1).height()
    assert abs(combat_height - score_height) <= 2


def test_combat_icon_render_preserves_edges(app, records):
    source = QtGui.QPixmap(64, 48)
    source.fill(QtGui.QColor('red'))
    painter = QtGui.QPainter(source)
    painter.fillRect(0, 0, 64, 3, QtGui.QColor('lime'))
    painter.fillRect(0, 45, 64, 3, QtGui.QColor('blue'))
    painter.end()
    icon = QtWidgets.QLabel(records._record_chart_widget)
    icon.setProperty('recordIconBaseline', (64, 48))
    icon.setProperty('recordOriginalPixmap', source)
    icon.setPixmap(source)
    records.resize(1000, 700)
    records.show()
    icon.show()
    for _ in range(3):
        records.apply_visual_metrics(
            ThemeMetrics(VisualScale(1600 / 1.5, records.logicalDpiY())))
        app.processEvents()
        rendered = icon.grab().toImage()
        assert rendered.pixelColor(rendered.width() // 2, 0).name() == '#00ff00'
        assert rendered.pixelColor(rendered.width() // 2, rendered.height() - 1).name() == '#0000ff'
        assert rendered.pixelColor(0, rendered.height() // 2).name() == '#ff0000'
        assert rendered.pixelColor(rendered.width() - 1, rendered.height() // 2).name() == '#ff0000'
        assert icon.pixmap().devicePixelRatioF() == icon.devicePixelRatioF()


def test_combat_icon_uses_native_source_bitmap_without_resampling(app, records):
    source = QtGui.QPixmap(RECORD_COMBAT_ICON_WIDTH, RECORD_COMBAT_ICON_HEIGHT)
    source.fill(QtGui.QColor('red'))
    icon = QtWidgets.QLabel(records._record_chart_widget)
    icon.setProperty('recordIconBaseline', (
        RECORD_COMBAT_ICON_WIDTH, RECORD_COMBAT_ICON_HEIGHT))
    icon.setProperty('recordOriginalPixmap', source)
    icon.setPixmap(source)
    icon.show()
    metrics = ThemeMetrics(VisualScale(1600 / 1.5, records.logicalDpiY()))

    records.resize(1000, 700)
    records.apply_visual_metrics(metrics)
    app.processEvents()
    base_pixmap_size = icon.pixmap().size()

    records.resize(1500, 900)
    records.relayout_for_size(records.size())
    app.processEvents()
    assert icon.size() == source.size()
    assert icon.pixmap().width() == RECORD_COMBAT_ICON_WIDTH
    assert icon.pixmap().height() == RECORD_COMBAT_ICON_HEIGHT

    records.resize(1000, 700)
    records.relayout_for_size(records.size())
    app.processEvents()
    assert icon.pixmap().size() == base_pixmap_size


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


def test_room_map_filter_combo_arrows_match_country_rows(app, room):
    """Map-filter combo arrows share the country-config row baseline."""
    page = room
    metrics = ThemeMetrics(VisualScale(900, page.logicalDpiY()))
    for size in ((1000, 600), (1400, 900), (1000, 600)):
        page.resize(*size)
        page.apply_visual_metrics(metrics)
        for _ in range(4):
            page.relayout_for_size(page.size())
            app.processEvents()
        country = page._slot_rows[0]['country_combo']
        expected_arrow = max(1, country.height() - 4)
        for combo in (page._room_mode_combo, page._room_player_filter):
            assert combo.height() == country.height()
            assert combo.iconSize() == country.iconSize()
            # The stock QSS min-height (39px) used to inflate the widget's
            # own height and produce oversized 39px arrows; they must now
            # track the slot-row height instead.
            assert _combo_arrow_height(combo) == expected_arrow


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
