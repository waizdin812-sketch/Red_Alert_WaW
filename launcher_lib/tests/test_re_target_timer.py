import pytest
from tools.re_target_timer import predicate,validate

@pytest.mark.parametrize('start,duration,clock,expected',[(-1,0,72,0),(-1,1,72,1),
    (60,12,71,1),(60,12,72,0),(60,12,73,0),(60,0,60,0),
    (2147483647,3,-2147483648,1),(-1,-1,0,0)])
def test_timer_semantics(start,duration,clock,expected):
    assert predicate(start,duration,clock)==expected

def test_native_disagreement_and_missing_return():
    a=dict(kind='mission-timer-before',seq=1,frame=72,thread=1,event_seq=10,call_seq=11,
        site=dict(module='gamemd.exe',rva='0x1bf40'),caller=dict(module='gamemd.exe',rva='0x82b328'),
        start=-1,duration=0,clock=72)
    b=dict(kind='mission-timer-after',seq=2,before_seq=1,frame=72,thread=1,event_seq=10,call_seq=11,predicate_low_byte=0)
    assert not validate([a,b])['issues']
    b['predicate_low_byte']=1
    assert validate([a,b])['issues']
    assert validate([a])['issues']
