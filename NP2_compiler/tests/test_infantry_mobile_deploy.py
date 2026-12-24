import hashlib
from pathlib import Path
from NP2_compiler.patch import infantry_mobile_deploy as patch
from NP2_compiler.patch.patch_exe import PATCHES, DEFAULT_PATCH_LIST
from NP2_compiler.patch.fix_rng import _va_offset

ROOT = Path(__file__).resolve().parents[2]
BASE_EXE = ROOT / 'NP2_compiler' / 'base' / 'gamemd.exe'

def test_install_remove_reenable_and_existing_patches(tmp_path):
    from NP2_compiler.patch.patch_exe import PatchExe

    game = tmp_path / 'gamemd.exe'
    game.write_bytes(BASE_EXE.read_bytes())
    class Config(dict):
        def set(self, key, value): self[key] = value
        def save_if_dirty(self): pass
    assert PatchExe(str(game), Config(patch_list=DEFAULT_PATCH_LIST)).ensure()
    assert patch.apply(game)['success']
    before = game.read_bytes()
    assert patch.is_applied(game, strict=True)
    assert patch.apply(game)['patches_applied'] == 0
    assert game.read_bytes() == before
    for name in DEFAULT_PATCH_LIST:
        assert PATCHES[name].is_applied(game, strict=True), name
    assert patch.remove(game)['success']
    assert not patch.is_applied(game)
    assert patch.apply(game)['success']
    assert game.read_bytes() == before

def test_conflict_does_not_write(tmp_path):
    game = tmp_path / 'gamemd.exe'
    data = bytearray(BASE_EXE.read_bytes())
    data[_va_offset(data, 0x51f6e0)] ^= 1
    game.write_bytes(data)
    assert not patch.apply(game)['success']
    assert game.read_bytes() == data

def test_payload_source_identity_and_separate_update_hooks():
    assert PATCHES[patch.NAME] is patch
    # The original MSVC build recorded the Windows checkout's CRLF bytes.
    data = (ROOT / 'NP2_compiler/patch/infantry_mobile_deploy.c').read_bytes()
    windows = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
    assert patch.payload.META['source_sha256'] in {
        hashlib.sha256(data).hexdigest(), hashlib.sha256(windows).hexdigest()
    }
    assert 0x51bab0 not in patch.HOOKS
    assert 0x7360c0 not in patch.HOOKS
    assert set(patch.HOOKS) == {0x51f6e0,0x5236b3,0x52473f}
    source = (ROOT / 'NP2_compiler/patch/infantry_mobile_deploy.c').read_text()
    assert 'type_constructor_hook' in source
    assert 'InfantryDeployTo' in source
    assert 'MobileDeploy.TransformTo' not in source
    assert 'weapon_hook' not in source
    assert 'animation_hook' not in source
    assert 'checksum_hook' not in source

def test_launcher_selection_and_removal(tmp_path):
    from NP2_compiler.patch.patch_exe import PatchExe
    game = tmp_path / 'gamemd.exe'
    game.write_bytes(BASE_EXE.read_bytes())
    class Config(dict):
        def set(self, key, value): self[key] = value
        def save_if_dirty(self): pass
    cfg = Config(patch_list=DEFAULT_PATCH_LIST + [patch.NAME])
    assert PatchExe(str(game), cfg).ensure()
    assert patch.is_applied(game)
    cfg['patch_list'] = [n for n in DEFAULT_PATCH_LIST if n != patch.NAME]
    assert PatchExe(str(game), cfg).ensure()
    assert not patch.is_applied(game)
    assert all(PATCHES[name].is_applied(game) for name in cfg['patch_list'])
