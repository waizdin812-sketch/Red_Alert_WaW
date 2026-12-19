import json
from collections import defaultdict
import pytest
from pathlib import Path
from tools import analyze_re_flight as module
from tools import re_diagnose as diagnose

def case(tmp,name,caller='0x10',crc=123,**overrides):
    p=tmp/name
    p.mkdir()
    manifest=dict(client_id=name,match_id='one-match',profile='test',exe_sha256='same',
                  participants=2,start_frame=0,status='stopped',rows=2,last_seq=2,
                  dropped=0,probe_errors=0,module_hashes={'gamemd.exe':'same'})
    manifest.update(overrides)
    (p/'manifest.json').write_text(json.dumps(manifest),encoding='utf-8')
    rows=[dict(seq=1,kind='rng',frame=1,thread=name,caller={'module':'gamemd.exe','rva':caller},disabled=0,i=0,j=1,a=1,b=2,result=3),
          dict(seq=2,kind='crc',frame=1,crc=crc)]
    (p/'events.jsonl').write_text(''.join(json.dumps(r)+chr(10) for r in rows),encoding='utf-8')
    return p

def test_thread_identity_is_not_simulation_difference(tmp_path):
    r=module.analyze([case(tmp_path,'a'),case(tmp_path,'b')])
    assert r['verdict']=='no-shared-crc-difference-observed'
    assert not r['root_cause_confirmed']

def test_caller_path_is_boundary_not_proven_root(tmp_path):
    r=module.analyze([case(tmp_path,'a'),case(tmp_path,'b',caller='0x20',crc=456)])
    assert r['verdict']=='execution-divergence-localized'
    assert r['observations'][0]['kind']=='random-call-path-divergence'
    assert not r['root_cause_confirmed']

def test_loss_prevents_localization_verdict(tmp_path):
    r=module.analyze([case(tmp_path,'a'),case(tmp_path,'b',caller='0x20',crc=456,dropped=3)])
    assert r['verdict']=='insufficient-evidence'
    assert r['coverage_issues']

def test_different_match_rejected(tmp_path):
    r=module.analyze([case(tmp_path,'a'),case(tmp_path,'b',match_id='other')])
    assert r['coverage_issues']==['incompatible match_id']


def test_intervention_manifest_never_claims_multiplayer_causality(tmp_path):
    r=module.analyze([case(tmp_path,'a',test_intervention='native-fixture-attack'),case(tmp_path,'b',crc=456)])
    assert r['verdict']=='insufficient-evidence'
    assert r['coverage_issues']==['test interventions are not observational multiplayer evidence']


def test_intervention_row_rejected_even_without_manifest_flag(tmp_path):
    a=case(tmp_path,'a');b=case(tmp_path,'b',crc=456)
    with (a/'events.jsonl').open('a') as stream:
        stream.write(json.dumps(dict(seq=3,kind='fixture-intervention',frame=1,phase='begin'))+'\n')
    r=module.analyze([a,b])
    assert 'test interventions are not observational multiplayer evidence' in r['coverage_issues']

def test_crc_difference_without_rng_evidence_is_unresolved(tmp_path):
    r=module.analyze([case(tmp_path,'a'),case(tmp_path,'b',crc=456)])
    assert r['first_observed_crc_difference']['frame']==1
    assert r['observations']==[]
    assert r['verdict']=='insufficient-evidence'

def test_late_capture_does_not_claim_complete_causal_chain(tmp_path):
    r=module.analyze([case(tmp_path,'a'),case(tmp_path,'b',caller='0x20',crc=456,start_frame=1)])
    assert r['verdict']=='insufficient-evidence'

def test_same_module_name_different_binary_is_not_equivalent(tmp_path):
    r=module.analyze([case(tmp_path,'a'),case(tmp_path,'b',caller='0x20',crc=456,module_hashes={'gamemd.exe':'different'})])
    assert r['verdict']=='insufficient-evidence'

def test_rng_after_crc_does_not_explain_prior_crc_difference(tmp_path):
    paths=[case(tmp_path,'a'),case(tmp_path,'b',caller='0x20',crc=456)]
    for path in paths:
        rows=[json.loads(line) for line in (path/'events.jsonl').read_text().splitlines()]
        rows.reverse()
        for n,row in enumerate(rows,1): row['seq']=n
        (path/'events.jsonl').write_text(''.join(json.dumps(r)+chr(10) for r in rows))
    r=module.analyze(paths)
    assert r['observations']==[]
    assert not r['root_cause_confirmed']

