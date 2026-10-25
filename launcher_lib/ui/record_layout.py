"""Baseline scaling and module-owned reflow for the record dashboard."""

import re

from PyQt5 import QtCore, QtWidgets

from launcher_lib.ui.metrics_widgets import append_metric_stylesheet, apply_control_metrics
from launcher_lib.ui.responsive_sections import ResponsiveSections
from launcher_lib.core.config import (
    RECORD_LEFT_COLUMN_STRETCH,
    RECORD_RIGHT_COLUMN_STRETCH,
    RECORD_STATS_FONT_SIZE_INCREASE,
    RECORD_DETAIL_FONT_SIZE_INCREASE,
    RECORD_FONT_SCREEN_SCALE_MIN,
    RECORD_FONT_LOCAL_SCALE_MIN,
    RECORD_COMBO_ARROW_RIGHT_OFFSET_RATIO,
    RECORD_COMBAT_ICON_WIDTH,
    RECORD_COMBAT_ICON_HEIGHT,
    RECORD_DETAIL_COMBAT_STRETCH,
    RECORD_DETAIL_SCORE_STRETCH,
)


# All record-dashboard action buttons share one visual width.  The value is a
# logical-pixel baseline and therefore still follows the page's screen-height
# scale, while remaining independent of the current button text.
RECORD_ACTION_BUTTON_BASE_WIDTH = 130
RECORD_LAYOUT_BASE_WIDTH = 1000
RECORD_LAYOUT_BASE_HEIGHT = 700
RECORD_LEFT_RATIO = (
    RECORD_LEFT_COLUMN_STRETCH /
    (RECORD_LEFT_COLUMN_STRETCH + RECORD_RIGHT_COLUMN_STRETCH)
)
RECORD_LOCAL_SCALE_MIN = 0.82
RECORD_LOCAL_SCALE_MAX = 1.25
RECORD_LEFT_MIN_WIDTH = 180
RECORD_RIGHT_MIN_WIDTH = 360


def _bounded_local_scale(size):
    width_scale = max(1, size.width()) / RECORD_LAYOUT_BASE_WIDTH
    height_scale = max(1, size.height()) / RECORD_LAYOUT_BASE_HEIGHT
    return max(RECORD_LOCAL_SCALE_MIN,
               min(RECORD_LOCAL_SCALE_MAX, min(width_scale, height_scale)))


