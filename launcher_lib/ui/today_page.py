"""Responsive metrics owner for the Designer-built Today page."""

import re

from PyQt5 import QtWidgets

from launcher_lib.core.config import BASE_TODAY_FLAG_H, BASE_TODAY_FLAG_W
from launcher_lib.ui.metrics_widgets import (
    append_metric_stylesheet,
    apply_control_metrics,
    apply_page_layout_metrics,
)


class TodayPageController:
    # demo128.py still contains five 20px Designer spacers between the cards
    # and the bottom actions.  They are decorative, but their fixed size hints
    # steal height from the card layouts when the launcher opens on a 1080p
    # screen (the default window is about 964x610 logical pixels).
    LEGACY_VERTICAL_SPACER_INDEXES = (2, 3, 4, 7, 8)

    LABEL_SPECS = {
        24: ('label_4', 'label_20', 'label_24'),
        18: ('label_19', 'label_21'),
    }

    def __init__(self, ui):
        self.ui = ui
        self.root = ui.tab_4
        self.root.setProperty('responsivePageManaged', True)
        self._html_baselines = {}

    def _scale_html(self, browser, factor):
        pattern = re.compile(
            r'(?i)(font-size\s*:\s*)([0-9]+(?:\.[0-9]+)?)(\s*pt)')
        current = browser.toHtml()
        structure = pattern.sub(r'\1\3', current)
        entry = self._html_baselines.get(browser)
        if entry is None or entry[0] != structure:
            entry = (structure, current)
            self._html_baselines[browser] = entry
        scaled = pattern.sub(
            lambda match: '%s%.6f%s' % (
                match.group(1), float(match.group(2)) * factor,
                match.group(3)),
            entry[1])
        if scaled != current:
            browser.setHtml(scaled)

    def apply_visual_metrics(self, metrics):
        self._theme_metrics = metrics
        for layout_name in ('horizontalLayout_16', 'verticalLayout_8',
                            'verticalLayout_9', 'verticalLayout_10'):
            layout = getattr(self.ui, layout_name, None)
            if layout is not None:
                apply_page_layout_metrics(layout, metrics, margin=6, spacing=6)

        flag_width = metrics.scaled_size(BASE_TODAY_FLAG_W)
        flag_height = metrics.scaled_size(BASE_TODAY_FLAG_H)
        for flag in (self.ui.graphicsView, self.ui.graphicsView_2):
            flag.setMinimumSize(0, flag_height)
            flag.setMaximumSize(flag_width, flag_height)
            flag.setSizePolicy(
                QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Fixed)

        browser_width = metrics.scaled_size(280)
        browser_height = metrics.scaled_size(100)
        for browser in (self.ui.textBrowser, self.ui.textBrowser_5):
            browser.setMinimumSize(0, browser_height)
            browser.setMaximumSize(browser_width, browser_height)
            browser.setSizePolicy(
                QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Fixed)
            font = browser.font()
            font.setPointSizeF(metrics.scaled_font(9))
            browser.setFont(font)
            self._scale_html(browser, metrics.scale.scale_factor)

        for base_font, names in self.LABEL_SPECS.items():
            for name in names:
                label = getattr(self.ui, name)
                append_metric_stylesheet(
                    label, 'task-a-today-metrics',
                    '#%s { font-size: %.6fpt; }' % (
                        label.objectName(), metrics.scaled_font(base_font)))
                label.ensurePolished()
                if name in ('label_19', 'label_21'):
                    # Keep a real row for the country name.  Without this,
                    # QVBoxLayout may place it inside the fixed-height flag
                    # when its parent is slightly shorter than its size hint.
                    label.setMinimumHeight(label.sizeHint().height())
                    label.setSizePolicy(
                        QtWidgets.QSizePolicy.Preferred,
                        QtWidgets.QSizePolicy.Minimum)
        apply_control_metrics(self.ui.pushButton_54, metrics,
                              base_height=40, base_font=14, min_width=100)
        append_metric_stylesheet(
            self.ui.pushButton_54, 'task-a-today-metrics',
            '#pushButton_54 { font-size: %.6fpt; }' % metrics.scaled_font(14))
        self.root.updateGeometry()

    def relayout_for_size(self, size):
        self.root.setMinimumSize(0, 0)
        self.root.setMaximumSize(16777215, 16777215)
        self.root.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        main_layout = getattr(self.ui, 'verticalLayout_10', None)
        if main_layout is not None:
            for index in self.LEGACY_VERTICAL_SPACER_INDEXES:
                item = main_layout.itemAt(index)
                spacer = item.spacerItem() if item is not None else None
                if spacer is not None:
                    spacer.changeSize(
                        0, 0, QtWidgets.QSizePolicy.Minimum,
                        QtWidgets.QSizePolicy.Fixed)
            main_layout.invalidate()
