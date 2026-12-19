"""Use retained checkpoints without inventing evicted detailed history."""
import json
from pathlib import Path

def compare_summaries(paths):
    maps=[];coverage=[]
    for path in paths:
        p=Path(path)/'summary.jsonl';values={}
        if p.is_file():
            with p.open(encoding='utf-8') as stream:
                for line in stream:
                    row=json.loads(line)
                    if row.get('kind')=='crc' and isinstance(row.get('frame'),int):
                        values.setdefault(row['frame'],[]).append(row.get('crc'))
        maps.append(values)
        coverage.append(dict(path=str(p),first_frame=min(values) if values else None,
                             last_frame=max(values) if values else None,frames=len(values)))
    common=sorted(set.intersection(*(set(m) for m in maps))) if maps else []
    first=next((dict(frame=f,values=[m[f] for m in maps]) for f in common
                if any(m[f]!=maps[0][f] for m in maps[1:])),None)
    return dict(coverage=coverage,first_retained_summary_difference=first,
                scope='Retained compact CRC observations only; details may already be evicted; missing checkpoints are unknown')
