import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import pytest
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QProcess, QTimer
from PyQt5.QtTest import QTest
import sys
import time


def test_archived_map_is_exported_without_overwriting_edits(tmp_path):
    from launcher_lib.core.map_editor import export_map
    entry = {'section': '../bad/name', 'map_ext': '.yrm'}
    path = export_map(tmp_path, entry, b'[Map]\nSize=0,0,40,40')
    assert path.parent == tmp_path / 'maps' / 'Custom'
    path.write_bytes(b'edited')
    second = export_map(tmp_path, entry, b'original')
    assert path.read_bytes() == b'edited'
    assert second != path
    assert second.read_bytes() == b'original'


def test_local_map_opens_original(tmp_path):
    from launcher_lib.core.map_editor import export_map
    path = tmp_path / 'mine.yrm'
    path.write_bytes(b'map')
    assert export_map(tmp_path, {'is_local': True, 'local_path': str(path)}, None) == path


def test_page_is_lazy_and_hiding_stops_process(tmp_path):
    from launcher_lib.ui.map_editor_page import MapEditorPage
    app = QApplication.instance() or QApplication([])
    page = MapEditorPage(tmp_path)
    assert page.process is None
    assert not page._poll.isActive()
    page.show()
    app.processEvents()
    page.hide()
    app.processEvents()
    assert page.process is None
    assert not page._poll.isActive()
    page.deleteLater()


def test_leaving_page_kills_only_owned_process_without_blocking(tmp_path):
    from launcher_lib.ui.map_editor_page import MapEditorPage
    app = QApplication.instance() or QApplication([])
    page = MapEditorPage(tmp_path)
    page.show()
    child = QProcess(page)
    child.start(sys.executable, ['-c', 'import time; time.sleep(60)'])
    assert child.waitForStarted(5000)
    page.process = child
    child.finished.connect(lambda *_: page._finished(child, 0))
    page._poll.start(10000)
    ticks = []
    timer = QTimer()
    timer.timeout.connect(lambda: ticks.append(True))
    timer.start(1)
    started = time.monotonic()
    page.hide()
    assert time.monotonic() - started < 0.2
    assert page.process is None
    assert not page._poll.isActive()
    for _ in range(100):
        QTest.qWait(10)
        if not page._closing:
            break
    assert not page._closing
    QTest.qWait(20)
    assert ticks
    timer.stop()
    page.deleteLater()


def test_right_click_opens_clicked_map_after_filtering(monkeypatch):
    import ast
    from types import SimpleNamespace
    from unittest.mock import Mock
    from PyQt5.QtCore import QPoint, Qt
    from PyQt5.QtWidgets import QListWidget, QMenu
    app = QApplication.instance() or QApplication([])
    source = Path(__file__).resolve().parents[1] / 'launcher_lib/ui/singleplayer_window.py'
    tree = ast.parse(source.read_text(encoding='utf-8-sig'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'SinglePlayerWindow')
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == '_show_map_editor_menu')
    namespace = {'QMenu': QMenu}
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(source), 'exec'), namespace)
    widget = QListWidget()
    widget.addItems(['First', 'Clicked'])
    widget.resize(250, 160)
    widget.show()
    app.processEvents()
    maps = [{'section': 'one'}, {'section': 'two'}]
    emit = Mock()
    menus = []
    def choose(menu, position):
        menus.append(menu)
        assert menu.actions()[0].text() == '用地图编辑器打开'
        menu.actions()[0].trigger()
    monkeypatch.setattr(QMenu, 'exec_', choose)
    room = SimpleNamespace(map_list_widget=widget, filtered_maps=maps, map_editor_requested=SimpleNamespace(emit=emit))
    namespace['_show_map_editor_menu'](room, widget.visualItemRect(widget.item(1)).center())
    emit.assert_called_once_with({'section': 'two'})
    namespace['_show_map_editor_menu'](room, QPoint(200, 140))
    assert len(menus) == 1
    widget.close()
