import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtCore, QtWidgets
from launcher_lib.ui.wrapping_layout import WrappingLayout


def test_actions_wrap_and_return_to_one_row_without_overlap():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    page = QtWidgets.QWidget()
    layout = WrappingLayout(page)
    buttons = [QtWidgets.QPushButton(str(index)) for index in range(4)]
    for button in buttons:
        button.setFixedSize(100, 36)
        layout.addWidget(button)
    for width, rows in ((500, 1), (220, 2), (110, 4), (500, 1)):
        height = layout.heightForWidth(width)
        layout.setGeometry(QtCore.QRect(0, 0, width, height))
        rects = [button.geometry() for button in buttons]
        assert len({rect.y() for rect in rects}) == rows
        assert all(QtCore.QRect(0, 0, width, height).contains(rect) for rect in rects)
        assert all(not a.intersects(b) for index, a in enumerate(rects)
                   for b in rects[index + 1:])


def test_wrapped_text_gets_its_required_height_before_next_row():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    page = QtWidgets.QWidget()
    layout = WrappingLayout(page)
    label = QtWidgets.QLabel('Connection status and detailed server information ' * 8)
    label.setWordWrap(True)
    button = QtWidgets.QPushButton('Connect')
    button.setFixedSize(100, 36)
    layout.addWidget(label)
    layout.addWidget(button)
    for width in (140, 240, 140):
        height = layout.heightForWidth(width)
        layout.setGeometry(QtCore.QRect(0, 0, width, height))
        assert label.height() >= label.heightForWidth(label.width())
        assert button.y() > label.geometry().bottom()
        assert button.geometry().bottom() < height
