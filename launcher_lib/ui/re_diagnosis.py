"""Offline RE diagnosis dialog. No runtime probe is attached by this UI."""
import sys
import uuid
from datetime import datetime
from pathlib import Path
from PyQt5 import QtCore,QtGui,QtWidgets
from launcher_lib.tools.re_diagnose import analyze_to_report
from launcher_lib.tools.re_case_bundle import analyze_bundles


class AnalysisWorker(QtCore.QThread):
    succeeded=QtCore.pyqtSignal(dict)
    failed=QtCore.pyqtSignal(str)

    def __init__(self,paths,output,parent=None):
        super().__init__(parent)
        self.paths=paths
        self.output=output

    def run(self):
        try:
            if self.paths and all(str(path).lower().endswith('.zip') for path in self.paths):
                result=analyze_bundles(self.paths,self.output)
            else:
                result=analyze_to_report(self.paths,self.output)
            self.succeeded.emit(result)
        except Exception as exc: self.failed.emit(str(exc))


class REDiagnosisDialog(QtWidgets.QDialog):
    analysis_completed = QtCore.pyqtSignal()

    def __init__(self,parent=None):
        super().__init__(parent)
        self.setWindowTitle('RE 记录分析')
        self.resize(820,560)
        self.worker=None
        self.report_path=None
        layout=QtWidgets.QVBoxLayout(self)
        intro=QtWidgets.QLabel('添加同一对局各玩家的运行记录目录，然后生成诊断报告。\n每个目录需包含 manifest.json 与 events.jsonl；只有 SYNC 文件无法还原未记录的执行过程。')
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.collection_status=QtWidgets.QLabel()
        self.collection_status.setWordWrap(True)
        self.collection_status.hide()
        layout.addWidget(self.collection_status)
        self.clients=QtWidgets.QListWidget()
        layout.addWidget(self.clients)
        buttons=QtWidgets.QHBoxLayout()
        self.add_button=QtWidgets.QPushButton('添加玩家记录')
        self.add_bundle_button=QtWidgets.QPushButton('导入玩家诊断包 ZIP')
        self.demo_button=QtWidgets.QPushButton('载入 Seed 分叉演示')
        self.remove_button=QtWidgets.QPushButton('移除选中记录')
        buttons.addWidget(self.add_button);buttons.addWidget(self.add_bundle_button);buttons.addWidget(self.demo_button);buttons.addWidget(self.remove_button);buttons.addStretch()
        layout.addLayout(buttons)
        output_row=QtWidgets.QHBoxLayout()
        output_row.addWidget(QtWidgets.QLabel('报告保存位置'))
        self.output_root=QtWidgets.QLineEdit(str(Path.cwd()/'debug'/'re-reports'))
        self.browse_button=QtWidgets.QPushButton('选择目录')
        output_row.addWidget(self.output_root);output_row.addWidget(self.browse_button)
        layout.addLayout(output_row)
        self.status=QtWidgets.QLabel('尚未分析。此预览可定位已采集的分叉，不能保证确认根因。')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        action_row=QtWidgets.QHBoxLayout()
        self.analyze_button=QtWidgets.QPushButton('分析本局 RE')
        self.open_button=QtWidgets.QPushButton('打开诊断报告')
        self.open_button.setEnabled(False)
        action_row.addWidget(self.analyze_button);action_row.addWidget(self.open_button)
        layout.addLayout(action_row)
        self.add_button.clicked.connect(self.choose_client)
        self.add_bundle_button.clicked.connect(self.choose_bundles)
        self.demo_button.clicked.connect(self.load_seed_demo)
        self.remove_button.clicked.connect(lambda:self.clients.takeItem(self.clients.currentRow()))
        self.browse_button.clicked.connect(self.choose_output)
        self.analyze_button.clicked.connect(self.start_analysis)
        self.open_button.clicked.connect(self.open_report)

    def add_client(self,path):
        path=Path(path).resolve()
        if not (path/'manifest.json').is_file() or not (path/'events.jsonl').is_file():
            self.status.setText('该目录缺少 manifest.json 或 events.jsonl。请添加运行记录，而非仅有 SYNC 的目录。')
            return False
        existing={self.clients.item(i).text() for i in range(self.clients.count())}
        if str(path) in existing:
            self.status.setText('这个玩家目录已添加。')
            return False
        self.clients.addItem(str(path))
        self.status.setText('已添加 '+str(self.clients.count())+' 个玩家目录。各目录须来自同一局。')
        return True

    def choose_client(self):
        path=QtWidgets.QFileDialog.getExistingDirectory(self,'选择一个玩家的运行记录目录')
        if path: self.add_client(path)

    def choose_bundles(self):
        paths,_=QtWidgets.QFileDialog.getOpenFileNames(self,'选择同一对局的玩家诊断包','', 'RE 诊断包 (*.zip)')
        if not paths:return
        existing={self.clients.item(i).text() for i in range(self.clients.count())}
        for path in paths:
            resolved=str(Path(path).resolve())
            if resolved not in existing:self.clients.addItem(resolved);existing.add(resolved)
        self.status.setText(f'已加入 {len(paths)} 份 ZIP。请确保它们来自同一对局且玩家不重复。')

    def load_seed_demo(self):
        root=Path(__file__).resolve().parents[2]
        bundle_root=root/'debug'/'re-seed-demo-20261031-v6'
        bundles=[bundle_root/'player0.zip',bundle_root/'player1.zip']
        if not all(path.is_file() for path in bundles):
            self.status.setText('未找到本地双端 Seed 演示包：'+str(bundle_root))
            return
        self.clients.clear()
        for path in bundles:self.clients.addItem(str(path.resolve()))
        self.status.setText('已载入 EXE359 双进程 Seed 受控分叉记录。点击“分析本局 RE”生成房主汇总报告。')

    def choose_output(self):
        path=QtWidgets.QFileDialog.getExistingDirectory(self,'选择报告保存位置',self.output_root.text())
        if path: self.output_root.setText(path)

    def set_busy(self,busy):
        for widget in (self.clients,self.add_button,self.add_bundle_button,self.demo_button,self.remove_button,self.browse_button,self.output_root,self.analyze_button):
            widget.setEnabled(not busy)

    def start_analysis(self):
        if self.worker is not None: return
        if not self.output_root.text().strip():
            self.status.setText('请选择报告保存位置。')
            return
        paths=[self.clients.item(i).text() for i in range(self.clients.count())]
        bundle_mode=all(path.lower().endswith('.zip') for path in paths)
        if any(path.lower().endswith('.zip') for path in paths) and not bundle_mode:
            self.status.setText('玩家记录目录与 ZIP 诊断包不能混合选择。')
            return
        if not paths or (not bundle_mode and len(paths)<2):
            self.status.setText('至少需要两个不同玩家的记录，或导入其 ZIP 诊断包。')
            return
        name=datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
        output=Path(self.output_root.text())/name
        self.report_path=None;self.open_button.setEnabled(False)
        self.set_busy(True)
        self.status.setText('正在核对记录、追溯执行链并生成报告……')
        self.worker=AnalysisWorker(paths,output,self)
        self.worker.succeeded.connect(self.analysis_succeeded)
        self.worker.failed.connect(lambda message:self.status.setText('分析失败：'+message))
        self.worker.finished.connect(self.analysis_finished)
        self.worker.start()

    def analysis_succeeded(self,result):
        self.report_path=result['report']
        self.open_button.setEnabled(True)
        verdict={'execution-divergence-localized':'已定位记录中的执行分叉，根因尚未确认。',
                 'insufficient-evidence':'证据不足，详细缺口见报告。',
                 'no-shared-crc-difference-observed':'共同记录区间未观察到 CRC 差异，不代表没有 RE。'}.get(result['verdict'],'请查看报告。')
        self.status.setText(verdict+'\n报告：'+self.report_path)

    def analysis_finished(self):
        worker=self.worker
        self.worker=None
        if worker: worker.deleteLater()
        self.set_busy(False)
        self.analysis_completed.emit()

    def open_report(self):
        if self.report_path:
            if not QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(self.report_path)):
                self.status.setText('无法自动打开浏览器，请手动打开：'+self.report_path)

    def reject(self):
        if self.worker is not None:
            self.status.setText('分析正在运行，请等待结束后关闭。')
            return
        super().reject()

    def closeEvent(self,event):
        if self.worker is not None:
            event.ignore();self.status.setText('分析正在运行，请等待结束后关闭。')
        else: super().closeEvent(event)


def main():
    QtWidgets.QApplication.setHighDpiScaleFactorRoundingPolicy(QtCore.Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling,True)
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv[:1])
    dialog=REDiagnosisDialog()
    dialog.show()
    return app.exec_()


def show_from_launcher(parent):
    dialog=getattr(parent,'_re_diagnosis_dialog',None)
    if dialog is None:
        dialog=REDiagnosisDialog(parent)
        parent._re_diagnosis_dialog=dialog
        dialog.finished.connect(lambda _result:setattr(parent,'_re_diagnosis_dialog',None))
    dialog.show();dialog.raise_();dialog.activateWindow()
    return dialog


if __name__=='__main__': raise SystemExit(main())
