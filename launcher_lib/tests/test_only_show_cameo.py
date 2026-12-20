import shutil
from pathlib import Path

from launcher_lib.core.patch import only_show_cameo as patch

ROOT = Path(__file__).resolve().parents[2] / 'NP2_compiler' / 'base'


def test_only_show_cameo_install_remove_cycle(tmp_path):
    target = tmp_path / 'gamemd.exe'
    shutil.copyfile(ROOT / 'gamemd.exe', target)
    original = target.read_bytes()

    installed = patch.apply(target)
    assert installed['success'], installed
    assert patch.is_applied(target)
    assert patch.apply(target)['patches_applied'] == 0
    assert len(target.read_bytes()) > len(original)
    assert patch.remove(target)['success']
    assert not patch.is_applied(target)


def test_only_show_cameo_rejects_modified_entry(tmp_path):
    target = tmp_path / 'gamemd.exe'
    shutil.copyfile(ROOT / 'gamemd.exe', target)
    data = bytearray(target.read_bytes())
    from launcher_lib.core.patch.fix_rng import _va_offset
    data[_va_offset(data, patch.SITE)] ^= 0x01
    target.write_bytes(data)
    result = patch.apply(target)
    assert not result['success']
    assert '签名' in result['message']
