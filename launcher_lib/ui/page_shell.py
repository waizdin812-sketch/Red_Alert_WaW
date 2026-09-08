"""Optional top-level shell for responsive pages used outside the launcher."""

from PyQt5.QtWidgets import QApplication, QDialog, QSizePolicy, QVBoxLayout

from launcher_lib.ui.page_contract import PageHostDispatcher
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale


class PageDialogShell(QDialog):
    """Host a page as a standalone dialog without leaking window geometry into it."""

    def __init__(self, page, title='', parent=None):
        super().__init__(parent)
        self._page = page
        self.setWindowTitle(title)
        embedded_mode = getattr(page, 'set_embedded_mode', None)
        if callable(embedded_mode):
            embedded_mode(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        page.setParent(self)
        page.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(page)

        screen = self.screen() or QApplication.primaryScreen()
        if screen is not None:
            available = screen.availableGeometry()
            width = min(available.width(), max(1080, int(available.width() * 0.82)))
            height = min(available.height(), max(800, int(available.height() * 0.82)))
            self.resize(width, height)
            frame = self.frameGeometry()
            frame.moveCenter(available.center())
            self.move(frame.topLeft())

        if (callable(getattr(page, 'apply_visual_metrics', None))
                and callable(getattr(page, 'relayout_for_size', None))):
            self._dispatcher = PageHostDispatcher(page)
            if screen is not None:
                self._dispatcher.set_metrics(
                    ThemeMetrics.from_scale(VisualScale.from_screen(screen)))

    @property
    def page(self):
        return self._page

    def closeEvent(self, event):
        close = getattr(self._page, 'close', None)
        if callable(close):
            close()
        super().closeEvent(event)