def layout_record_dashboard(page, size):
    """Reflow record modules and controls from their actual available space."""
    root = getattr(page, '_record_page', None)
    metrics = getattr(page, '_theme_metrics', None)
    if root is None or metrics is None:
        return

    local_scale = _bounded_local_scale(size)
    screen_scale = metrics.scale.scale_factor
    visual_scale = screen_scale * local_scale
    font_visual_scale = (max(screen_scale, RECORD_FONT_SCREEN_SCALE_MIN)
                         * max(local_scale, RECORD_FONT_LOCAL_SCALE_MIN))
    gap = lambda value: max(0, round(value * visual_scale))

    # Keep the four-module desktop composition available at the launcher's
    # normal size. ResponsiveSections still pages genuinely narrow windows.
    left_pane = getattr(page, '_record_left_scroll', None)
    right_pane = getattr(page, '_record_right_panel', None)
    if left_pane is not None:
        left_pane.setMinimumWidth(gap(RECORD_LEFT_MIN_WIDTH))
    if right_pane is not None:
        right_pane.setMinimumWidth(gap(RECORD_RIGHT_MIN_WIDTH))
    root.reflow()
    if root.orientation() != QtCore.Qt.Horizontal:
        root.setOrientation(QtCore.Qt.Horizontal)
    extent = max(2, root.width() - root._splitter.handleWidth())
    left_width = max(1, round(extent * RECORD_LEFT_RATIO))
    root.setSizes([left_width, max(1, extent - left_width)])

    # Module-owned rhythm: default stays compact; maximized windows gain a
    # restrained amount of breathing room instead of producing giant controls.
    for layout, margins, spacing in (
            (getattr(page, '_record_left_layout', None), (8, 8, 6, 8), 8),
            (getattr(page, '_profile_layout', None), (8, 6, 8, 6), 6),
            (getattr(page, '_record_right_layout', None), (6, 8, 8, 8), 8),
            (getattr(page, '_record_top_layout', None), (12, 8, 12, 8), 6),
            (getattr(page, '_record_chart_layout', None), (10, 8, 10, 8), 8)):
        if layout is not None:
            layout.setContentsMargins(*(gap(value) for value in margins))
            layout.setSpacing(gap(spacing))

    profile = getattr(page, '_profile_widget', None)
    measured_profile_width = (
        profile.contentsRect().width() if profile is not None else left_width)
    # During a top-level resize child geometries still describe the preceding
    # frame. Use the smaller of measured and newly allocated widths so the
    # compact decision is correct before Qt's next layout pass.
    profile_width = min(measured_profile_width, left_width)
    avatar_side = max(gap(52), min(gap(80), gap(64)))
    page._avatar_label.setFixedSize(avatar_side, avatar_side)

    profile_margins = page._profile_layout.contentsMargins()
    profile_inner_width = max(
        1, profile_width - profile_margins.left() - profile_margins.right())
    level_layout = getattr(page, '_profile_level_layout', None)
    vertical_profile = profile_inner_width < gap(150)
    if level_layout is not None:
        level_layout.setDirection(
            QtWidgets.QBoxLayout.TopToBottom if vertical_profile
            else QtWidgets.QBoxLayout.LeftToRight)
        level_layout.invalidate()
    horizontal_controls_width = max(
        1, profile_inner_width - avatar_side - gap(10))
    controls_width = (profile_inner_width if vertical_profile else
                      horizontal_controls_width)
    # QBoxLayout can still expose the previous direction for one layout pass
    # immediately after a resize. Cap against the horizontal remainder as
    # well, so controls never escape the panel during that transition.
    if vertical_profile:
        controls_width = min(controls_width, horizontal_controls_width)
    controls_width = max(1, min(gap(156), controls_width))
    action_height = max(gap(30), min(gap(44), gap(36)))
    for button in (page._signin_btn,):
        button.setFixedSize(controls_width, action_height)
        button.setSizePolicy(QtWidgets.QSizePolicy.Fixed,
                             QtWidgets.QSizePolicy.Fixed)

    # Other action controls use the same bounded local scale but remain text
    # independent; elastic fields such as the game combo stay layout-owned.
    for button in (getattr(page, 'btn', None),
                   getattr(page, '_refresh_btn', None),
                   getattr(page, 'timeline_btn', None),
                   getattr(page, '_expand_btn', None)):
        if button is not None:
            button.setFixedWidth(gap(RECORD_ACTION_BUTTON_BASE_WIDTH))

    for combo in root.findChildren(QtWidgets.QComboBox):
        arrow_offset = round(combo.height() * RECORD_COMBO_ARROW_RIGHT_OFFSET_RATIO)
        append_metric_stylesheet(
            combo, 'record-combo-arrow',
            'QComboBox::down-arrow { position: relative; right: -%dpx; }'
            % arrow_offset)

    for widget in root.findChildren(QtWidgets.QWidget):
        baseline = widget.property('recordFontBaseline')
        if baseline is None or not isinstance(
                widget, (QtWidgets.QLabel, QtWidgets.QAbstractButton,
                         QtWidgets.QComboBox, QtWidgets.QProgressBar)):
            continue
        font_increase = 0.0
        if _is_descendant_of(widget, getattr(page, '_record_stats_widget', None)):
            font_increase = RECORD_STATS_FONT_SIZE_INCREASE
        elif _is_descendant_of(widget, getattr(page, '_record_chart_widget', None)):
            font_increase = RECORD_DETAIL_FONT_SIZE_INCREASE
        # In compact tabbed layouts very narrow combos must retain their
        # minimum geometry; the readability floor applies to normal-width
        # module controls only.
        widget_font_scale = (screen_scale * local_scale
                             if widget.width() and widget.width() < 120
                             else font_visual_scale)
        point_size = ((float(baseline) + font_increase) * widget_font_scale
                      * 96.0 / metrics.scale.logical_dpi)
        selector = widget.metaObject().className()
        if isinstance(widget, QtWidgets.QLabel):
            selector = 'QLabel'
        elif isinstance(widget, QtWidgets.QPushButton):
            selector = 'QPushButton'
        elif isinstance(widget, QtWidgets.QToolButton):
            selector = 'QToolButton'
        elif isinstance(widget, QtWidgets.QComboBox):
            selector = 'QComboBox'
        append_metric_stylesheet(
            widget, 'record-local-layout',
            '%s { font-size: %.6fpt; }' % (selector, point_size))
    page.setProperty('recordLocalScale', local_scale)
    icon_bound = QtCore.QSize(
        gap(RECORD_COMBAT_ICON_WIDTH), gap(RECORD_COMBAT_ICON_HEIGHT))
    for icon in root.findChildren(QtWidgets.QLabel):
        original = icon.property('recordOriginalPixmap')
        if original is None or icon.property('recordIconBaseline') is None:
            continue
        source_size = original.size()
        target_bound = QtCore.QSize(
            min(icon_bound.width(), source_size.width()),
            min(icon_bound.height(), source_size.height()))
        target_size = source_size.scaled(
            target_bound, QtCore.Qt.KeepAspectRatio)
        # Rasterize directly at device resolution, avoiding a logical-size
        # downsample followed by Qt's high-DPI upscale.
        dpr = icon.devicePixelRatioF()
        device_size = QtCore.QSize(max(1, round(target_size.width() * dpr)),
                                  max(1, round(target_size.height() * dpr)))
        displayed = original.scaled(device_size, QtCore.Qt.IgnoreAspectRatio,
                                    QtCore.Qt.FastTransformation)
        displayed.setDevicePixelRatio(dpr)
        icon.setStyleSheet('QLabel { padding: 0px; margin: 0px; border: none; background: transparent; }')
        icon.setMargin(0)
        icon.setContentsMargins(0, 0, 0, 0)
        icon.setScaledContents(False)
        icon.setPixmap(displayed)
        icon.setFixedSize(target_size)
        icon.setAlignment(QtCore.Qt.AlignCenter)
    if profile is not None and profile.layout() is not None:
        profile.layout().activate()
    combat_splitter = getattr(page, '_combat_chart_splitter', None)
    if combat_splitter is not None and combat_splitter.height() > 0:
        total_weight = RECORD_DETAIL_COMBAT_STRETCH + RECORD_DETAIL_SCORE_STRETCH
        available = max(2, combat_splitter.height() - combat_splitter.handleWidth())
        combat_height = round(
            available * RECORD_DETAIL_COMBAT_STRETCH / total_weight)
        combat_splitter.setSizes([combat_height, available - combat_height])


