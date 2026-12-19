"""Room timers, stale results and native cooperative cancellation."""
import os
import threading
import time
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest
from PyQt5 import QtWidgets
from launcher_lib.utils import cpu_benchmark as bench


def test_room_metric_pause_resume_and_stale_results(monkeypatch):
    from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    monkeypatch.setattr(MultiPlayerWindow, '_start_room_discovery', lambda self: None)
    monkeypatch.setattr(MultiPlayerWindow, '_check_audio_allow', lambda self: False)
    window = MultiPlayerWindow(resource_paths={})
    window._ensure_room_page()
    monkeypatch.setattr(window, '_run_cpu_benchmark', Mock())
    monkeypatch.setattr(window, '_update_all_pings', Mock())
    try:
        window._is_in_room = True
        window._room_game_status = 'waiting'
        window._sync_room_metric_timers()
        app.processEvents()
        assert window._ping_timer.interval() == 5000
        assert window._cpu_timer.interval() == 10000
        assert window._ping_timer.isActive() and window._cpu_timer.isActive()
        window._run_cpu_benchmark.assert_called_once()
        window._sync_room_metric_timers()
        app.processEvents()
        window._run_cpu_benchmark.assert_called_once()
        event = window._cpu_cancel_event = threading.Event()
        session = window._cpu_session_id
        window._cpu_score = 6000
        window._room_game_status = 'gaming'
        window._sync_room_metric_timers()
        assert event.is_set()
        assert not window._ping_timer.isActive() and not window._cpu_timer.isActive()
        window._on_cpu_score(session, 9000)
        assert window._cpu_score == 6000
        window._room_game_status = 'waiting'
        window._sync_room_metric_timers()
        app.processEvents()
        assert window._cpu_timer.isActive() and window._ping_timer.isActive()
        assert window._run_cpu_benchmark.call_count == 2
        window._cleanup_room()
        assert not window._cpu_timer.isActive() and not window._ping_timer.isActive()
    finally:
        window.close()


def test_native_cancel_exits_without_score(monkeypatch):
    monkeypatch.setattr(bench, 'is_game_process_running', lambda: False)
    event = threading.Event()
    outcome = []
    def run():
        try:
            bench.measure_cpu0_counts(cancel_event=event)
        except bench.CpuBenchmarkDeferred:
            outcome.append('cancelled')
    worker = threading.Thread(target=run)
    worker.start()
    time.sleep(0.1)
    event.set()
    worker.join(2)
    assert not worker.is_alive()
    assert outcome == ['cancelled']
