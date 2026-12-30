import hashlib
from pathlib import Path
import pytest
from NP2_compiler.patch import ai_trigger_modify as patch
from NP2_compiler.patch.patch_exe import PATCHES,PatchExe
from NP2_compiler.patch.fix_rng import _layout,_va_offset

ROOT=Path(__file__).resolve().parents[2]
from patch_audit_baseline import baseline
SOURCE=baseline()

@pytest.fixture
def game(tmp_path):
    p=tmp_path/'gamemd.exe';p.write_bytes(SOURCE.read_bytes());return p

def test_registry_apply_idempotence_and_corruption(game):
    assert PATCHES[patch.NAME] is patch
    assert patch.apply(game)['success']
    assert patch.is_applied(game,strict=True)
    data=game.read_bytes();assert patch.apply(game)['patches_applied']==0;assert game.read_bytes()==data
    sec=next(s for s in _layout(data)[6] if s[0]==patch.SECTION_NAME)
    bad=bytearray(data);bad[sec[4]+payload_offset()]^=1;game.write_bytes(bad)
    assert not patch.is_applied(game);assert not patch.apply(game)['success'];assert game.read_bytes()==bad

def payload_offset():return patch.payload.META['exports']['hook']

def test_unknown_hook_refused_without_write(game):
    data=bytearray(game.read_bytes());data[_va_offset(data,0x51BAB0)]^=1;game.write_bytes(data)
    assert not patch.apply(game)['success'];assert game.read_bytes()==data

def test_remove_and_reenable_preserve_image(game):
    assert patch.apply(game)['success']
    before=game.read_bytes()
    assert patch.remove(game)['success'];assert not patch.is_applied(game)
    assert patch.apply(game)['success'];assert patch.is_applied(game)
    assert game.read_bytes()==before

def test_other_patch_order_and_opt_out(game):
    from NP2_compiler.patch import animation_damage_record,fix_invisible,fix_rng,ini_auto_loading,jumpover_list
    for feature in [jumpover_list,fix_rng,ini_auto_loading,fix_invisible,animation_damage_record]:
        assert feature.apply(game)['success'],feature.NAME
    assert patch.apply(game)['success']
    for feature in [patch,jumpover_list,fix_rng,ini_auto_loading,fix_invisible,animation_damage_record]:assert feature.is_applied(game),feature.NAME
    class Config(dict):
        def set(self,k,v):self[k]=v
        def save_if_dirty(self):pass
    assert PatchExe(str(game),Config(patch_list=[patch.NAME])).ensure()

def test_native_payload_provenance_and_scope():
    source=ROOT/'NP2_compiler/patch/ai_trigger_modify.c'
    # The original MSVC build recorded the Windows checkout's CRLF bytes.
    data = source.read_bytes()
    windows = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
    assert patch.payload.META['source_sha256'] in {
        hashlib.sha256(data).hexdigest(), hashlib.sha256(windows).hexdigest()
    }
    text=source.read_text()
    for name,digest in patch.payload.META['sources'].items():
        src=source.with_name(name).read_bytes()
        src=src.replace(b'\r\n',b'\n')
        assert digest in (hashlib.sha256(src).hexdigest(),
                          hashlib.sha256(src.replace(b'\n',b'\r\n')).hexdigest())
        if name.endswith('.h'):
            text+='\n'+src.decode('utf8')
    assert 'Ukraine' not in text and 'WAWUK50T' not in text
    assert '0x7eb058' in text and 'infantry_hook' in text
    assert '0xa8b238!=5' in text
    assert 'P(u,0x6c4)' not in text and 'P(v,0x6c4)' not in text
    assert 'BYTE(t,0xcce)' in text
    assert 's->jam_elapsed<900' in text
    assert 'jam_orders<3' in text
    assert 'jam_stats[1]++' in text
