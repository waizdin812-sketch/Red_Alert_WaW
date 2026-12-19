import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QListWidget

from launcher_lib.ui.map_search import MapSearchEdit, normalize_map_name


@pytest.fixture
def search_ui():
    app = QApplication.instance() or QApplication([])
    window = QWidget()
    layout = QVBoxLayout(window)
    maps = QListWidget()
    maps.addItems(['黃金海岸', '冰天雪地', '台湾海峡', '黄金', 'Golden Coast'])
    search = MapSearchEdit(maps)
    layout.addWidget(maps)
    layout.addWidget(search)
    window.show()
    search.setFocus()
    app.processEvents()
    yield app, maps, search
    window.close()
    window.deleteLater()
    app.processEvents()


@pytest.mark.parametrize('query,expected', [('黄金海岸', 0), ('臺灣海峽', 2),
                                           ('ＧＯＬＤＥＮ', 4), ('黄金', 3)])
def test_search_selects_only_after_return(search_ui, query, expected):
    app, maps, search = search_ui
    maps.setCurrentRow(1)
    selected = []
    maps.currentRowChanged.connect(selected.append)
    search.setText(query)
    app.processEvents()
    assert maps.currentRow() == 1
    QTest.keyClick(search, Qt.Key_Return)
    app.processEvents()
    assert maps.currentRow() == expected
    assert selected == [expected]


def test_no_match_clear_rebuild_and_readonly(search_ui):
    app, maps, search = search_ui
    maps.setCurrentRow(1)
    search.setText('不存在')
    QTest.keyClick(search, Qt.Key_Return)
    assert maps.currentRow() == 1
    search.setText('黄金')
    maps.clear()
    maps.addItems(['冰天雪地', '黃金海岸'])
    app.processEvents()
    QTest.keyClick(search, Qt.Key_Return)
    assert maps.currentRow() == 1
    maps.setEnabled(False)
    assert not search.isEnabled()
    maps.setEnabled(True)
    assert search.isEnabled()
    search.clear()
    assert search._matches.rowCount() == 0
    assert maps.count() == 2


def test_popup_keyboard_selects_second_suggestion(search_ui):
    app, maps, search = search_ui
    search.setText('海')
    app.processEvents()
    popup = search.completer().popup()
    popup.setCurrentIndex(search.completer().completionModel().index(1, 0))
    QTest.keyClick(popup, Qt.Key_Return)
    app.processEvents()
    assert maps.currentRow() == 2
