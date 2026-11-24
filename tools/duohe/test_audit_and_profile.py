import ctypes
import hashlib
import json
import os
from pathlib import Path
import pytest
from audit_baseline import HERE,ROOT,inspect
from profile_windows import Context32,FloatSave,summarize,EXPECTED_SHA256,run


def test_x86_context_layout_matches_windows_abi():
    assert ctypes.sizeof(FloatSave)==112
    assert ctypes.sizeof(Context32)==716
    assert Context32.eip.offset==184
    assert Context32.esp.offset==196
    assert Context32.extended.offset==204


def test_backup_is_exact_and_current_binary_identity_matches():
    manifest=json.loads((HERE/'baseline.json').read_text())
    backup=ROOT/manifest['backup']
    assert backup.read_bytes()==(ROOT/'gamemd.exe').read_bytes()
    assert hashlib.sha256(backup.read_bytes()).hexdigest()==EXPECTED_SHA256


def test_hook_inventory_matches_current_removed_spawner():
    dll=inspect(ROOT/'CnCNet-Spawner-NP2.dll')
    assert len(dll['hooks'])==149
    assert not any(h['game_va']=='0x4fa35d' for h in dll['hooks'])


def test_hot_pages_are_per_thread_and_module_relative():
    mods=[{'name':'gamemd.exe','base':0x400000,'size':0x400000},
          {'name':'helper.dll','base':0x10000000,'size':0x20000}]
    samples=[{'tid':7,'eip':0x55afb0},{'tid':7,'eip':0x55afee},
             {'tid':8,'eip':0x55afb0},{'tid':7,'eip':0x10001234},
             {'tid':7,'eip':0xdeadbeef}]
    rows=summarize(samples,mods)
    assert rows[0]=={'tid':7,'module':'gamemd.exe','rva_page':'0x15af00','samples':2}
    assert sum(r['samples'] for r in rows)==5
    assert any(r['module']=='helper.dll' and r['rva_page']=='0x1200' for r in rows)
    assert any(r['module']=='<unmapped>' for r in rows)


@pytest.mark.skipif(os.name=='nt',reason='non-Windows rejection only')
def test_sampler_refuses_to_fake_windows_runtime_on_linux():
    with pytest.raises(RuntimeError,match='Windows runtime required'):
        run(1,1,10)
