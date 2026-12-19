#!/usr/bin/env python3
"""Package and re-analyze a retained two-client EXE359 seed-divergence run."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

from .analyze_re_flight import analyze
from .re_case_bundle import analyze_bundles, build_bundle


def run(captures: list[Path], output: Path) -> dict:
    if len(captures) != 2:
        raise ValueError('The seed demonstration requires exactly two client captures')
    output=output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    result=analyze(captures)
    boundary=result.get('rng_initial_boundary') or {}
    intervention=boundary.get('seed_input_boundary') or {}
    if boundary.get('kind')!='rng-state-different-at-first-observed-use':
        raise ValueError('Captures do not contain a first-use RNG state divergence')
    if intervention.get('kind')!='different-seed-inputs-explain-initial-rng-state':
        raise ValueError('Captures do not contain verified differing seed inputs')
    if result.get('verdict')!='execution-divergence-localized':
        raise ValueError('Analyzer did not localize the controlled divergence')
    for index,capture in enumerate(captures):
        build_bundle([capture],output/f'player{index}.zip')
    report=analyze_bundles([output/'player0.zip',output/'player1.zip'],output/'host-report')
    packaged=json.loads((output/'host-report'/'analysis.json').read_text(encoding='utf-8'))
    excerpts=[]
    kinds={'rng-init-before','rng-init-after','rng-copy-before','rng-copy-after','rng-state','crc','mismatch'}
    for capture in captures:
        selected=[]
        with (capture/'events.jsonl').open(encoding='utf-8') as stream:
            for line in stream:
                row=json.loads(line)
                if row.get('kind') not in kinds:continue
                if row['kind']=='crc' and row.get('frame')!=0:continue
                if row['kind'] not in ('mismatch','crc') and row.get('seq',0)>20:continue
                if 'table' in row:
                    table=row.pop('table')
                    packed=b''.join(struct.pack('<I',value) for value in table)
                    row['table_entries']=len(table)
                    row['table_sha256']=hashlib.sha256(packed).hexdigest()
                    row['first_4_table_values']=table[:4]
                selected.append(row)
        excerpts.append(dict(client=json.loads((capture/'manifest.json').read_text(encoding='utf-8'))['client_id'],
                             records=selected))
    (output/'record-excerpts.json').write_text(json.dumps(excerpts,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    rng=packaged.get('rng_initial_boundary') or {}
    seed_boundary=rng.get('seed_input_boundary') or {}
    summary={
        'demo_kind':'controlled-seed-divergence-on-two-local-EXE359-processes',
        'root_cause_confirmed':False,
        'capture_directories':[str(p.resolve()) for p in captures],
        'portable_bundles':[str(output/'player0.zip'),str(output/'player1.zip')],
        'host_report':report['report'],
        'host_analysis':report['analysis'],
        'host_verdict':report['verdict'],
        'first_crc_difference':packaged.get('first_observed_crc_difference'),
        'rng_boundary':{
            'kind':rng.get('kind'),'frame':rng.get('frame'),
            'differing_slot_count':rng.get('differing_slot_count'),
            'seeds':seed_boundary.get('seeds'),
            'seed_boundary_kind':seed_boundary.get('kind'),
            'initialization_origins':[{
                'client':excerpts[i]['client'],'initializer':origin.get('initializer'),
                'copy_site':origin.get('copy_site'),'copy_confirmed':origin.get('copy_confirmed'),
                'initializer_matches_copy_source':origin.get('initializer_matches_copy_source'),
                'seed_expansion':origin.get('seed_expansion')
            } for i,origin in enumerate(rng.get('initialization_origins',[]))]
        },
        'record_excerpts':str(output/'record-excerpts.json'),
        'coverage_issues':packaged.get('coverage_issues',[]),
        'limits':[
            'Two game processes ran on one computer over loopback, not on two physical computers.',
            'Client1 seed was deliberately changed from client0 seed by exactly one.',
            'This proves the recorder and analyzer can identify this controlled seed cause; it does not establish that ordinary historical REs are seed-caused.',
            'The analyzer localizes the seed input as the cause of RNG-state divergence, but root_cause_confirmed remains false for the game desynchronization as a product-level diagnosis.'
        ]
    }
    (output/'demo-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return summary


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('captures',nargs=2,type=Path)
    args=parser.parse_args()
    result=run(args.captures,args.output)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
