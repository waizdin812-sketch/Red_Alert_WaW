from pathlib import Path
import shutil
import subprocess
import pytest


def test_production_write_callbacks():
    node=shutil.which('node')
    if not node:pytest.skip('Node required for isolated callbacks')
    subprocess.run([node,str(Path(__file__).with_name('re_production_writes_behavior.cjs'))],check=True)


def test_production_write_binary_gate_and_store_blocks(tmp_path):
    from tools.re_production_writes import configuration
    path=tmp_path/'unsupported.exe';path.write_bytes(b'unsupported')
    with pytest.raises(ValueError,match='exact'):configuration(path)
    exe=Path(__file__).resolve().parents[1]/'gamemd.exe'
    if not exe.is_file():pytest.skip('Local EXE359 absent')
    config=configuration(exe)
    assert len(config['productionWrites'])==9
    for site in config['productionWrites']:
        assert site['after']-site['va']>=5
        assert bytes.fromhex(site['bytes'])==b''.join(bytes.fromhex(i['bytes']) for i in site['instructions'])
    assert len({p['va'] for p in config['productionWriteAuditSites']})==21
