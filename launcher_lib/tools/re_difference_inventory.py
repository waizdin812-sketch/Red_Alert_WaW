"""Enumerate retained observations, distinguishing unknown bytes from semantics."""
from collections import Counter
if __package__:
    from .re_event_payload import decode_event
else:
    from re_event_payload import decode_event

KINDS=('production-enter','production-leave','autoload-enter','autoload-exit',
       'autoload-query','input-queue-check')

def semantic(value):
    if isinstance(value,list): return [semantic(v) for v in value]
    if not isinstance(value,dict): return value
    return {k:semantic(v) for k,v in value.items() if k not in
        ('pointer','args','queue_capacity','seq','thread','event_seq','call_seq',
         'parent_call_seq','caller')}

def inventory(cases, limit=2000):
    findings=[]; total=0; unknown=[]
    def keep(row):
        nonlocal total
        total+=1
        if len(findings)<limit:findings.append(row)
    for meta,frames,*_ in cases:
        unsupported=Counter()
        for frame in frames.values():
            for row in frame['event-enter']:
                status=decode_event(row,meta)['status']
                if status!='decoded':unsupported[(row['event_type'],status)]+=1
        unknown.append(dict(client=meta['client_id'],events=[dict(event_type=k[0],status=k[1],count=v)
                                                          for k,v in sorted(unsupported.items())]))
    frame_sets=[set(c[1]) for c in cases]
    common=sorted(set.intersection(*frame_sets))
    for frame in common:
        for kind in ('event-enter',)+KINDS:
            logs=[c[1][frame].get(kind,[]) for c in cases]
            for ordinal in range(max(map(len,logs),default=0)):
                rows=[v[ordinal] if ordinal<len(v) else None for v in logs]
                uncertainty='Per-frame ordinal alignment; insertion/deletion can shift later rows. Candidate IDs do not prove lifecycle identity.'
                if kind=='event-enter':
                    decoded=[decode_event(r,c[0]) if r else None for r,c in zip(rows,cases)]
                    values=[dict(event_type=r['event_type'],house=r.get('house'),event_frame=r.get('event_frame'),
                        fields=d['fields'] if d and d['status']=='decoded' else None) if r else None
                        for r,d in zip(rows,decoded)]
                    raw=[r.get('payload_hex') if r else None for r in rows]
                    if all(v==values[0] for v in values[1:]):
                        if all(d and d['status']=='decoded' for d in decoded):continue
                        if all(v==raw[0] for v in raw[1:]):continue
                        classification='unparsed-payload-byte-difference'
                        values=[dict(v, payload_hex=r) if v else None for v,r in zip(values,raw)]
                        uncertainty+=' Raw bytes may include padding; not a confirmed semantic difference.'
                    else:classification='event-difference'
                else:
                    values=[semantic(r) if r else None for r in rows]
                    if all(v==values[0] for v in values[1:]):continue
                    classification='production-observation-difference'
                keep(dict(frame=frame,kind=kind,ordinal=ordinal,classification=classification,
                    values=values,sequences=[r['seq'] if r else None for r in rows],scope=uncertainty))
    return dict(total=total,shown=len(findings),omitted=total-len(findings),differences=findings,
        unsupported_events=unknown,scope='Retained common frames, event and production observations; not all game state',
        missing_frame_counts=[len(s-set(common)) for s in frame_sets])
