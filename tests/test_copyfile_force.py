import os

import pytest

from launcher_lib.core import helpers


def test_copyfile_force_retries_temporary_replace_denial(tmp_path, monkeypatch):
    source = tmp_path / 'source.mix'
    target = tmp_path / 'target.mix'
    source.write_bytes(b'new contents')
    target.write_bytes(b'old contents')
    replace = os.replace
    attempts = 0

    def fail_once(src, dst):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise PermissionError('temporary file lock')
        replace(src, dst)

    monkeypatch.setattr(helpers.os, 'replace', fail_once)
    monkeypatch.setattr(helpers.time, 'sleep', lambda _delay: None)

    helpers.copyfile_force(str(source), str(target))

    assert target.read_bytes() == b'new contents'
    assert attempts == 2
    assert list(tmp_path.glob('.target.mix.*.tmp')) == []


def test_copyfile_force_preserves_target_after_replace_denials(tmp_path, monkeypatch):
    source = tmp_path / 'source.mix'
    target = tmp_path / 'target.mix'
    source.write_bytes(b'new contents')
    target.write_bytes(b'old contents')

    def always_fail(_src, _dst):
        raise PermissionError('persistent file lock')

    monkeypatch.setattr(helpers.os, 'replace', always_fail)
    monkeypatch.setattr(helpers.time, 'sleep', lambda _delay: None)

    with pytest.raises(PermissionError, match='persistent file lock'):
        helpers.copyfile_force(str(source), str(target))

    assert target.read_bytes() == b'old contents'
    assert list(tmp_path.glob('.target.mix.*.tmp')) == []
