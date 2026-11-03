import json
import pytest
from tools.re_association_evidence import predicts_store, summarize
from tools.analyze_re_flight import load_case


def rows(store=True):
    context=dict(frame=8,thread=1,event_seq=None,pointer='0x100',candidate_id=1,
        vtable={'module':'gamemd.exe','rva':'0x123'},invalidation_seq=None)
    before=dict(context,seq=1,kind='association-check-before',site=dict(module='gamemd.exe',rva='0x3078b2'),
        offset=0x11c,old_value=0x200,expired_pointer=0x200 if store else 0x300,
        zero_register=0,alive_raw=0 if store else None,health_raw=None,global_raw=None)
    write=dict(context,seq=2,kind='field-write-before',name='Invalidation.Field11C',
        site=dict(module='gamemd.exe',rva='0x3078d5'),branch_seq=1,offset=0x11c,old_value=0x200,proposed_value=0)
    confirm=dict(context,seq=3,kind='field-write-after',before_seq=2,offset=0x11c,actual_value=0)
    after=dict(context,seq=4 if store else 2,kind='association-check-after',before_seq=1,
        site=dict(module='gamemd.exe',rva='0x3078db'),write_seq=2 if store else None,actual_value=0 if store else 0x200)
    return [before,write,confirm,after] if store else [before,after]


@pytest.mark.parametrize('store',[True,False])
def test_store_and_skip_with_short_circuit_operands(store):
    result=summarize(rows(store))
    assert not result['issues']
    assert result['pairs'][0]['predicted_store']==store
    assert not result['root_cause_confirmed']


@pytest.mark.parametrize('field,value',[('thread',2),('candidate_id',9),('invalidation_seq',88),('actual_value',3)])
def test_exit_corruption(field,value):
    data=rows();data[-1][field]=value
    assert summarize(data)['issues']


def test_missing_store_and_confirmation():
    data=rows()
    assert summarize([data[0],data[-1]])['issues']
    assert summarize([data[0],data[1],data[-1]])['issues']
    assert summarize(data[:1])['issues']


def test_conditional_operands_zero_health_and_global():
    row=rows()[0]
    row.update(alive_raw=1,health_raw=0)
    assert predicts_store(row)
    row.update(health_raw=0xffffffff,global_raw=0)
    assert not predicts_store(row)
    row['global_raw']=1
    assert predicts_store(row)
    row['zero_register']=1
    with pytest.raises(ValueError): predicts_store(row)


def test_loader_retains_and_validates_new_events(tmp_path):
    data=rows()
    (tmp_path/'manifest.json').write_text(json.dumps(dict(rows=4,last_seq=4,status='stopped')))
    (tmp_path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in data))
    case=load_case(tmp_path)
    assert case[1][8]['association-check-before']
    assert not case[3]
    data[-1]['actual_value']=4
    (tmp_path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in data))
    assert 'association exit value differs from branch prediction' in load_case(tmp_path)[3]