def test_missing_participant_prevents_complete_localization(tmp_path):
    r=module.analyze([case(tmp_path,'a',participants=3),case(tmp_path,'b',caller='0x20',crc=456,participants=3)])
    assert r['verdict']=='insufficient-evidence'
    assert 'missing participants' in r['coverage_issues']

def test_truncated_trace_is_reported(tmp_path):
    r=module.analyze([case(tmp_path,'a'),case(tmp_path,'b',caller='0x20',crc=456,last_seq=3)])
    assert r['verdict']=='insufficient-evidence'

def object_case(tmp,name,old=0,contribution=123,object_id=42,x=100):
    path=case(tmp,name,crc=(old*2+contribution)&0xffffffff,rows=3,last_seq=3,objects=True)
    rows=[dict(seq=1,kind='object-input',frame=1,call=0,collection='set1',index=0,
               object_id=object_id,pointer=name,vtable={'module':'gamemd.exe','rva':'0x123'},coordinates=[x,200,0]),
          dict(seq=2,kind='object-contribution',frame=1,call=0,collection='set1',index=0,
               object_id=object_id,input_seq=1,old_crc=old,new_crc=(old*2+contribution)&0xffffffff,contribution=contribution),
          dict(seq=3,kind='crc',frame=1,call=0,crc=(old*2+contribution)&0xffffffff)]
    (path/'events.jsonl').write_text(''.join(json.dumps(r)+chr(10) for r in rows))
    return path

def test_inherited_accumulator_difference_is_not_new_object_difference(tmp_path):
    r=module.analyze([object_case(tmp_path,'a'),object_case(tmp_path,'b',old=10)])
    assert r['first_observed_crc_difference']
    assert r['object_boundary'] is None
    assert not r['root_cause_confirmed']

def test_object_input_and_contribution_boundary(tmp_path):
    r=module.analyze([object_case(tmp_path,'a'),object_case(tmp_path,'b',contribution=124,x=110)])
    assert r['object_boundary']['kind']=='object-crc-input-divergence'
    assert r['object_boundary']['candidate_object_id']==42
    assert r['object_boundary']['coordinates']==[[100,200,0],[110,200,0]]
    assert r['verdict']=='execution-divergence-localized'
    assert not r['root_cause_confirmed']

def test_reordered_objects_are_not_compared_as_same_object(tmp_path):
    r=module.analyze([object_case(tmp_path,'a'),object_case(tmp_path,'b',contribution=124,object_id=43)])
    assert r['object_boundary']['kind']=='object-identity-or-order-divergence'
    assert 'coordinates' not in r['object_boundary']

def test_missing_input_link_invalidates_object_verdict(tmp_path):
    a=object_case(tmp_path,'a')
    b=object_case(tmp_path,'b',contribution=124)
    rows=[json.loads(line) for line in (b/'events.jsonl').read_text().splitlines()]
    rows[1]['input_seq']=99
    (b/'events.jsonl').write_text(''.join(json.dumps(r)+chr(10) for r in rows))
    r=module.analyze([a,b])
    assert r['verdict']=='insufficient-evidence'
    assert 'missing object input/contribution link' in r['coverage_issues']

def test_rng_continuity_recovers_unexplained_slot_change(tmp_path):
    p=case(tmp_path,'a')
    meta,frames,mismatch,issues=module.load_case(p)
    frames[1]['rng'].append(dict(seq=2,kind='rng',frame=1,caller={'module':'gamemd.exe','rva':'0x20'},
        disabled=0,i=1,j=2,a=99,b=4,result=103))
    findings=module.random_continuity((meta,frames,mismatch,issues),3)
    assert len(findings)==1
    assert findings[0]['details'][0]['kind']=='slot-changed-outside-observed-transition'
    assert findings[0]['details'][0]['previous']['value']==2
    assert findings[0]['rng_seq']==2

def test_rng_continuity_accepts_expected_xor_progression(tmp_path):
    p=case(tmp_path,'a')
    meta,frames,mismatch,issues=module.load_case(p)
    frames[1]['rng'].append(dict(seq=2,kind='rng',frame=1,caller={'module':'gamemd.exe','rva':'0x20'},
        disabled=0,i=1,j=2,a=2,b=4,result=6))
    assert module.random_continuity((meta,frames,mismatch,issues),3)==[]

