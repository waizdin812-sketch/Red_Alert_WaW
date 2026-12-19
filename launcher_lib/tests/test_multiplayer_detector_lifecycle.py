"""A timed-out detector must remain owned rather than be overwritten."""
import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


@pytest.mark.parametrize('wait_error', [False, True])
def test_old_detector_is_retained_when_stop_fails(wait_error):
    source = Path(__file__).resolve().parents[1] / 'launcher_lib/core/game_mixin.py'
    tree = ast.parse(source.read_text(encoding='utf-8'))
    method = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == '_on_multiplayer_start')
    warning = Mock()
    namespace = dict(log_info=Mock(), log_warning=warning, logging=Mock())
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(source), 'exec'), namespace)
    old = Mock(running=True)
    old.isRunning.return_value = True
    if wait_error:
        old.wait.side_effect = RuntimeError('wait failed')
    window = SimpleNamespace(game_thread=old, rulesmd_value={},
                             pause_music_for_game_start=Mock())
    namespace['_on_multiplayer_start'](window, {})
    assert window.game_thread is old
    assert old.running is False
    old.wait.assert_called_once_with(2000)
    warning.assert_called_once()
