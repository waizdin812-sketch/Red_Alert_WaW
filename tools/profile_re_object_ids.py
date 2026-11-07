"""Offline identity observation volume audit; no record filtering or runtime changes."""
import argparse
import json
from collections import Counter
from pathlib import Path
from .analyze_re_flight import load_case
from .re_object_identity import command_origins

def inspect(path):
    callers=Counter();vtables=Counter();frames=Counter();total=0
    with (path/'events.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            if not line.strip():continue
            row=json.loads(line)
            if row['kind']=='object-id-before':
                total+=1;frames[row['frame']]+=1
                callers[json.dumps(row.get('caller'),sort_keys=True)]+=1
            elif row['kind']=='object-id-after':
                vtables[json.dumps(row.get('vtable'),sort_keys=True)]+=1
    case=load_case(path);origins=command_origins(case)
    return dict(path=str(path),events_bytes=(path/'events.jsonl').stat().st_size,
        assignments=total,frame_zero=frames[0],top_callers=callers.most_common(12),
        top_vtables=vtables.most_common(12),loader_issues=case[3],
        command_links=len(origins['command_links']),
        command_origin_statuses=dict(Counter(r['status'] for r in origins['command_links'])),
        limitation='Full recording intervals may differ; counts and throughput are not causal or controlled performance comparisons.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('clients',nargs='+',type=Path);p.add_argument('--output',required=True,type=Path)
    args=p.parse_args();result=dict(clients=[inspect(path) for path in args.clients])
    with args.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2)
    print(json.dumps(result))

if __name__=='__main__':main()