def test_disabled_rng_does_not_advance_indices(tmp_path):
    p=case(tmp_path,'a')
    meta,frames,mismatch,issues=module.load_case(p)
    frames[1]['rng'].extend([
        dict(seq=2,kind='rng',frame=1,caller={},disabled=1,i=1,j=2,a=2,b=4,result=0),
        dict(seq=3,kind='rng',frame=1,caller={},disabled=0,i=1,j=2,a=2,b=4,result=6)])
    assert module.random_continuity((meta,frames,mismatch,issues),4)==[]


def event_case(tmp,name,crc=123,caller='0x10',event_type=1,payload='00'*104):
    p=case(tmp,name,crc=crc,caller=caller,rows=4,last_seq=4)
    rng,checksum=[json.loads(line) for line in (p/'events.jsonl').read_text().splitlines()]
    rng.update(seq=2,event_seq=1)
    checksum['seq']=4
    rows=[dict(seq=1,kind='event-enter',frame=1,thread=name,parent_event_seq=None,
               event_type=event_type,house=2,event_frame=1,executed=0,
               caller={'module':'gamemd.exe','rva':'0x24c916'},payload_hex=payload),
          rng,dict(seq=3,kind='event-leave',frame=1,thread=name,event_seq=1),checksum]
    (p/'events.jsonl').write_text(''.join(json.dumps(r)+chr(10) for r in rows))
    return p


def cancel_queue_case(tmp,name,crc=123,include_dispatch=True,dispatch_after_crc=False,
                      count=127,after=128,queued=True,payload=b'Q'*104):
    p=case(tmp,name,rows=5 if include_dispatch else 3,last_seq=5 if include_dispatch else 3)
    event=bytes((0x10,0,2))+(1).to_bytes(4,'little')+payload
    check=dict(seq=1,kind='input-queue-check',frame=1,thread=name,name='cancel-one-queue',
        queue_count=count,queue_tail=0,accepted_by_capacity=count<128,attempted_event_hex=event.hex())
    result=dict(seq=2,kind='input-queue-result',frame=1,thread=name,name='cancel-one-queue',
        queue_check_seq=1,queue_count_before=count,queue_count_after=after,
        queue_count_delta=after-count,queue_tail_before=0,queue_tail_after=1 if queued else 0,
        queue_delta_indicates_enqueue=queued,queued_event_hex=event.hex() if queued else None)
    rows=[check,result]
    if include_dispatch:
        enter=dict(seq=4 if dispatch_after_crc else 3,kind='event-enter',frame=1,thread=name,
            parent_event_seq=None,event_type=0x10,house=2,event_frame=1,executed=1,
            caller={'module':'gamemd.exe','rva':'0x24c916'},payload_hex=payload.hex())
        leave=dict(seq=enter['seq']+1,kind='event-leave',frame=1,thread=name,event_seq=enter['seq'])
        crc_row=dict(seq=3 if dispatch_after_crc else 5,kind='crc',frame=1,crc=crc)
        rows.extend([crc_row,enter,leave] if dispatch_after_crc else [enter,leave,crc_row])
    else:
        rows.append(dict(seq=3,kind='crc',frame=1,crc=crc))
    rows.sort(key=lambda row:row['seq'])
    manifest=json.loads((p/'manifest.json').read_text(encoding='utf-8'))
    manifest.update(rows=len(rows),last_seq=len(rows))
    (p/'manifest.json').write_text(json.dumps(manifest),encoding='utf-8')
    (p/'events.jsonl').write_text(''.join(json.dumps(row)+chr(10) for row in rows),encoding='utf-8')
    return p


def test_rng_boundary_links_to_executing_event(tmp_path):
    r=module.analyze([event_case(tmp_path,'a'),event_case(tmp_path,'b',crc=456,caller='0x20')])
    contexts=r['observations'][0]['event_contexts']
    assert contexts[0]['chain'][0]['event_type']==1
    assert contexts[1]['chain'][0]['seq']==1
    assert r['event_boundary'] is None
    assert r['verdict']=='execution-divergence-localized'
    assert not r['root_cause_confirmed']


