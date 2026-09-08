"""Responsive metrics owner for the sponsor page."""

from PyQt5 import QtWidgets

from launcher_lib.ui.metrics_widgets import (
    append_metric_stylesheet,
    apply_page_layout_metrics,
)


class SponsorPageController:
    def __init__(self, ui):
        self.ui = ui
        self.root = ui.tab_6
        self.root.setProperty('responsivePageManaged', True)
        self._metrics = None

    def apply_visual_metrics(self, metrics):
        self._metrics = metrics
        for layout_name in ('horizontalLayout_22', 'verticalLayout_16'):
            layout = getattr(self.ui, layout_name, None)
            if layout is not None:
                apply_page_layout_metrics(layout, metrics, margin=8, spacing=8)
        append_metric_stylesheet(
            self.ui.label_17, 'task-a-sponsor-metrics',
            '#label_17 { font-size: %.6fpt; }' % metrics.scaled_font(24))
        self.root.updateGeometry()

    def relayout_for_size(self, size):
        self.root.setMinimumSize(0, 0)
        self.root.setMaximumSize(16777215, 16777215)
        self.root.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        if self._metrics is None:
            return
        maximum = self._metrics.scaled_size(400)
        side = min(maximum, max(
            1, int(min(size.width(), size.height()) * 0.62)))
        self.ui.label_18.setFixedSize(side, side)
