import json
from pathlib import Path
import pytest
from tools import re_diagnose


def make_case(root,name,crc=123):
    path=root/name
    path.mkdir()
    meta=dict(client_id=name,match_id='test-match',profile='test',exe_sha256='same',
        participants=2,start_frame=0,status='stopped',rows=1,last_seq=1,dropped=0,probe_errors=0)
    (path/'manifest.json').write_text(json.dumps(meta),encoding='utf-8')
    (path/'events.jsonl').write_text(json.dumps(dict(seq=1,kind='crc',frame=1,crc=crc))+'\n',encoding='utf-8')
    return path


def test_report_has_source_hashes_and_no_root_claim(tmp_path):
    paths=[make_case(tmp_path,'a'),make_case(tmp_path,'b',456)]
    result=re_diagnose.analyze_to_report(paths,tmp_path/'report')
    assert not result['root_cause_confirmed']
    assert result['verdict']=='insufficient-evidence'
    document=Path(result['report']).read_text(encoding='utf-8')
    assert '证据不足，不能确认根因' in document
    assert '最早共同记录到 CRC 不同的帧：1' in document
    sources=json.loads(Path(result['sources']).read_text(encoding='utf-8'))
    assert sources[0]['events_sha256']==re_diagnose.file_hash(paths[0]/'events.jsonl')
    with pytest.raises(FileExistsError): re_diagnose.analyze_to_report(paths,tmp_path/'report')


def test_html_escapes_untrusted_names_and_fields():
    malicious='<script>alert(1)</script>'
    document=re_diagnose.render_report(dict(verdict='insufficient-evidence',clients=[malicious],
        coverage_issues=[malicious],observations=[{'kind':malicious}]),[])
    assert malicious not in document
    assert '&lt;script&gt;' in document
    assert '<script' not in document


def test_capture_changing_during_analysis_is_rejected(tmp_path,monkeypatch):
    paths=[make_case(tmp_path,'a'),make_case(tmp_path,'b')]
    original=re_diagnose.analyze
    def change(inputs):
        result=original(inputs)
        with (paths[0]/'events.jsonl').open('a') as stream: stream.write('\n')
        return result
    monkeypatch.setattr(re_diagnose,'analyze',change)
    with pytest.raises(RuntimeError,match='发生变化'):
        re_diagnose.analyze_to_report(paths,tmp_path/'report')
    assert not (tmp_path/'report').exists()


def test_duplicate_source_directory_rejected(tmp_path):
    path=make_case(tmp_path,'a')
    with pytest.raises(ValueError): re_diagnose.analyze_to_report([path,path],tmp_path/'report')


def test_qt_worker_generates_report_without_blocking_gui(tmp_path):
    import os
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PyQt5 import QtCore,QtWidgets
    from launcher_lib.ui.re_diagnosis import REDiagnosisDialog
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    dialog=REDiagnosisDialog()
    assert not dialog.add_client(tmp_path)
    assert dialog.add_client(make_case(tmp_path,'a'))
    assert not dialog.add_client(tmp_path/'a')
    assert dialog.add_client(make_case(tmp_path,'b',456))
    dialog.output_root.setText(str(tmp_path/'reports'))
    dialog.start_analysis()
    assert dialog.worker is not None
    assert not dialog.analyze_button.isEnabled()
    loop=QtCore.QEventLoop()
    dialog.worker.finished.connect(loop.quit)
    timer=QtCore.QTimer()
    timer.setSingleShot(True);timer.timeout.connect(loop.quit);timer.start(10000)
    loop.exec_()
    app.processEvents()
    assert dialog.worker is None,dialog.status.text()
    assert Path(dialog.report_path).is_file()
    assert dialog.open_button.isEnabled() and dialog.analyze_button.isEnabled()
    assert '证据不足' in dialog.status.text()
    dialog.close()


def test_launcher_re_helper_routes_without_importing_main_ui(monkeypatch):
    import sys
    from types import SimpleNamespace
    from launcher_lib.core import helper_process
    monkeypatch.setitem(sys.modules,'launcher_lib.ui.re_diagnosis',SimpleNamespace(main=lambda:17))
    assert helper_process.run_helper_mode(['launcher','--waw-re-diagnose'])==17
    monkeypatch.setattr(sys,'frozen',True,raising=False)
    assert helper_process.re_diagnosis_command()==[sys.executable,'--waw-re-diagnose']


def test_seed_demo_dialog_loads_two_bundles_and_generates_readable_report(tmp_path):
    import os
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PyQt5 import QtCore,QtWidgets
    from launcher_lib.ui.re_diagnosis import REDiagnosisDialog

    demo=Path(__file__).resolve().parents[1]/'debug'/'re-seed-demo-20261031-v6'
    if not (demo/'player0.zip').is_file() or not (demo/'player1.zip').is_file():
        pytest.skip('Local two-process seed capture is not installed')
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    dialog=REDiagnosisDialog()
    dialog.load_seed_demo()
    assert dialog.clients.count()==2
    assert {Path(dialog.clients.item(i).text()).name for i in range(2)}=={'player0.zip','player1.zip'}
    dialog.output_root.setText(str(tmp_path))
    dialog.start_analysis()
    loop=QtCore.QEventLoop()
    dialog.worker.finished.connect(loop.quit)
    QtCore.QTimer.singleShot(10000,loop.quit)
    loop.exec_()
    app.processEvents()
    assert dialog.worker is None,dialog.status.text()
    document=Path(dialog.report_path).read_text(encoding='utf-8')
    assert '最早共同记录到 CRC 不同的帧：0' in document
    assert '585333145' in document and '585333146' in document
    assert '250 项及状态头全部吻合' in document
    assert '保留的开局配置' in document
    assert 'candidate-input' in document
    dialog.close()


def test_launcher_dialog_reuses_open_window():
    import os
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PyQt5 import QtWidgets
    from launcher_lib.ui.re_diagnosis import show_from_launcher

    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    parent=QtWidgets.QWidget()
    first=show_from_launcher(parent)
    assert show_from_launcher(parent) is first
    first.close()
    app.processEvents()
    assert parent._re_diagnosis_dialog is None
    parent.close()
