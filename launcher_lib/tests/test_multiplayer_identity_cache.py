"""Room identity defaults survive a new launcher instance without restoring other settings."""
import ast
import json
import logging
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication, QComboBox

SOURCE = Path(__file__).resolve().parents[1] / 'launcher_lib/ui/multiplayer_window.py'


def methods():
    tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
    names = {'_multiplayer_identity_path', '_load_last_multiplayer_identity',
             '_save_last_multiplayer_identity', '_apply_last_multiplayer_identity'}
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'MultiPlayerWindow')
    nodes = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in names]
    namespace = dict(os=os, json=json, logging=logging, Qt=Qt,
                     color_mapping={'#red': 0, '#blue': 1})
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SOURCE), 'exec'), namespace)
    return namespace


def instance(root, ns):
    window = SimpleNamespace(realpath=str(root))
    window._multiplayer_identity_path = lambda: ns['_multiplayer_identity_path'](window)
    return window


@pytest.mark.parametrize('color', ['#blue', '随机'])
def test_restart_restores_only_identity_once(tmp_path, color):
    app = QApplication.instance() or QApplication([])
    ns = methods()
    first = instance(tmp_path, ns)
    ns['_save_last_multiplayer_identity'](first, dict(country='测试国', color=color, team='B', position='5'))
    saved = json.loads(Path(first._multiplayer_identity_path()).read_text(encoding='utf-8'))
    assert saved == {'country': '测试国', 'color': color}
    second = instance(tmp_path, ns)
    second._preferred_identity = ns['_load_last_multiplayer_identity'](second)
    country, colors = QComboBox(), QComboBox()
    country.addItems(['随机', '测试国'])
    for value in ('随机', '#red', '#blue'):
        colors.addItem(value, value)
    second._slot_rows = [{'country_combo': country, 'color_combo': colors}]
    second._slot_assignments = ['me']
    second._my_player_id = 'me'
    second._room_players = {'me': {'config': {'team': 'A', 'position': '随机'}}}
    second.country_list = ['随机', '测试国']
    second._on_my_config_changed = Mock()
    ns['_apply_last_multiplayer_identity'](second)
    assert country.currentText() == '测试国'
    assert colors.currentData() == color
    assert second._room_players['me']['config'] == {'team': 'A', 'position': '随机'}
    country.setCurrentIndex(0)
    ns['_apply_last_multiplayer_identity'](second)
    assert country.currentText() == '随机'  # Later refreshes cannot override choices.
    second._on_my_config_changed.assert_called_once()


def test_missing_or_broken_cache_uses_defaults(tmp_path):
    ns = methods()
    window = instance(tmp_path, ns)
    expected = {'country': '随机', 'color': '随机'}
    assert ns['_load_last_multiplayer_identity'](window) == expected
    path = Path(window._multiplayer_identity_path())
    path.parent.mkdir()
    for content in ('{broken', '[]', '{"country":null,"color":42}'):
        path.write_text(content, encoding='utf-8')
        assert ns['_load_last_multiplayer_identity'](window) == expected


def test_interrupted_save_keeps_previous_cache(tmp_path, monkeypatch):
    ns = methods()
    window = instance(tmp_path, ns)
    ns['_save_last_multiplayer_identity'](window, {'country': '测试国', 'color': '#blue'})
    def fail(*args):
        raise OSError('disk unavailable')
    monkeypatch.setattr(os, 'replace', fail)
    ns['_save_last_multiplayer_identity'](window, {'country': '随机', 'color': '#red'})
    assert ns['_load_last_multiplayer_identity'](window) == {'country': '测试国', 'color': '#blue'}
    assert not list(Path(window._multiplayer_identity_path()).parent.glob('*.tmp'))
