"""Background adapter inspection and per-interface metric editing."""
from PyQt5 import QtCore, QtWidgets
from launcher_lib.core.adapter_metrics import list_adapter_metrics, set_adapter_metric


class _NetworkTask(QtCore.QThread):
    result = QtCore.pyqtSignal(object, str)

    def __init__(self, action, parent):
        super().__init__(parent)
        self.action = action

    def run(self):
        try:
            self.result.emit(self.action(), '')
        except Exception as exc:
            self.result.emit(None, str(exc))


class AdapterMetricsDialog(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('网卡信息与跃点数设置')
        self.resize(980, 520)
        self._task = None
        self._rows = []
        layout = QtWidgets.QVBoxLayout(self)
        note = QtWidgets.QLabel('选择网卡的 IPv4 或 IPv6 行后设置跃点数。数值越小，接口优先级越高；修改需要管理员权限。')
        note.setWordWrap(True)
        layout.addWidget(note)
        self.table = QtWidgets.QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(['索引', '网卡名称', '描述', '状态', '协议', 'IP 地址', '跃点数', '自动跃点'])
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self._selection_changed)
        layout.addWidget(self.table)
        controls = QtWidgets.QHBoxLayout()
        self.refresh_button = QtWidgets.QPushButton('刷新网卡信息')
        self.refresh_button.clicked.connect(self.refresh)
        controls.addWidget(self.refresh_button)
        controls.addWidget(QtWidgets.QLabel('跃点数：'))
        self.metric = QtWidgets.QSpinBox()
        self.metric.setRange(1, 9999)
        controls.addWidget(self.metric)
        self.automatic = QtWidgets.QCheckBox('自动跃点')
        self.automatic.toggled.connect(lambda checked: self.metric.setEnabled(not checked))
        controls.addWidget(self.automatic)
        self.apply_button = QtWidgets.QPushButton('应用到所选网卡')
        self.apply_button.clicked.connect(self.apply)
        controls.addWidget(self.apply_button)
        close = QtWidgets.QPushButton('关闭')
        close.clicked.connect(self.close)
        controls.addWidget(close)
        layout.addLayout(controls)
        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        layout.addWidget(self.status)
        self.refresh()

    def _selection_changed(self):
        row = self.table.currentRow()
        valid = 0 <= row < len(self._rows) and self._rows[row]['Family'] in ('IPv4', 'IPv6')
        self.apply_button.setEnabled(valid and self._task is None)
        if valid:
            info = self._rows[row]
            self.metric.setValue(max(1, info['Metric'] or 1))
            self.automatic.setChecked(info['Automatic'] == 'Enabled')
            self.metric.setEnabled(not self.automatic.isChecked())

    def _start(self, action, applying=False):
        if self._task is not None:
            return
        self.refresh_button.setEnabled(False)
        self.apply_button.setEnabled(False)
        self.table.setEnabled(False)
        self.status.setText('正在应用并重新读取网卡信息…' if applying else '正在获取网卡信息…')
        task = self._task = _NetworkTask(action, self)
        self._result = (None, '')
        task.result.connect(self._receive_result)
        task.finished.connect(self._finished)
        task.start()

    def _receive_result(self, rows, error):
        self._result = (rows, error)

    def _finished(self):
        task, self._task = self._task, None
        task.deleteLater()
        self.refresh_button.setEnabled(True)
        self.table.setEnabled(True)
        rows, error = self._result
        if error:
            self.status.setText('操作失败：' + error)
        else:
            self._rows = rows
            self.table.setRowCount(0)
            self.table.setRowCount(len(rows))
            for r, info in enumerate(rows):
                for c, key in enumerate(('Index', 'Name', 'Description', 'Status', 'Family', 'Addresses', 'Metric', 'Automatic')):
                    value = info.get(key)
                    self.table.setItem(r, c, QtWidgets.QTableWidgetItem('—' if value is None else str(value)))
            self.status.setText('已读取 %d 张网卡，%d 条协议记录。' % (len({r['Index'] for r in rows}), len(rows)))
        self._selection_changed()

    def refresh(self):
        self._start(list_adapter_metrics)

    def apply(self):
        row = self.table.currentRow()
        if self._task is not None or not 0 <= row < len(self._rows):
            return
        info = self._rows[row]
        metric, automatic = self.metric.value(), self.automatic.isChecked()
        def action():
            set_adapter_metric(info['Index'], info['Family'], metric, automatic)
            return list_adapter_metrics()
        self._start(action, applying=True)

    def closeEvent(self, event):
        if self._task is not None:
            self.status.setText('正在操作网卡，请等待操作完成后关闭。')
            event.ignore()
            return
        super().closeEvent(event)

    def reject(self):
        if self._task is None:
            super().reject()
