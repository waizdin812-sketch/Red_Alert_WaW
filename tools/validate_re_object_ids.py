"""Summarize observed ID assignments and local command receiver links."""
import argparse
import json
from pathlib import Path
from .re_object_identity import summarize

def inspect(path):
    rows=[json.loads(line) for line in (path/'events.jsonl').open(encoding='utf-8') if line.strip()]
    summary=summarize(rows); latest={}; assignments={a['after_seq']:a for a in summary['assignments']}; links=[]
    for row in rows:
        if row['seq'] in assignments:
            a=assignments[row['seq']];latest[a['pointer']]=a
        if row['kind']=='mission-call-before' and row.get('name')=='target':
            obj=row['object'];a=latest.get(obj['pointer'])
            links.append(dict(call_seq=row['seq'],assignment=a,
                id_matches=bool(a and a['assigned_id']==obj['candidate_id'])))
    return dict(path=str(path),assignments=len(summary['assignments']),
        reassignment_events=sum(a['observed_assignment_epoch']>1 for a in summary['assignments']),
        issues=summary['issues'],command_links=links,limitation=summary['limitation'])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clients',nargs='+',type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    result=dict(clients=[inspect(p) for p in args.clients],root_cause_confirmed=False)
    with args.output.open('x',encoding='utf-8') as f: json.dump(result,f,indent=2)
    print(json.dumps(result))

if __name__=='__main__': main()
