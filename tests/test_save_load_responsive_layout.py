import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtCore, QtWidgets
from launcher_lib.ui.singleplayer_save_load import SaveLoadPage


@pytest.mark.parametrize('width,height', [(480, 360), (640, 480), (1000, 700)])
def test_save_list_fits_and_last_save_remains_reachable(width, height):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    page = SaveLoadPage()
    listing = page._save_list_widget
    listing.addItems(['Saved game %d' % index for index in range(100)])
    page.resize(width, height)
    page.show()
    try:
        for _ in range(5):
            app.processEvents()
        assert page.size() == QtCore.QSize(width, height)
        assert page.rect().contains(listing.geometry())
        buttons = page.findChildren(QtWidgets.QPushButton)
        assert all(page.rect().contains(button.geometry()) for button in buttons)
        assert all(not listing.geometry().intersects(button.geometry())
                   for button in buttons)
        listing.setCurrentRow(99)
        listing.scrollToItem(listing.item(99))
        app.processEvents()
        assert listing.viewport().rect().intersects(listing.visualItemRect(listing.item(99)))
        assert page._load_game_btn.isEnabled()
    finally:
        page.hide()
        page.deleteLater()
