import os
from launcher_lib.core.session_log import create_session_log


def test_retains_five_newest_sessions_without_truncation(tmp_path):
    paths = []
    for i in range(8):
        path = create_session_log(tmp_path)
        path.write_text(f'session {i}', encoding='utf-8')
        os.utime(path, (1000 + i, 1000 + i))
        paths.append(path)
    assert [p.exists() for p in paths] == [False] * 3 + [True] * 5
    assert paths[-2].read_text(encoding='utf-8') == 'session 6'


def test_preserves_legacy_and_unrelated_files(tmp_path):
    legacy = tmp_path / '报错文档.txt'
    unrelated = tmp_path / '报错文档_玩家备份.txt'
    legacy.write_text('old evidence', encoding='utf-8')
    unrelated.write_text('manual backup', encoding='utf-8')
    for _ in range(7):
        create_session_log(tmp_path)
    assert legacy.read_text(encoding='utf-8') == 'old evidence'
    assert unrelated.read_text(encoding='utf-8') == 'manual backup'
    assert len(list(tmp_path.glob('*.txt'))) == 7


def test_filename_contains_timestamp_and_is_unique(tmp_path):
    first = create_session_log(tmp_path)
    second = create_session_log(tmp_path)
    assert first != second
    assert first.name.startswith('报错文档_')
    assert first.suffix == '.txt'
    assert first.exists() and second.exists()
