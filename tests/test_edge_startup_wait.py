from types import SimpleNamespace
from unittest.mock import Mock
from launcher_lib.core import helpers

def test_slow_edge_start_waits_past_old_deadline(tmp_path, monkeypatch):
    clock = [0.]
    monkeypatch.setattr(helpers.time, 'monotonic', lambda: clock[0])
    monkeypatch.setattr(helpers.time, 'sleep', lambda seconds: clock.__setitem__(0, clock[0] + seconds))
    log = tmp_path / 'server_error.txt'
    log.write_text('[ip=10.128.22.166]', encoding='utf-8')
    monkeypatch.setattr(helpers, 'get_adapter_ipv4', lambda name: '10.128.22.166' if clock[0] >= 20 else '')
    assert helpers.wait_for_edge_address('TAP', '10.128.22', log) == '10.128.22.166'
    assert clock[0] == 20

def test_log_alone_cannot_claim_connection_success(tmp_path, monkeypatch):
    clock = [0.]
    monkeypatch.setattr(helpers.time, 'monotonic', lambda: clock[0])
    monkeypatch.setattr(helpers.time, 'sleep', lambda seconds: clock.__setitem__(0, clock[0] + seconds))
    log = tmp_path / 'server_error.txt'
    log.write_text('[ip=10.128.22.166]', encoding='utf-8')
    monkeypatch.setattr(helpers, 'get_adapter_ipv4', lambda name: '')
    assert helpers.wait_for_edge_address('TAP', '10.128.22', log, timeout=2) is None
    assert clock[0] == 2

def test_address_without_edge_confirmation_is_not_success(tmp_path, monkeypatch):
    clock = [0.]
    monkeypatch.setattr(helpers.time, 'monotonic', lambda: clock[0])
    monkeypatch.setattr(helpers.time, 'sleep', lambda seconds: clock.__setitem__(0, clock[0] + seconds))
    log = tmp_path / 'server_error.txt'
    log.write_text('[ip=10.128.22.99]', encoding='utf-8')
    monkeypatch.setattr(helpers, 'get_adapter_ipv4', lambda name: '10.128.22.166')
    assert helpers.wait_for_edge_address('TAP', '10.128.22', log, timeout=2) is None
