"""Owned single-client combat fixture; no claim of docked aircraft or RE reproduction."""
import argparse
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import re
import uuid
try:
    from .test_re_probe_game import validate_reuse, set_ini_values, run
    from .analyze_re_flight import load_case
except ImportError:
    from test_re_probe_game import validate_reuse, set_ini_values, run
    from analyze_re_flight import load_case


def section(raw,name,lines):
    header=('['+name+']').encode('ascii')
    pattern=re.compile(rb'(?im)^'+re.escape(header)+rb'[^\r\n]*\r?\n.*?(?=^\[|\Z)',re.S)
    replacement=header+b'\r\n'+b'\r\n'.join(line.encode('ascii') for line in lines)+b'\r\n\r\n'
    return pattern.sub(lambda _:replacement,raw) if pattern.search(raw) else raw+b'\r\n'+replacement


@contextmanager
def scenario(source,clone,mission='Area Guard',aircraft=False):
    if mission not in ('Area Guard','Hunt','Sleep'): raise ValueError('Unsupported fixture mission')
    validate_reuse(source,clone)
    backup=clone/('combat-input-backup-'+uuid.uuid4().hex[:12])
    backup.mkdir()
    originals={name:(clone/name).read_bytes() for name in ('spawn.ini','spawnmap.ini')}
    for name,data in originals.items(): (backup/name).write_bytes(data)
    report=dict(backup=str(backup),original_hashes={n:hashlib.sha256(b).hexdigest() for n,b in originals.items()},
        intervention='Map preplaced six <human player> HTNK against one Computer GAAIRC; real rules unchanged.',mission=mission,aircraft=aircraft,
        limitations=['Map-loaded owners/positions require runtime confirmation.',
                     'Single-player combat fixture, not historical RE or multiplayer reproduction.'])
    try:
        raw=originals['spawnmap.ini']
        raw=section(raw,'Units',[f'{i}=<human player>,HTNK,256,42,{125+i},64,{mission},None,0,-1,0,-1,1,1' for i in range(6)])
        raw=section(raw,'Structures',['0=Computer,GAAIRC,256,46,128,64,None,0,0,1,0,0,None,None,None,0,0'])
        raw=section(raw,'Aircraft',['0=Computer,ORCA,256,50,130,64,Return,None,0,-1,1,1'] if aircraft else [])
        raw=section(raw,'Infantry',[])
        (clone/'spawnmap.ini').write_bytes(raw)
        set_ini_values(clone/'spawn.ini','Settings',dict(GameSpeed='0',UnitCount='0',AIPlayers='1',ShortGame='No',AutoSaveInterval='0'))
        report['fixture_hashes']={name:hashlib.sha256((clone/name).read_bytes()).hexdigest() for name in originals}
        for name in originals: (backup/('fixture-'+name)).write_bytes((clone/name).read_bytes())
        yield report
    finally:
        for name,data in originals.items(): (clone/name).write_bytes(data)
        report['restored_hashes']={name:hashlib.sha256((clone/name).read_bytes()).hexdigest() for name in originals}
        report['restored']=report['restored_hashes']==report['original_hashes']


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path('.'))
    parser.add_argument('--clone',type=Path,required=True)
    parser.add_argument('--seconds',type=float,default=45)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--mission',choices=('Area Guard','Hunt','Sleep'),default='Area Guard')
    parser.add_argument('--fixture-attack',action='store_true',help='Synthetic native attack commands; local test only')
    parser.add_argument('--aircraft',action='store_true',help='Preplace one ORCA; docking must be verified at runtime')
    args=parser.parse_args()
    if not 1<=args.seconds<=60: parser.error('seconds must be between 1 and 60')
    result={}
    with scenario(args.source.resolve(),args.clone.resolve(),args.mission,args.aircraft) as inputs:
        result['scenario']=inputs
        result['runtime']=run(args.source.resolve(),args.clone.resolve(),args.seconds,early=True,reuse=True,damage=True,map_load=True,fixture_attack=args.fixture_attack,fixture_aircraft=args.aircraft)
        path=Path(result['runtime']['capture_directory'])
        if (path/'events.jsonl').is_file():
            meta,frames,_,issues=load_case(path)
            damage=[r for f in frames.values() for r in f.get('damage-enter',[])]
            area=[r for f in frames.values() for r in f.get('area-enter',[])]
            result['evidence']=dict(rows=meta['rows'],dropped=meta['dropped'],errors=meta['probe_errors'],
                issues=issues,damage_counts=dict(Counter(r['name'] for r in damage)),area_calls=len(area),
                damage_examples=damage[:8],area_examples=area[:4])
            attributed=[r for r in damage if r['inputs']['attacker_pointer']!='0x0']
            airfield=[r for r in attributed if r['object'].get('type_id_candidate')=='GAAIRC']
            result['evidence'].update(attributed_damage_count=len(attributed),
                airfield_candidate_damage_count=len(airfield),airfield_candidate_examples=airfield[:6],
                type_candidates=dict(Counter(r['object'].get('type_id_candidate','unknown') for r in damage)))
            with (path/'events.jsonl').open(encoding='utf-8') as stream:
                selected=[r for line in stream if (r:=json.loads(line)).get('kind') in ('map-load','fixture-intervention','fixture-docking-observation')]
            result['map_load']=[r for r in selected if r['kind']=='map-load']
            result['interventions']=[r for r in selected if r['kind']=='fixture-intervention']
            result['aircraft_association']=[r for r in selected if r['kind']=='fixture-docking-observation']
            if args.fixture_attack:
                from tools.validate_re_airfield_fixture import summarize
                with (path/'events.jsonl').open(encoding='utf-8') as stream:
                    causal_rows=[r for line in stream if (r:=json.loads(line))['kind'] in
                        ('fixture-intervention','fixture-docking-observation','damage-enter','damage-leave','damage-branch','area-enter','map-load')
                        or (r['kind'] in ('rng','rng-range-result') and r.get('damage_seq') is not None)]
                result['attack_chain']=summarize(causal_rows,require_aircraft=args.aircraft)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='runtime'},ensure_ascii=False))
    print(json.dumps({k:v for k,v in result.get('runtime',{}).items() if k!='manifest'},ensure_ascii=False))
    evidence=result.get('evidence',{})
    return 0 if (evidence.get('airfield_candidate_damage_count') and not evidence.get('issues')
        and not evidence.get('errors') and not evidence.get('dropped') and result['scenario']['restored']
        and not result['runtime'].get('cleanup',{}).get('remaining_owned_pids')
        and not result['runtime'].get('injector_exceptions') and result['runtime'].get('status')!='failed'
        and (not args.fixture_attack or ('attack_chain' in result and not result['attack_chain']['issues']))) else 1


if __name__=='__main__': raise SystemExit(main())
