"""Prove real request delivery and production observations, not an RE cause."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
from .audit_sync_binary import SHA256
from .re_event_payload import decode_event
from .re_difference_inventory import semantic
from .re_production_evidence import _client_calls, _snapshot_issues, compare_production
from .re_production_write_evidence import KINDS as WRITE_KINDS, compare_writes
from .re_input_queue_transfer import KINDS as TRANSFER_KINDS, summarize as transfer_summary

LABELS=['deploy-mcv','produce','suspend','resume','abandon','produce-again']


def labels(cycles):
    if type(cycles) is not int or not 0<=cycles<=32:raise ValueError('Invalid stress cycles')
    return LABELS[:-1]+[label for i in range(cycles) for label in
        (f'stress-produce-{i}',f'stress-abandon-{i}')]+LABELS[-1:]


def stress_cadence(requests,cycles):
    expected=labels(cycles)
    if [r.get('label') for r in requests]!=expected:
        return dict(verified=False,reason='request-label-order')
    burst=[r for r in requests if r['label'].startswith('stress-')]+requests[-1:]
    gaps=[b['frame']-a['frame'] for a,b in zip(burst,burst[1:])]
    return dict(verified=all(g==2 for g in gaps),cycles=cycles,
                request_count=len(requests),burst_frame_gaps=gaps,
                scope='Simulation-frame request cadence; not wall-clock UI input rate')


def command(row, meta):
    if row['event_type']==9:
        raw=bytes.fromhex(row['payload_hex'])
        if len(raw)!=104:raise ValueError('Invalid deploy payload')
        # Constructor 4C65E0 / target consumer 4C76BC; unused tail excluded.
        fields=dict(target_id=int.from_bytes(raw[:4],'little'),target_kind=raw[4])
    else:
        decoded=decode_event(row,meta)
        if decoded['status']!='decoded':raise ValueError('Unsupported production command')
        fields=decoded['fields']
    return dict(event_type=row['event_type'],house=row['house'],fields=fields)


def validate(paths, run_report):
    issues=[];clients=[];commands=[];crc_maps=[];expected=None;metas=[];cases=[]
    if len(paths)!=2:
        raise ValueError('Two isolated production streams required')
    for index,path in enumerate(map(Path,paths)):
        meta=json.loads((path/'manifest.json').read_text(encoding='utf-8'));metas.append(meta)
        rows=[];count=last=0;sequence_ok=True;crcs={}
        with (path/'events.jsonl').open(encoding='utf-8') as stream:
            for line in stream:
                row=json.loads(line);count+=1
                if row['seq']!=last+1:sequence_ok=False
                last=row['seq']
                if row['kind']=='crc':crcs.setdefault(row['frame'],[]).append(row['crc'])
                if row['kind'] in ('event-enter','event-leave','production-enter','production-leave',
                                   'fixture-intervention','fixture-observation','fixture-error','probe-error','mismatch')+WRITE_KINDS+TRANSFER_KINDS:
                    rows.append(row)
        crc_maps.append(crcs)
        if not crcs or min(crcs)!=0 or len(crcs)!=max(crcs)+1:
            issues.append(f'client{index}: CRC coverage is not continuous from frame zero')
        if any(len(v)!=1 for v in crcs.values()):issues.append(f'client{index}: duplicate CRC frame')
        if not sequence_ok or count!=meta.get('rows') or last!=meta.get('last_seq'):
            issues.append(f'client{index}: sequence/count mismatch')
        if meta.get('status')!='stopped' or meta.get('dropped')!=0 or meta.get('probe_errors')!=0 or meta.get('start_frame')!=0:
            issues.append(f'client{index}: incomplete/error/late capture')
        if (meta.get('exe_sha256')!=SHA256 or meta.get('participants')!=2 or
            meta.get('test_intervention')!='production-queue-fixture' or meta.get('capture_scope')!='local-validation' or
            meta.get('production_fixture_role')!=('sender' if index==0 else 'observer')):
            issues.append(f'client{index}: wrong experiment identity')
        for filename,key in [('probe.js','probe_source_sha256'),('probe-config.json','probe_config_sha256')]:
            if hashlib.sha256((path/filename).read_bytes()).hexdigest()!=meta.get(key):
                issues.append(f'client{index}: archived probe mismatch')
        errors=[r for r in rows if r['kind'] in ('fixture-error','probe-error','mismatch')]
        if errors:issues.append(f'client{index}: runtime/fixture error')
        requests=[r for r in rows if r.get('phase')=='production-request-queued']
        if index==0:
            expected=[command(r,meta) for r in requests]
            cadence=stress_cadence(requests,meta.get('production_stress_cycles',0))
            if not cadence['verified']:issues.append('sender stress request cadence differs')
            if [r['label'] for r in requests]!=labels(meta.get('production_stress_cycles',0)):
                issues.append('sender did not queue every requested production step')
            if any(not 0<=r.get('queue_count_before',-1)<128 or
                   r['queue_count_after']!=r['queue_count_before']+1 or
                   not 0<=r.get('queue_tail_before',-1)<128 or
                   r.get('queue_tail_after')!=(r['queue_tail_before']+1)%128 for r in requests):
                issues.append('sender queue count did not advance as expected')
        elif any(r['kind']=='fixture-intervention' for r in rows):issues.append('observer performed intervention')
        events=[r for r in rows if r['kind']=='event-enter' and r.get('event_type') in (9,14,15,16)]
        leaves={r['event_seq'] for r in rows if r['kind']=='event-leave'}
        delivered=[command(r,meta) for r in events]
        if delivered!=expected or any(r['seq'] not in leaves for r in events):
            issues.append(f'client{index}: request execution missing/different')
        commands.append([dict(command(r,meta),frame=r['frame'],event_frame=r['event_frame']) for r in events])
        frames=defaultdict(lambda:defaultdict(list))
        for row in rows:frames[row['frame']][row['kind']].append(row)
        cases.append((meta,frames))
        if meta.get('hook_installation',{}).get('input_queue_transfers'):
            queue_evidence=transfer_summary([cases[-1]],[float('inf')])[0]
            if queue_evidence['issues'] or not queue_evidence['observations']:
                issues.append(f'client{index}: configured queue transfers missing/incomplete')
            if any(r['classification']!='transferred-to-local-dispatch-queue' for r in queue_evidence['observations']):
                issues.append(f'client{index}: fixture queue transfer did not complete')
        else:
            queue_evidence=None
        entries={r['seq']:r for r in rows if r['kind']=='production-enter'}
        linked=[]
        for row in rows:
            if row['kind']!='production-leave':continue
            entry=entries.get(row.get('call_seq'))
            if not entry or any(entry.get(k)!=row.get(k) for k in ('name','thread','event_seq')):
                issues.append(f'client{index}: invalid production call link');continue
            if entry.get('event_seq') in {r['seq'] for r in events}:
                linked.append(dict(name=entry['name'],event_seq=entry['event_seq'],entry_seq=entry['seq'],
                                   leave_seq=row['seq'],frame=entry['frame'],before=entry['state'],
                                   after=row['state'],return_value=row.get('return_value'),
                                   caller=entry.get('caller'),parent_call_seq=entry.get('parent_call_seq')))
        names=Counter(r['name'] for r in linked)
        for name in ('DemandProduction','Suspend','Unsuspend','AbandonProduction'):
            if not names[name]:issues.append(f'client{index}: missing executed production call '+name)
        clients.append(dict(client=meta.get('client_id'),requests=requests,events=commands[-1],
                            input_queue_transfer_evidence=queue_evidence,
                            executed_event_sequences=[r['seq'] for r in events],
                            production_calls=linked,errors=errors,event_counts=dict(Counter(r['kind'] for r in rows))))
        issues.extend(f'client{index}: '+e for e in validate_transitions(cases[-1],events,clients[-1]))
    if len({m.get('match_id') for m in metas})!=1 or not metas[0].get('match_id'):
        issues.append('different/missing match identity')
    if len({m.get('production_stress_cycles',0) for m in metas})!=1:
        issues.append('different stress schedule identity')
    if any(not m.get('client_id') for m in metas) or len({m.get('client_id') for m in metas})!=2:
        issues.append('missing/duplicate client identity')
    if run_report.get('match_id')!=metas[0].get('match_id'):issues.append('run report match identity differs')
    comparison=compare_production(cases)
    if comparison['issues'] or comparison['total']:
        issues.append('cross-client production calls differ or cannot be paired completely')
    write_comparison=compare_writes(cases)
    if write_comparison['issues'] or write_comparison['total']:
        issues.append('production store/lifecycle evidence differs or is incomplete')
    if any(m.get('production_write_coverage') for m in metas):
        for client in write_comparison['clients']:
            names={w['anchor']['name'] for w in client['writes']}
            required={'advance-progress','pay-production-cost','production-ready','create-product-link',
                      'set-production-cost','suspend-production','resume-production','cancel-clear-cost','cancel-clear-product'}
            if not required<=names:issues.append(client['client']+': missing selected production store observations')
            cycles=metas[0].get('production_stress_cycles',0)
            if len(client['lifetimes'])!=2+cycles or sum(l['destroy_leave_seq'] is not None for l in client['lifetimes'])!=1+cycles:
                issues.append(client['client']+': factory birth/destruction count differs from schedule')
    samples=[{r['frame']:semantic(r['factories']) for r in c['factory_samples']} for c in clients]
    shared_samples=set(samples[0])&set(samples[1])
    if not shared_samples or any(samples[0][f]!=samples[1][f] for f in shared_samples):
        issues.append('cross-client factory snapshots differ or are missing')
    if commands[0]!=commands[1]:issues.append('different cross-client command execution timing/semantics')
    common=sorted(set(crc_maps[0])&set(crc_maps[1]))
    differences=[f for f in common if crc_maps[0][f]!=crc_maps[1][f]]
    if not common or differences:issues.append('no shared CRC or unexpected CRC divergence')
    if common and commands[0] and common[-1]<commands[0][-1]['frame']+120:
        issues.append('insufficient CRC coverage after final command')
    ready=[c['ready_for_placement'] for c in clients]
    if common and all(ready) and common[-1]<max(r['frame'] for r in ready)+120:
        issues.append('insufficient CRC coverage after production-ready observation')
    if run_report.get('status')!='multiplayer-crc-observed' or any(run_report.get('injector_exceptions',{}).values()):
        issues.append('runtime status/exception failed')
    stopped=run_report.get('retained_stop_observation')
    if stopped is not None and (stopped.get('seconds',0)<2 or
            stopped.get('clients_alive')!=[True,True] or
            stopped.get('owners_retained')!=[True,True]):
        issues.append('retained stop observation failed')
    cleanup=run_report.get('cleanup',{})
    if not cleanup or cleanup.get('remaining_owned_pids') or cleanup.get('errors') or not run_report.get('restored_inputs') or not all(run_report['restored_inputs'].values()):
        issues.append('cleanup or input restoration failed')
    return dict(experiment_validated=not issues,root_cause_confirmed=False,issues=list(dict.fromkeys(issues)),clients=clients,
                stress_cadence=cadence,
                production_comparison=comparison,
                production_write_comparison=write_comparison,
                common_crc_frames=len(common),crc_frame_range=[common[0],common[-1]] if common else None,
                differing_crc_frames=differences[:20],
                scope='Two local processes; native test requests; building ready for placement, not placed or delivered. Selected confirmed stores and observed factory births only; product lifetime and other writers remain unobserved. Not a natural RE reproduction or root-cause proof.')


def validate_transitions(case, events, client):
    meta,frames=case
    rows=sorted((r for frame in frames.values() for group in frame.values() for r in group),key=lambda r:r['seq'])
    issues=[];returns=defaultdict(list)
    for row in rows:
        if row['kind']=='event-leave':returns[row['event_seq']].append(row)
    for event in events:
        leaves=returns[event['seq']]
        if (len(leaves)!=1 or leaves[0]['seq']<=event['seq'] or
                leaves[0].get('thread')!=event.get('thread') or leaves[0]['frame']!=event['frame'] or
                event['event_frame']!=event['frame']):issues.append('invalid command return/timing')
    calls,errors=_client_calls(case,float('inf'));issues.extend(errors)
    linked=defaultdict(list)
    for call in calls:
        entry,leave=call['entry'],call['leave'];event_seq=entry.get('event_seq')
        if event_seq is None:continue
        event=next((r for r in events if r['seq']==event_seq),None);end=returns[event_seq]
        if (event is None or len(end)!=1 or
            not event['seq']<entry['seq']<leave['seq']<end[0]['seq'] or
            event['thread']!=entry['thread'] or event['frame']!=entry['frame']):
            issues.append('production call outside command execution')
        linked[event_seq].append(call)
    by_label={label:linked[event['seq']] for label,event in zip(labels(meta.get('production_stress_cycles',0)),events)}
    success={}
    def require(label,name,predicate):
        found=[c for c in by_label.get(label,[]) if c['entry']['name']==name and
               c['leave'].get('return_value') is True and predicate(c['entry'],c['leave'])]
        if len(found)!=1:issues.append(f'{label}: expected one successful {name} state transition')
        else:success[label]=found[0]
    for label in ('produce','produce-again'):
        require(label,'DemandProduction',lambda a,b:a.get('type',{}).get('type_id')=='GAPOWR' and
                a['state'].get('object') is None and b['state'].get('object') is not None and
                b['state'].get('balance',0)>0 and b['state'].get('owner') is not None)
    require('suspend','Suspend',lambda a,b:a['state'].get('suspended')==0 and b['state'].get('suspended')==1)
    require('resume','Unsuspend',lambda a,b:a['state'].get('suspended')==1 and b['state'].get('suspended')==0)
    require('abandon','AbandonProduction',lambda a,b:a['state'].get('object') is not None and
            b['state'].get('object') is None and b['state'].get('balance')==0)
    for i in range(meta.get('production_stress_cycles',0)):
        require(f'stress-produce-{i}','DemandProduction',lambda a,b:a['state'].get('object') is None and
                b['state'].get('object') is not None)
        require(f'stress-abandon-{i}','AbandonProduction',lambda a,b:a['state'].get('object') is not None and
                b['state'].get('object') is None and b['state'].get('balance')==0)
    samples=[r for r in rows if r.get('name')=='production-factories']
    if len({r['frame'] for r in samples})!=len(samples):issues.append('duplicate factory sample frame')
    sample_frames=sorted({r['frame'] for r in samples})
    if not sample_frames or sample_frames[0]!=60 or any(b-a!=30 for a,b in zip(sample_frames,sample_frames[1:])):
        issues.append('factory samples are not continuous at the fixture cadence')
    for sample in samples:
        for state in sample.get('factories',[]):issues.extend(_snapshot_issues(state))
    ready=[];final_call=success.get('produce-again')
    if final_call:
        state=final_call['leave']['state']
        ready=[dict(frame=r['frame'],state=s,seq=r['seq']) for r in samples for s in r.get('factories',[])
            if r['seq']>final_call['leave']['seq'] and s.get('factory_id')==state['factory_id'] and
            semantic(s.get('object'))==semantic(state['object']) and s.get('product_type')=='GAPOWR' and
            s.get('progress')==54 and s.get('balance')==0 and s.get('suspended')==1]
    if not ready:issues.append('no recorded finished building waiting for placement')
    client.update(factory_samples=samples,ready_for_placement=ready[0] if ready else None)
    return issues
