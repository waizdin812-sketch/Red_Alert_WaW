"""Native score correctness, GUI handoff, affinity isolation and frozen loading."""
import ast
import ctypes
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest

from launcher_lib.utils import cpu_benchmark as bench


def test_native_resource_path_is_module_relative(monkeypatch, tmp_path):
    monkeypatch.setattr(bench, '__file__', str(tmp_path / 'launcher_lib/utils/cpu_benchmark.py'))
    assert bench.native_library_path().parent == tmp_path / 'launcher_lib/native/bin'


def test_missing_dll_is_not_silently_replaced_with_python_score(monkeypatch, tmp_path):
    if os.name != 'nt':
        pytest.skip('Windows loader')
    monkeypatch.setattr(bench, 'native_library_path', lambda: tmp_path / 'missing.dll')
    with pytest.raises(RuntimeError, match='DLL missing'):
        bench.measure_cpu0_score()


def test_wrong_dll_version_is_rejected(monkeypatch, tmp_path):
    if os.name != 'nt':
        pytest.skip('Windows loader')
    path = tmp_path / 'fake.dll'
    path.touch()
    monkeypatch.setattr(bench, 'native_library_path', lambda: path)
    monkeypatch.setattr(bench.ctypes, 'CDLL', lambda p: SimpleNamespace(
        waw_cpu_benchmark_version=Mock(return_value=1)))
    with pytest.raises(RuntimeError, match='version mismatch'):
        bench._load_native()


@pytest.mark.parametrize('status,pattern', [(1, 'ABI'), (2, 'CPU0'), (3, 'runtime'),
                                         (4, 'restore'), (6, 'process scan')])
def test_native_failure_never_returns_a_score(monkeypatch, status, pattern):
    monkeypatch.setattr(bench, '_load_native', lambda: SimpleNamespace(
        waw_cpu_benchmark_counts=Mock(return_value=status)))
    with pytest.raises(RuntimeError, match=pattern):
        bench.measure_cpu0_score()


def test_native_active_game_has_distinct_deferred_result(monkeypatch):
    monkeypatch.setattr(bench, '_load_native', lambda: SimpleNamespace(
        waw_cpu_benchmark_counts=Mock(return_value=5)))
    with pytest.raises(bench.CpuBenchmarkDeferred):
        bench.measure_cpu0_score()


@pytest.mark.parametrize('field,value', [('processor', 1), ('rounds', 1),
                                       ('version', 99), ('elapsed', float('nan'))])
def test_invalid_native_results_are_rejected(monkeypatch, field, value):
    def native_run(size, seconds, pause, pointer):
        result = pointer._obj
        result.version, result.processor, result.rounds = 2, 0, 3
        result.elapsed[:] = [0.151] * 9
        if field == 'elapsed':
            result.elapsed[0] = value
        else:
            setattr(result, field, value)
        return 0
    monkeypatch.setattr(bench, '_load_native', lambda: SimpleNamespace(
        waw_cpu_benchmark_counts=Mock(side_effect=native_run)))
    with pytest.raises(RuntimeError, match='invalid results'):
        bench.measure_cpu0_score()


def _room_methods():
    path = Path(__file__).resolve().parents[1] / 'launcher_lib/ui/multiplayer_window.py'
    tree = ast.parse(path.read_text(encoding='utf-8'))
    names = {'_run_cpu_benchmark', '_on_cpu_score', '_retry_cpu_benchmark',
             '_begin_cpu_benchmark_session'}
    nodes = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name in names]
    namespace = dict(threading=threading, logging=Mock(), QTimer=SimpleNamespace(singleShot=Mock()))
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), namespace)
    return namespace


