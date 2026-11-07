from tools.re_invalidation_context import summarize

def rows():
    common=dict(frame=736,thread=1,event_seq=None)
    expired=dict(pointer='0x100',candidate_id=7)
    return [dict(common,kind='invalidation-notify-before',seq=1,parent_invalidation_seq=None,
        site=dict(module='gamemd.exe',rva='0x3258d0'),expired=expired,removed_low_byte=1),
        dict(common,kind='invalidation-target-before',seq=2,invalidation_seq=1),
        dict(common,kind='rng',seq=3,invalidation_seq=1),
        dict(common,kind='invalidation-notify-after',seq=4,before_seq=1,invalidation_seq=1,expired=expired)]

def test_explicit_child_context():
    result=summarize(rows())
    assert not result['issues']
    assert result['chains'][0]['target_call_sequences']==[2]
    assert result['chains'][0]['rng_sequences']==[3]

def test_temporal_proximity_is_not_parent_link():
    data=rows();data[1].pop('invalidation_seq')
    assert summarize(data)['issues']

def test_inactive_parent_and_missing_return():
    data=rows();data[2]['invalidation_seq']=9
    assert summarize(data)['issues']
    assert summarize(rows()[:-1])['issues']


def test_association_parent_must_be_active():
    data=rows();data[1]['kind']='association-check-before'
    result=summarize(data)
    assert not result['issues']
    assert result['chains'][0]['association_sequences']==[2]
    data[1]['invalidation_seq']=99
    assert summarize(data)['issues']
