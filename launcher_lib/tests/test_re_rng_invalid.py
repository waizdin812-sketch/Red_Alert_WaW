import json
import pytest
from tools.re_rng_model import initialize,verify_initialization
from tools import analyze_re_flight as analyzer
from tests.test_re_rng_evidence import initialized_capture,mutate

@pytest.mark.parametrize('seed',[None,True,-1,2**32,'123',[],{}])
def test_bad_seed_is_reported_without_reconstruction(seed):
    result=verify_initialization(seed,initialize(1))
    assert result['matches'] is False and 'error' in result

@pytest.mark.parametrize('table',[None,{},'bad',[],[0]*249,[True]*250,[2**32]*250])
def test_bad_table_is_reported_without_reconstruction(table):
    state=initialize(1);state['table']=table
    assert verify_initialization(1,state)['matches'] is False

@pytest.mark.parametrize('missing',[False,True])
def test_invalid_initializer_does_not_crash_entire_report(tmp_path,missing):
    from tools.re_rng_model import EXE_SHA256
    paths=[initialized_capture(tmp_path,'a',crc=123),initialized_capture(tmp_path,'b',crc=456)]
    def damage(rows):
        if missing: rows[0].pop('seed')
        else: rows[0]['seed']=None
        rows[1]['table']=None
    mutate(paths[1],damage)
    for path in paths:
        file=path/'manifest.json';meta=json.loads(file.read_text())
        meta['exe_sha256']=EXE_SHA256;file.write_text(json.dumps(meta))
    result=analyzer.analyze(paths)
    assert any('invalid RNG seed' in issue for issue in result['coverage_issues'])
    assert any('invalid RNG initialized state' in issue for issue in result['coverage_issues'])
    assert not result['root_cause_confirmed']
    assert 'seed_input_boundary' not in result['rng_initial_boundary']

def test_seed_write_pair_is_checked(tmp_path):
    path=initialized_capture(tmp_path,'a')
    file=path/'events.jsonl'
    rows=[json.loads(x) for x in file.read_text().splitlines()]
    rows.extend([
        dict(seq=4,kind='seed-write-before',frame=1,thread='a',event_seq=None,
             name='seed',proposed_value=7,old_value=1),
        dict(seq=5,kind='seed-write-after',frame=1,thread='a',event_seq=None,
             name='seed',before_seq=4,actual_value=7),
    ])
    file.write_text(''.join(json.dumps(x)+'\n' for x in rows))
    meta=json.loads((path/'manifest.json').read_text());meta.update(rows=5,last_seq=5)
    (path/'manifest.json').write_text(json.dumps(meta))
    case=analyzer.load_case(path)
    assert not any('seed write' in issue for issue in case[3])
