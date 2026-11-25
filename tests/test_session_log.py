from launcher_lib.core.session_log import create_session_log


def test_next_launch_reuses_filename_and_clears_previous_session(tmp_path):
    path = create_session_log(tmp_path)
    assert path.name == '报错文档.txt'
    path.write_text('previous session', encoding='utf-8')
    assert create_session_log(tmp_path) == path
    assert path.read_text(encoding='utf-8') == ''
    assert list(tmp_path.iterdir()) == [path]


def test_upgrade_cleans_generated_sessions_and_keeps_manual_backup(tmp_path):
    manual = tmp_path / '报错文档_玩家备份.txt'
    manual.write_text('manual backup', encoding='utf-8')
    for suffix in ('', '_1'):
        (tmp_path / f'报错文档_20261107_102643_991257_17536{suffix}.txt').touch()
    current = create_session_log(tmp_path)
    assert set(tmp_path.iterdir()) == {current, manual}
    assert manual.read_text(encoding='utf-8') == 'manual backup'
