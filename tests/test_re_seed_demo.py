import json

import pytest

from tools import re_seed_demo


def make_capture(root,name,seed):
    path=root/name;path.mkdir()
    (path/'manifest.json').write_text(json.dumps({'client_id':name}),encoding='utf-8')
    rows=[
        {'seq':1,'kind':'rng-init-before','frame':0,'seed':seed},
        {'seq':2,'kind':'rng-init-after','frame':0,'before_seq':1,'table':[1,2,3,4]},
        {'seq':3,'kind':'rng-copy-before','frame':0,'table':[1,2,3,4]},
        {'seq':4,'kind':'rng-state','frame':0,'table':[1,2,3,4]},
        {'seq':5,'kind':'crc','frame':0,'crc':seed},
        {'seq':6,'kind':'mismatch','frame':1},
    ]
    (path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
    return path


def analysis(seed_kind='different-seed-inputs-explain-initial-rng-state'):
    return {'verdict':'execution-divergence-localized','root_cause_confirmed':False,
        'coverage_issues':[],'first_observed_crc_difference':{'frame':0},
        'rng_initial_boundary':{'kind':'rng-state-different-at-first-observed-use',
            'frame':0,'differing_slot_count':250,
            'seed_input_boundary':{'kind':seed_kind,'seeds':[585333145,585333146]},
            'initialization_origins':[]}}


def test_seed_demo_packages_two_clients_and_emits_short_event_excerpt(tmp_path,monkeypatch):
    captures=[make_capture(tmp_path,'p0',585333145),make_capture(tmp_path,'p1',585333146)]
    monkeypatch.setattr(re_seed_demo,'analyze',lambda paths:analysis())
    monkeypatch.setattr(re_seed_demo,'build_bundle',lambda paths,output:output.write_bytes(b'zip'))
    def host(sources,output):
        output.mkdir()
        (output/'analysis.json').write_text(json.dumps(analysis()),encoding='utf-8')
        return {'report':str(output/'report.html'),'analysis':str(output/'analysis.json'),'verdict':'execution-divergence-localized'}
    monkeypatch.setattr(re_seed_demo,'analyze_bundles',host)
    summary=re_seed_demo.run(captures,tmp_path/'demo')
    excerpts=json.loads((tmp_path/'demo'/'record-excerpts.json').read_text(encoding='utf-8'))
    assert summary['rng_boundary']['seeds']==[585333145,585333146]
    assert [x.name for x in (tmp_path/'demo').glob('player*.zip')]==['player0.zip','player1.zip']
    assert excerpts[0]['records'][1]['table_entries']==4
    assert 'table' not in excerpts[0]['records'][1]


def test_seed_demo_rejects_records_without_verified_seed_cause(tmp_path,monkeypatch):
    captures=[make_capture(tmp_path,'p0',1),make_capture(tmp_path,'p1',2)]
    monkeypatch.setattr(re_seed_demo,'analyze',lambda paths:analysis('other-boundary'))
    with pytest.raises(ValueError,match='verified differing seed inputs'):
        re_seed_demo.run(captures,tmp_path/'demo')
    assert not (tmp_path/'demo'/'player0.zip').exists()