def _is_descendant_of(widget, ancestor):
    if ancestor is None:
        return False
    current = widget
    while current is not None:
        if current is ancestor:
            return True
        current = current.parentWidget()
    return False


def apply_record_metrics(page, metrics):
    root = getattr(page, '_record_page', None)
    if root is None:
        return
    gap = metrics.scaled_spacing
    for layout in root.findChildren(QtWidgets.QLayout):
        baseline = layout.property('recordLayoutBaseline')
        if baseline is None:
            baseline = list(layout.getContentsMargins()) + [max(0, layout.spacing())]
            layout.setProperty('recordLayoutBaseline', baseline)
        layout.setContentsMargins(*(gap(min(12, x)) for x in baseline[:4]))
        layout.setSpacing(gap(min(8, baseline[4])))
    for widget in root.findChildren(QtWidgets.QWidget):
        if isinstance(widget.parentWidget(), QtWidgets.QTabBar):
            continue
        if isinstance(widget, ResponsiveSections):
            widget.apply_visual_metrics(metrics)
        if widget.property('recordIconBaseline') is not None:
            # Icon geometry and rasterization have a single owner above.
            widget.setProperty('recordFontBaseline', 11.0)
            continue
        if not isinstance(widget, (QtWidgets.QLabel, QtWidgets.QAbstractButton,
                                   QtWidgets.QComboBox, QtWidgets.QProgressBar)):
            continue
        baseline = widget.property('recordFontBaseline')
        if baseline is None:
            widget.ensurePolished()
            match = re.search(r'([\d.]+)pt', widget.styleSheet())
            baseline = float(match.group(1)) if match else widget.font().pointSizeF()
            baseline = baseline if baseline > 0 else 11.0
            widget.setProperty('recordFontBaseline', baseline)
        font = metrics.scaled_font(baseline)
        selector = widget.metaObject().className()
        if isinstance(widget, QtWidgets.QLabel):
            selector = 'QLabel'
            widget.setWordWrap(True)
            widget.setMinimumWidth(0)
            widget.setSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
            if widget.text() and 'pt' in widget.text():
                current = widget.text()
                if current != widget.property('recordScaledHtml'):
                    widget.setProperty('recordOriginalHtml', current)
                original = widget.property('recordOriginalHtml') or current
                scaled = re.sub(r'(font-size\s*:\s*)([\d.]+)(pt)',
                    lambda m: '%s%.6f%s' % (m[1], metrics.scaled_font(float(m[2])), m[3]),
                    original, flags=re.IGNORECASE)
                widget.setProperty('recordScaledHtml', scaled)
                widget.setText(scaled)
            pixmap = widget.pixmap()
            if (pixmap is not None and not pixmap.isNull()
                    and widget is not getattr(page, '_avatar_label', None)
                    and widget.property('recordIconBaseline') is None):
                original = widget.property('recordOriginalPixmap')
                if (original is None or pixmap.cacheKey() !=
                        getattr(widget, '_record_scaled_pixmap_key', None)):
                    original = pixmap
                    widget.setProperty('recordOriginalPixmap', original)
                target = QtCore.QSize(metrics.scaled_size(original.width()),
                                     metrics.scaled_size(original.height()))
                widget.setPixmap(original.scaled(target, QtCore.Qt.KeepAspectRatio,
                                                  QtCore.Qt.SmoothTransformation))
                widget._record_scaled_pixmap_key = widget.pixmap().cacheKey()
                widget.setFixedSize(target)
            elif widget.minimumHeight() == widget.maximumHeight() and widget.maximumHeight() > 0:
                original = widget.property('recordHeightBaseline')
                if original is None:
                    original = widget.height()
                    widget.setProperty('recordHeightBaseline', original)
                widget.setFixedHeight(metrics.scaled_size(original))
        elif isinstance(widget, QtWidgets.QComboBox):
            selector = 'QComboBox'
        elif isinstance(widget, QtWidgets.QPushButton):
            selector = 'QPushButton'
        elif isinstance(widget, QtWidgets.QToolButton):
            selector = 'QToolButton'
        append_metric_stylesheet(widget, 'record-metrics',
            '%s { font-size: %.6fpt; padding: %dpx; min-height: 0px; }' % (selector, font, gap(3)))
        if isinstance(widget, (QtWidgets.QAbstractButton, QtWidgets.QComboBox)):
            apply_control_metrics(widget, metrics, base_height=34, base_font=baseline)
            if isinstance(widget, QtWidgets.QComboBox):
                widget.setSizeAdjustPolicy(QtWidgets.QComboBox.AdjustToMinimumContentsLengthWithIcon)
                widget.setMinimumContentsLength(0)
                widget.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)
            elif isinstance(widget, QtWidgets.QPushButton):
                widget.setFixedWidth(
                    metrics.scaled_size(RECORD_ACTION_BUTTON_BASE_WIDTH))
            else:
                # Collapsible QToolButton headers are section-wide controls,
                # not actions; keep their width owned by the layout.
                widget.setMaximumWidth(16777215)
        elif isinstance(widget, QtWidgets.QProgressBar):
            widget.setFixedHeight(metrics.scaled_size(16))
    for name in ('stat_games', 'stat_winrate', 'stat_value', 'stat_loss', 'stat_kd', 'stat_time'):
        label = getattr(page, name, None)
        if label is not None:
            label.setMinimumHeight(label.fontMetrics().lineSpacing() * 2 + gap(12))
    avatar = getattr(page, '_avatar_label', None)
    if avatar is not None:
        avatar.setFixedSize(metrics.scaled_size(64), metrics.scaled_size(64))
        avatar.setScaledContents(False)
    for label in getattr(page, '_record_filter_labels', ()):
        label.setFixedWidth(label.fontMetrics().horizontalAdvance(label.text()) + gap(6))
        label.setWordWrap(False)
    page.combo.setMinimumWidth(0)
    page._record_left_scroll.setMinimumWidth(
        metrics.scaled_size(RECORD_LEFT_MIN_WIDTH))
    page._record_right_panel.setMinimumWidth(
        metrics.scaled_size(RECORD_RIGHT_MIN_WIDTH))
    root.apply_visual_metrics(metrics)
    for table in root.findChildren(ResponsiveScoreTable):
        table.reflow()


