"""First observed RNG state evidence; never labels it seed or root cause."""


def valid_snapshot(row):
    return valid_state(row) and type(row.get('epoch')) is int and row['epoch']>0


def valid_state(row):
    uint=lambda value: type(value) is int and 0<=value<=0xffffffff
    table=row.get('table')
    return (type(table) is list and len(table)==250 and all(map(uint,table))
            and uint(row.get('i')) and row['i']<250
            and uint(row.get('j')) and row['j']<250
            and uint(row.get('disabled')) and row['disabled']<=255)


def state_equal(a,b):
    return valid_state(a) and valid_state(b) and all(a.get(k)==b.get(k) for k in ('disabled','i','j','table'))


def initialization_rows(frames):
    return sorted((r for f in frames.values() for k in
                   ('rng-init-before','rng-init-after','rng-copy-before','rng-copy-after')
                   for r in f.get(k,[])),key=lambda r:r['seq'])


def validate_initialization(frames):
    pending={}
    issues=[]
    for row in initialization_rows(frames):
        kind=row['kind']
        if kind.endswith('-before'):
            pending[row['seq']]=row
            if kind=='rng-init-before':
                seed=row.get('seed')
                if type(seed) is not int or not 0<=seed<=0xffffffff: issues.append('invalid RNG seed input')
            elif not valid_state(row) or row.get('dwords')!=253:
                issues.append('invalid RNG copy source')
        else:
            before=pending.pop(row.get('before_seq'),None)
            if (before is None or before['kind']!=kind.replace('-after','-before')
                or any(before.get(k)!=row.get(k) for k in ('pointer','thread','event_seq'))):
                issues.append('invalid RNG initialization/copy pair')
                continue
            if not valid_state(row): issues.append('invalid RNG initialized state')
            if kind=='rng-copy-after' and not state_equal(before,row):
                issues.append('RNG copy destination differs from observed source')
    if pending: issues.append('unconfirmed RNG initialization/copy')
    return list(dict.fromkeys(issues))


def initialization_origin(case,snapshot):
    if snapshot is None or not valid_snapshot(snapshot): return None
    rows=[r for r in initialization_rows(case[1]) if r['seq']<snapshot['seq']]
    by_seq={r['seq']:r for r in rows}
    candidates=[r for r in rows if r['kind'].endswith('-after') and r.get('pointer')==snapshot.get('pointer')]
    if not candidates: return {'status':'no-observed-initialization','meaning':'Initialization may predate capture or use an uncovered write/copy path.'}
    after=candidates[-1]
    before=by_seq.get(after.get('before_seq'))
    if before is None or any(before.get(k)!=after.get(k) for k in ('pointer','thread','event_seq')):
        return {'status':'invalid-initialization-pair'}
    result={'status':'preceding-initialization-candidate','write_before_seq':before['seq'],
            'write_after_seq':after['seq'],'write_kind':after['kind'],
            'matches_first_use':state_equal(after,snapshot),
            'meaning':'Local address and full state correlation only; object lifetime, intervening writes and runtime patches remain unproven.'}
    if after['kind']=='rng-copy-after':
        result['copy_site']=before.get('site')
        result['copy_confirmed']=state_equal(before,after)
        initializers=[r for r in rows if r['kind']=='rng-init-after' and r['seq']<before['seq']
                      and r.get('pointer')==before.get('source_pointer') and r.get('thread')==before.get('thread')]
        init_after=initializers[-1] if initializers else None
        init_before=by_seq.get(init_after.get('before_seq')) if init_after else None
        result['initializer_matches_copy_source']=bool(init_after and state_equal(init_after,before))
    else:
        init_after,init_before=after,before
    if init_after and init_before and init_before.get('kind')=='rng-init-before' and all(
            init_before.get(k)==init_after.get(k) for k in ('pointer','thread','event_seq')):
        result['initializer']={'before_seq':init_before['seq'],'after_seq':init_after['seq'],
                               'seed':init_before.get('seed'),'caller':init_before.get('caller'),
                               'is_scenario_at_entry':init_before.get('is_scenario_at_entry')}
        if __package__: from .re_rng_model import EXE_SHA256,verify_initialization
        else: from re_rng_model import EXE_SHA256,verify_initialization
        if case[0].get('exe_sha256')==EXE_SHA256:
            result['seed_expansion']=verify_initialization(init_before.get('seed'),init_after)
    return result


