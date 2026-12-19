from copy import deepcopy
import pytest
from tools.validate_re_mission_transitions import summarize
from tools.validate_re_mission_transitions import target_store_chain


def chain():
    obj=dict(pointer='0x1000',candidate_id=4,vtable={'module':'gamemd.exe','rva':'0x1'},mission=0,queued_mission=-1)
    rows=[dict(kind='event-enter',seq=1,event_type=4,frame=72,thread=1,event_frame=60,house=0)]
    for name in ('convert','queue','target','destination'):
        before=dict(kind='mission-call-before',name=name,seq=len(rows)+1,event_seq=1,frame=72,thread=1,
                    object=deepcopy(obj),method={'module':'gamemd.exe','rva':'0x2'})
        if name=='queue': before['argument']={'mission':1,'force':0}
        after=dict(kind='mission-call-after',name=name,seq=len(rows)+2,event_seq=1,frame=72,thread=1,
                   object=deepcopy(obj),before_seq=before['seq'],identity_unchanged=True)
        if name=='convert': after['converted_mission']=1
        rows.extend([before,after])
    rows.append(dict(kind='event-leave',seq=10,event_seq=1,frame=72,thread=1))
    return rows


def test_complete_call_chain():
    assert not summarize(chain())['issues']


@pytest.mark.parametrize('change', ['missing','identity','thread','return','conversion','orphan'])
def test_broken_call_chain_rejected(change):
    rows=chain()
    if change=='missing': rows.pop(3)
    if change=='identity': rows[2]['object']['candidate_id']=99
    if change=='thread': rows[2]['thread']=2
    if change=='return': rows[2]['before_seq']=999
    if change=='conversion': rows[2]['converted_mission']=7
    if change=='orphan': rows[2]['event_seq']=99
    assert summarize(rows)['issues']


def store_fixture():
    obj=dict(pointer='0x100',candidate_id=1,vtable={'module':'gamemd.exe','rva':'0x123'})
    context=dict(event_seq=1,frame=72,thread=1,object=obj)
    value=dict(pointer='0x200',candidate_id=2)
    before=dict(seq=5,**context)
    after=dict(seq=8,final_target=value,**context)
    a=dict(seq=6,kind='mission-target-write-before',call_seq=5,offset=0x2b4,
        site={'module':'gamemd.exe','rva':'0x82b2f6'},old_value=dict(pointer='0x0',candidate_id=None),
        proposed_value=value,**context)
    b=dict(seq=7,kind='mission-target-write-after',call_seq=5,before_seq=6,offset=0x2b4,
        site={'module':'gamemd.exe','rva':'0x82b2fc'},actual_value=value,**context)
    return deepcopy([a,b]),deepcopy(before),deepcopy(after)


def test_store_confirmation_and_later_clear_are_distinct():
    rows,before,after=store_fixture()
    result,error=target_store_chain(rows,before,after)
    assert not error and not result['final_changed_after_store']
    after['final_target']=dict(pointer='0x0',candidate_id=None)
    result,error=target_store_chain(rows,before,after)
    assert not error and result['final_changed_after_store']


@pytest.mark.parametrize('change',['missing','site','thread','identity','actual','return'])
def test_invalid_target_store_rejected(change):
    rows,before,after=store_fixture()
    if change=='missing': rows.pop()
    if change=='site': rows[0]['site']['rva']='0x1'
    if change=='thread': rows[0]['thread']=3
    if change=='identity': rows[0]['object']['candidate_id']=8
    if change=='actual': rows[1]['actual_value']={'pointer':'0x300','candidate_id':3}
    if change=='return': rows[1]['before_seq']=999
    assert target_store_chain(rows,before,after)[1]