class RecordMetricsWatcher(QtCore.QObject):
    """Refresh newly rendered score/combat rows without recreating them."""
    def __init__(self, page):
        super().__init__(page)
        self.page = page
        self._busy = False
        self._layout_check_pending = False
        for widget in (page._record_page, page._score_display_widget,
                       page.loss_box._content_widget, page.kill_box._content_widget,
                       page._profile_widget):
            widget.installEventFilter(self)

    def _run_layout_check(self):
        """Coalesced: re-measure only when a row still lacks its font baseline."""
        self._layout_check_pending = False
        if self._busy:
            return
        metrics = getattr(self.page, '_theme_metrics', None)
        if metrics is None:
            return
        labels = self.page._record_page.findChildren(QtWidgets.QLabel)
        if not any(label.property('recordFontBaseline') is None for label in labels):
            return
        self._busy = True
        try:
            apply_record_metrics(self.page, metrics)
            layout_record_dashboard(self.page, self.page.size())
        finally:
            self._busy = False

    def eventFilter(self, watched, event):
        if (watched is self.page._profile_widget
                and event.type() == QtCore.QEvent.Resize and not self._busy):
            self._busy = True
            try:
                layout_record_dashboard(self.page, self.page.size())
            finally:
                self._busy = False
        if (event.type() == QtCore.QEvent.LayoutRequest
                and not self._busy and not self._layout_check_pending):
            # LayoutRequest fires very frequently; coalesce the expensive
            # findChildren scan into one pass per event-loop iteration.
            self._layout_check_pending = True
            QtCore.QTimer.singleShot(0, self._run_layout_check)
        return super().eventFilter(watched, event)


