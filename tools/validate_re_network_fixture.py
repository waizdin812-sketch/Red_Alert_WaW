"""Validate native outgoing attack delivery and matched local damage, not RE causality."""
import argparse
import hashlib
import json
from pathlib import Path


def target(raw,offset):
    kind=raw[offset+4]
    return (int.from_bytes(raw[offset:offset+4],'little'),kind) if kind else (0,0)


def mission(raw):
    # Event+7 payload layout from audited 0x4C6860 and handler field reads.
    if len(raw)!=104: raise ValueError('Expected full event payload')
    return dict(source=target(raw,0),mission=raw[5],target=target(raw,7),
                destination=target(raw,12),follow=target(raw,17),planning=raw[22]==1)


def read_capture(path):
    meta=json.loads((path/'manifest.json').read_text(encoding='utf-8'))
    kinds={'fixture-intervention','event-enter','event-leave','map-load','damage-enter','damage-leave',
           'area-enter','area-leave','crc','mismatch','probe-error','fixture-aircraft-observation'}
    rows=[];count=0;last=0;sequence_ok=True;crc_seen=set();duplicate_crc=False
    with (path/'events.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            row=json.loads(line)
            count+=1
            if row.get('seq')!=last+1: sequence_ok=False
            last=row.get('seq',last)
            if row['kind']=='crc':
                if row['frame'] in crc_seen: duplicate_crc=True
                crc_seen.add(row['frame'])
            if row['kind'] in kinds: rows.append(row)
    meta['_record_integrity']=dict(rows=count,last_seq=last,sequence_ok=sequence_ok,duplicate_crc=duplicate_crc)
    return meta,rows


def validate(paths, run_report=None, require_aircraft_observation=False):
    if len(paths)!=2: raise ValueError('Exactly two fixture captures required')
    cases=[read_capture(Path(p)) for p in paths]
    issues=[];clients=[];sequences=[];damage=[];crcs=[];expected=[]
    aircraft_presence=[]
    aircraft_observations=[]
    if cases[0][0].get('match_id')!=cases[1][0].get('match_id') or not cases[0][0].get('match_id'):
        issues.append('Missing or mismatched match identity')
    if not all(m.get('client_id') for m,_ in cases) or cases[0][0].get('client_id')==cases[1][0].get('client_id'):
        issues.append('Missing or duplicate client identity')
    for index,(meta,rows) in enumerate(cases):
        integrity=meta['_record_integrity']
        if not integrity['sequence_ok'] or integrity['rows']!=meta.get('rows') or integrity['last_seq']!=meta.get('last_seq'):
            issues.append(f'client{index}: record sequence/count mismatch')
        if integrity['duplicate_crc']: issues.append(f'client{index}: duplicate CRC frame')
        if meta.get('dropped') or meta.get('probe_errors') or meta.get('status')!='stopped':
            issues.append(f'client{index}: capture incomplete or erroneous')
        if meta.get('participants')!=2 or meta.get('test_intervention')!='native-network-fixture':
            issues.append(f'client{index}: missing explicit fixture identity')
        if meta.get('network_fixture_role')!=('sender' if index==0 else 'observer'):
            issues.append(f'client{index}: incorrect sender/observer role')
        for filename,key in [('probe.js','probe_source_sha256'),('probe-config.json','probe_config_sha256')]:
            path=Path(paths[index])/filename
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=meta.get(key):
                issues.append(f'client{index}: archived probe mismatch')
        if any(r['kind'] in ('mismatch','probe-error') for r in rows):
            issues.append(f'client{index}: runtime mismatch or probe error')
        commands=[r for r in rows if r.get('phase')=='network-command-return']
        if index==0:
            if len(commands)!=6 or any(not r.get('accepted') or r.get('queue_count_after')!=r.get('queue_count_before',0)+1 for r in commands):
                issues.append('Sender did not queue exactly six accepted native attacks')
            expected=[mission(bytes.fromhex(r['queued_event_hex'])[7:]) for r in commands]
        elif commands or any(r.get('phase')=='network-begin' for r in rows):
            issues.append('Observer sent commands')
        executed=[r for r in rows if r['kind']=='event-enter' and r.get('event_type')==4]
        leaves={r.get('event_seq'):r for r in rows if r['kind']=='event-leave'}
        semantic=[dict(frame=r['frame'],event_frame=r['event_frame'],house=r['house'],
                       fields=mission(bytes.fromhex(r['payload_hex']))) for r in executed]
        sequences.append(semantic)
        if len(executed)!=6 or any(r['seq'] not in leaves for r in executed):
            issues.append(f'client{index}: expected six completed mission dispatches')
        airport=[r for r in rows if r.get('name')=='building-placement-result' and r.get('success')
                 and r.get('object',{}).get('type_id_candidate')=='GAAIRC']
        if len(airport)!=1:
            issues.append(f'client{index}: airport placement missing or ambiguous')
        aircraft_presence.append([r for r in rows if r.get('name')=='aircraft-placement-result' and r.get('success')])
        aircraft_observations.append([r for r in rows if r.get('kind')=='fixture-aircraft-observation'])
        pointer=airport[0]['object']['pointer'] if len(airport)==1 else None
        units={r['object']['pointer']:r['object']['candidate_id'] for r in rows
               if r.get('name')=='unit-placement-result' and r.get('success')
               and r.get('object',{}).get('type_id_candidate')=='HTNK'}
        hits=[r for r in rows if r['kind']=='damage-enter' and r.get('object',{}).get('pointer')==pointer]
        returns={r['damage_seq']:r for r in rows if r['kind']=='damage-leave'}
        areas={r['seq']:r for r in rows if r['kind']=='area-enter'}
        signature=[]
        for h in hits:
            attacker=h.get('inputs',{}).get('attacker_pointer');leave=returns.get(h['seq']);area=areas.get(h.get('area_seq'))
            if attacker not in units or not leave or not area or area['inputs']['source_pointer']!=attacker:
                issues.append(f'client{index}: airport hit lacks attacker/area/return chain');continue
            if not (area['seq']<h['seq']<leave['seq'] and area['thread']==h['thread']==leave['thread']):
                issues.append(f'client{index}: airport damage context mismatch')
            signature.append(dict(frame=h['frame'],object_id=h['object']['candidate_id'],attacker_id=units[attacker],
                health=h['object']['health'],damage=h['inputs']['damage'],distance=h['inputs']['distance'],
                caller=h.get('caller'),result=leave['result']))
        if not signature or signature[-1]['result']!=4:
            issues.append(f'client{index}: no completed lethal airport attack')
        damage.append(signature)
        crc={r['frame']:r['crc'] for r in rows if r['kind']=='crc'};crcs.append(crc)
        clients.append(dict(client=index,rows=meta.get('rows'),status=meta.get('status'),
            command_count=len(commands),dispatches=semantic,airport=airport,damage=signature))
    if sequences[0]!=sequences[1]: issues.append('Mission dispatch semantics/timing differ across clients')
    if [s['fields'] for s in sequences[0]]!=expected: issues.append('Executed missions differ from queued commands')
    if damage[0]!=damage[1]: issues.append('Airport damage sequences differ across clients')
    common=sorted(set(crcs[0])&set(crcs[1]))
    unequal=[f for f in common if crcs[0][f]!=crcs[1][f]]
    if unequal: issues.append('Common-frame CRC mismatch')
    last_hit=max((r['frame'] for seq in damage for r in seq),default=None)
    if not common or common[0]!=0 or last_hit is None or common[-1]<=last_hit:
        issues.append('CRC coverage does not span initialization through airport destruction')
    if common and len(common)!=common[-1]-common[0]+1:
        issues.append('Interior CRC coverage gaps')
    trace_validated=not issues
    runtime_issues=[]
    if run_report is not None:
        reported=[Path(c['capture_directory']).resolve() for c in run_report.get('clients',[])]
        if reported!=[Path(p).resolve() for p in paths]: runtime_issues.append('Run report capture identities do not match')
        if run_report.get('status')!='multiplayer-crc-observed': runtime_issues.append('Run did not finish with healthy multiplayer status')
        if any(run_report.get('injector_exceptions',{}).values()): runtime_issues.append('Native runtime exceptions observed')
        cleanup=run_report.get('cleanup',{})
        if not {'remaining_owned_pids','errors'}.issubset(cleanup): runtime_issues.append('Missing process cleanup evidence')
        if cleanup.get('remaining_owned_pids') or cleanup.get('errors'): runtime_issues.append('Owned process cleanup incomplete')
        restored=run_report.get('restored_inputs',{})
        if not restored or not all(restored.values()): runtime_issues.append('Input restoration not verified')
    if run_report is not None and run_report.get('aircraft_fixture'):
        if any(len(items)!=1 for items in aircraft_presence):
            issues.append('Aircraft fixture requested but exactly one aircraft was not placed on each client')
        else:
            for index, items in enumerate(aircraft_presence):
                clients[index]['aircraft_presence'] = items
            for index, items in enumerate(aircraft_observations):
                clients[index]['aircraft_observations'] = items
        trace_validated = not issues
    association=[]
    for index, observations in enumerate(aircraft_observations):
        item=dict(client=index,status='unobserved',reciprocal_link=None)
        if len(observations)==1 and len(aircraft_presence[index])==1 and len(clients[index]['airport'])==1:
            row=observations[0]
            plane=aircraft_presence[index][0]['object']['pointer']
            airport=clients[index]['airport'][0]['object']['pointer']
            if (row.get('aircraft')!=plane or row.get('airport')!=airport or
                row.get('role')!=('sender' if index==0 else 'observer')):
                item['status']='invalid-identity'
            elif not isinstance(row.get('aircraft_radio',{}).get('links'),list) or not isinstance(row.get('airport_radio',{}).get('links'),list):
                item['status']='missing-radio-evidence'
            else:
                linked=airport in row['aircraft_radio']['links'] and plane in row['airport_radio']['links']
                item.update(status='reciprocal-link-observed' if linked else 'no-reciprocal-link-at-snapshot',
                    reciprocal_link=linked,frame=row['frame'],source_seq=row['seq'],
                    coordinates=row.get('aircraft_coordinates'),mission=row.get('aircraft_mission'))
        elif observations:
            item['status']='ambiguous-observation-or-placement'
        if require_aircraft_observation and item['reciprocal_link'] is None:
            issues.append(f'client{index}: aircraft association snapshot not validated ({item["status"]})')
        association.append(item)
    if require_aircraft_observation and all(a['reciprocal_link'] is not None for a in association):
        semantic=lambda a: {k:a[k] for k in ('frame','coordinates','mission','reciprocal_link')}
        if semantic(association[0])!=semantic(association[1]):
            issues.append('Aircraft association snapshot semantics differ across clients')
    trace_validated=not issues
    return dict(aircraft_association=association,association_snapshot_required=require_aircraft_observation,
        association_limit='One frame only; reciprocal radio link does not prove landing or causal history.',
        validated=trace_validated and run_report is not None and not runtime_issues,trace_validated=trace_validated,
        experiment_validated=trace_validated and run_report is not None and not runtime_issues,
        runtime_checked=run_report is not None,runtime_issues=runtime_issues,
        issues=list(dict.fromkeys(issues)),root_cause_confirmed=False,
        scope='Owned loopback experiment; no historical RE cause or physical-machine coverage',
        clients=clients,common_crc_frames=len(common),crc_range=[common[0],common[-1]] if common else None,
        first_crc_difference=unequal[0] if unequal else None)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('captures',nargs=2,type=Path)
    p.add_argument('--output',required=True,type=Path);p.add_argument('--run-report',type=Path)
    p.add_argument('--require-aircraft-observation',action='store_true');a=p.parse_args()
    report=json.loads(a.run_report.read_text(encoding='utf-8')) if a.run_report else None
    result=validate(a.captures,report,a.require_aircraft_observation);a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='clients'}))
    return 0 if result['experiment_validated' if report is not None else 'trace_validated'] else 1

if __name__=='__main__': raise SystemExit(main())
