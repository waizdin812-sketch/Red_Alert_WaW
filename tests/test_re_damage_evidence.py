import copy
from collections import defaultdict

import pytest

from tools.re_damage_evidence import DamageLinks, damage_context, damage_summary


def records(thread=7):
    return [
        dict(seq=1,kind='damage-enter',thread=thread,frame=10,event_seq=None,parent_damage_seq=None,object={'pointer':'0xa','candidate_id':42},inputs={}),
        dict(seq=2,kind='damage-enter',thread=thread,frame=10,event_seq=None,parent_damage_seq=1,object={'pointer':'0xb','candidate_id':43},inputs={}),
        dict(seq=3,kind='rng',thread=thread,frame=10,damage_seq=2),
        dict(seq=4,kind='damage-leave',thread=thread,frame=10,event_seq=None,damage_seq=2,result=4),
        dict(seq=5,kind='damage-leave',thread=thread,frame=10,event_seq=None,damage_seq=1,result=4),
        dict(seq=6,kind='rng',thread=thread,frame=10,damage_seq=None),
    ]


def check(rows,status='stopped'):
    links=DamageLinks(required=True)
    for row in rows: links.consume(row)
    return links.finish(status)


def test_nested_returns_and_context_clear():
    assert check(records())==[]


def test_damage_branch_must_reference_active_call():
    rows=records()
    rows.insert(2,dict(seq=10,kind='damage-branch',thread=7,frame=10,damage_seq=1))
    assert 'invalid active damage context' in check(rows)
    rows[2]['damage_seq']=2
    assert check(rows)==[]


@pytest.mark.parametrize('index,field,value,issue', [
    (1,'parent_damage_seq',None,'invalid damage parent context'),
    (2,'damage_seq',1,'invalid active damage context'),
    (3,'damage_seq',1,'invalid damage return context'),
    (3,'thread',8,'invalid damage return context'),
    (5,'damage_seq',2,'invalid active damage context'),
])
def test_corrupt_context_is_rejected(index,field,value,issue):
    rows=records()
    rows[index][field]=value
    assert issue in check(rows)


def test_missing_context_rejected_when_enabled():
    rows=records()
    del rows[2]['damage_seq']
    assert 'missing RNG damage context' in check(rows)


def test_freeze_preserves_open_calls_without_fake_return():
    rows=records()[:3]
    assert check(rows,'mismatch-frozen')==[]
    assert 'capture stopped inside damage function' in check(rows)
    frames=defaultdict(lambda:defaultdict(list))
    for row in rows: frames[row['frame']][row['kind']].append(row)
    case=({'client_id':'a','damage_capture':True},frames)
    assert all(r['return_seq'] is None for r in damage_context(case,rows[2])['chain'])
    summary=damage_summary(case,4,maximum=1)
    assert summary['observed_entries']==2 and summary['omitted_entries']==1
    assert summary['recent_calls'][0]['rng_sequences']==[3]
    assert summary['recent_calls'][0]['open_at_boundary']


def test_thread_stacks_are_independent():
    left,right=records(7),records(8)
    for row in right:
        row['seq']+=10
        for field in ('damage_seq','parent_damage_seq'):
            if row.get(field) is not None: row[field]+=10
    assert check([item for pair in zip(left,right) for item in pair])==[]


def test_raw_addresses_do_not_change_context_validation():
    rows=copy.deepcopy(records())
    rows[0]['object']['pointer']='0xffff'
    rows[1]['object']['pointer']='0x1234'
    assert check(rows)==[]


def test_optional_profile_preflights_both_entry_windows():
    from pathlib import Path
    from tools.audit_sync_binary import audit
    from tools.record_re_flight import configuration
    binary=audit(Path(__file__).resolve().parents[1]/'gamemd.exe')
    assert configuration(binary,100)['damageFunctions']==[]
    cfg=configuration(binary,100,damage=True)
    assert {s['va'] for s in cfg['damageFunctions']}=={0x442230,0x4165C0}
    windows={s['va']:s['bytes'] for s in cfg['sites']}
    assert all(len(windows[s['va']])>=16 for s in cfg['damageFunctions'])
    assert cfg['areaEntry']==0x489280 and len(windows[0x489280])>=16


