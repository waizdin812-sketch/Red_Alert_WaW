"""Queued, page-owned layout refreshes for incrementally migrated pages."""

from PyQt5 import QtCore, QtWidgets


class ResponsivePage(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty('responsivePageManaged', True)
        self.visual_metrics = None
        self.available_size = QtCore.QSize()
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding,
                           QtWidgets.QSizePolicy.Expanding)
        self.visual_dispatcher = PageHostDispatcher(self)

    def apply_visual_metrics(self, metrics):
        self.visual_metrics = metrics

    def relayout_for_size(self, size):
        self.available_size = QtCore.QSize(size)


class PageHostDispatcher(QtCore.QObject):
    """Own a cancellable timer; apply metrics before allocating page content."""

    def __init__(self, page, controller=None):
        super().__init__(page)
        self._page = page
        self._controller = controller if controller is not None else page
        self._metrics = None
        self._refreshing = False
        self._timer = QtCore.QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._refresh)
        page.installEventFilter(self)

    def watch(self, widget):
        """Refresh when a business-owned child replaces style or state."""
        if widget is not None:
            widget.installEventFilter(self)
        return widget

    def set_metrics(self, metrics):
        self._metrics = metrics
        self.request_refresh()

    def request_refresh(self):
        if not self._refreshing and not self._timer.isActive():
            self._timer.start(0)

    def eventFilter(self, watched, event):
        if event.type() in (QtCore.QEvent.Resize, QtCore.QEvent.Show,
                            QtCore.QEvent.ParentChange, QtCore.QEvent.StyleChange,
                            QtCore.QEvent.FontChange, QtCore.QEvent.PaletteChange,
                            QtCore.QEvent.EnabledChange):
            self.request_refresh()
        return super().eventFilter(watched, event)

    def _refresh(self):
        if self._metrics is None:
            return
        self._refreshing = True
        try:
            self._controller.apply_visual_metrics(self._metrics)
            self._controller.relayout_for_size(self._page.contentsRect().size())
            layout = self._page.layout()
            if layout is not None:
                layout.activate()
        finally:
            self._refreshing = False
