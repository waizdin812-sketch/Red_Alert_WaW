import json

from tools import analyze_re_flight as analyzer
from tools import re_diagnose
from tools.re_rng_evidence import initial_boundary, valid_snapshot


def capture(root, name, *, hidden_value=4, caller='0x10', crc=123, changed_read=False):
    path=root/name
    path.mkdir()
    table=[1,2,hidden_value]+[0]*247
    rows=[dict(seq=1,kind='rng-state',frame=1,thread=name,event_seq=None,
               epoch=1,reason='first-observed-use',mode='direct',
               caller={'module':'gamemd.exe','rva':caller},pointer=name,
               disabled=0,i=0,j=1,table=table),
          dict(seq=2,kind='rng',frame=1,thread=name,event_seq=None,
               caller={'module':'gamemd.exe','rva':caller},mode='direct',
               state_seq=1,state_epoch=1,disabled=0,i=0,j=1,a=1,b=2,result=3)]
    if changed_read:
        rows.append(dict(seq=3,kind='rng',frame=1,thread=name,event_seq=None,
                         caller={'module':'gamemd.exe','rva':'0x20'},mode='direct',
                         state_seq=1,state_epoch=1,disabled=0,i=1,j=2,a=2,b=99,result=97))
    rows.append(dict(seq=len(rows)+1,kind='crc',frame=1,crc=crc))
    meta=dict(client_id=name,match_id='one-match',profile='359-rng-crc-events-v9',
              exe_sha256='fixture-only',participants=2,start_frame=0,status='stopped',
              rows=len(rows),last_seq=len(rows),dropped=0,probe_errors=0,
              module_hashes={'gamemd.exe':'fixture-only'})
    (path/'manifest.json').write_text(json.dumps(meta),encoding='utf-8')
    (path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
    return path


def mutate(path, edit):
    file=path/'events.jsonl'
    rows=[json.loads(line) for line in file.read_text(encoding='utf-8').splitlines()]
    edit(rows)
    file.write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')


def test_full_snapshot_exposes_difference_outside_first_consumed_slots(tmp_path):
    a=capture(tmp_path,'a')
    b=capture(tmp_path,'b',hidden_value=17,crc=456)
    result=analyzer.analyze([a,b])
    boundary=result['rng_initial_boundary']
    assert boundary['kind']=='rng-state-different-at-first-observed-use'
    assert boundary['differing_slots']==[dict(index=2,values=[4,17])]
    assert result['observations']==[]
    assert result['verdict']=='insufficient-evidence'
    assert not result['root_cause_confirmed']
    assert '第一次观察随机数使用时' in re_diagnose.render_report(result,[])


def test_snapshot_seeds_continuity_for_previously_unread_slot(tmp_path):
    a=capture(tmp_path,'a',changed_read=True)
    b=capture(tmp_path,'b',crc=456)
    result=analyzer.analyze([a,b])
    findings=result['random_state_continuity'][0]['findings']
    change=findings[0]['details'][0]
    assert change['kind']=='slot-changed-outside-observed-transition'
    assert change['index']==2
    assert change['previous']['source']=='observed-state-snapshot'
    assert change['previous']['value']==4 and change['actual']==99
    assert result['verdict']=='insufficient-evidence'
    assert any('unexplained RNG state transitions' in s for s in result['coverage_issues'])


def test_snapshot_pointer_and_thread_are_local_not_cross_client_keys(tmp_path):
    a=capture(tmp_path,'a')
    b=capture(tmp_path,'b',crc=456)
    result=analyzer.analyze([a,b])
    assert result['rng_initial_boundary']['kind']=='rng-state-equal-at-first-observed-use'
    assert result['coverage_issues']==[]
    assert not result['root_cause_confirmed']


def test_different_first_use_context_cannot_establish_equal_initial_state(tmp_path):
    a=capture(tmp_path,'a')
    b=capture(tmp_path,'b',crc=456)
    mutate(b,lambda rows: rows[0].update(mode='ranged-step'))
    result=analyzer.analyze([a,b])
    assert result['rng_initial_boundary']['kind']=='rng-first-use-context-different'


def test_missing_snapshot_link_downgrades_caller_finding(tmp_path):
    a=capture(tmp_path,'a')
    b=capture(tmp_path,'b',caller='0x20',crc=456)
    mutate(b,lambda rows: rows[1].update(state_seq=999))
    result=analyzer.analyze([a,b])
    assert result['verdict']=='insufficient-evidence'
    assert any('missing/invalid RNG snapshot link' in s for s in result['coverage_issues'])


def test_malformed_snapshot_rejected_without_false_state_comparison(tmp_path):
    a=capture(tmp_path,'a')
    b=capture(tmp_path,'b',crc=456)
    mutate(b,lambda rows: rows[0].update(table=[0]))
    result=analyzer.analyze([a,b])
    assert result['rng_initial_boundary']['kind']=='rng-initial-state-unavailable'
    assert result['verdict']=='insufficient-evidence'
    assert any('invalid RNG state snapshot' in s for s in result['coverage_issues'])


def test_later_epoch_cannot_silently_join_histories(tmp_path):
    path=capture(tmp_path,'a')
    def add_epoch(rows):
        snapshot=dict(rows[0],seq=3,epoch=2,reason='scenario-rng-address-changed')
        rows.insert(2,snapshot)
        rows[-1]['seq']=4
    mutate(path,add_epoch)
    _,_,_,issues=analyzer.load_case(path)
    assert 'multiple observed RNG epochs; separate match/load histories required' in issues


def test_snapshot_after_crc_cannot_explain_earlier_difference(tmp_path):
    a=analyzer.load_case(capture(tmp_path,'a'))
    b=analyzer.load_case(capture(tmp_path,'b',crc=456))
    assert initial_boundary([a,b],[1,1]) is None


def test_snapshot_rejects_boolean_or_overflow_table_values(tmp_path):
    case=analyzer.load_case(capture(tmp_path,'a'))
    row=case[1][1]['rng-state'][0]
    assert valid_snapshot(row)
    row['table'][0]=True
    assert not valid_snapshot(row)
    row['table'][0]=0x100000000
    assert not valid_snapshot(row)


def test_snapshot_cannot_be_paired_with_different_first_call(tmp_path):
    a=capture(tmp_path,'a')
    b=capture(tmp_path,'b',crc=456)
    mutate(b,lambda rows: rows[1].update(caller={'module':'gamemd.exe','rva':'0x20'}))
    result=analyzer.analyze([a,b])
    assert result['verdict']=='insufficient-evidence'
    assert any('does not match snapshot context' in s for s in result['coverage_issues'])


def initialized_capture(root,name,seed=1,crc=123):
    path=capture(root,name,crc=crc)
    def prepend(rows):
        state={k:rows[0][k] for k in ('disabled','i','j','table')}
        common=dict(frame=0,thread=name,event_seq=None)
        init=[dict(common,seq=1,kind='rng-init-before',pointer='temporary-'+name,seed=seed,
                   caller={'module':'gamemd.exe','rva':'0x12fe1c'},is_scenario_at_entry=False),
              dict(common,seq=2,kind='rng-init-after',pointer='temporary-'+name,before_seq=1,
                   is_scenario_at_return=False,**state),
              dict(common,seq=3,kind='rng-copy-before',pointer=name,source_pointer='temporary-'+name,
                   site={'module':'gamemd.exe','rva':'0x12fe2c'},name='copy-a',dwords=253,**state),
              dict(common,seq=4,kind='rng-copy-after',pointer=name,before_seq=3,**state)]
        for row in rows:
            row['seq']+=4
            if 'state_seq' in row: row['state_seq']+=4
        rows[:0]=init
    mutate(path,prepend)
    file=path/'manifest.json'
    meta=json.loads(file.read_text())
    meta.update(profile='359-rng-crc-events-v10',rows=7,last_seq=7)
    file.write_text(json.dumps(meta),encoding='utf-8')
    return path


def test_seed_to_temporary_copy_to_first_use_chain(tmp_path):
    a=initialized_capture(tmp_path,'a')
    b=initialized_capture(tmp_path,'b',crc=456)
    result=analyzer.analyze([a,b])
    origins=result['rng_initial_boundary']['initialization_origins']
    assert result['coverage_issues']==[]
    for origin in origins:
        assert origin['copy_confirmed'] and origin['initializer_matches_copy_source']
        assert origin['matches_first_use']
        assert origin['initializer']['seed']==1
        assert not origin['initializer']['is_scenario_at_entry']
        assert origin['initializer']['before_seq']==1
    assert '整块复制到本局随机状态' in re_diagnose.render_report(result,[])
    assert not result['root_cause_confirmed']


def test_temporary_state_mutation_is_not_hidden_by_same_pointer(tmp_path):
    a=initialized_capture(tmp_path,'a')
    b=initialized_capture(tmp_path,'b',crc=456)
    def change(rows): rows[1]['table'][200]=123
    mutate(b,change)
    result=analyzer.analyze([a,b])
    origin=result['rng_initial_boundary']['initialization_origins'][1]
    assert origin['copy_confirmed']
    assert not origin['initializer_matches_copy_source']


def test_confirmed_destination_must_equal_copy_source(tmp_path):
    a=initialized_capture(tmp_path,'a')
    b=initialized_capture(tmp_path,'b',crc=456)
    def change(rows): rows[3]['table'][200]=123
    mutate(b,change)
    result=analyzer.analyze([a,b])
    origin=result['rng_initial_boundary']['initialization_origins'][1]
    assert not origin['copy_confirmed'] and not origin['matches_first_use']
    assert any('RNG copy destination differs' in i for i in result['coverage_issues'])


def test_same_address_reinitialized_temporary_uses_latest_observed_writer(tmp_path):
    path=initialized_capture(tmp_path,'a')
    def reuse(rows):
        new_before=dict(rows[0],seq=3,seed=999)
        new_after=dict(rows[1],seq=4,before_seq=3,table=[99]*250)
        for row in rows[2:]:
            row['seq']+=2
            if 'state_seq' in row: row['state_seq']+=2
        rows[3]['before_seq']=5
        rows[2:2]=[new_before,new_after]
    mutate(path,reuse)
    case=analyzer.load_case(path)
    # The newest initializer at the same address must win even if an older
    # initializer would have matched the later copied table.
    result=initial_boundary([case,case],[100,100])
    assert not result['initialization_origins'][0]['initializer_matches_copy_source']
    assert result['initialization_origins'][0]['initializer']['seed']==999


def test_unconfirmed_initializer_downgrades_analysis(tmp_path):
    path=initialized_capture(tmp_path,'a')
    mutate(path,lambda rows: rows[1].update(before_seq=100))
    issues=analyzer.load_case(path)[3]
    assert 'invalid RNG initialization/copy pair' in issues
    assert 'unconfirmed RNG initialization/copy' in issues


def test_seed_model_explains_only_verified_complete_initialization_chain(tmp_path):
    from tools.re_rng_model import EXE_SHA256,initialize
    paths=[]
    for name,seed,crc in [('a',585333145,123),('b',585333146,456)]:
        path=initialized_capture(tmp_path,name,seed=seed,crc=crc)
        def fill(rows):
            state=initialize(seed)
            for row in rows:
                if row['kind'] in ('rng-init-after','rng-copy-before','rng-copy-after','rng-state'):
                    row.update(state)
        mutate(path,fill)
        meta_path=path/'manifest.json';meta=json.loads(meta_path.read_text())
        meta['exe_sha256']=EXE_SHA256;meta_path.write_text(json.dumps(meta))
        paths.append(path)
    result=initial_boundary([analyzer.load_case(p) for p in paths],[100,100])
    assert result['seed_input_boundary']['seeds']==[585333145,585333146]
    assert not result['seed_input_boundary']['root_cause_confirmed']
    html=re_diagnose.render_report({'rng_initial_boundary':result,'clients':['a','b']},[])
    assert '初始化函数收到的种子已经不同' in html
    # A corrupt initialized value invalidates this explanation, even if later
    # copy and first-use states happen to agree with one another.
    mutate(paths[1],lambda rows: rows[1]['table'].__setitem__(99,123))
    result=initial_boundary([analyzer.load_case(p) for p in paths],[100,100])
    assert 'seed_input_boundary' not in result


def test_seed_model_is_not_applied_to_unverified_executable(tmp_path):
    from tools.re_rng_model import initialize
    path=initialized_capture(tmp_path,'a')
    mutate(path,lambda rows: [r.update(initialize(1)) for r in rows if 'table' in r])
    meta_path=path/'manifest.json';meta=json.loads(meta_path.read_text())
    meta['exe_sha256']='different-image';meta_path.write_text(json.dumps(meta))
    result=initial_boundary([analyzer.load_case(path)],[100])
    assert 'seed_expansion' not in result['initialization_origins'][0]
