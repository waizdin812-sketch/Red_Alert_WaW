import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtWidgets
import pytest
from launcher_lib.ui.waw_database import WAWDatabaseWindow


@pytest.mark.parametrize('width,height', [(480, 480), (900, 600)])
def test_database_empty_page_fits_launcher_content_area(width, height):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    page = WAWDatabaseWindow({'general': {}}, {}, {})
    page.resize(width, height)
    page.show()
    for _ in range(3):
        app.processEvents()
    assert page.width() == width
    assert page.height() == height
    page.hide()
    page.deleteLater()


def test_database_embedded_wide_attributes_remain_scroll_accessible():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    host = QtWidgets.QWidget()
    layout = QtWidgets.QVBoxLayout(host)
    page = WAWDatabaseWindow({'general': {}}, {}, {})
    layout.addWidget(page)
    page.empty_hint.hide()
    page.left_card.show()
    page.left_card._weapons_container.show()
    host.resize(480, 480)
    host.show()
    try:
        for _ in range(5):
            app.processEvents()
        assert host.width() == 480
        assert host.height() == 480
        assert host.rect().contains(page.geometry())
        scrollbar = page._unit_scroll.horizontalScrollBar()
        assert scrollbar.maximum() > 0
        assert scrollbar.isVisible()
        scrollbar.setValue(scrollbar.maximum())
        app.processEvents()
        assert scrollbar.value() == scrollbar.maximum()
    finally:
        host.hide()
        host.deleteLater()


def test_database_attribute_columns_reflow_with_viewport():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    page = WAWDatabaseWindow({'general': {}}, {}, {})
    page.empty_hint.hide()
    page.left_card.show()
    page.left_card._weapons_container.show()
    page.show()
    try:
        for width in (1000, 480, 1000):
            page.resize(width, 600)
            for _ in range(5):
                app.processEvents()
            attrs = page.left_card._attrs_container.geometry()
            weapons = page.left_card._weapons_container.geometry()
            if width == 480:
                assert weapons.top() > attrs.bottom()
            else:
                assert weapons.left() > attrs.right()
            assert not attrs.intersects(weapons)
    finally:
        page.hide()
        page.deleteLater()
