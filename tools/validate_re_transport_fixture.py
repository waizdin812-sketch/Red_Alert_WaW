"""Native Enter delivery and confirmed passenger association, never RE proof."""
import hashlib
import json
from pathlib import Path
from tools.analyze_re_flight import load_case
from tools.validate_re_network_fixture import mission,read_capture


def validate(paths,report):
    if len(paths)!=2:raise ValueError('Two captures required')
    issues=[];clients=[];crcs=[];dispatches=[];metas=[];expected=[]
    for index,path in enumerate(map(Path,paths)):
        case=load_case(path);meta,rows=read_capture(path);metas.append(meta)
        issues.extend(f'client{index}: '+x for x in case[3])
        integrity=meta['_record_integrity']
        if not integrity['sequence_ok'] or integrity['duplicate_crc'] or integrity['rows']!=meta.get('rows') or integrity['last_seq']!=meta.get('last_seq'):
            issues.append(f'client{index}: record integrity failure')
        if meta.get('status')!='stopped' or meta.get('dropped') or meta.get('probe_errors'):
            issues.append(f'client{index}: incomplete capture')
        if meta.get('participants')!=2 or meta.get('test_intervention')!='native-network-fixture' or meta.get('network_fixture_scenario')!='transport' or meta.get('network_fixture_role')!=('sender' if index==0 else 'observer'):
            issues.append(f'client{index}: incorrect fixture identity')
        for filename,key in [('probe.js','probe_source_sha256'),('probe-config.json','probe_config_sha256')]:
            if hashlib.sha256((path/filename).read_bytes()).hexdigest()!=meta.get(key):issues.append('Archived probe/config mismatch')
        commands=[r for r in rows if r.get('phase')=='network-command-return']
        if index==0:
            if len(commands)!=1 or commands[0].get('accepted')!=1:issues.append('Expected one accepted Enter command')
            else:expected=[mission(bytes.fromhex(commands[0]['queued_event_hex'])[7:])]
        elif commands or any(r.get('phase')=='network-begin' for r in rows):issues.append('Observer sent commands')
        events=[r for r in rows if r['kind']=='event-enter' and r.get('event_type')==4]
        returns={r.get('event_seq') for r in rows if r['kind']=='event-leave'}
        semantic=[dict(frame=r['frame'],event_frame=r['event_frame'],house=r['house'],fields=mission(bytes.fromhex(r['payload_hex']))) for r in events]
        dispatches.append(semantic)
        if len(events)!=1 or any(r['seq'] not in returns for r in events):issues.append('Expected one completed Enter dispatch')
        if any(s['fields']['mission']!=7 for s in semantic):issues.append('Executed mission is not Enter')
        if any(s['fields']['target']!=s['fields']['destination'] or not s['fields']['destination'][1] for s in semantic):
            issues.append('Enter destination does not identify carrier')
        objects={}
        for kind in ('HTNK','SAPC'):
            selected=[r['object'] for r in rows if r.get('name')=='unit-placement-result' and r.get('success') and r.get('object',{}).get('type_id_candidate')==kind]
            if len(selected)!=1:issues.append(f'client{index}: missing unique {kind}')
            else:objects[kind]=selected[0]
        allrows=sorted((r for f in case[1].values() for k in ('field-write-before','field-write-after') for r in f[k]),key=lambda r:r['seq'])
        after={r['before_seq']:r for r in allrows if r['kind']=='field-write-after'}
        assignments=[]
        for w in allrows:
            if w.get('name')!='Assignment.Field11C':continue
            a=after.get(w['seq']);unit=objects.get('HTNK',{});carrier=objects.get('SAPC',{})
            if (a and w.get('pointer')==unit.get('pointer') and w.get('candidate_id')==unit.get('candidate_id') and
                w.get('source',{}).get('pointer')==carrier.get('pointer') and w.get('source',{}).get('candidate_id')==carrier.get('candidate_id') and
                w.get('proposed_value')==a.get('actual_value') and w.get('method_context_matches') and
                events and events[0]['seq']<w['seq']<a['seq']):
                assignments.append(dict(frame=w['frame'],before_seq=w['seq'],after_seq=a['seq'],
                    object_id=w['candidate_id'],source_id=w['source']['candidate_id'],method_context=w['method_context']))
        if len(assignments)!=1:issues.append(f'client{index}: expected one confirmed carrier assignment')
        crc={r['frame']:r['crc'] for r in rows if r['kind']=='crc'};crcs.append(crc)
        clients.append(dict(client=meta.get('client_id'),assignments=assignments,dispatches=semantic,objects=objects))
    if not metas[0].get('match_id') or metas[0].get('match_id')!=metas[1].get('match_id') or metas[0].get('client_id')==metas[1].get('client_id'):issues.append('Match/client identity mismatch')
    if report.get('match_id')!=metas[0].get('match_id') or not report.get('transport_fixture'):
        issues.append('Run report does not match transport capture')
    if report.get('status')!='multiplayer-crc-observed':issues.append('Run did not finish in expected state')
    if dispatches[0]!=dispatches[1] or [s['fields'] for s in dispatches[0]]!=expected:issues.append('Queued/executed commands differ')
    common=sorted(set(crcs[0])&set(crcs[1]))
    if not common or common!=list(range(0,common[-1]+1)):issues.append('Missing continuous shared CRC range from frame zero')
    if any(crcs[0][f]!=crcs[1][f] for f in common):issues.append('CRC divergence observed')
    if common and any(a['frame']>=common[-1] for c in clients for a in c['assignments']):issues.append('No CRC after assignment')
    signatures=[[{k:a[k] for k in ('frame','object_id','source_id')} for a in c['assignments']] for c in clients]
    if signatures[0]!=signatures[1]:issues.append('Assignment semantics/timing differ')
    if report.get('cleanup',{}).get('remaining_owned_pids') or report.get('cleanup',{}).get('errors') or 'cleanup' not in report:issues.append('Owned process cleanup missing/failed')
    if not report.get('restored_inputs') or not all(report['restored_inputs'].values()):issues.append('Input restoration missing/failed')
    if set(report.get('injector_exceptions',{}))!={'client0','client1'} or any(report['injector_exceptions'].values()):issues.append('Native exception checks missing/failed')
    return dict(experiment_validated=not issues,issues=issues,clients=clients,common_crc_frames=len(common),
        crc_range=[common[0],common[-1]] if common else None,root_cause_confirmed=False,
        limitation='Same-machine controlled transport Enter only; pointer assignment is not complete passenger lifecycle or airport RE proof.')
