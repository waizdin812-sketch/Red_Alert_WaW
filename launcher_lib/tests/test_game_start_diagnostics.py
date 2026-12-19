import logging
import threading
from types import SimpleNamespace

from launcher_lib.core import game_start_diagnostics as diagnostics


def test_heartbeat_keeps_logging_while_launch_thread_is_blocked(tmp_path, caplog):
    caplog.set_level(logging.INFO)
    ready, release = threading.Event(), threading.Event()
    traces = []

    def blocked_click():
        trace = diagnostics.GameStartDiagnostics(tmp_path, interval=.02)
        traces.append(trace)
        trace.set_stage('等待补丁锁')
        ready.set()
        release.wait(3)

    thread = threading.Thread(target=blocked_click)
    thread.start()
    try:
        assert ready.wait(2)
        # Observe multiple heartbeats without releasing the blocked click.
        deadline = threading.Event()
        for _ in range(100):
            messages = [r.message for r in caplog.records if '启动等待' in r.message]
            if len(messages) >= 2:
                break
            deadline.wait(.01)
        assert len(messages) >= 2
        assert all('阶段=等待补丁锁' in msg for msg in messages)
        assert any('blocked_click' in msg for msg in messages)
        assert thread.is_alive()
    finally:
        if traces:
            traces[0].finish('测试结束')
        release.set()
        thread.join(2)


def test_previous_syringe_log_is_never_reported_as_this_launch(tmp_path):
    log = tmp_path / 'syringe.log'
    log.write_text('old session finished\n', encoding='utf-8')
    trace = diagnostics.GameStartDiagnostics(tmp_path)
    try:
        assert '上一局' in trace._syringe_tail()
        log.write_text('new launch checking DLLs\n', encoding='utf-8')
        assert trace._syringe_tail() == 'new launch checking DLLs'
    finally:
        trace.finish('测试结束')


def test_probe_only_accepts_own_game_window_and_stops_on_display(monkeypatch, tmp_path, caplog):
    caplog.set_level(logging.INFO)
    snapshots = iter([
        [(10, 1, 'cmd.exe'), (20, 10, 'syringe.exe'), (99, 98, 'gamemd.exe')],
        [(10, 1, 'cmd.exe'), (20, 10, 'syringe.exe'), (30, 20, 'gamemd.exe')],
    ])
    monkeypatch.setattr(diagnostics, '_process_snapshot', lambda: next(snapshots))
    windows = []

    def visible(pids):
        windows.extend(pids)
        return pids

    monkeypatch.setattr(diagnostics, '_visible_game_window', visible)
    trace = diagnostics.GameStartDiagnostics(tmp_path, interval=.01)
    trace.process = SimpleNamespace(pid=10, poll=lambda: None)
    try:
        trace._probe()
        assert windows == [30]
        assert trace._stop.is_set()
        assert any('游戏窗口已显示' in r.message for r in caplog.records)
    finally:
        trace.finish('测试结束')


def test_patch_wait_reports_worker_stack_and_callback_wait(tmp_path, caplog):
    caplog.set_level(logging.INFO)
    trace = diagnostics.GameStartDiagnostics(tmp_path)
    prep = SimpleNamespace(worker=SimpleNamespace(diagnostic_thread_id=threading.get_ident()), result=None)
    try:
        trace.wait_for_patch(prep)
        trace._heartbeat()
        assert '补丁线程调用位置=' in caplog.records[-1].message
        prep.worker = None
        prep.result = (True, '')
        trace._heartbeat()
        assert '等待主线程处理回调' in caplog.records[-1].message
    finally:
        trace.finish('测试结束')


def test_process_failure_and_timeout_end_diagnostics(monkeypatch, tmp_path, caplog):
    caplog.set_level(logging.INFO)
    monkeypatch.setattr(diagnostics, '_process_snapshot', lambda: [])
    trace = diagnostics.GameStartDiagnostics(tmp_path)
    trace.process = SimpleNamespace(pid=10, poll=lambda: 1)
    trace._probe()
    assert trace._stop.is_set()
    assert any('exit_code=1' in r.message for r in caplog.records)
    timeout = diagnostics.GameStartDiagnostics(tmp_path, interval=.01, timeout=0)
    try:
        assert timeout._stop.wait(2)
        assert any('诊断超时' in r.message for r in caplog.records)
    finally:
        timeout.finish('测试结束')


def test_slow_process_probe_does_not_stop_heartbeat(monkeypatch, tmp_path, caplog):
    caplog.set_level(logging.INFO)
    entered, release = threading.Event(), threading.Event()

    def blocked_probe():
        entered.set()
        release.wait(3)
        return []

    monkeypatch.setattr(diagnostics, '_process_snapshot', blocked_probe)
    trace = diagnostics.GameStartDiagnostics(tmp_path, interval=.02)
    try:
        trace.process_submitted(SimpleNamespace(pid=10, poll=lambda: None))
        assert entered.wait(2)
        for _ in range(100):
            messages = [r.message for r in caplog.records if '进程探测进行中=' in r.message]
            if len(messages) >= 2:
                break
            threading.Event().wait(.01)
        assert len(messages) >= 2
        assert not release.is_set()
    finally:
        trace.finish('测试结束')
        release.set()
