import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import time
from unittest.mock import patch
from PyQt5 import QtWidgets
from launcher_lib.ui import adapter_metrics_dialog as module
from launcher_lib.core import adapter_metrics as backend


def wait(app, dialog):
    deadline = time.monotonic() + 5
    while dialog._task is not None and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(.01)
    assert dialog._task is None


def test_dialog_refresh_apply_and_error():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    rows = [dict(Index=4, Name='测试网卡', Description='Virtual adapter', Status='Up',
                 Family='IPv4', Addresses='10.0.0.2', Metric=25, Automatic='Enabled')]
    with patch.object(module, 'list_adapter_metrics', return_value=rows), patch.object(module, 'set_adapter_metric') as setter:
        dialog = module.AdapterMetricsDialog()
        wait(app, dialog)
        assert dialog.table.rowCount() == 1
        dialog.table.selectRow(0)
        assert dialog.automatic.isChecked()
        dialog.automatic.setChecked(False)
        dialog.metric.setValue(8)
        dialog.apply()
        wait(app, dialog)
        setter.assert_called_once_with(4, 'IPv4', 8, False)
        with patch.object(module, 'list_adapter_metrics', side_effect=RuntimeError('access denied')):
            dialog.refresh()
            wait(app, dialog)
            assert 'access denied' in dialog.status.text()
        dialog.close()


def test_metric_command_and_validation():
    with patch.object(backend, '_powershell') as run:
        backend.set_adapter_metric(5, 'IPv4', 7)
        assert '-InterfaceIndex 5 -AddressFamily IPv4 -AutomaticMetric Disabled -InterfaceMetric 7' in run.call_args.args[0]
        backend.set_adapter_metric(5, 'IPv6', 7, True)
        assert '-AutomaticMetric Enabled' in run.call_args.args[0]
        assert '-InterfaceMetric' not in run.call_args.args[0]
        for args in [(0,'IPv4',1), (1,'bad',1), (1,'IPv4',0), (1,'IPv4',10000)]:
            try:
                backend.set_adapter_metric(*args)
                assert False
            except ValueError:
                pass


def test_button_position():
    from launcher_lib.ui.demo128 import Ui_MainWindow
    from launcher_lib.core.init_mixin import InitMixin
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    class Host(QtWidgets.QMainWindow, InitMixin):
        def release_all_virtual_network_adapters(self):
            pass
    host = Host()
    host.ui = Ui_MainWindow()
    host.ui.setupUi(host)
    host._install_release_network_button()
    host._install_adapter_info_button()
    host._install_adapter_info_button()
    layout = host.ui.horizontalLayout_35
    assert layout.indexOf(host.ui.pushButton_adapter_info) == layout.indexOf(host.ui.pushButton_release_network) + 1
    assert host.ui.pushButton_adapter_info.text() == '获取网卡信息'
    host.close()


def test_ipv4_query_excludes_hidden_and_keeps_disconnected():
    import json
    rows = [dict(Index=7, Name='TAP', Description='TAP-Windows Adapter V9',
                 Status='Disconnected', Family='IPv4', Addresses='', Metric=1, Automatic='Disabled')]
    with patch.object(backend, '_powershell', return_value=json.dumps(rows)) as run:
        assert backend.list_adapter_metrics() == rows
        command = run.call_args.args[0]
        assert '(Get-NetAdapter)' in command
        assert '-IncludeHidden' not in command
        assert '-AddressFamily IPv4' in command
        assert 'Status -eq' not in command


def test_compact_columns_and_refresh_preserves_selection():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    rows = [dict(Index=7, Name='TAP', Description='TAP-Windows Adapter V9',
                 Status='Disconnected', Family='IPv4', Addresses='', Metric=1, Automatic='Disabled')]
    parent = QtWidgets.QWidget()
    parent._edge_adapter_name = 'TAP'
    with patch.object(module, 'list_adapter_metrics', return_value=rows):
        dialog = module.AdapterMetricsDialog(parent)
        wait(app, dialog)
        assert dialog.table.columnCount() == 6
        assert dialog.table.item(0, 0).text() == 'TAP-Windows Adapter V9'
        assert dialog.table.item(0, 1).text() == '未连接'
        assert dialog.table.item(0, 5).text() == '当前联机'
        dialog.table.selectRow(0)
        dialog.refresh()
        wait(app, dialog)
        assert dialog.table.currentRow() == 0
        assert dialog.apply_button.isEnabled()
        dialog.close()
        parent.close()
