import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtCore, QtWidgets
from launcher_lib.ui.waw_global_data_window import WawGlobalDataWindow


@pytest.mark.parametrize('width', [480, 640, 1000])
@pytest.mark.parametrize('long_map_name', [False, True])
def test_global_data_filters_fit_embedded_content(width, long_map_name):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    host = QtWidgets.QWidget()
    layout = QtWidgets.QVBoxLayout(host)
    page = WawGlobalDataWindow()
    if long_map_name:
        page.map_combo.addItem('Very long custom multiplayer map name ' * 6, 1)
        page.map_combo.setCurrentIndex(1)
    page.setWindowFlags(QtCore.Qt.Widget)
    layout.addWidget(page)
    host.resize(width, 600)
    host.show()
    try:
        for _ in range(5):
            app.processEvents()
        assert host.width() == width
        assert host.height() == 600
        controls = [page.map_combo, page.map_diff_combo, page.diff_combo,
                    page.lan_combo, page.sort_combo, page.refresh_btn, page.table]
        rects = [QtCore.QRect(control.mapTo(page, QtCore.QPoint()), control.size())
                 for control in controls]
        assert all(page.rect().contains(rect) for rect in rects)
        assert all(not first.intersects(second)
                   for index, first in enumerate(rects)
                   for second in rects[index + 1:])
    finally:
        host.hide()
        host.deleteLater()
