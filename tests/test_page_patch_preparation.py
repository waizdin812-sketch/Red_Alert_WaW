import ast
from pathlib import Path
from unittest.mock import Mock

from PyQt5.QtCore import QCoreApplication
from launcher_lib.core.patch import patch_worker
from launcher_lib.utils import game_process


def test_entry_prepares_once_and_start_waits_for_result(monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    worker = Mock()
    factory = Mock(return_value=worker)
    monkeypatch.setattr(patch_worker, 'PatchWorker', factory)
    monkeypatch.setattr(game_process, 'is_game_process_running', lambda **kw: False)
    preparation = patch_worker.PagePatchPreparation('gamemd.exe', {})
    preparation.prepare()
    preparation.prepare()
    factory.assert_called_once()
    callback = Mock()
    preparation.when_ready(callback)
    callback.assert_not_called()
    preparation._completed(True, '')
    callback.assert_called_once_with(True, '')
    cached = Mock()
    preparation.when_ready(cached)
    cached.assert_not_called()
    app.processEvents()
    cached.assert_called_once_with(True, '')
    factory.assert_called_once()
    preparation.prepare()
    assert factory.call_count == 2


def test_failure_is_preserved_without_repatching_at_start(monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    preparation = patch_worker.PagePatchPreparation('gamemd.exe', {})
    preparation._completed(False, 'file busy')
    callback = Mock()
    preparation.when_ready(callback)
    app.processEvents()
    callback.assert_called_once_with(False, 'file busy')


def test_entry_does_not_patch_running_game(monkeypatch):
    monkeypatch.setattr(game_process, 'is_game_process_running', lambda **kw: True)
    factory = Mock()
    monkeypatch.setattr(patch_worker, 'PatchWorker', factory)
    preparation = patch_worker.PagePatchPreparation('gamemd.exe', {})
    preparation.prepare()
    factory.assert_not_called()


def test_pages_prepare_on_entry_and_start_handlers_only_wait():
    for filename, entry, handlers in (
        ('singleplayer_window.py', 'showEvent', ['_on_start_game']),
        ('multiplayer_window.py', '_show_room_page', ['_on_start_game', '_on_game_starting']),
    ):
        source = Path('launcher_lib/ui', filename).read_text(encoding='utf-8-sig')
        tree = ast.parse(source)
        methods = {node.name: node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
        assert '_prepare_page_patch' in ast.unparse(methods[entry])
        for handler in handlers:
            body = ast.unparse(methods[handler])
            assert '_wait_for_page_patch' in body
            assert 'PatchWorker(' not in body
