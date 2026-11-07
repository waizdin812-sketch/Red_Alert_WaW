import logging

from launcher_lib.core.session_log import RoutineDiagnosticFilter


def record(message, level=logging.INFO):
    return logging.LogRecord('test', level, '', 0, message, (), None)


def test_polling_limits_count_skipped_records_and_preserve_errors():
    now = [0]
    limiter = RoutineDiagnosticFilter(clock=lambda: now[0])
    assert limiter.filter(record('[CPU benchmark] native_v5 score=100'))
    now[0] = 10
    assert not limiter.filter(record('[CPU benchmark] native_v5 score=101'))
    now[0] = 60
    latest = record('[CPU benchmark] native_v5 score=102')
    assert limiter.filter(latest)
    assert '省略同类周期记录 1 条' in latest.getMessage()
    assert limiter.filter(record('[CPU benchmark] native_v5 failed', logging.ERROR))
    assert limiter.filter(record('[MP][LAUNCH] pid=123'))
    assert limiter.filter(record('启动后未检测到当前目录的 gamemd.exe', logging.WARNING))


def test_performance_stages_have_independent_limits():
    limiter = RoutineDiagnosticFilter(clock=lambda: 0)
    assert limiter.filter(record('[performance] stage=grid elapsed=110 ms', logging.WARNING))
    assert not limiter.filter(record('[performance] stage=grid elapsed=120 ms', logging.WARNING))
    assert limiter.filter(record('[performance] stage=maps elapsed=110 ms', logging.WARNING))


def test_tracebacks_are_never_suppressed():
    limiter = RoutineDiagnosticFilter(clock=lambda: 0)
    message = record('[CPU benchmark] sample spread exceeds 25%', logging.WARNING)
    assert limiter.filter(message)
    message.exc_info = (RuntimeError, RuntimeError('failure'), None)
    assert limiter.filter(message)
