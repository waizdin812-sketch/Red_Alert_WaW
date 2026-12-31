import os
from unittest.mock import Mock

import pytest

from launcher_lib.core import game_focus as focus


def _simulate(monkeypatch, foreground, capture=True):
    gui = Mock()
    gui.EnumWindows.side_effect = lambda visit, ctx: visit(22, ctx)
    gui.GetForegroundWindow.side_effect = foreground
    gui.IsIconic.return_value = False
    gui.GetClassName.return_value = "Yuri's Revenge "
    gui.GetClientRect.return_value = (0, 0, 800, 600)
    gui.ScreenToClient.return_value = (345, 123)
    stop = Mock()
    stop.wait.return_value = False
    clock = iter(range(30))
    monkeypatch.setattr(focus.time, 'monotonic', lambda: next(clock))
    focus._handoff(gui, {11: os.getpid(), 22: 9981, 33: 9982}.get,
                   lambda: {9981}, capture, 15, stop)
    return gui


def test_launcher_once_then_capture(monkeypatch):
    gui = _simulate(monkeypatch, [11, 11, 22, 22, 22])
    gui.SetForegroundWindow.assert_called_once_with(22)
    gui.SendMessageTimeout.assert_called_once_with(22, 0x210, 0x207, (123 << 16) | 345, 2, 300)


@pytest.mark.parametrize('sequence', [[33], [22, 33], [22, 22, 33], [22, 11]])
def test_never_retake_focus(monkeypatch, sequence):
    gui = _simulate(monkeypatch, sequence)
    gui.SetForegroundWindow.assert_not_called()
    gui.SendMessageTimeout.assert_not_called()


def test_fullscreen_no_cursor_request(monkeypatch):
    gui = _simulate(monkeypatch, [22, 22], False)
    gui.SendMessageTimeout.assert_not_called()


def test_renderer_guard(tmp_path, monkeypatch):
    path = tmp_path / 'ddraw.ini'
    (tmp_path / 'ddraw.dll').write_bytes(b'test')
    path.write_text('[ddraw]\nwindowed=true\n')
    assert not focus._needs_capture(tmp_path)
    monkeypatch.setattr(focus, '_DDRAW', focus.hashlib.sha256(b'test').hexdigest())
    assert focus._needs_capture(tmp_path)
    for setting in ['fullscreen=true', 'devmode=true', 'windowed=false']:
        path.write_text('[ddraw]\nwindowed=true\n[gamemd]\n' + setting)
        assert not focus._needs_capture(tmp_path)
