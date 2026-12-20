import shutil
from pathlib import Path

from launcher_lib.core.patch import cameo_change as patch

ROOT = Path(__file__).resolve().parents[2] / 'NP2_compiler' / 'base'


def test_cameo_change_install_remove_and_idempotence(tmp_path):
    target = tmp_path / 'gamemd.exe'
    shutil.copyfile(ROOT / 'gamemd.exe', target)
    original = target.read_bytes()
    result = patch.apply(target)
    assert result['success'], result
    assert patch.is_applied(target)
    assert patch.apply(target)['patches_applied'] == 0
    assert len(target.read_bytes()) > len(original)
    assert patch.remove(target)['success']
    assert not patch.is_applied(target)


def test_cameo_change_rejects_hook_conflict(tmp_path):
    target = tmp_path / 'gamemd.exe'
    shutil.copyfile(ROOT / 'gamemd.exe', target)
    data = bytearray(target.read_bytes())
    from launcher_lib.core.patch.fix_rng import _va_offset
    data[_va_offset(data, next(iter(patch.HOOKS)))] ^= 1
    target.write_bytes(data)
    result = patch.apply(target)
    assert not result['success']
    assert '签名' in result['message']