class ResponsiveScoreTable(QtWidgets.QFrame):
    """A full table on wide views, labelled player records on narrow views."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._cells = []
        self._headers = []
        self._compact = None

    def capture_cells(self):
        grid = self.layout()
        self._headers = [grid.itemAtPosition(0, c).widget()
                         for c in range(grid.columnCount())]
        self._cells = [[grid.itemAtPosition(r, c).widget()
                        for c in range(grid.columnCount())]
                       for r in range(1, grid.rowCount())]
        for row in self._cells:
            for label in row:
                label.setProperty('scoreValue', label.text())
        self.reflow()

    def reflow(self):
        if not self._headers:
            return
        required = sum(max(label.fontMetrics().horizontalAdvance(
            str(label.property('scoreValue') or label.text()))
            for label in [header] + [row[col] for row in self._cells])
            for col, header in enumerate(self._headers))
        required += (len(self._headers) - 1) * self.layout().horizontalSpacing() + 24
        compact = self.width() < required
        if compact == self._compact:
            return
        self._compact = compact
        grid = self.layout()
        while grid.count():
            grid.takeAt(0)
        for c in range(grid.columnCount()):
            grid.setColumnStretch(c, 0)
        for header in self._headers:
            header.setVisible(not compact)
        if compact:
            for row_index, row in enumerate(self._cells):
                for col, label in enumerate(row):
                    label.setText('%s\n%s' % (self._headers[col].text(), label.property('scoreValue')))
                    label.setWordWrap(True)
                    grid.addWidget(label, row_index * 3 + col // 3, col % 3)
            for c in range(3):
                grid.setColumnStretch(c, 1)
        else:
            for col, header in enumerate(self._headers):
                grid.addWidget(header, 0, col)
                grid.setColumnStretch(col, 3 if col == 0 else 1)
            for row_index, row in enumerate(self._cells, 1):
                for col, label in enumerate(row):
                    label.setText(label.property('scoreValue'))
                    grid.addWidget(label, row_index, col)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow()
