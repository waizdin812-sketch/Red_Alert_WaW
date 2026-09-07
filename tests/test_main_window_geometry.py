import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtCore, QtWidgets
from WAWlauncher import Window


def test_main_window_initial_size_does_not_lock_future_layout_space():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    host = QtWidgets.QWidget()
    Window._apply_fixed_screen_size(host)
    initial = host.size()
    available = host.screen().availableGeometry()
    assert initial.width() <= available.width()
    assert initial.height() <= available.height()
    smaller = QtCore.QSize(initial.width() - 40, initial.height() - 40)
    host.resize(smaller)
    assert host.size() == smaller
    host.resize(initial)
    assert host.size() == initial
