import pytest
from tools import test_re_airfield_combat as combat


def test_section_replacement_preserves_other_sections():
    raw=b'[Map]\r\nSize=1,2\r\n[Units]\r\n0=old\r\n[Waypoints]\r\n0=128042\r\n'
    changed=combat.section(raw,'Units',['0=new','1=new'])
    assert b'0=old' not in changed
    assert b'[Units]\r\n0=new\r\n1=new' in changed
    assert b'[Waypoints]\r\n0=128042' in changed
    assert changed.startswith(b'[Map]\r\nSize=1,2')


def test_scenario_restores_inputs_on_failure(tmp_path,monkeypatch):
    monkeypatch.setattr(combat,'validate_reuse',lambda *a:None)
    original={'spawn.ini':b'[Settings]\r\nPlayerCount=1\r\nGameSpeed=4\r\n',
              'spawnmap.ini':b'[Map]\r\nSize=0,0,110,115\r\n[Units]\r\n0=old\r\n'}
    for name,data in original.items(): (tmp_path/name).write_bytes(data)
    with pytest.raises(RuntimeError):
        with combat.scenario(tmp_path/'source',tmp_path) as report:
            assert b'<human player>,HTNK' in (tmp_path/'spawnmap.ini').read_bytes()
            raise RuntimeError('test failure')
    assert report['restored']
    assert all((tmp_path/name).read_bytes()==data for name,data in original.items())