def test_room_retests_on_new_entry(monkeypatch):
    namespace = _room_methods()
    measured = Mock(return_value=6123)
    monkeypatch.setattr(bench, 'measure_cpu0_score', measured)
    received = []
    room = SimpleNamespace(_cpu_test_started=False, _cpu_score=0,
                           _cpu_session_id=1, _is_in_room=True, _room_game_status='waiting',
                           _cpu_result_signal=SimpleNamespace(emit=lambda *args: received.append(args)))
    namespace['_run_cpu_benchmark'](room)
    deadline = time.monotonic() + 3
    while not received and time.monotonic() < deadline:
        time.sleep(0.005)
    assert received == [(1, 6123)]
    room._my_player_id = 'me'
    room._room_players = {'me': {}}
    room._room_client = Mock()
    room._refresh_player_grid = Mock()
    room._broadcast_player_list = Mock()
    room._is_host = True
    namespace['_on_cpu_score'](room, *received[0])
    assert room._cpu_score == 6123
    assert room._room_players['me']['cpu_score'] == 6123
    room._room_client.send_cpu_score.assert_called_once_with(6123)
    room._broadcast_player_list.assert_called_once()
    measured.assert_called_once()
    namespace['_begin_cpu_benchmark_session'](room)
    assert room._cpu_score == 0 and not room._cpu_test_started
    namespace['_run_cpu_benchmark'](room)
    deadline = time.monotonic() + 3
    while len(received) < 2 and time.monotonic() < deadline:
        time.sleep(0.005)
    assert received == [(1, 6123), (2, 6123)]
    assert measured.call_count == 2


def test_deferred_sentinel_is_not_displayed_or_transmitted():
    namespace = _room_methods()
    room = SimpleNamespace(_cpu_test_started=True, _cpu_score=0,
                           _cpu_session_id=1, _is_in_room=True, _room_game_status='waiting',
                           _retry_cpu_benchmark=Mock())
    namespace['_on_cpu_score'](room, 1, -1)
    assert room._cpu_score == 0 and not room._cpu_test_started
    namespace['QTimer'].singleShot.assert_not_called()
    room._is_in_room = False
    namespace['_retry_cpu_benchmark'](room, 1)
    room._is_in_room = True
    room._run_cpu_benchmark = Mock()
    namespace['_retry_cpu_benchmark'](room, 1)
    room._run_cpu_benchmark.assert_called_once()


@pytest.mark.parametrize('old_score', [-1, 0, 5000])
def test_old_room_result_and_retry_cannot_modify_new_room(old_score):
    namespace = _room_methods()
    room = SimpleNamespace(_cpu_test_started=True, _cpu_score=0, _cpu_session_id=2,
                           _is_in_room=True, _run_cpu_benchmark=Mock())
    namespace['_on_cpu_score'](room, 1, old_score)
    namespace['_retry_cpu_benchmark'](room, 1)
    assert room._cpu_score == 0 and room._cpu_test_started
    room._run_cpu_benchmark.assert_not_called()
    namespace['QTimer'].singleShot.assert_not_called()


def test_leaving_room_discards_pending_result_and_gaming_does_not_start_test():
    namespace = _room_methods()
    room = SimpleNamespace(_cpu_test_started=True, _cpu_score=0, _cpu_session_id=1,
                           _is_in_room=False, _room_game_status='waiting')
    namespace['_on_cpu_score'](room, 1, 5000)
    namespace['_run_cpu_benchmark'](room)
    room._is_in_room = True
    room._room_game_status = 'gaming'
    room._cpu_test_started = False
    assert room._cpu_score == 0 and not room._cpu_test_started


def test_real_qt_signal_ignores_worker_finishing_after_room_changed(monkeypatch):
    from PyQt5 import QtCore, QtWidgets
    from launcher_lib.ui import multiplayer_window as mp
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    monkeypatch.setattr(mp.MultiPlayerWindow, '_start_room_discovery', lambda self: None)
    monkeypatch.setattr(mp.MultiPlayerWindow, '_check_audio_allow', lambda self: False)
    window = mp.MultiPlayerWindow(resource_paths={})
    window._ensure_room_page()
    monkeypatch.setattr(window, '_refresh_player_grid', Mock())
    monkeypatch.setattr(window, '_broadcast_player_list', Mock())
    entered, release, returned = threading.Event(), threading.Event(), threading.Event()
    calls = []
    delivered = []
    window._cpu_result_signal.connect(lambda session, score: delivered.append((session, score)))

    def measure(cancel_event=None):
        calls.append(True)
        if len(calls) == 1:
            entered.set()
            assert release.wait(3)
            returned.set()
            return 5000
        return 6200

    monkeypatch.setattr(bench, 'measure_cpu0_score', measure)

    def pump_until(predicate):
        loop = QtCore.QEventLoop()
        timer = QtCore.QTimer()
        timer.timeout.connect(lambda: loop.quit() if predicate() else None)
        timer.start(5)
        QtCore.QTimer.singleShot(3000, loop.quit)
        if not predicate():
            loop.exec_()
        timer.stop()
        assert predicate()

    try:
        window._is_in_room = True
        window._begin_cpu_benchmark_session()
        window._run_cpu_benchmark()
        pump_until(entered.is_set)
        window._begin_cpu_benchmark_session()
        window._run_cpu_benchmark()
        pump_until(lambda: window._cpu_score == 6200)
        release.set()
        pump_until(lambda: returned.is_set() and len(delivered) == 2)
        app.processEvents()
        assert window._cpu_score == 6200
        assert delivered == [(2, 6200), (1, 5000)]
        assert len(calls) == 2
    finally:
        release.set()
        window.close()


