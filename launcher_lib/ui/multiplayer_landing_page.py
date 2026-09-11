"""Responsive owner for the launcher's multiplayer connection page."""

import re

from PyQt5 import QtWidgets
from PyQt5.QtCore import Qt, QObject, QEvent

from launcher_lib.ui.metrics_widgets import (
    append_metric_stylesheet,
    apply_control_metrics,
    apply_page_layout_metrics,
)


LANDING_UTILITY_BUTTON_BASE_WIDTH = 140


class MultiplayerLandingPageController(QObject):
    def __init__(self, ui):
        super().__init__(ui.scrollAreaWidgetContents_2)
        self.ui = ui
        self.root = ui.scrollAreaWidgetContents_2
        self.root.setProperty('responsivePageManaged', True)
        ui.tab_5.setProperty('responsivePageManaged', True)
        self._html_baselines = {}
        self._metrics = None
        self._applying_connection_metrics = False
        for widget in (ui.pushButton_8, ui.comboBox_2):
            widget.installEventFilter(self)

    def eventFilter(self, watched, event):
        if (event.type() == QEvent.StyleChange and self._metrics is not None
                and not self._applying_connection_metrics):
            self._apply_connection_metrics()
        return super().eventFilter(watched, event)

    def _apply_connection_metrics(self):
        # State styles replace the complete QSS. Restore metrics synchronously,
        # before the next layout/paint, and measure only the final styled font.
        self._applying_connection_metrics = True
        try:
            metrics = self._metrics
            for widget, font, width, radius, padding in (
                    (self.ui.comboBox_2, 14, 180, 12, ''),
                    (self.ui.pushButton_8, 13, 100, 15,
                     'padding: %dpx;' % metrics.scaled_spacing(5))):
                append_metric_stylesheet(
                    widget, 'task-a-multiplayer-landing',
                    '#%s { font-size: %.6fpt; border-radius: %dpx; %s }' % (
                        widget.objectName(), metrics.scaled_font(font),
                        metrics.scaled_spacing(radius), padding))
                apply_control_metrics(widget, metrics, base_height=40,
                                      base_font=font, min_width=width)
        finally:
            self._applying_connection_metrics = False

    def _scale_html(self, label, factor):
        pattern = re.compile(
            r'(?i)(font-size\s*:\s*)([0-9]+(?:\.[0-9]+)?)(\s*pt)')
        current = label.text()
        structure = pattern.sub(r'\1\3', current)
        entry = self._html_baselines.get(label)
        if entry is None or entry[0] != structure:
            entry = (structure, current)
            self._html_baselines[label] = entry
        scaled = pattern.sub(
            lambda match: '%s%.6f%s' % (
                match.group(1), float(match.group(2)) * factor,
                match.group(3)), entry[1])
        if scaled != current:
            label.setText(scaled)

    def set_embedded_mode(self, enabled=True):
        if not enabled:
            return
        for widget in (self.root, self.ui.tab_5):
            widget.setMinimumSize(0, 0)
            widget.setMaximumSize(16777215, 16777215)
            widget.setSizePolicy(
                QtWidgets.QSizePolicy.Expanding,
                QtWidgets.QSizePolicy.Expanding)
        self.ui.scrollArea_2.setWidgetResizable(True)
        self.ui.scrollArea_2.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff)

    def apply_visual_metrics(self, metrics):
        self._metrics = metrics
        self.ui.label_2.apply_visual_metrics(metrics)
        self.set_embedded_mode(True)
        for layout_name in ('verticalLayout_14', 'horizontalLayout_7',
                            'horizontalLayout_8', 'horizontalLayout_9'):
            layout = getattr(self.ui, layout_name, None)
            if layout is not None:
                apply_page_layout_metrics(layout, metrics, margin=6, spacing=6)

        self._apply_connection_metrics()

        button_specs = (
            (self.ui.pushButton_9, 10, 110),
            (self.ui.pushButton_59, 10, 110),
            (getattr(self.ui, 'pushButton_release_network', None), 10, 110),
        )
        for button, base_font, min_width in button_specs:
            if button is None:
                continue
            apply_control_metrics(button, metrics, base_height=40,
                                  base_font=base_font, min_width=min_width)
            append_metric_stylesheet(
                button, 'task-a-multiplayer-landing',
                '#%s { font-size: %.6fpt; padding: %dpx; '
                'border-radius: %dpx; }' % (
                    button.objectName(), metrics.scaled_font(base_font),
                    metrics.scaled_spacing(5), metrics.scaled_spacing(15)))
            button.setFixedWidth(
                metrics.scaled_size(LANDING_UTILITY_BUTTON_BASE_WIDTH))
            button.setSizePolicy(
                QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)

        for label, base_font in ((self.ui.label_7, 20),
                                 (self.ui.label_6, 20),
                                 (self.ui.label_16, 10),
                                 (self.ui.label_8, 20),
                                 (self.ui.label_5, 24)):
            append_metric_stylesheet(
                label, 'task-a-multiplayer-landing',
                '#%s { font-size: %.6fpt; }' % (
                    label.objectName(), metrics.scaled_font(base_font)))
            self._scale_html(label, metrics.scale.scale_factor)
        self.root.updateGeometry()

    def relayout_for_size(self, size):
        self.set_embedded_mode(True)
        metrics = self._metrics
        if metrics is None:
            return
        # QScrollArea keeps the generated contents widget's design-time width
        # (866px) until a real resize event arrives.  On first navigation that
        # width is larger than the launcher's left pane, creating a horizontal
        # overflow that becomes visible only after dragging the scrollbar.
        viewport_width = self.ui.scrollArea_2.viewport().width()
        if viewport_width > 0:
            self.root.setMinimumWidth(0)
            self.root.setMaximumWidth(16777215)
            self.root.setFixedWidth(viewport_width)
        available_width = max(0, size.width())
        maximum = metrics.scaled_size(400)
        side = min(maximum, max(1, int(available_width * 0.36)))
        self.ui.label_22.setFixedSize(side, side)
