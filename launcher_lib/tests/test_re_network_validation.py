import hashlib
import json

from tools.validate_re_network_fixture import validate


def fixture(tmp_path):
    paths=[]
    for client in range(2):
        path=tmp_path/str(client);path.mkdir();paths.append(path)
        rows=[]
        def add(kind,**fields):
            row=dict(seq=len(rows)+1,kind=kind,**fields);rows.append(row);return row['seq']
        add('map-load',name='building-placement-result',success=True,
            object=dict(pointer='airport',type_id_candidate='GAAIRC',candidate_id=100))
        for i in range(6):
            add('map-load',name='unit-placement-result',success=True,
                object=dict(pointer='tank'+str(i),type_id_candidate='HTNK',candidate_id=i+1))
            payload=bytearray(104)
            payload[:4]=(i+1).to_bytes(4,'little');payload[4]=1;payload[5]=1
            payload[7:11]=(100).to_bytes(4,'little');payload[11]=1
            if client==0:
                add('fixture-intervention',phase='network-command-return',accepted=True,
                    queue_count_before=i,queue_count_after=i+1,queued_event_hex=(bytes(7)+payload).hex())
            seq=add('event-enter',event_type=4,frame=1,event_frame=1,house=0,payload_hex=payload.hex())
            add('event-leave',event_seq=seq)
        area=add('area-enter',frame=2,thread=1,inputs={'source_pointer':'tank0'})
        hit=add('damage-enter',frame=2,thread=1,area_seq=area,
            object=dict(pointer='airport',candidate_id=100,health=10),
            inputs=dict(attacker_pointer='tank0',damage=20,distance=0))
        add('damage-leave',damage_seq=hit,result=4,thread=1)
        add('area-leave',area_seq=area)
        for frame in range(4): add('crc',frame=frame,crc=frame+100)
        meta=dict(status='stopped',dropped=0,probe_errors=0,participants=2,match_id='test',
            client_id=str(client),test_intervention='native-network-fixture',rows=len(rows),last_seq=len(rows),
            network_fixture_role='sender' if client==0 else 'observer')
        for filename,key in [('probe.js','probe_source_sha256'),('probe-config.json','probe_config_sha256')]:
            (path/filename).write_bytes(b'test')
            meta[key]=hashlib.sha256(b'test').hexdigest()
        (path/'manifest.json').write_text(json.dumps(meta))
        (path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    report=dict(clients=[dict(capture_directory=str(p)) for p in paths],status='multiplayer-crc-observed',
                injector_exceptions={'client0':[],'client1':[]},
                cleanup=dict(remaining_owned_pids=[],errors=[]),restored_inputs={'map':True})
    return paths,report


def test_complete_fixture_requires_runtime_report(tmp_path):
    paths,report=fixture(tmp_path)
    result=validate(paths)
    assert result['trace_validated'],result['issues']
    assert not result['validated']
    assert validate(paths,report)['experiment_validated']


def test_interior_crc_gap_rejected_even_with_resealed_sequences(tmp_path):
    paths,report=fixture(tmp_path)
    for path in paths:
        rows=[json.loads(s) for s in (path/'events.jsonl').read_text().splitlines()]
        rows=[r for r in rows if not (r['kind']=='crc' and r['frame']==1)]
        for seq,row in enumerate(rows,1): row['seq']=seq
        (path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
        meta=json.loads((path/'manifest.json').read_text());meta.update(rows=len(rows),last_seq=len(rows))
        (path/'manifest.json').write_text(json.dumps(meta))
    result=validate(paths,report)
    assert 'Interior CRC coverage gaps' in result['issues']
    assert not result['experiment_validated']


def test_missing_nonselected_record_rejected(tmp_path):
    paths,report=fixture(tmp_path)
    path=paths[0]/'events.jsonl'
    rows=path.read_text().splitlines()
    # Remove a row without repairing sequence/count; no silent filtered-row pass.
    path.write_text('\n'.join(rows[1:])+'\n')
    result=validate(paths,report)
    assert 'client0: record sequence/count mismatch' in result['issues']


def test_runtime_exception_and_missing_cleanup_block_success(tmp_path):
    paths,report=fixture(tmp_path)
    report['injector_exceptions']['client0']=['native exception']
    report['cleanup']={}
    result=validate(paths,report)
    assert result['trace_validated']
    assert not result['validated']
    assert 'Native runtime exceptions observed' in result['runtime_issues']
    assert 'Missing process cleanup evidence' in result['runtime_issues']


def test_aircraft_fixture_requires_one_placement_per_client(tmp_path):
    paths,report=fixture(tmp_path)
    report['aircraft_fixture']=True
    for path in paths:
        rows=[json.loads(s) for s in (path/'events.jsonl').read_text().splitlines()]
        rows.append(dict(seq=len(rows)+1,kind='map-load',name='aircraft-placement-result',success=True,
                         object=dict(pointer='plane',type_id_candidate='ORCA',candidate_id=8)))
        for seq,row in enumerate(rows,1): row['seq']=seq
        (path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
        meta=json.loads((path/'manifest.json').read_text());meta.update(rows=len(rows),last_seq=len(rows))
        (path/'manifest.json').write_text(json.dumps(meta))
    result=validate(paths,report)
    assert result['experiment_validated'],result['issues']
    assert all('aircraft_presence' in c for c in result['clients'])
    assert not validate(paths,report,True)['experiment_validated']
    for index,path in enumerate(paths):
        rows=[json.loads(s) for s in (path/'events.jsonl').read_text().splitlines()]
        rows.append(dict(seq=len(rows)+1,kind='fixture-aircraft-observation',frame=1,
            role='sender' if index==0 else 'observer',aircraft='plane',airport='airport',
            aircraft_radio={'links':['0x0']},airport_radio={'links':['0x0']},
            aircraft_coordinates=[1,2,3],aircraft_mission=0))
        (path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
        meta=json.loads((path/'manifest.json').read_text());meta.update(rows=len(rows),last_seq=len(rows))
        (path/'manifest.json').write_text(json.dumps(meta))
    result=validate(paths,report,True)
    assert result['experiment_validated'],result['issues']
    assert all(a['reciprocal_link'] is False for a in result['aircraft_association'])
    path=paths[1]/'events.jsonl'
    rows=[json.loads(s) for s in path.read_text().splitlines()]
    rows[-1]['aircraft']='wrong'
    path.write_text(''.join(json.dumps(r)+'\n' for r in rows))
    result=validate(paths,report,True)
    assert not result['experiment_validated']
    assert result['aircraft_association'][1]['status']=='invalid-identity'
