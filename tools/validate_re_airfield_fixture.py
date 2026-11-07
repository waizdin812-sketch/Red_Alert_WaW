"""Verify a local native attack chain; never labels a historical RE root cause."""
import argparse
import hashlib
import json
from pathlib import Path
from tools.analyze_re_flight import load_case


def aircraft_chain(rows, start, hits, branches, returns):
    issues=[]
    gates=[r for r in rows if r.get('kind')=='fixture-docking-observation']
    result=dict(issues=issues,association_observation=None,damage_paths=[],linked_death_chains=[])
    if len(gates)!=1:
        issues.append('Expected exactly one aircraft association observation');return result
    gate=gates[0];plane=gate.get('plane');target=start['target']
    result['association_observation']=gate
    stationary=gate.get('stationary_since_frame');frame=gate.get('frame')
    if (not plane or gate.get('airport')!=target or gate.get('seq',float('inf'))>=start['seq']
        or type(frame) is not int or type(stationary) is not int
        or frame-stationary<120 or frame>start['frame']
        or plane not in gate.get('radio_airport',{}).get('links',[])
        or target not in gate.get('radio_plane',{}).get('links',[])):
        issues.append('Invalid reciprocal stationary association before attack')
    placements=[r for r in rows if r.get('kind')=='map-load' and r.get('name')=='aircraft-placement-result'
                and r.get('object',{}).get('pointer')==plane and r['seq']<gate['seq']]
    identities={(r['object'].get('candidate_id'),json.dumps(r['object'].get('vtable'),sort_keys=True)) for r in placements}
    if len(identities)!=1 or next(iter(identities),(None,None))[0] is None:
        issues.append('Missing or ambiguous placed aircraft identity')
    parents={h['seq']:h for h in hits}
    for hit in rows:
        if hit.get('kind')!='damage-enter' or hit.get('object',{}).get('pointer')!=plane: continue
        caller=hit.get('caller',{});rva=caller.get('rva','').lower()
        path=('airport-linked' if rva=='0x425f4' else 'area-direct' if rva=='0x89abc' else 'other') if caller.get('module','').lower()=='gamemd.exe' else 'other'
        leave=returns.get(hit['seq'])
        result['damage_paths'].append(dict(path=path,entry=hit,leave=leave))
        if path!='airport-linked': continue
        parent=parents.get(hit.get('parent_damage_seq'));parent_leave=returns.get(hit.get('parent_damage_seq'))
        identity=(hit['object'].get('candidate_id'),json.dumps(hit['object'].get('vtable'),sort_keys=True))
        links=[b for b in branches if b.get('name')=='building-radio-candidate'
               and b.get('damage_seq')==hit.get('parent_damage_seq') and b.get('link_pointer')==plane
               and b.get('link',{}).get('candidate_id')==hit['object'].get('candidate_id')
               and b.get('thread')==hit.get('thread') and b['seq']<hit['seq']]
        dead=[b for b in branches if b.get('name')=='building-base-damage-result'
              and b.get('damage_seq')==hit.get('parent_damage_seq') and b.get('result')==4
              and b.get('thread')==hit.get('thread') and b['seq']<hit['seq']]
        ordered=bool(parent and parent_leave and leave and
                     parent['seq']<hit['seq']<leave['seq']<parent_leave['seq'])
        contexts=bool(parent and leave and parent_leave and all(
            r.get('thread')==hit.get('thread') and r.get('area_seq')==hit.get('area_seq')
            for r in (parent,leave,parent_leave)))
        if not (identity in identities and links and dead and ordered and contexts
                and hit['seq']>start['seq'] and hit.get('name')=='Aircraft.ReceiveDamage'
                and leave.get('result')==4 and parent_leave.get('result')==4):
            issues.append('Incomplete or inconsistent airport-linked aircraft death chain');continue
        rng=[r for r in rows if r.get('kind') in ('rng','rng-range-result')
             and r.get('damage_seq')==hit['seq'] and hit['seq']<r['seq']<leave['seq']]
        observed_branches=[r for r in rows if r.get('kind')=='damage-branch' and
            r.get('damage_seq') in (parent['seq'],hit['seq']) and
            (r.get('name','').startswith('building-linked-') or r.get('name','').startswith('aircraft-'))]
        result['linked_death_chains'].append(dict(parent=parent,parent_leave=parent_leave,
            aircraft_entry=hit,aircraft_leave=leave,radio_link=links[-1],
            building_base_result=dead[-1],aircraft_rng=rng,observed_branches=observed_branches))
    if not result['linked_death_chains']:
        issues.append('No validated airport-linked aircraft death chain')
    result['issues']=list(dict.fromkeys(issues))
    return result


