from unittest.mock import Mock, patch
from launcher_lib.core.patch.patch_exe import PatchExe, PATCHES


def test_patch_failure_reports_specific_reason():
    feature = Mock()
    feature.is_applied.return_value = False
    feature.apply.return_value = {'success': False, 'message': '文件被占用 WinError 32'}
    with patch('launcher_lib.core.patch.patch_exe.PATCHES', {**{name: Mock(is_applied=Mock(return_value=False)) for name in PATCHES}, 'jump': feature}):
        config = Mock()
        config.get.return_value = ['jump']
        patcher = PatchExe('gamemd.exe', config)
        assert not patcher.ensure()
        assert '文件被占用 WinError 32' in patcher.last_error


def test_unknown_patch_reports_name():
    config = Mock()
    config.get.return_value = ['unknown_patch']
    patcher = PatchExe('gamemd.exe', config)
    assert not patcher.ensure()
    assert 'unknown_patch' in patcher.last_error


def test_transient_read_retried_without_writing():
    feature = Mock()
    feature.is_applied.side_effect = [PermissionError(13, 'busy'), True]
    config = Mock(); config.get.return_value = ['jump']
    with patch('launcher_lib.core.patch.patch_exe.PATCHES', {**{name: Mock(is_applied=Mock(return_value=False)) for name in PATCHES}, 'jump': feature}), patch('launcher_lib.core.patch.patch_exe.time.sleep'):
        assert PatchExe('gamemd.exe', config).ensure()
        feature.apply.assert_not_called()
        assert feature.is_applied.call_count == 2


def test_persistent_read_error_never_attempts_patch():
    feature = Mock(); feature.is_applied.side_effect = PermissionError(13, 'busy')
    config = Mock(); config.get.return_value = ['jump']
    with patch('launcher_lib.core.patch.patch_exe.PATCHES', {**{name: Mock(is_applied=Mock(return_value=False)) for name in PATCHES}, 'jump': feature}), patch('launcher_lib.core.patch.patch_exe.time.sleep'):
        manager = PatchExe('gamemd.exe', config)
        assert not manager.ensure()
        assert 'busy' in manager.last_error
        feature.apply.assert_not_called()
        assert feature.is_applied.call_count == 3


def test_transient_write_retry_and_postcheck():
    feature = Mock(); feature.is_applied.side_effect = [False, False, True]
    feature.apply.side_effect = [{'success':False,'retryable':True,'message':'busy'}, {'success':True}]
    config = Mock(); config.get.return_value = ['jump']
    with patch('launcher_lib.core.patch.patch_exe.PATCHES', {**{name: Mock(is_applied=Mock(return_value=False)) for name in PATCHES}, 'jump': feature}), patch('launcher_lib.core.patch.patch_exe.time.sleep'):
        assert PatchExe('gamemd.exe', config).ensure()
        assert feature.apply.call_count == 2


def test_permanent_signature_failure_not_retried():
    feature = Mock(); feature.is_applied.return_value = False
    feature.apply.return_value = {'success':False,'message':'signature mismatch'}
    config = Mock(); config.get.return_value = ['jump']
    with patch('launcher_lib.core.patch.patch_exe.PATCHES', {**{name: Mock(is_applied=Mock(return_value=False)) for name in PATCHES}, 'jump': feature}):
        assert not PatchExe('gamemd.exe', config).ensure()
        assert feature.apply.call_count == 1


def test_verified_replace_preserves_original_on_failure(tmp_path):
    from launcher_lib.core.patch.patch_io import replace_verified
    import pytest
    target = tmp_path / 'game.exe'; target.write_bytes(b'original')
    with pytest.raises(ValueError):
        replace_verified(target, b'bad', lambda *a, **k: False)
    assert target.read_bytes() == b'original'
    assert list(tmp_path.iterdir()) == [target]


def test_unique_temporary_file_and_replace_failure_cleanup(tmp_path):
    from launcher_lib.core.patch.patch_io import replace_verified
    import pytest
    target = tmp_path / 'game.exe'; target.write_bytes(b'original')
    with patch('launcher_lib.core.patch.patch_io.os.replace', side_effect=PermissionError(13, 'busy')):
        with pytest.raises(PermissionError):
            replace_verified(target, b'new', lambda *a, **k: True)
    assert target.read_bytes() == b'original'
    assert list(tmp_path.iterdir()) == [target]
