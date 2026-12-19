"""Synthetic records test rejection rules; they are not gameplay evidence."""
import copy
import hashlib
import json
import struct
from collections import defaultdict

import pytest
from tools.audit_sync_binary import SHA256
from tools.validate_re_production_fixture import LABELS, validate


def fixture():
    identity=lambda n:dict(pointer=hex(n),candidate_id=n,vtable=dict(module='gamemd.exe',rva='0x111'))
    base=dict(pointer='0x1000',factory_id=42,owner=identity(1),object=None,queue=[],queue_count=0,
              balance=0,suspended=0,progress=0,queue_truncated=False)
    rows=[]
    def add(kind,frame,**kwargs):
        row=dict(kind=kind,frame=frame,seq=len(rows)+1,**kwargs);rows.append(row);return row
    for i,(label,kind) in enumerate(zip(LABELS,[9,14,15,14,16,14])):
        frame=10+i*10
        payload=(struct.pack('<IB',12,52)+bytes(99)) if kind==9 else struct.pack('<iiI',6,0,0)+bytes(92)
        add('fixture-intervention',frame-1,phase='production-request-queued',label=label,event_type=kind,
            house=0,event_frame=frame-1,payload_hex=payload.hex(),queue_count_before=0,queue_count_after=1,
            queue_tail_before=i,queue_tail_after=i+1)
        event=add('event-enter',frame,thread=1,event_type=kind,house=0,event_frame=frame,
                  payload_hex=payload.hex(),parent_event_seq=None)
        if i:
            before=copy.deepcopy(base);after=copy.deepcopy(base)
            name={1:'DemandProduction',2:'Suspend',3:'Unsuspend',4:'AbandonProduction',5:'DemandProduction'}[i]
            if i in (1,5):after.update(object=identity(100+i),balance=900,suspended=1)
            elif i==2:
                before.update(object=identity(101),balance=800,suspended=0);after.update(before,suspended=1)
            elif i==3:
                before.update(object=identity(101),balance=800,suspended=1);after.update(before,suspended=0)
            elif i==4:
                before.update(object=identity(101),balance=750);after.update(suspended=1)
            entry=add('production-enter',frame,name=name,thread=1,event_seq=event['seq'],parent_call_seq=None,
                caller=dict(module='gamemd.exe',rva='0x222'),state=before,type=dict(type_id='GAPOWR'))
            add('production-leave',frame,name=name,thread=1,event_seq=event['seq'],call_seq=entry['seq'],
                state=after,return_value=True)
        add('event-leave',frame,thread=1,event_seq=event['seq'])
    ready=copy.deepcopy(base);ready.update(object=identity(105),product_type='GAPOWR',progress=54,balance=0,suspended=1)
    add('fixture-observation',60,name='production-factories',factories=[])
    add('fixture-observation',90,name='production-factories',factories=[ready])
    for frame in range(211):add('crc',frame,crc=123)
    return rows


def store_case(root,rows,index,mutate=None):
    rows=copy.deepcopy(rows);path=root/f'client{index}';path.mkdir()
    if index==1:rows=[r for r in rows if r['kind']!='fixture-intervention']
    meta=dict(client_id=f'client{index}',match_id='synthetic-validation',participants=2,
        profile='359-rng-crc-events-v13-production',exe_sha256=SHA256,module_hashes={'gamemd.exe':SHA256},
        status='stopped',start_frame=0,dropped=0,probe_errors=0,test_intervention='production-queue-fixture',
        capture_scope='local-validation',production_fixture_role='sender' if index==0 else 'observer')
    if mutate:mutate(meta,rows)
    old={r['seq']:i+1 for i,r in enumerate(rows)}
    for i,r in enumerate(rows):
        r['seq']=i+1
        for field in ('event_seq','call_seq','parent_call_seq','parent_event_seq'):
            if r.get(field) in old:r[field]=old[r[field]]
    meta.update(rows=len(rows),last_seq=len(rows))
    for filename,key in [('probe.js','probe_source_sha256'),('probe-config.json','probe_config_sha256')]:
        data=b'synthetic validator test';(path/filename).write_bytes(data);meta[key]=hashlib.sha256(data).hexdigest()
    (path/'manifest.json').write_text(json.dumps(meta),encoding='utf-8')
    (path/'events.jsonl').write_text(''.join(json.dumps(r)+chr(10) for r in rows),encoding='utf-8')
    return path


def check(tmp_path,mutation=None,stop_observation=None):
    rows=fixture();paths=[store_case(tmp_path,rows,0),store_case(tmp_path,rows,1,mutation)]
    report=dict(status='multiplayer-crc-observed',match_id='synthetic-validation',
        cleanup=dict(remaining_owned_pids=[],errors=[]),restored_inputs={'test':True},injector_exceptions={})
    if stop_observation is not None:report['retained_stop_observation']=stop_observation
    return validate(paths,report)


def test_complete_synthetic_fixture_satisfies_validation(tmp_path):
    result=check(tmp_path)
    assert result['experiment_validated'],result['issues']
    assert result['root_cause_confirmed'] is False


@pytest.mark.parametrize('field,value', [('seconds',0),('clients_alive',[True,False]),
                                       ('owners_retained',[True,False])])
def test_validator_rejects_failed_post_freeze_observation(tmp_path,field,value):
    stopped=dict(seconds=2.1,clients_alive=[True,True],owners_retained=[True,True])
    stopped[field]=value
    result=check(tmp_path,stop_observation=stopped)
    assert not result['experiment_validated']
    assert 'retained stop observation failed' in result['issues']


def test_fixture_report_labels_scope_and_escapes_values(tmp_path):
    from tools.report_re_production_fixture import render
    result=check(tmp_path)
    result['clients'][0]['production_calls'][0]['name']='<script>bad()</script>'
    document=render(result)
    assert '不是自然 RE 复现' in document
    assert '玩家 0 完整记录' in document
    assert '&lt;script&gt;bad()&lt;/script&gt;' in document
    assert '<script>bad()</script>' not in document


@pytest.mark.parametrize('mutation,issue',[
    (lambda m,r:m.update(client_id='client0'),'duplicate client'),
    (lambda m,r:m['module_hashes'].update({'gamemd.exe':'different'}),'cannot be paired'),
    (lambda m,r:r.append(dict(r[-1])),'duplicate CRC'),
    (lambda m,r:r.remove(next(x for x in r if x['kind']=='crc' and x['frame']==20)),'continuous'),
    (lambda m,r:next(x for x in r if x['kind']=='production-leave' and x['name']=='Suspend').update(return_value=False),'successful Suspend'),
    (lambda m,r:next(x for x in r if x['kind']=='production-enter' and x['name']=='DemandProduction')['type'].update(type_id='WRONG'),'successful DemandProduction'),
    (lambda m,r:next(x for x in r if x.get('factories'))['factories'][0].update(progress=53),'finished building'),
    (lambda m,r:next(x for x in r if x['kind']=='event-leave').update(thread=2),'command return'),
    (lambda m,r:r.append(dict(kind='fixture-intervention',frame=1,seq=999)),'observer performed'),
    (lambda m,r:next(x for x in r if x['kind']=='production-leave')['state'].update(queue_truncated=True),'snapshot'),
])
def test_validator_rejects_incomplete_or_different_evidence(tmp_path,mutation,issue):
    result=check(tmp_path,mutation)
    assert not result['experiment_validated']
    assert any(issue in message for message in result['issues']),result['issues']
