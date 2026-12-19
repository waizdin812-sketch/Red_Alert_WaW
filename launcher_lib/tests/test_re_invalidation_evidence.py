from tools.re_invalidation_evidence import summarize

def pair():
    obj=dict(pointer='0x100',candidate_id=1,vtable={})
    context=dict(frame=737,thread=1,event_seq=None,object=obj)
    target=dict(pointer='0x200',candidate_id=2)
    return [dict(context,kind='invalidation-target-before',seq=1,
        site=dict(module='gamemd.exe',rva='0x307a33'),expired=target,old_target=target,
        argument=dict(pointer='0x0',candidate_id=None)),
        dict(context,kind='invalidation-target-after',seq=2,before_seq=1,
        site=dict(module='gamemd.exe',rva='0x307a39'),final_target=dict(pointer='0x0',candidate_id=None))]

def test_valid_and_later_result_are_retained():
    rows=pair();assert not summarize(rows)['issues']
    rows[1]['final_target']=dict(pointer='0x300',candidate_id=3)
    result=summarize(rows)
    assert not result['issues'] and result['pairs'][0]['final_target']['candidate_id']==3
    assert not result['root_cause_confirmed']

def test_missing_return_and_wrong_thread():
    rows=pair();assert summarize(rows[:1])['issues']
    rows[1]['thread']=2;assert summarize(rows)['issues']
