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


def test_page_creation_never_loads_native_editor(tmp_path, monkeypatch):
    from launcher_lib.ui.map_editor_page import MapEditorPage
    from launcher_lib.core import fa2sp
    from unittest.mock import Mock
    app = QApplication.instance() or QApplication([])
    load = Mock(side_effect=AssertionError('unexpected native load'))
    monkeypatch.setattr(fa2sp, 'HostedEditor', load)
    page = MapEditorPage(tmp_path)
    page.show()
    app.processEvents()
    assert page._editor is None
    load.assert_not_called()
    page.close()


def test_editor_menu_omits_local_fa2sp_action(tmp_path, monkeypatch):
    from unittest.mock import Mock
    from launcher_lib.ui.map_editor_page import MapEditorPage
    from launcher_lib.core import fa2sp

    app = QApplication.instance() or QApplication([])
    page = MapEditorPage(tmp_path)
    monkeypatch.setattr(fa2sp, 'HostedEditor', lambda *_args: Mock())
    monkeypatch.setattr(page, '_fill_menu', lambda *_args: None)
    page.show()
    page._start_native_editor(None, page._generation)

    assert [action.text() for action in page.menus.actions()] == ['地形管理器']
    page.close()


def test_leaving_page_releases_editor_once(tmp_path):
    from launcher_lib.ui.map_editor_page import MapEditorPage
    from unittest.mock import Mock
    app = QApplication.instance() or QApplication([])
    page = MapEditorPage(tmp_path)
    page.show()
    editor = page._editor = Mock()
    page.hide()
    page.stop()
    editor.close.assert_called_once_with()
    assert page._editor is None


def test_right_click_opens_clicked_map_after_filtering(monkeypatch):
    import ast
    from types import SimpleNamespace
    from unittest.mock import Mock
    from PyQt5.QtCore import QPoint, Qt
    from PyQt5.QtWidgets import QListWidget, QMenu
    app = QApplication.instance() or QApplication([])
    source = Path(__file__).resolve().parents[1] / 'ui/singleplayer_window.py'
    tree = ast.parse(source.read_text(encoding='utf-8-sig'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'SinglePlayerWindow')
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == '_show_map_editor_menu')
    namespace = {'QMenu': QMenu, 'MAP_EDITOR_ENABLED': True}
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


def test_embedded_menu_reloads_commands_and_dispatches_to_editor(tmp_path):
    from unittest.mock import Mock
    from launcher_lib.ui.map_editor_page import MapEditorPage
    app = QApplication.instance() or QApplication([])
    page = MapEditorPage(tmp_path)
    editor = page._editor = Mock()
    editor.menu_items.side_effect = lambda path: (
        [(0, 'File', True, -1, 0)] if not path else
        [(0, 'Save', False, 42, 0), (1, 'Disabled', False, 43, 3)]
    )
    page._fill_menu(page.menus, ())
    menu = page.menus.actions()[0].menu()
    menu.aboutToShow.emit()
    save, disabled = menu.actions()
    assert not disabled.isEnabled()
    save.trigger()
    editor.command.assert_called_once_with(42)
    menu.aboutToShow.emit()
    assert len(menu.actions()) == 2
    page.stop()
    assert not page.menus.actions()
    page.close()


def test_disabled_editor_ignores_direct_requests():
    import ast
    from launcher_lib.core.map_editor import MAP_EDITOR_ENABLED
    from launcher_lib.ui.singleplayer_window import SinglePlayerWindow

    assert not MAP_EDITOR_ENABLED
    SinglePlayerWindow._show_map_editor_menu(object(), None)
    source = Path(__file__).resolve().parents[2] / 'WAWlauncher.py'
    tree = ast.parse(source.read_text(encoding='utf-8-sig'))
    method = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == '_embed_map_editor')
    namespace = {'MAP_EDITOR_ENABLED': MAP_EDITOR_ENABLED}
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(source), 'exec'), namespace)
    namespace['_embed_map_editor'](object(), {'section': 'test'})
