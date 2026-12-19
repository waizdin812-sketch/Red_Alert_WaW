import json
from tools.analyze_re_flight import writer_evidence,load_case,writer_guard


def evidence():
    before=dict(seq=2,kind='field-write-before',frame=1,thread=10,event_seq=None,
        pointer='0x123',candidate_id=42,vtable={'module':'gamemd.exe','rva':'0x100'},
        offset=0x660,old_value=1,proposed_value=0,name='GoOffline.HasPower',
        site={'module':'gamemd.exe','rva':'0x52393'})
    after=dict(seq=3,kind='field-write-after',frame=1,thread=10,event_seq=None,
        before_seq=2,pointer='0x123',candidate_id=42,offset=0x660,actual_value=0)
    consumer=dict(seq=8,name='power-state-660',pointer='0x123',candidate_id=42,
        vtable=before['vtable'],left=0)
    frames={1:{'field-write-before':[before],'field-write-after':[after],'event-enter':[]}}
    return ({},frames,[],[]),consumer,before,after


def test_confirmed_write_connects_to_later_filter():
    case,consumer,_,_=evidence()
    result=writer_evidence(case,consumer)
    assert result['writer']=='GoOffline.HasPower'
    assert result['write_before_seq']==2 and result['write_after_seq']==3
    assert result['matches_consumer']


def test_local_pointer_is_not_cross_client_identity():
    case,consumer,_,_=evidence()
    consumer['pointer']='0x456'
    assert writer_evidence(case,consumer)['status']=='no-observed-writer'


def test_unexplained_change_after_last_write_is_visible():
    case,consumer,_,_=evidence()
    consumer['left']=1
    result=writer_evidence(case,consumer)
    assert not result['matches_consumer']
    assert result['confirmed_value']==0


def test_later_write_cannot_explain_earlier_filter():
    case,consumer,_,after=evidence()
    after['seq']=9
    assert writer_evidence(case,consumer)['status']=='no-observed-writer'


def test_failed_or_mismatched_write_is_not_confirmed():
    case,consumer,_,after=evidence()
    after['actual_value']=1
    assert writer_evidence(case,consumer)['status']=='no-observed-writer'


def test_reused_candidate_id_does_not_override_vtable_check():
    case,consumer,_,_=evidence()
    consumer['vtable']={'module':'gamemd.exe','rva':'0x200'}
    assert writer_evidence(case,consumer)['status']=='no-observed-writer'


def test_unconfirmed_write_is_coverage_gap(tmp_path):
    _,_,before,_=evidence()
    before['seq']=1
    (tmp_path/'manifest.json').write_text(json.dumps(dict(rows=1,last_seq=1,status='mismatch-frozen')))
    (tmp_path/'events.jsonl').write_text(json.dumps(before)+'\n')
    assert 'unconfirmed field write' in load_case(tmp_path)[3]


def test_corrupt_write_pair_is_coverage_gap(tmp_path):
    _,_,before,after=evidence()
    before['seq']=1
    after.update(seq=2,before_seq=1,pointer='0x456')
    (tmp_path/'manifest.json').write_text(json.dumps(dict(rows=2,last_seq=2,status='stopped')))
    (tmp_path/'events.jsonl').write_text(json.dumps(before)+'\n'+json.dumps(after)+'\n')
    assert 'invalid field write pair' in load_case(tmp_path)[3]


def test_online_guard_requires_both_conditions():
    entry=dict(name='GoOnline',fields=dict(has_power=0,blocker_504=0))
    assert writer_guard(entry)['predicted_permits_write']
    entry['fields']['blocker_504']=123
    assert not writer_guard(entry)['predicted_permits_write']
    entry['fields'].update(has_power=1,blocker_504=0)
    assert not writer_guard(entry)['predicted_permits_write']


def test_offline_guard_uses_signed_power_and_special_flag():
    entry=dict(name='GoOffline',fields=dict(has_power=1,type_power_ee4=0xffffffff,type_flag_1573=0))
    assert not writer_guard(entry)['predicted_permits_write']
    entry['fields']['type_flag_1573']=1
    assert writer_guard(entry)['predicted_permits_write']
    entry['fields']['has_power']=0
    assert not writer_guard(entry)['predicted_permits_write']


def test_writer_evidence_contains_upstream_caller_and_guard():
    case,consumer,before,after=evidence()
    entry=dict(seq=1,kind='writer-enter',thread=10,frame=1,event_seq=None,name='GoOffline',
        pointer=before['pointer'],candidate_id=42,vtable=before['vtable'],
        caller={'module':'gamemd.exe','rva':'0x1234'},fields=dict(has_power=1,type_power_ee4=10,type_flag_1573=0))
    before.update(writer_seq=1,caller=entry['caller'])
    case[1][1]['writer-enter']=[entry]
    result=writer_evidence(case,consumer)
    assert result['caller']==entry['caller']
    assert result['entry_guard']['predicted_permits_write']


def test_wrong_writer_entry_identity_is_coverage_gap(tmp_path):
    _,_,before,after=evidence()
    before.update(writer_seq=1)
    entry=dict(seq=1,kind='writer-enter',thread=10,frame=1,event_seq=None,
        pointer='0xWRONG',candidate_id=42,vtable=before['vtable'])
    leave=dict(seq=4,kind='writer-leave',thread=10,frame=1,event_seq=None,writer_seq=1,observed_writes=1)
    (tmp_path/'manifest.json').write_text(json.dumps(dict(rows=4,last_seq=4,status='stopped')))
    (tmp_path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in (entry,before,after,leave)))
    issues=load_case(tmp_path)[3]
    assert 'invalid writer entry link' in issues


def test_missing_writer_return_is_incomplete_capture(tmp_path):
    entry=dict(seq=1,kind='writer-enter',thread=10,frame=1,event_seq=None)
    (tmp_path/'manifest.json').write_text(json.dumps(dict(rows=1,last_seq=1,status='stopped')))
    (tmp_path/'events.jsonl').write_text(json.dumps(entry)+'\n')
    assert 'capture stopped inside writer function' in load_case(tmp_path)[3]
