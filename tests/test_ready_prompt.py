from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from test_multiplayer_paths import method


def owner():
    timer = Mock()
    timer.isActive.side_effect = lambda: timer.running
    timer.running = False
    timer.start.side_effect = lambda: setattr(timer, 'running', True)
    timer.stop.side_effect = lambda: setattr(timer, 'running', False)
    window = SimpleNamespace(
        _is_in_room=True, _is_host=False, _my_ready=False,
        _room_game_status='waiting', _btn_ready=Mock(),
        _ready_prompt_timer=timer, _ready_prompt_bright=False,
        _add_chat_system_msg=Mock(), _set_ready_button_style=Mock())
    window._btn_ready.styleSheet.return_value = 'base'
    for name in ('_on_ready_prompt_received', '_tick_ready_prompt', '_stop_ready_prompt'):
        fn = method(name)
        setattr(window, name, lambda *args, fn=fn: fn(window, *args))
    return window


def test_prompt_continues_flashing_and_reuses_timer():
    window = owner()
    window._on_ready_prompt_received('请准备')
    assert window._ready_prompt_timer.running
    assert window._ready_prompt_bright
    for _ in range(20):
        window._tick_ready_prompt()
    assert window._ready_prompt_timer.running
    assert window._btn_ready.setStyleSheet.call_count == 11
    timer = window._ready_prompt_timer
    window._on_ready_prompt_received('再次提醒')
    assert window._ready_prompt_timer is timer


@pytest.mark.parametrize('state', [
    {'_my_ready': True}, {'_is_in_room': False},
    {'_room_game_status': 'gaming'}, {'_is_host': True},
])
def test_prompt_stops_and_restores_style_when_no_longer_needed(state):
    window = owner()
    window._on_ready_prompt_received('请准备')
    for name, value in state.items():
        setattr(window, name, value)
    window._tick_ready_prompt()
    assert not window._ready_prompt_timer.running
    window._btn_ready.setToolTip.assert_called_with('')
    window._set_ready_button_style.assert_called_with(False)
