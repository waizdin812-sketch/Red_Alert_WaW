from copy import deepcopy
import pytest
from tools.re_target_policy_evidence import summarize

def rows(clear=True):
    ctx=dict(call_seq=1,thread=1,frame=72,event_seq=99,object=dict(pointer='0x100',candidate_id=1,vtable={}))
    target=dict(pointer='0x200',candidate_id=2);null=dict(pointer='0x0',candidate_id=None)
    result=[dict(ctx,seq=1,kind='mission-call-before',name='target'),
        dict(ctx,seq=2,kind='mission-policy-before',site=dict(module='gamemd.exe',rva='0x82b33f'),
             method=dict(module='gamemd.exe',rva='0xf9a50'),current_target=target)]
    if clear: result.append(dict(ctx,seq=3,kind='mission-clear-before',policy_seq=2,
        site=dict(module='gamemd.exe',rva='0x82b348'),predicate_low_byte=0,offset=0x2b4,proposed_value=null))
    result.append(dict(ctx,seq=4,kind='mission-policy-after',before_seq=2,clear_seq=3 if clear else None,
        site=dict(module='gamemd.exe',rva='0x82b352'),predicate_low_byte=0 if clear else 1,actual_value=null if clear else target))
    result.append(dict(ctx,seq=5,kind='mission-call-after',before_seq=1))
    return deepcopy(result)

@pytest.mark.parametrize('clear',[True,False])
def test_confirmed_branch(clear):
    result=summarize(rows(clear))
    assert not result['issues'] and result['chains'][0]['cleared']==clear

@pytest.mark.parametrize('change',['missing','predicate','actual','context','site'])
def test_broken_evidence(change):
    r=rows()
    if change=='missing': r.pop(2)
    if change=='predicate': r[3]['predicate_low_byte']=1
    if change=='actual': r[3]['actual_value']=dict(pointer='0x300',candidate_id=3)
    if change=='context': r[2]['thread']=2
    if change=='site': r[2]['site']['rva']='0x1'
    assert summarize(r)['issues']