def area_records():
    rows=records()
    for row in rows:
        row['seq']+=1
        for field in ('damage_seq','parent_damage_seq'):
            if row.get(field) is not None: row[field]+=1
        row['area_seq']=1
    return [dict(seq=1,kind='area-enter',frame=10,thread=7,event_seq=None,
                 parent_area_seq=None,damage_seq=None,inputs={})]+rows+[
        dict(seq=8,kind='area-leave',frame=10,thread=7,event_seq=None,area_seq=1,damage_seq=None,result=1)]


@pytest.mark.parametrize('index,field,value,expected', [
    (0,'parent_area_seq',99,'invalid area parent context'),
    (0,'damage_seq',2,'invalid area damage context'),
    (1,'area_seq',None,'invalid active area context'),
    (3,'area_seq',99,'invalid active area context'),
    (7,'area_seq',99,'invalid area return context'),
    (7,'thread',8,'invalid area return context'),
])
def test_corrupt_area_link_rejected(index,field,value,expected):
    rows=area_records()
    rows[index][field]=value
    links=DamageLinks(True,True)
    for row in rows: links.consume(row)
    assert expected in links.finish('stopped')


def test_area_ancestry_and_truncation():
    from tools.re_damage_evidence import area_context
    rows=area_records()
    frames=defaultdict(lambda:defaultdict(list))
    links=DamageLinks(True,True)
    for row in rows:
        links.consume(row)
        frames[row['frame']][row['kind']].append(row)
    assert links.finish('stopped')==[]
    assert area_context(({},frames),rows[3])['chain'][0]['seq']==1
    partial=DamageLinks(True,True)
    for row in rows[:4]: partial.consume(row)
    assert partial.finish('mismatch-frozen')==[]
    assert 'capture stopped inside area function' in partial.finish('stopped')


def test_recursive_area_calls_restore_parent():
    rows=[
        dict(seq=1,kind='area-enter',thread=7,parent_area_seq=None,damage_seq=None),
        dict(seq=2,kind='damage-enter',thread=7,parent_damage_seq=None,area_seq=1),
        dict(seq=3,kind='area-enter',thread=7,parent_area_seq=1,damage_seq=2),
        dict(seq=4,kind='rng',thread=7,damage_seq=2,area_seq=3),
        dict(seq=5,kind='area-leave',thread=7,area_seq=3,damage_seq=2),
        dict(seq=6,kind='rng',thread=7,damage_seq=2,area_seq=1),
        dict(seq=7,kind='damage-leave',thread=7,damage_seq=2,area_seq=1),
        dict(seq=8,kind='area-leave',thread=7,area_seq=1,damage_seq=None),
        dict(seq=9,kind='rng',thread=7,damage_seq=None,area_seq=None),
    ]
    links=DamageLinks(True,True)
    for row in rows: links.consume(row)
    assert links.finish('stopped')==[]


def test_multiplayer_report_retains_damage_chain_without_root_claim(tmp_path):
    import json
    from tools.analyze_re_flight import analyze
    from tools.re_diagnose import render_report
    paths=[]
    for index in range(2):
        path=tmp_path/str(index)
        path.mkdir()
        rows=records(thread=index+20)
        rows[0]['object']['pointer']=hex(0x1000+index*0x1000)
        rows[1]['object']['pointer']=hex(0x1100+index*0x1000)
        rows[2].update(caller={'module':'gamemd.exe','rva':hex(0x40+index)},disabled=0,i=0,j=1,a=1,b=2,result=3)
        rows[5]=dict(seq=6,kind='crc',frame=10,crc=123+index)
        meta=dict(client_id=str(index),match_id='test',profile='test',exe_sha256='same',participants=2,
                  start_frame=0,status='stopped',rows=6,last_seq=6,dropped=0,probe_errors=0,damage_capture=True,
                  module_hashes={'gamemd.exe':'same'})
        (path/'manifest.json').write_text(json.dumps(meta),encoding='utf-8')
        (path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
        paths.append(path)
    result=analyze(paths)
    assert not result['root_cause_confirmed']
    assert result['coverage_issues']==[]
    assert all(len(context['chain'])==2 for context in result['observations'][0]['damage_contexts'])
    assert all(item['observed_entries']==2 for item in result['damage_evidence'])
    html=render_report(result,[])
    assert '伤害调用链' in html and '尚不能证明 AOE 是原因' in html
