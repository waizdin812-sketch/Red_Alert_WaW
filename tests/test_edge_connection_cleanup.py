from types import SimpleNamespace
from unittest.mock import Mock
from launcher_lib.core import helpers
import ast
from pathlib import Path
import pytest


def test_reconnect_releases_only_owned_resources_before_selection(monkeypatch):
    owner = SimpleNamespace(_edge_service_name='WAW_test',
                            _edge_adapter_name='my TAP', online_server_level=0, n2n_ip='10.1.1.2')
    monkeypatch.setattr(helpers, 'window', owner)
    calls = []
    monkeypatch.setattr(helpers, '_cleanup_edge_resources',
                        lambda service, adapter: calls.append((service, adapter)))
    def select(mapping):
        assert calls == [('WAW_test', 'my TAP')]
        assert owner.n2n_ip is None
        return 'my TAP'
    monkeypatch.setattr(helpers, 'init_adapters_ip', select)
    assert helpers.prepare_current_edge_adapter({}) == 'my TAP'
    assert owner._edge_service_name is None


def test_adapter_inventory_can_settle_after_cleanup(monkeypatch):
    monkeypatch.setattr(helpers, 'window', None)
    monkeypatch.setattr(helpers, 'cleanup_current_edge_resources', Mock())
    select = Mock(side_effect=[None, None, 'TAP'])
    monkeypatch.setattr(helpers, 'init_adapters_ip', select)
    monkeypatch.setattr(helpers.time, 'sleep', Mock())
    assert helpers.prepare_current_edge_adapter() == 'TAP'
    assert select.call_count == 3


def test_foreign_configured_adapters_remain_occupied():
    selected, candidates, occupied = helpers.select_available_virtual_adapter({
        'VPN': {'name': 'TAP-Windows Adapter V9', 'ip': '10.8.0.1'},
        'WAW': {'name': 'TAP-Windows Adapter V9', 'ip': '169.254.1.2'},
    })
    assert selected == 'WAW'
    assert occupied == ['VPN']


def test_failed_connection_cleans_up_before_reenabling_button(tmp_path):
    source = Path('launcher_lib/core/threads.py')
    tree = ast.parse(source.read_text(encoding='utf-8'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'OnlineThread')
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'run')
    events = []
    window = SimpleNamespace(online_mapping={'test': 'server'}, virture_ip_mapping={},
                             realpath=str(tmp_path), n2n_ip='stale', online_server='test',
                             current_virture_ip='10.1.1')
    backend = SimpleNamespace(window=window, prepare_current_edge_adapter=Mock(return_value=None),
                              cleanup_current_edge_resources=lambda: events.append('cleanup'))
    ns = dict(helpers=backend, logging=Mock(), log_info=Mock(), log_error=Mock(),
              log_warning=Mock(), subrun=Mock(), os=__import__('os'))
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(source), 'exec'), ns)
    thread = SimpleNamespace(selected_server_index=0, selected_server_text='test',
                             ui_state=SimpleNamespace(emit=lambda s: events.append(s)))
    ns['run'](thread)
    assert events == ['connecting', 'cleanup', 'failed']
    assert window.n2n_ip is None


def test_repeated_click_does_not_enter_connection_flow():
    source = Path('launcher_lib/core/game_mixin.py')
    tree = ast.parse(source.read_text(encoding='utf-8'))
    method = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'button7')
    ns = {}
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(source), 'exec'), ns)
    button = Mock()
    button.isEnabled.return_value = True
    worker = Mock()
    worker.isRunning.return_value = True
    owner = SimpleNamespace(ui=SimpleNamespace(pushButton_8=button), online_thread=worker)
    ns['button7'](owner)
    button.text.assert_not_called()


@pytest.mark.parametrize('network,blocked', [(False, False), (True, True), (False, True)])
def test_disconnect_still_cleans_up_when_connection_is_not_allowed(network, blocked):
    source = Path('launcher_lib/core/game_mixin.py')
    tree = ast.parse(source.read_text(encoding='utf-8'))
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'button7')
    critical, cleanup = Mock(), Mock()
    ns = dict(logging=Mock(), log_info=Mock(), QMessageBox=SimpleNamespace(critical=critical),
              break_connection_button_style='', break_connection_combo_box_style='',
              break_connection_button_style_reset='', break_connection_combo_box_style_reset='',
              terminate_edge_process_gracefully=cleanup, init_adapters_ip=Mock(),
              time=SimpleNamespace(sleep=Mock()), QApplication=Mock(),
              _translate=lambda context, text: text, error_msg=Mock())
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), 'exec'), ns)
    button = Mock()
    button.isEnabled.return_value = True
    button.text.return_value = '断开连接'
    window = SimpleNamespace(
        ui=SimpleNamespace(pushButton_8=button, comboBox_2=Mock(), label_2=Mock()),
        online_thread=Mock(isRunning=Mock(return_value=False)), detect_online_thread=Mock(),
        connect_network=network, player_id='player', bad_ids=['player'] if blocked else [],
        online_server='server', virture_ip_mapping={}, n2n_ip='10.0.0.1',
        current_virture_ip='10.0.0', _multiplayer_window=Mock())
    ns['button7'](window)
    critical.assert_not_called()
    ns['error_msg'].assert_not_called()
    cleanup.assert_called_once_with('server')
    window._multiplayer_window.handle_server_disconnected.assert_called_once()
    assert window.online_server is None
    assert window.n2n_ip is None
    assert window.current_virture_ip is None
    button.setText.assert_called_with('连接')
