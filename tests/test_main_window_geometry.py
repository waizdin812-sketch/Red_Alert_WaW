import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtCore, QtWidgets
from WAWlauncher import Window


def test_main_window_initial_size_is_minimum_but_allows_growth():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    host = QtWidgets.QWidget()
    Window._apply_fixed_screen_size(host)
    initial = host.size()
    available = host.screen().availableGeometry()
    assert initial.width() <= available.width()
    assert initial.height() <= available.height()
    assert host.minimumSize() == initial
    for smaller in (QtCore.QSize(initial.width() - 40, initial.height()),
                    QtCore.QSize(initial.width(), initial.height() - 40),
                    initial - QtCore.QSize(40, 40)):
        host.resize(smaller)
        assert host.size() == initial
    larger = initial + QtCore.QSize(80, 80)
    host.resize(larger)
    assert host.size() == larger
    host.showMaximized()
    app.processEvents()
    assert host.isMaximized()
    host.showNormal()
    host.resize(initial)
    assert host.size() == initial
    host.close()