@pytest.fixture
def native():
    if os.name != 'nt':
        pytest.skip('Windows native benchmark')
    # A missing DLL on Windows is a build/test failure, not a skipped test.
    return bench._load_native()


def test_native_workloads_have_repeatable_known_results(native):
    native.waw_cpu_benchmark_selftest.argtypes = []
    native.waw_cpu_benchmark_selftest.restype = ctypes.c_uint64
    assert native.waw_cpu_benchmark_selftest() == 467884163543422169
    assert native.waw_cpu_benchmark_selftest() == 467884163543422169


def test_native_rejects_wrong_abi_and_duration(native):
    result = bench._NativeCounts()
    assert ctypes.sizeof(result) == 168
    assert native.waw_cpu_benchmark_counts(0, 0.15, bench._PauseProbe(lambda: 0), ctypes.byref(result)) == 1
    assert native.waw_cpu_benchmark_counts(168, float('nan'), bench._PauseProbe(lambda: 0), ctypes.byref(result)) == 1
    assert native.waw_cpu_benchmark_counts(168, 0, bench._PauseProbe(lambda: 0), ctypes.byref(result)) == 1
    assert list(result.counts) == [0] * 9


@pytest.mark.parametrize('ratios,expected', [([1, 1, 1], 6000), ([0.5]*3, 3000),
                                          ([2]*3, 12000), ([2, 1, 0], 6000),
                                          ([1.3, 1, 1], 6600)])
def test_score_uses_equal_arithmetic_weights(ratios, expected):
    means = [r*b for r, b in zip(ratios, bench.BASELINE_COUNTS)]
    assert abs(bench.score_from_counts(means) - expected) <= 1


def test_count_baselines_match_original_record_and_window_is_fixed():
    import json
    record = Path(__file__).resolve().parents[1] / 'docs/cpu_counts_20261024.json'
    baseline = json.loads(record.read_text(encoding='utf-8'))
    assert tuple(baseline['means']) == bench.BASELINE_COUNTS
    assert bench.score_from_counts(baseline['means']) == 6000
    with pytest.raises(ValueError, match='150 ms'):
        bench.measure_cpu0_details(1.0)


@pytest.mark.parametrize('means', [[], [1, 2], [-1, 2, 3], [float('nan'), 2, 3]])
def test_invalid_counts_cannot_become_a_score(means):
    with pytest.raises(ValueError):
        bench.score_from_counts(means)


def test_score_normalizes_crossing_batches_and_rejects_one_round_outlier(monkeypatch):
    monkeypatch.setattr(bench, 'measure_cpu0_counts', lambda *a, **kw: dict(
        rounds_per_task=3, counts=[[5, 6, 100]] * 3, means=[37] * 3,
        elapsed_ms=[[150, 180, 150]] * 3))
    result = bench.measure_cpu0_details()
    assert result['score_means'] == pytest.approx([5, 5, 5])
    assert result['score'] == bench.score_from_counts([5, 5, 5])


def test_raw_count_report_uses_arithmetic_mean_without_reference_score(monkeypatch):
    def run(size, seconds, pause, pointer):
        result = pointer._obj
        assert size == 168 and seconds == 0.15
        result.version, result.rounds, result.processor = 2, 3, 0
        result.counts[:] = [1, 2, 9, 2, 3, 10, 4, 6, 20]
        result.elapsed[:] = [0.151] * 9
        return 0
    # No score/rate functions exist on this fake library.
    monkeypatch.setattr(bench, '_load_native', lambda: SimpleNamespace(
        waw_cpu_benchmark_counts=Mock(side_effect=run)))
    result = bench.measure_cpu0_counts()
    assert result['counts'] == [[1, 2, 9], [2, 3, 10], [4, 6, 20]]
    assert result['means'] == [4, 5, 10]
    assert 'score' not in result and 'rates' not in result