def test_opaque_payload_difference_is_reported_as_coverage_gap(tmp_path):
    r=module.analyze([event_case(tmp_path,'a'),event_case(tmp_path,'b',crc=456,payload='ff'*104)])
    assert r['event_boundary']['kind']=='event-payload-opaque-divergence'
    assert 'event payload differs with incomplete semantic decoder' in r['coverage_issues']
    assert r['observations']==[]
    assert r['verdict']=='insufficient-evidence'


def test_event_header_boundary_precedes_crc(tmp_path):
    r=module.analyze([event_case(tmp_path,'a'),event_case(tmp_path,'b',crc=456,event_type=2)])
    assert r['event_boundary']['kind']=='event-dispatch-order-or-header-divergence'
    assert r['event_boundary']['values'][1]['event_type']==2
    assert r['verdict']=='execution-divergence-localized'


def test_invalid_event_link_cannot_support_verdict(tmp_path):
    a=event_case(tmp_path,'a')
    b=event_case(tmp_path,'b',crc=456,caller='0x20')
    rows=[json.loads(line) for line in (b/'events.jsonl').read_text().splitlines()]
    rows[1]['event_seq']=999
    (b/'events.jsonl').write_text(''.join(json.dumps(r)+chr(10) for r in rows))
    r=module.analyze([a,b])
    assert r['verdict']=='insufficient-evidence'
    assert r['observations'][0]['event_contexts'][1]['link_error']==999


def test_event_after_crc_does_not_explain_earlier_difference(tmp_path):
    paths=[event_case(tmp_path,'a'),event_case(tmp_path,'b',crc=456,event_type=2)]
    for p in paths:
        rows=[json.loads(line) for line in (p/'events.jsonl').read_text().splitlines()]
        rows=[rows[3],rows[0],rows[1],rows[2]]
        for seq,row in enumerate(rows,1): row['seq']=seq
        rows[2]['event_seq']=rows[3]['event_seq']=2
        (p/'events.jsonl').write_text(''.join(json.dumps(r)+chr(10) for r in rows))
    r=module.analyze(paths)
    assert r['event_boundary'] is None
    assert r['observations']==[]


def test_cancel_enqueue_is_linked_to_dispatch_before_first_crc_difference(tmp_path):
    r=module.analyze([cancel_queue_case(tmp_path,'a'),cancel_queue_case(tmp_path,'b',crc=456)])
    evidence=r['input_queue_evidence'][0]['observations'][0]
    assert evidence['classification']=='local-queue-entry-matched-to-dispatch'
    assert evidence['queue_count_before']==127 and evidence['queue_count_after']==128
    assert evidence['matching_dispatches'][0]['seq']==3
    report=diagnose.render_report(r,[])
    assert '生产与取消输入的本地队列证据' in report
    assert '本地队列增长，随后观察到内容匹配的候选派发' in report


def test_cancel_capacity_rejection_is_reported_without_dispatch(tmp_path):
    r=module.analyze([cancel_queue_case(tmp_path,'a',count=128,after=128,queued=False,include_dispatch=False),
                      cancel_queue_case(tmp_path,'b',crc=456,count=128,after=128,queued=False,include_dispatch=False)])
    assert r['input_queue_evidence'][0]['observations'][0]['classification']=='rejected-at-observed-capacity-check'
    assert r['input_queue_evidence'][0]['observations'][0]['matching_dispatches']==[]


def test_cancel_dispatch_after_crc_is_not_matched_as_prior_evidence(tmp_path):
    r=module.analyze([cancel_queue_case(tmp_path,'a',dispatch_after_crc=True),
                      cancel_queue_case(tmp_path,'b',crc=456,dispatch_after_crc=True)])
    evidence=r['input_queue_evidence'][0]['observations'][0]
    assert evidence['classification']=='queue-growth-without-matching-dispatch-before-crc'
    assert evidence['matching_dispatches']==[]


def test_malformed_cancel_snapshot_is_a_coverage_issue_not_analyzer_crash(tmp_path):
    a=cancel_queue_case(tmp_path,'a')
    b=cancel_queue_case(tmp_path,'b',crc=456)
    rows=[json.loads(line) for line in (b/'events.jsonl').read_text(encoding='utf-8').splitlines()]
    rows[1]['queued_event_hex']='zz'*111
    (b/'events.jsonl').write_text(''.join(json.dumps(row)+chr(10) for row in rows),encoding='utf-8')
    r=module.analyze([a,b])
    assert any('b: invalid queued event snapshot' in issue for issue in r['coverage_issues'])
    assert r['input_queue_evidence'][1]['observations'][0]['classification']=='queue-outcome-not-established'


