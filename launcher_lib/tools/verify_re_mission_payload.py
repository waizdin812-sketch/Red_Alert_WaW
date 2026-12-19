"""Check general mission decoding against archived fixture command/dispatch evidence."""
import argparse
import hashlib
import json
from pathlib import Path
from .re_event_payload import decode_event
from .validate_re_network_fixture import mission


def verify(paths):
    outputs=[]
    for path in paths:
        path=Path(path)
        meta=json.loads((path/'manifest.json').read_text(encoding='utf-8'))
        records=[]
        with (path/'events.jsonl').open(encoding='utf-8') as stream:
            for line in stream:
                row=json.loads(line)
                if row['kind']=='event-enter' and row.get('event_type')==4:
                    decoded=decode_event(row,meta)
                    if decoded['status']!='decoded': raise ValueError(decoded)
                    existing=mission(bytes.fromhex(row['payload_hex']))
                    converted={k:(v['id'],v['kind']) if isinstance(v,dict) else v
                               for k,v in decoded['fields'].items()}
                    if existing!=converted: raise ValueError('Existing audited fixture interpretation differs')
                    records.append(dict(seq=row['seq'],frame=row['frame'],event_frame=row['event_frame'],
                                        house=row['house'],fields=decoded['fields']))
        outputs.append(dict(path=str(path.resolve()),client_id=meta['client_id'],match_id=meta['match_id'],
            manifest_sha256=hashlib.sha256((path/'manifest.json').read_bytes()).hexdigest(),
            events_sha256=hashlib.sha256((path/'events.jsonl').read_bytes()).hexdigest(),commands=records))
    semantic=lambda c:[{k:v for k,v in r.items() if k!='seq'} for r in c['commands']]
    same=all(semantic(c)==semantic(outputs[0]) for c in outputs[1:])
    return dict(clients=outputs,same_semantic_dispatches=same,
        matched_six_attack_commands= len(outputs)==2 and same and all(len(c['commands'])==6 and
            all(r['fields']['mission']==1 for r in c['commands']) for c in outputs),
        scope='Archived attack commands only; Enter/docking and upstream cause are not validated.',root_cause_confirmed=False)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('captures',type=Path,nargs=2)
    p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    result=verify(a.captures)
    with a.output.open('x',encoding='utf-8') as stream: json.dump(result,stream,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='clients'}))
    return 0 if result['matched_six_attack_commands'] else 1


if __name__=='__main__': raise SystemExit(main())