def test_real_raw_count_measurement_reports_nine_windows(native):
    result = bench.measure_cpu0_counts()
    assert result['cpu'] == 0 and result['rounds_per_task'] == 3
    assert len(result['counts']) == len(result['elapsed_ms']) == 3
    for row, elapsed, mean in zip(result['counts'], result['elapsed_ms'], result['means']):
        assert len(row) == len(elapsed) == 3
        assert all(isinstance(n, int) and n >= 0 for n in row)
        assert all(ms >= 150 for ms in elapsed)
        assert mean == sum(row) / 3


def test_real_native_run_releases_gil_and_restores_affinity(native):
    import psutil
    from PyQt5.QtCore import QEventLoop, QTimer
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    process_mask = psutil.Process().cpu_affinity()
    ticks, results, failures, masks = [], [], [], []
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetCurrentThread.restype = ctypes.c_void_p

    class GroupAffinity(ctypes.Structure):
        _fields_ = [('mask', ctypes.c_size_t), ('group', ctypes.c_uint16),
                    ('reserved', ctypes.c_uint16 * 3)]

    kernel.GetThreadGroupAffinity.argtypes = [ctypes.c_void_p, ctypes.POINTER(GroupAffinity)]
    kernel.GetThreadGroupAffinity.restype = ctypes.c_int

    def mask():
        value = GroupAffinity()
        assert kernel.GetThreadGroupAffinity(kernel.GetCurrentThread(), ctypes.byref(value))
        return value.group, value.mask

    def run():
        try:
            masks.append(mask())
            results.append(bench.measure_cpu0_details())
            masks.append(mask())
        except Exception as error:
            failures.append(error)

    worker = threading.Thread(target=run)
    loop = QEventLoop()
    timer = QTimer()
    timer.timeout.connect(lambda: ticks.append(time.perf_counter()))
    timer.start(20)
    poll = QTimer()
    poll.timeout.connect(lambda: loop.quit() if not worker.is_alive() else None)
    poll.start(20)
    QTimer.singleShot(10000, loop.quit)
    worker.start()
    loop.exec_()
    worker.join(1)
    timer.stop()
    poll.stop()
    assert not worker.is_alive() and not failures
    assert len(ticks) >= 10
    assert max(b-a for a, b in zip(ticks, ticks[1:])) < 0.5
    assert masks[0] == masks[1]
    assert psutil.Process().cpu_affinity() == process_mask
    result = results[0]
    assert result['cpu'] == 0 and result['score'] > 0
    expected = int(6000 * (result['score_means'][0] / (707/3)
                          + result['score_means'][1] / (14/3)
                          + result['score_means'][2] / (428/3)) / 3)
    assert abs(result['score'] - expected) <= 1


def test_native_defers_when_game_named_process_exists(native, tmp_path):
    # Harmless command interpreter waiting on stdin; no real game is launched.
    fake_game = tmp_path / 'gamemd.exe'
    shutil.copy2(Path(os.environ['SystemRoot']) / 'System32/cmd.exe', fake_game)
    process = subprocess.Popen([str(fake_game), '/d', '/c', 'set /p waw_test_wait='],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        assert process.poll() is None
        with pytest.raises(bench.CpuBenchmarkDeferred):
            bench.measure_cpu0_details()
    finally:
        process.communicate(b'finished\n', timeout=5)


def test_cpu0_unavailable_does_not_fall_back_to_other_core(native):
    import psutil
    available = psutil.Process().cpu_affinity()
    alternatives = [cpu for cpu in available if cpu != 0]
    if not alternatives:
        pytest.skip('Needs at least one alternative CPU')
    code = ('import psutil; from launcher_lib.utils.cpu_benchmark import measure_cpu0_score; '
            f'psutil.Process().cpu_affinity([{alternatives[0]}]); measure_cpu0_score()')
    result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=15)
    assert result.returncode != 0 and 'CPU0 unavailable' in result.stderr