def validate_links(frames,required):
    rows=sorted((r for f in frames.values() for k in ('rng-state','rng') for r in f[k]),key=lambda r:r['seq'])
    current=None
    issues=[]
    epoch=0
    threads=set()
    first_transition=False
    for row in rows:
        threads.add(row.get('thread'))
        if row['kind']=='rng-state':
            if not valid_snapshot(row):
                issues.append('invalid RNG state snapshot')
                current=None
                continue
            if row['epoch']!=epoch+1: issues.append('invalid RNG snapshot epoch sequence')
            epoch=row['epoch']
            if epoch==1 and row.get('reason')!='first-observed-use':
                issues.append('invalid first RNG snapshot reason')
            if epoch>1:
                issues.append('multiple observed RNG epochs; separate match/load histories required')
            current=row
            first_transition=True
        elif required or 'state_seq' in row:
            if (current is None or row.get('state_seq')!=current['seq']
                    or row.get('state_epoch')!=current['epoch']):
                issues.append('missing/invalid RNG snapshot link')
            elif first_transition:
                if any(row.get(k)!=current.get(k) for k in
                       ('frame','thread','event_seq','caller','mode','disabled','i','j')):
                    issues.append('RNG first transition does not match snapshot context')
                elif row.get('a')!=current['table'][current['i']] or row.get('b')!=current['table'][current['j']]:
                    issues.append('RNG first transition differs from snapshot slots')
                first_transition=False
    if len(threads)>1 and rows:
        issues.append('RNG snapshot/transition ordering spans multiple threads')
    return list(dict.fromkeys(issues))


def initial_boundary(cases,limits):
    snapshots=[]
    for case,limit in zip(cases,limits):
        rows=sorted((r for f in case[1].values() for r in f['rng-state'] if r['seq']<limit),key=lambda r:r['seq'])
        snapshots.append(rows[0] if rows else None)
    if not any(snapshots): return None
    base={'evidence_sequences':[r['seq'] if r else None for r in snapshots],
          'initialization_origins':[initialization_origin(c,r) for c,r in zip(cases,snapshots)],
          'meaning':'First observed use only, not constructor/seed state. No unrecorded execution is recovered.'}
    if any(r is None or not valid_snapshot(r) for r in snapshots):
        return dict(base,kind='rng-initial-state-unavailable')
    keys=[(r.get('frame'),r.get('mode'),r.get('caller'),r.get('reason'),r.get('epoch')) for r in snapshots]
    if any(k!=keys[0] for k in keys[1:]) or snapshots[0].get('reason')!='first-observed-use':
        return dict(base,kind='rng-first-use-context-different',
                    contexts=[dict(frame=r.get('frame'),mode=r.get('mode'),caller=r.get('caller'),reason=r.get('reason')) for r in snapshots])
    differing=[n for n in range(250) if any(r['table'][n]!=snapshots[0]['table'][n] for r in snapshots[1:])]
    headers=[{k:r[k] for k in ('disabled','i','j')} for r in snapshots]
    changed=bool(differing or any(h!=headers[0] for h in headers[1:]))
    origins=base['initialization_origins']
    verified=all(o and o.get('seed_expansion',{}).get('matches') and o.get('matches_first_use') and
                 (o.get('write_kind')!='rng-copy-after' or
                  (o.get('copy_confirmed') and o.get('initializer_matches_copy_source'))) for o in origins)
    seeds=[o.get('initializer',{}).get('seed') if o else None for o in origins]
    if changed and verified and len(set(seeds))>1:
        base['seed_input_boundary']={
            'kind':'different-seed-inputs-explain-initial-rng-state', 'seeds':seeds,
            'callers':[o['initializer']['caller'] for o in origins],
            'initializer_sequences':[o['initializer']['before_seq'] for o in origins],
            'meaning':'Recorded distinct seed arguments reproduce each full initialized table; observed copy and first-use states match.',
            'remaining_unknown':'Why the seed arguments differ: configuration reader, upstream writer and interventions require separate evidence.',
            'root_cause_confirmed':False}
    return dict(base,kind='rng-state-different-at-first-observed-use' if changed else 'rng-state-equal-at-first-observed-use',
                frame=snapshots[0]['frame'],headers=headers,differing_slot_count=len(differing),
                differing_slots=[dict(index=n,values=[r['table'][n] for r in snapshots]) for n in differing],
                next_step='Trace seeding/loading and state writes before this observation; equal snapshots do not prove equal full game state.')