def summarize(rows, require_aircraft=False):
    starts=[r for r in rows if r.get('kind')=='fixture-intervention' and r.get('phase')=='begin']
    result=dict(scope='Single-client synthetic native command; not multiplayer RE reproduction',
                root_cause_confirmed=False,issues=[])
    if len(starts)!=1:
        result['issues'].append('Expected exactly one intervention');return result
    start=starts[0];target=start['target'];units=set(start['units'])
    commands=[r for r in rows if r.get('phase')=='unit-command-return' and r.get('kind')=='fixture-intervention']
    valid=[r for r in commands if r.get('pointer') in units and r.get('target_after')==target
           and r.get('queue_return') and (r.get('mission_after')==1 or r.get('queued_mission_after')==1)]
    if len(units)!=6 or len(valid)!=6 or {r['pointer'] for r in valid}!=units:
        result['issues'].append('Not all six fixture attackers accepted the target and mission')
    areas={r['seq']:r for r in rows if r.get('kind')=='area-enter'}
    returns={r['damage_seq']:r for r in rows if r.get('kind')=='damage-leave'}
    hits=[r for r in rows if r.get('kind')=='damage-enter' and r.get('object',{}).get('pointer')==target
          and r['object'].get('type_id_candidate')=='GAAIRC' and r.get('inputs',{}).get('attacker_pointer') in units
          and r['seq']>start['seq']]
    if not hits: result['issues'].append('No airport damage attributable to fixture attackers')
    for hit in hits:
        area=areas.get(hit.get('area_seq'));leave=returns.get(hit['seq'])
        if not area or area['seq']>=hit['seq'] or area.get('thread')!=hit.get('thread') or area['inputs'].get('source_pointer')!=hit['inputs']['attacker_pointer']:
            result['issues'].append('Missing or inconsistent area source for airport hit')
        if not leave or leave['seq']<=hit['seq'] or leave.get('thread')!=hit.get('thread'):
            result['issues'].append('Missing or inconsistent airport damage return')
    health=[h['object']['health'] for h in hits if type(h['object'].get('health')) is int]
    decreased=bool(health and min(health)<health[0])
    if not decreased: result['issues'].append('No observed airport health decrease')
    branches=[r for r in rows if r.get('kind')=='damage-branch' and r.get('damage_seq') in {h['seq'] for h in hits}]
    deletion=[r for r in rows if r.get('kind')=='map-load' and r.get('name')=='building-delete' and r.get('object',{}).get('pointer')==target]
    result.update(intervention_frame=start['frame'],target=target,attackers=sorted(units),
        accepted_commands=len(valid),attributed_hits=len(hits),
        first_hit=hits[0] if hits else None,last_hit=hits[-1] if hits else None,
        health_first=health[0] if health else None,health_min=min(health) if health else None,
        health_decrease_observed=decreased,
        damage_result_counts={str(n):sum(returns.get(h['seq'],{}).get('result')==n for h in hits) for n in range(6)},
        branch_counts={name:sum(r['name']==name for r in branches) for name in sorted({r['name'] for r in branches})},
        radio_capacities=sorted({r['capacity'] for r in branches if 'capacity' in r}),
        nonnull_radio_links=[r for r in branches if r.get('link_pointer') not in (None,'0x0')],
        deletion=deletion,issues=list(dict.fromkeys(result['issues'])))
    if require_aircraft:
        result['aircraft']=aircraft_chain(rows,start,hits,branches,returns)
        result['issues']=list(dict.fromkeys(result['issues']+result['aircraft']['issues']))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture',type=Path);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--require-aircraft',action='store_true')
    args=parser.parse_args()
    meta,_,_,issues=load_case(args.capture)
    with (args.capture/'events.jsonl').open(encoding='utf-8') as stream:
        rows=[r for line in stream if (r:=json.loads(line))['kind'] in
              ('fixture-intervention','fixture-docking-observation','damage-enter','damage-leave','damage-branch','area-enter','map-load')
              or (r['kind'] in ('rng','rng-range-result') and r.get('damage_seq') is not None)]
    result=summarize(rows,require_aircraft=args.require_aircraft)
    result.update(capture=str(args.capture.resolve()),rows=meta['rows'],dropped=meta['dropped'],probe_errors=meta['probe_errors'],
                  trace_issues=issues,manifest_intervention=meta.get('test_intervention'))
    archives={}
    for name,key in [('probe.js','probe_source_sha256'),('probe-config.json','probe_config_sha256')]:
        expected=meta.get(key);path=args.capture/name
        actual=hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        archives[name]=dict(expected=expected,actual=actual,verified=bool(expected and actual==expected))
        if expected and actual!=expected: result['issues'].append('Archived probe hash mismatch: '+name)
    result['archives']=archives
    result['validated']=not (result['issues'] or issues or meta['dropped'] or meta['probe_errors'])
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ('first_hit','last_hit','deletion','nonnull_radio_links','aircraft')}))
    return 0 if result['validated'] else 1

if __name__=='__main__': raise SystemExit(main())