def test_stopped_capture_with_unpaired_cancel_check_is_incomplete(tmp_path):
    a=case(tmp_path,'a')
    rows=[dict(seq=1,kind='input-queue-check',frame=1,thread='a',name='cancel-one-queue',
               queue_count=0,queue_tail=0,accepted_by_capacity=True),
          dict(seq=2,kind='crc',frame=1,crc=123)]
    (a/'manifest.json').write_text(json.dumps(dict(client_id='a',match_id='one-match',profile='test',exe_sha256='same',
        participants=2,start_frame=0,status='stopped',rows=2,last_seq=2,dropped=0,probe_errors=0,
        module_hashes={'gamemd.exe':'same'})),encoding='utf-8')
    (a/'events.jsonl').write_text(''.join(json.dumps(row)+chr(10) for row in rows),encoding='utf-8')
    r=module.analyze([a,case(tmp_path,'b',crc=456)])
    assert any('a: capture stopped inside input queue handler' in issue for issue in r['coverage_issues'])
    assert r['input_queue_evidence'][0]['observations'][0]['classification']=='queue-outcome-not-established'


def queue_observations(path,rows,limit=999):
    frames=defaultdict(lambda:defaultdict(list))
    for row in rows: frames[row['frame']][row['kind']].append(row)
    return module.input_queue_evidence([(json.loads((path/'manifest.json').read_text()),frames)], [limit])[0]['observations']


def test_cancel_queue_does_not_match_an_identical_earlier_dispatch(tmp_path):
    path=cancel_queue_case(tmp_path,'a')
    check,result,enter,leave,crc=[json.loads(line) for line in (path/'events.jsonl').read_text().splitlines()]
    enter['seq']=1;leave.update(seq=2,event_seq=1);check['seq']=3;result.update(seq=4,queue_check_seq=3)
    row=queue_observations(path,[enter,leave,check,result,crc])[0]
    assert row['classification']=='queue-growth-without-matching-dispatch-before-crc'
    assert row['matching_dispatches']==[]


def test_multiple_identical_cancel_dispatches_remain_candidates(tmp_path):
    path=cancel_queue_case(tmp_path,'a')
    rows=[json.loads(line) for line in (path/'events.jsonl').read_text().splitlines()]
    rows.append(dict(rows[2],seq=6))
    row=queue_observations(path,rows)[0]
    assert row['dispatch_match_count']==2
    assert row['dispatch_link_status']=='content-candidates-only'


@pytest.mark.parametrize('patch', [dict(queue_check_seq=999),dict(queue_count_delta='1'),
    dict(queue_tail_after=7),dict(queued_event_hex=' '*222),dict(return_value=False)])
def test_invalid_queue_pairs_cannot_claim_capacity_or_dispatch_evidence(tmp_path,patch):
    path=cancel_queue_case(tmp_path,'a')
    rows=[json.loads(line) for line in (path/'events.jsonl').read_text().splitlines()]
    rows[1].update(patch)
    result=queue_observations(path,rows)
    assert result[0]['classification']=='queue-outcome-not-established'
    assert result[0]['matching_dispatches']==[]


def test_equal_crc_capture_still_reports_cancel_attempts(tmp_path):
    r=module.analyze([cancel_queue_case(tmp_path,'a'),cancel_queue_case(tmp_path,'b')])
    assert r['verdict']=='no-shared-crc-difference-observed'
    assert r['input_queue_evidence'][0]['analysis_boundary']=='all-retained-records'
    assert r['input_queue_evidence'][0]['observations'][0]['matching_dispatches']


def test_cancel_result_after_crc_is_shown_as_unconfirmed_before_boundary(tmp_path):
    path=cancel_queue_case(tmp_path,'a')
    rows=[json.loads(line) for line in (path/'events.jsonl').read_text().splitlines()]
    row=queue_observations(path,rows,limit=2)[0]
    assert row['classification']=='queue-outcome-not-established'
    assert row['result_seq'] is None
