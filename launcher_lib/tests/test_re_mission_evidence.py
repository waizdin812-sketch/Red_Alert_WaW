from collections import defaultdict
from copy import deepcopy
import pytest
from tools.re_mission_evidence import mission_summary, KINDS, valid_target, queued_mission_origins
from tests.test_re_mission_transitions import store_fixture


def fixture():
    stores, before, after = store_fixture()
    before.update(kind='mission-call-before', name='target',
                  site=dict(module='gamemd.exe', rva='0xc7467'),
                  method=dict(module='gamemd.exe', rva='0x2fcdb0'))
    after.update(kind='mission-call-after', name='target', before_seq=5,
                 identity_unchanged=True, site=dict(module='gamemd.exe', rva='0xc746d'))
    return [dict(kind='event-enter', seq=1, frame=72, thread=1, event_type=4),
            before, *stores, after, dict(kind='event-leave', seq=9, event_seq=1, frame=72, thread=1)]


def summarize(rows, limit=float('inf')):
    frames=defaultdict(lambda: {k:[] for k in (*KINDS, 'event-enter', 'event-leave')})
    for row in rows: frames[row['frame']][row['kind']].append(row)
    return mission_summary(({'client_id':'a'},frames),limit)


def test_arbitrary_subset_is_valid_without_four_attack_calls():
    result=summarize(fixture())
    assert not result['issues']
    assert result['observed_calls']==1
    assert result['calls'][0]['ordinary_target_store']['actual']['candidate_id']==2
    assert not result['root_cause_confirmed']


def test_absent_store_is_unknown_not_branch_proof():
    result=summarize([r for r in fixture() if r['kind'] not in KINDS[2:]])
    assert not result['issues']
    assert result['calls'][0]['store_coverage']=='not-observed'


@pytest.mark.parametrize('change',['orphan','thread','return','site','leave','receiver','actual'])
def test_bad_links_do_not_become_valid_evidence(change):
    rows=deepcopy(fixture())
    if change=='orphan': rows[2]['call_seq']=99
    if change=='thread': rows[3]['thread']=99
    if change=='return': rows[4]['before_seq']=99
    if change=='site': rows[1]['site']['rva']='0x1'
    if change=='leave': rows.pop()
    if change=='receiver': rows[4]['object']['candidate_id']=99
    if change=='actual': rows[3]['actual_value']=dict(pointer='0x300',candidate_id=99)
    assert summarize(rows)['issues']


def test_crc_cutoff_does_not_use_later_return():
    result=summarize(fixture(),8)
    assert result['observed_calls']==0 and result['issues']


def test_later_clear_kept_separate_from_immediate_write():
    rows=fixture()
    rows[4]['final_target']=dict(pointer='0x0',candidate_id=None)
    result=summarize(rows)
    assert not result['issues']
    assert result['calls'][0]['ordinary_target_store']['final_changed_after_store']


@pytest.mark.parametrize('value',[None,{},dict(pointer='oops',candidate_id=1),
    dict(pointer='0x0',candidate_id=1),dict(pointer='0x1',candidate_id=None)])
def test_invalid_identity_is_not_normalized_as_equal(value):
    assert not valid_target(value)


def activation_case(actual=5, activation_queued=5):
    obj=dict(pointer='0x100',candidate_id=7,vtable=dict(module='gamemd.exe',rva='0x1000'),
             mission=0,queued_mission=5)
    after_obj=dict(obj,mission=actual,queued_mission=-1)
    rows=[
        dict(seq=10,frame=72,thread=1,event_seq=1,kind='mission-call-before',name='queue',
             object=dict(pointer='0x100',candidate_id=7),argument=dict(mission=5,force=0)),
        dict(seq=11,frame=72,thread=1,event_seq=1,kind='mission-queue-write-before',
             site=dict(module='gamemd.exe',rva='0x82bdb4'),pointer='0x100',candidate_id=7,
             vtable=obj['vtable'],offset=0xb4,old_value=-1,proposed_value=5,source_call_seq=10),
        dict(seq=12,frame=72,thread=1,event_seq=1,kind='mission-queue-write-after',before_seq=11,
             site=dict(module='gamemd.exe',rva='0x82bdba'),pointer='0x100',candidate_id=7,
             vtable=obj['vtable'],offset=0xb4,actual_value=5),
        dict(seq=40,frame=128,thread=1,event_seq=None,kind='mission-activation-before',
             site=dict(module='gamemd.exe',rva='0x1b3570'),object=dict(obj,queued_mission=activation_queued)),
        dict(seq=41,frame=128,thread=1,event_seq=None,kind='mission-activation-after',before_seq=40,
             site=dict(module='gamemd.exe',rva='0x1b3642'),object=after_obj,identity_unchanged=True),
    ]
    frames=defaultdict(lambda:{k:[] for k in KINDS})
    for row in rows:frames[row['frame']][row['kind']].append(row)
    return ({'client_id':'p0','dropped':0,'probe_errors':0},frames,[],[])


def test_delayed_activation_links_confirmed_queue_write_by_identity_and_value():
    result=queued_mission_origins(activation_case())
    assert not result['issues']
    consumer=result['consumers'][0]
    assert consumer['status']=='matches-prior-queued-write'
    assert consumer['queued_write']['source_call']['seq']==10
    assert consumer['elapsed_frames']==56
    assert consumer['mission_after']==5 and consumer['activation_value_matches']
    assert not result['root_cause_confirmed']


def test_delayed_activation_does_not_link_when_consumed_value_differs():
    result=queued_mission_origins(activation_case(activation_queued=6))
    assert result['consumers'][0]['status']=='queued-value-differs-from-prior-write'


def test_crc_cutoff_excludes_later_queue_write_and_activation():
    result=queued_mission_origins(activation_case(),limit=11)
    assert not result['writes'] and not result['consumers']
