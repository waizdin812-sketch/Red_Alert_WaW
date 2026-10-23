import logging

from launcher_lib.core.performance_diagnostics import report_slow_stage, slow_stage


def test_report_slow_stage_logs_stage_and_elapsed_time(caplog):
    with caplog.at_level(logging.WARNING):
        report_slow_stage('launcher.theme_apply', 0.125, threshold=0.1)

    assert 'launcher.theme_apply' in caplog.text
    assert '125.0 ms' in caplog.text


def test_report_slow_stage_ignores_fast_stage(caplog):
    with caplog.at_level(logging.WARNING):
        report_slow_stage('launcher.theme_apply', 0.05, threshold=0.1)

    assert not caplog.records


def test_slow_stage_preserves_return_value_and_logs_call(caplog):
    @slow_stage('launcher.test_stage', threshold=0)
    def operation(value):
        return value + 1

    with caplog.at_level(logging.WARNING):
        assert operation(4) == 5

    assert 'launcher.test_stage' in caplog.text
