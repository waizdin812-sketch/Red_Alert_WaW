from collections import defaultdict
from copy import deepcopy
import pytest
from tools.re_mission_evidence import KINDS, compare_missions
from tools.analyze_re_flight import event_context
from tools.re_event_payload import SHA256
from tests.test_re_mission_evidence import fixture
from tests.test_re_mission_payload import payload


def case(name):
    rows=fixture()
    rows[0].update(parent_event_seq=None,house=0,event_frame=72,
        payload_hex=payload(target=2).hex(),caller=dict(module='gamemd.exe',rva='0x24c916'))
    rows[1]['argument']=dict(pointer='0x200',candidate_id=2)
    for row in rows:
        if 'object' in row: row['object'].update(mission=1,queued_mission=-1)
    frames=defaultdict(lambda:{k:[] for k in (*KINDS,'event-enter','event-leave')})
    for row in rows: frames[72][row['kind']].append(row)
    meta=dict(client_id=name,match_id='test',participants=2,exe_sha256=SHA256,
        profile='359-rng-crc-events-v12-area-damage',module_hashes={'gamemd.exe':SHA256})
    return meta,frames


def compare(a,b,limits=(99,99)):
    return compare_missions([a,b],limits,event_context)


def test_equal_observations_do_not_establish_root_cause():
    r=compare(case('a'),case('b'))
    assert r['status']=='observed-stages-equal' and r['compared_calls']==1
    assert not r['root_cause_confirmed']


@pytest.mark.parametrize('change,stage',[('input','call-input'),('old','pre-store-target'),
    ('source','store-source'),('final','target-return-after-confirmed-store'),('method','concrete-method')])
def test_first_observed_stage_distinguishes_upstream_from_later_change(change,stage):
    a,b=case('a'),case('b');f=b[1][72]
    value=dict(pointer='0x300',candidate_id=3)
    if change=='input': f['mission-call-before'][0]['argument']=value
    if change=='old': f['mission-target-write-before'][0]['old_value']=value
    if change=='source':
        f['mission-target-write-before'][0]['proposed_value']=value
        f['mission-target-write-after'][0]['actual_value']=value
    if change=='final': f['mission-call-after'][0]['final_target']=dict(pointer='0x0',candidate_id=None)
    if change=='method': f['mission-call-before'][0]['method']['rva']='0x2'
    result=compare(a,b)
    assert result['status']=='observed-divergence',result
    assert result['boundary']['stage']==stage
    assert not result['root_cause_confirmed']


@pytest.mark.parametrize('change',['command','planning','module','missing-store','missing-client','cutoff','missing-argument'])
def test_incomplete_or_unaligned_evidence_does_not_claim_execution_difference(change):
    a,b=case('a'),case('b');f=b[1][72];limits=(99,99)
    if change=='command': f['event-enter'][0]['payload_hex']=payload(target=3).hex()
    if change=='planning': f['event-enter'][0]['payload_hex']=payload(planning=1).hex()
    if change=='module': b[0]['module_hashes']['gamemd.exe']='other'
    if change=='missing-store':
        for kind in KINDS[2:]: f[kind]=[]
    if change=='missing-client':
        for kind in KINDS: f[kind]=[]
    if change=='cutoff': limits=(99,8)
    if change=='missing-argument': f['mission-call-before'][0]['argument']=None
    r=compare(a,b,limits)
    assert r['status']=='unresolved' and r['issues'] and r['boundary'] is None


def test_local_pointer_and_thread_values_are_not_cross_client_identity():
    a,b=case('a'),case('b')
    def relocate(value):
        if isinstance(value,dict):
            for k,v in value.items():
                if k=='pointer' and v!='0x0': value[k]=hex(int(v,16)+0x1000)
                elif k=='thread': value[k]=9
                else: relocate(v)
        elif isinstance(value,list):
            for v in value: relocate(v)
    # JSON records do not share nested dictionaries; reproduce that on test input.
    import json
    b=(b[0],{72:json.loads(json.dumps(b[1][72]))})
    relocate(b[1][72])
    assert compare(a,b)['status']=='observed-stages-equal'


def test_html_shows_mission_evidence_without_claiming_cause():
    from tools.re_diagnose import render_report
    result=compare(case('a'),case('b'))
    html=render_report(dict(mission_comparison=result),[])
    assert '网络命令到字段写入' in html and '未记录路径仍未知' in html


def test_general_analyzer_includes_pre_crc_mission_difference(tmp_path):
    import json
    from tools.analyze_re_flight import analyze
    paths=[]
    for name,crc in [('a',123),('b',456)]:
        meta,frames=case(name)
        if name=='b':
            frames[72]['mission-call-after'][0]['final_target']=dict(pointer='0x0',candidate_id=None)
        rows=sorted([r for entries in frames[72].values() for r in entries],key=lambda r:r['seq'])
        mapping={r['seq']:n for n,r in enumerate(rows,1)}
        for row in rows:
            for key in ('seq','event_seq','before_seq','call_seq'):
                if row.get(key) is not None: row[key]=mapping[row[key]]
        rows.append(dict(kind='crc',seq=len(rows)+1,frame=72,crc=crc))
        meta.update(start_frame=0,status='stopped',dropped=0,probe_errors=0,rows=len(rows),last_seq=len(rows))
        path=tmp_path/name;path.mkdir();paths.append(path)
        (path/'manifest.json').write_text(json.dumps(meta))
        (path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    result=analyze(paths)
    assert result['mission_comparison']['boundary']['stage']=='target-return-after-confirmed-store'
    assert not result['root_cause_confirmed']
    # Candidate-ID-only evidence does not upgrade the overall verdict.
    assert result['verdict']=='insufficient-evidence'


def test_dropped_records_block_ordinal_comparison():
    a,b=case('a'),case('b');b[0]['dropped']=1
    assert compare(a,b)['status']=='unresolved'
