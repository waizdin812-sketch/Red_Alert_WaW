from pathlib import Path

import pytest

from tools.triage_re_sync_case import compare_blocks, compare_ring, parse_report, triage


def sample(tmp_path, name, text):
    path = tmp_path / name
    path.write_bytes(text.encode('latin-1'))
    return parse_report(path)


def test_headers_boundaries_bytes_and_event(tmp_path):
    report = sample(tmp_path, 'SYNC0.TXT', """Frames: 300
-------------------- Special (9) Aircraft -------------------
>>>> MAP LAYER 0 <<<<
Object 0: 1 Anim
>>>> Logic <<<<
Object 0: 2 Anim
Random Number:10
My Frame:300
Offending event:
Type: 28
Frame: 300
ID: 2
CRC: abc
Delay: 6
*************** Bullet Type's**************
00000 abc
*************** Unit CRCs**************
00000 def
""")
    assert report['blocks']['Special (9) Aircraft'] == []
    assert report['blocks']['MAP LAYER 0'] == [(4, 'Object 0: 1 Anim')]
    assert report['blocks']['Logic'] == [(6, 'Object 0: 2 Anim')]
    assert list(report['sections']) == ["Bullet Type's", 'Unit CRCs']
    assert report['event'] == dict(type=28, frame=300, id=2, crc='abc', delay=6)


def test_wrap_missing_slots_and_frame_disagreement():
    reports = [dict(file='a', metadata={'frames': '258'}, ring={255:'1',0:'1',1:'1'}),
               dict(file='b', metadata={'frames': '258'}, ring={255:'2',0:'2'})]
    result = compare_ring(reports)
    assert [(d['slot'], d['candidate_frame']) for d in result['differences']] == [(255,255),(0,256)]
    assert result['common_slots'] == 2
    assert 1 in result['missing_slots']['b']
    reports[1]['metadata']['frames'] = '259'
    assert all(d['candidate_frame'] is None for d in compare_ring(reports)['differences'])


def test_insertions_missing_sections_and_bounded_examples():
    reports = [dict(file='a', sections={'x': [(i,str(i)) for i in range(20)], 'empty': []}),
               dict(file='b', sections={'x': [(i,str(i-1)) for i in range(21)]})]
    result = compare_blocks(reports,'sections',limit=2)
    assert result['x']['ordinal_mismatch_count'] == 21
    assert len(result['x']['examples']) == 2
    assert result['empty']['different']
    assert result['empty']['row_counts'] == {'a':0,'b':None}


def test_two_two_split_does_not_assign_blame(tmp_path):
    paths = []
    for i in range(4):
        local, remote = ('abc','def') if i < 2 else ('def','abc')
        report = sample(tmp_path, f'SYNC{i}.TXT', f"""Version: test #359
Frames: 300
CRC[38]={local}
Offending event:
Type:28
Frame:300
Delay:6
CRC:{remote}
""")
        paths.append(Path(report['path']))
    result = triage(paths)
    assert result['root_cause_confirmed'] is False
    assert result['ring']['differences'][0]['groups'][0]['reports'] == ['SYNC0.TXT','SYNC1.TXT']
    assert all(r['offending_crc_lookup']['source_frame'] == 294 for r in result['reports'])
    assert all(r['offending_crc_lookup']['equal'] is False for r in result['reports'])
    with pytest.raises(ValueError, match='Duplicate'):
        triage([paths[0],paths[0]])


def test_legacy_event_does_not_inherit_exe359_semantics(tmp_path):
    paths = []
    for i in range(2):
        report = sample(tmp_path, f'SYNC{i}.TXT', f"""Version: NPSE 2.0 #352
Frames: 300
CRC[38]=abc
Offending event:
Type:28
Frame:300
Delay:6
CRC:def
""")
        paths.append(Path(report['path']))
    lookup = triage(paths)['reports'][0]['offending_crc_lookup']
    assert lookup['status'] == 'version-semantics-unverified'
    assert 'source_frame' not in lookup


def test_invalid_duplicate_slot_warns_and_raw_encoding_stays_distinct(tmp_path):
    a = sample(tmp_path,'a', 'Frames: 300\nCRC[256]=abc\nCRC[0]=1\nCRC[0]=2\n*** Unit CRCs ***\nname:\xff\n')
    b = sample(tmp_path,'b', 'Frames: 300\n*** Unit CRCs ***\nname:\xfe\n')
    assert len(a['warnings']) == 2
    assert compare_blocks([a,b],'sections')['Unit CRCs']['different']


def test_current_incident_regression_when_available():
    root = Path(__file__).resolve().parents[1]
    paths = sorted((root/'docs/RE/new').glob('SYNC*.TXT'))
    if len(paths) != 4:
        pytest.skip('Private incident records not installed')
    result = triage(paths)
    assert result['ring']['common_slots'] == 256
    assert [d['slot'] for d in result['ring']['differences']] == list(range(71,79))
    assert not result['state_blocks']['Special (9) Aircraft']['different']
    assert "Bullet Type's" in result['sections']
    assert all(not r['warnings'] for r in result['reports'])
