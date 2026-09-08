import subprocess
from types import SimpleNamespace
from unittest.mock import patch

from launcher_lib.ui.multiplayer_window import MultiPlayerWindow


def test_windows_ping_probe_does_not_create_console_window():
    host = SimpleNamespace()
    completed = SimpleNamespace(returncode=0, stdout=b'Average = 12ms', stderr=b'')
    with patch('platform.system', return_value='Windows'), \
            patch('launcher_lib.ui.multiplayer_window.subprocess.run', return_value=completed) as run:
        assert MultiPlayerWindow._ping_ip(host, '10.0.0.2') == 12
    assert run.call_args.kwargs['creationflags'] == getattr(
        subprocess, 'CREATE_NO_WINDOW', 0x08000000)


def test_non_windows_ping_probe_has_no_windows_creation_flag():
    host = SimpleNamespace()
    completed = SimpleNamespace(returncode=0, stdout=b'min/avg/max/mdev = 1/4/8/1', stderr=b'')
    with patch('platform.system', return_value='Linux'), \
            patch('launcher_lib.ui.multiplayer_window.subprocess.run', return_value=completed) as run:
        assert MultiPlayerWindow._ping_ip(host, '10.0.0.2') == 4
    assert 'creationflags' not in run.call_args.kwargs
