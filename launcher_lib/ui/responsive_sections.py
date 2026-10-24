"""Keep split panes readable by paging them when their minima no longer fit."""

from PyQt5 import QtCore, QtWidgets
from launcher_lib.core.performance_diagnostics import slow_stage


class ResponsiveSections(QtWidgets.QWidget):
    def __init__(self, orientation, titles, parent=None, defer_layout=False):
        super().__init__(parent)
        self._construction_pending = defer_layout
        self._titles = titles
        self._panes = []
        self._changing = False
        self._compact = False
        self._selected = 0
        self._splitter = QtWidgets.QSplitter(orientation)
        self._splitter.setChildrenCollapsible(False)
        self._tabs = QtWidgets.QTabWidget()
        self._tabs.setDocumentMode(True)
        self._tabs.hide()
        self._tabs.currentChanged.connect(self._remember_tab)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSizeConstraint(QtWidgets.QLayout.SetNoConstraint)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._splitter)
        layout.addWidget(self._tabs)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)

    def sizeHint(self):
        return self.minimumSizeHint()

    def finish_construction(self):
        self._construction_pending = False
        self.updateGeometry()

    def _remember_tab(self, index):
        if not self._changing and index >= 0:
            self._selected = index

    def addWidget(self, widget):
        self._panes.append(widget)
        self._splitter.addWidget(widget)

    def setStretchFactor(self, index, factor):
        self._splitter.setStretchFactor(index, factor)

    def setSizes(self, sizes):
        if not self._compact:
            horizontal = self.orientation() == QtCore.Qt.Horizontal
            minimums = self._minimums()
            minima = [m.width() if horizontal else m.height() for m in minimums]
            extent = self.width() if horizontal else self.height()
            available = max(0, extent - self._splitter.handleWidth() * (len(minima) - 1))
            extra = max(0, available - sum(minima))
            weights = [max(0, s - m) for s, m in zip(sizes, minima)]
            total = sum(weights) or 1
            self._splitter.setSizes([m + int(extra * w / total)
                                     for m, w in zip(minima, weights)])

    def setChildrenCollapsible(self, enabled):
        self._splitter.setChildrenCollapsible(enabled)

    def setHandleWidth(self, width):
        self._splitter.setHandleWidth(width)

    def orientation(self):
        return self._splitter.orientation()

    def setOrientation(self, orientation):
        self._splitter.setOrientation(orientation)

    def minimumSizeHint(self):
        # Panes can be visited individually; the split sum is not our minimum.
        return QtCore.QSize(0, 0)

    def apply_visual_metrics(self, metrics):
        self._tabs.setStyleSheet(
            'QTabWidget::pane { border: 0px; background: transparent; } '
            'QTabBar::tab { color: white; background: #292323; border: 1px solid #666666; '
            'font-size: %.6fpt; padding: %dpx %dpx; } '
            'QTabBar::tab:selected { background: #593333; }' % (
                metrics.scaled_font(10), metrics.scaled_spacing(5),
                metrics.scaled_spacing(8)))
        self.setHandleWidth(max(1, metrics.scaled_spacing(4)))

    def _minimums(self):
        if self._construction_pending:
            return [QtCore.QSize(0, 0) for _pane in self._panes]
        minima = []
        for pane in self._panes:
            hint = pane.minimumSizeHint().expandedTo(pane.minimumSize())
            # Scroll areas report their viewport chrome, not their content.
            if isinstance(pane, QtWidgets.QScrollArea) and pane.widget() is not None:
                content = pane.widget()
                hint = hint.expandedTo(content.minimumSizeHint())
                if content.layout() is not None:
                    hint = hint.expandedTo(content.layout().minimumSize())
            minima.append(hint.expandedTo(QtCore.QSize(0, 0)))
        return minima

    @slow_stage('launcher.responsive_reflow')
    def reflow(self):
        if self._construction_pending or self._changing or len(self._panes) < 2:
            return
        horizontal = self.orientation() == QtCore.Qt.Horizontal
        minima = [m.width() if horizontal else m.height() for m in self._minimums()]
        required = sum(minima) + self._splitter.handleWidth() * (len(minima) - 1)
        extent = self.width() if horizontal else self.height()
        compact = extent < required
        if compact == self._compact:
            return
        self._changing = True
        try:
            self._compact = compact
            if compact:
                for index, pane in enumerate(self._panes):
                    self._tabs.addTab(pane, self._titles[index])
                self._splitter.hide()
                self._tabs.show()
                self._tabs.setCurrentIndex(self._selected)
            else:
                for pane in self._panes:
                    self._splitter.addWidget(pane)
                    pane.show()
                self._tabs.hide()
                self._splitter.show()
            self.layout().activate()
        finally:
            self._changing = False

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow()
