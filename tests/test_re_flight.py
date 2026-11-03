import json
from pathlib import Path
from tools import analyze_re_flight as module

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


def test_rng_boundary_links_to_executing_event(tmp_path):
    r=module.analyze([event_case(tmp_path,'a'),event_case(tmp_path,'b',crc=456,caller='0x20')])
    contexts=r['observations'][0]['event_contexts']
    assert contexts[0]['chain'][0]['event_type']==1
    assert contexts[1]['chain'][0]['seq']==1
    assert r['event_boundary'] is None
    assert r['verdict']=='execution-divergence-localized'
    assert not r['root_cause_confirmed']


def test_opaque_payload_difference_is_not_semantic_divergence(tmp_path):
    r=module.analyze([event_case(tmp_path,'a'),event_case(tmp_path,'b',crc=456,payload='ff'*104)])
    assert r['event_boundary'] is None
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
