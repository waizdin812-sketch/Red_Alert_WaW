import copy
import pytest
from tools.record_re_flight import validate_fixture_options
from tools.validate_re_airfield_fixture import summarize


@pytest.mark.parametrize('options',[(False,2,True,True,True),(True,2,True,True,True),
                                  (True,1,False,True,True),(True,1,True,False,True),
                                  (False,2,True,False,False)])
def test_fixture_rejects_unsafe_scope(options):
    with pytest.raises(ValueError): validate_fixture_options(*options)


def test_fixture_accepts_only_explicit_isolated_scope():
    validate_fixture_options(True,1,True,True,True)
    validate_fixture_options(False,2,False,True,False)


def rows():
    units=[str(i) for i in range(6)]
    result=[dict(seq=1,kind='fixture-intervention',phase='begin',frame=60,target='airport',units=units)]
    result += [dict(seq=i+2,kind='fixture-intervention',phase='unit-command-return',pointer=u,
                    target_after='airport',queue_return=1,mission_after=1) for i,u in enumerate(units)]
    for i,health in enumerate((2500,2468)):
        seq=10+i*3
        result.extend([dict(seq=seq,kind='area-enter',thread=1,inputs={'source_pointer':'0'}),
                       dict(seq=seq+1,kind='damage-enter',thread=1,area_seq=seq,
                            object={'pointer':'airport','type_id_candidate':'GAAIRC','health':health},
                            inputs={'attacker_pointer':'0'}),
                       dict(seq=seq+2,kind='damage-leave',thread=1,damage_seq=seq+1,result=1)])
    return result


def test_fixture_chain_requires_matched_area_attacker_and_damage_return():
    assert summarize(rows())['issues']==[]
    bad=copy.deepcopy(rows());bad[7]['inputs']['source_pointer']='unrelated'
    assert 'Missing or inconsistent area source for airport hit' in summarize(bad)['issues']
    assert 'Missing or inconsistent airport damage return' in summarize(rows()[:-1])['issues']


def test_damage_callbacks_without_health_loss_are_not_success():
    bad=rows();bad[-2]['object']['health']=2500
    assert 'No observed airport health decrease' in summarize(bad)['issues']


def test_missing_command_and_wrong_airport_are_not_success():
    assert 'Not all six fixture attackers accepted the target and mission' in summarize(rows()[:2]+rows()[3:])['issues']
    bad=rows()
    for row in bad:
        if row['kind']=='damage-enter': row['object']['pointer']='other-building'
    assert 'No airport damage attributable to fixture attackers' in summarize(bad)['issues']


def aircraft_rows():
    data=rows()
    data.insert(0,dict(seq=-2,kind='map-load',name='aircraft-placement-result',
        object=dict(pointer='plane',candidate_id=42,vtable={'rva':'aircraft'})))
    data.insert(1,dict(seq=0,kind='fixture-docking-observation',frame=60,stationary_since_frame=-60,
        plane='plane',airport='airport',radio_plane={'links':['airport']},radio_airport={'links':['plane']}))
    parent=data[-2];parent.update(area_seq=13)
    data[-1].update(seq=25,result=4,area_seq=13)
    data.extend([dict(seq=16,kind='damage-branch',name='building-radio-candidate',damage_seq=14,
                     thread=1,link_pointer='plane',link={'candidate_id':42}),
                 dict(seq=17,kind='damage-branch',name='building-base-damage-result',damage_seq=14,thread=1,result=4),
                 dict(seq=18,kind='damage-enter',name='Aircraft.ReceiveDamage',thread=1,area_seq=13,
                      parent_damage_seq=14,caller={'module':'gamemd.exe','rva':'0x425f4'},
                      object={'pointer':'plane','candidate_id':42,'vtable':{'rva':'aircraft'},'health':150}),
                 dict(seq=19,kind='damage-leave',damage_seq=18,thread=1,area_seq=13,result=4)])
    return sorted(data,key=lambda r:r['seq'])


def test_aircraft_requires_association_and_complete_nested_death():
    result=summarize(aircraft_rows(),require_aircraft=True)
    assert result['issues']==[]
    assert len(result['aircraft']['linked_death_chains'])==1
    assert summarize(rows(),require_aircraft=True)['issues']


@pytest.mark.parametrize('fault',['one_way','late_gate','moving','wrong_parent','wrong_thread',
                                  'wrong_area','wrong_identity','missing_return','nonlethal','direct_area'])
def test_aircraft_rejects_incomplete_or_unrelated_causality(fault):
    data=aircraft_rows()
    gate=next(r for r in data if r['kind']=='fixture-docking-observation')
    hit=next(r for r in data if r.get('name')=='Aircraft.ReceiveDamage')
    leave=next(r for r in data if r.get('damage_seq')==18)
    if fault=='one_way': gate['radio_plane']['links']=[]
    elif fault=='late_gate': gate['seq']=100
    elif fault=='moving': gate['stationary_since_frame']=59
    elif fault=='wrong_parent': hit['parent_damage_seq']=11
    elif fault=='wrong_thread': hit['thread']=2
    elif fault=='wrong_area': hit['area_seq']=10
    elif fault=='wrong_identity': hit['object']['candidate_id']=43
    elif fault=='missing_return': data.remove(leave)
    elif fault=='nonlethal': leave['result']=1
    elif fault=='direct_area': hit['caller']['rva']='0x89abc'
    assert summarize(data,require_aircraft=True)['issues']
