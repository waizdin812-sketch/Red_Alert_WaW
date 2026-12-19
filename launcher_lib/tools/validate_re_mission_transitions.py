"""Validate the four-call attack fixture chain; not a general RE root-cause proof."""
import argparse
import json
from pathlib import Path
from .validate_re_network_fixture import validate as validate_fixture


from .re_mission_evidence import target_store_chain


def summarize(rows,require_target_store=False):
    issues=[];chains=[]
    events={r['seq']:r for r in rows if r['kind']=='event-enter' and r.get('event_type')==4}
    leaves={r.get('event_seq'):r for r in rows if r['kind']=='event-leave'}
    transitions=[r for r in rows if r['kind'] in ('mission-call-before','mission-call-after')]
    if any(r.get('event_seq') not in events for r in transitions): issues.append('orphan mission transition')
    for seq,event in events.items():
        calls=[r for r in transitions if r.get('event_seq')==seq]
        expected=[(kind,name) for name in ('convert','queue','target','destination')
                  for kind in ('mission-call-before','mission-call-after')]
        if [(r['kind'],r.get('name')) for r in calls]!=expected:
            issues.append(f'{seq}: missing, duplicate or reordered mission call');continue
        leave=leaves.get(seq)
        if not leave or not all(seq<r['seq']<leave['seq'] and r['thread']==event['thread'] and
                               r['frame']==event['frame'] for r in calls):
            issues.append(f'{seq}: invalid event nesting/frame/thread');continue
        signatures=[]
        receiver=calls[0]['object']
        for before,after in zip(calls[::2],calls[1::2]):
            if (after.get('before_seq')!=before['seq'] or not after.get('identity_unchanged') or
                any(r.get('read_error') for r in (before,after)) or
                any(r.get('object',{}).get(k)!=receiver.get(k)
                    for r in (before,after) for k in ('pointer','candidate_id','vtable'))):
                issues.append(f'{seq}: invalid return link or receiver identity')
            state=lambda r:{k:r['object'].get(k) for k in ('candidate_id','vtable','mission','queued_mission')}
            arg={k:v for k,v in before.get('argument',{}).items() if k!='pointer'}
            signatures.append(dict(name=before['name'],method=before['method'],before=state(before),
                after=state(after),argument=arg,converted_mission=after.get('converted_mission')))
            if before['name']=='target' and require_target_store:
                store,error=target_store_chain(rows,before,after)
                if error: issues.append(f'{seq}: {error}')
                signatures[-1]['target_store']=store
        if calls[1].get('converted_mission')!=calls[2].get('argument',{}).get('mission'):
            issues.append(f'{seq}: converted mission not passed into queue')
        chains.append(dict(frame=event['frame'],event_frame=event['event_frame'],house=event['house'],
                           evidence_event_seq=seq,calls=signatures))
    return dict(issues=issues,chains=chains)


def verify(paths,report,require_target_store=False):
    fixture=validate_fixture(paths,report,require_aircraft_observation=report.get('aircraft_fixture',False))
    clients=[]
    for path in paths:
        with (Path(path)/'events.jsonl').open(encoding='utf-8') as f:
            rows=[r for line in f if (r:=json.loads(line))['kind'] in
                  ('event-enter','event-leave','mission-call-before','mission-call-after',
                   'mission-target-write-before','mission-target-write-after')]
        clients.append(summarize(rows,require_target_store))
    semantic=lambda c:[{k:v for k,v in r.items() if k!='evidence_event_seq'} for r in c['chains']]
    same=len(clients)==2 and semantic(clients[0])==semantic(clients[1])
    valid=fixture['experiment_validated'] and same and all(len(c['chains'])==6 and not c['issues'] for c in clients)
    return dict(validated=valid,fixture_validated=fixture['experiment_validated'],
                fixture_issues=fixture['issues']+fixture['runtime_issues'],same_transitions=same,clients=clients,
                target_store_required=require_target_store,root_cause_confirmed=False,
                limitation='Attack fixture only; optional ordinary target store verified. Other target writers, destination writes, lifetime and Enter path not proven.')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-report',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--require-target-store',action='store_true');a=p.parse_args()
    report=json.loads(a.run_report.read_text(encoding='utf-8'))
    result=verify([Path(c['capture_directory']) for c in report['clients']],report,a.require_target_store)
    with a.output.open('x',encoding='utf-8') as f: json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='clients'}))
    return 0 if result['validated'] else 1


if __name__=='__main__': raise SystemExit(main())
