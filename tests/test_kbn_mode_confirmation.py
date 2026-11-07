import ast
import logging
import os
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest
from PyQt5.QtWidgets import QApplication, QCheckBox, QMessageBox


@pytest.mark.parametrize('old_mode', [0, 1])
@pytest.mark.parametrize('confirm', [False, True])
def test_checkbox_reflects_only_confirmed_mode(monkeypatch, old_mode, confirm):
    app = QApplication.instance() or QApplication([])
    tree = ast.parse(Path('launcher_lib/ui/kanbanniang_mixin.py').read_text(encoding='utf-8-sig'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'KanbanniangMixin')
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'button62')
    namespace = {'logging': logging, '_translate': lambda context, text: text}
    exec(compile(ast.Module(body=[method], type_ignores=[]), '<mode>', 'exec'), namespace)
    checkbox = QCheckBox()
    checkbox.setChecked(bool(old_mode))
    saved = {'kbn_windowset': old_mode}
    saves = []
    host = SimpleNamespace(_kanbanniang_initialized=True, kbn_windowset=old_mode,
        _kbn_mode_checkbox=checkbox,
        ui=SimpleNamespace(pushButton_62=SimpleNamespace(setText=lambda text: None)),
        user_config=SimpleNamespace(get=saved.get, set=saved.__setitem__, save=lambda: saves.append(True)))
    targets = []
    def question(*args):
        targets.append(args[2])
        return QMessageBox.Yes if confirm else QMessageBox.No
    monkeypatch.setattr(QMessageBox, 'question', question)
    monkeypatch.setattr(QMessageBox, 'information', lambda *args: None)
    checkbox.clicked.connect(lambda: namespace['button62'](host))
    checkbox.click()
    expected = 1 - old_mode if confirm else old_mode
    assert checkbox.isChecked() == bool(expected)
    assert host.kbn_windowset == expected
    assert saved['kbn_windowset'] == expected
    assert len(saves) == int(confirm)
    assert len(targets) == 1
    assert ('窗口内模式' if old_mode == 0 else '桌面模式') in targets[0].split('吗')[0]
    # Repeated cancellation must also keep the correct state and avoid saves.
    if not confirm:
        checkbox.click()
        assert checkbox.isChecked() == bool(old_mode)
        assert not saves
