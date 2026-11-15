"""Audited OutList to DoList observations; no network delivery identity claimed."""
from bisect import bisect_left, bisect_right
from collections import defaultdict

KINDS = ('input-queue-transfer-before', 'input-queue-transfer-after')


def queued_event(raw):
    if not isinstance(raw, str) or len(raw) != 222:
        return None
    try:
        data = bytes.fromhex(raw)
    except ValueError:
        return None
    if len(data) != 111:
        return None
    return dict(event_type=data[0], executed=data[1],
                house=int.from_bytes(data[2:3], 'little', signed=True),
                event_frame=int.from_bytes(data[3:7], 'little'), payload_hex=data[7:].hex())


def pair_issues(before, after):
    if before is None:
        return ['outbound transfer result lacks retained input']
    issues = []
    if (before['seq'] >= after['seq'] or any(before.get(k) != after.get(k)
            for k in ('thread', 'name', 'frame', 'event_seq'))):
        issues.append('invalid outbound transfer input/result link')
    for row in (before, after):
        for field, maximum in (('queue_head', 127), ('queue_count', 128),
                               ('destination_tail', 16383), ('destination_count', 16384)):
            if type(row.get(field)) is not int or not 0 <= row[field] <= maximum:
                issues.append('invalid outbound transfer '+field)
    source = queued_event(before.get('queued_event_hex'))
    changed = queued_event(after.get('queued_event_hex'))
    if source is None or changed is None:
        issues.append('invalid outbound transfer event snapshot')
    delay = before.get('scheduled_delay'); house = before.get('scheduled_house')
    schedule = before.get('scheduled_frame') if 'scheduled_frame' in before else (
        (before['frame']+delay)&0xffffffff if type(before.get('frame')) is int and type(delay) is int else None)
    if (type(schedule) is not int or not 0 <= schedule <= 0xffffffff or
            ('scheduled_frame' not in before and (type(delay) is not int or not 0<=delay<=0xffffffff)) or
            type(house) is not int or not -128 <= house <= 127 or
            type(before.get('frame')) is not int):
        issues.append('invalid outbound transfer scheduling inputs')
    if issues:
        return issues
    expected = dict(source, event_frame=schedule,
                    house=house, executed=source['executed'] & 254)
    if changed != expected:
        issues.append('outbound scheduling rewrite differs from audited inputs')
    if before['queue_count'] < 1:
        issues.append('outbound transfer began with empty queue')
    if after.get('observation_point') == 'dequeue-join':
        if (before['destination_count'] >= 16384 or
                after['queue_count'] != before['queue_count']-1 or
                after['queue_head'] != (before['queue_head']+1) % 128 or
                after['destination_count'] != before['destination_count']+1 or
                after['destination_tail'] != (before['destination_tail']+1) % 16384):
            issues.append('inconsistent outbound transfer queue transition')
        if queued_event(after.get('destination_event_hex')) != expected:
            issues.append('outbound destination snapshot differs from scheduled event')
    elif after.get('observation_point') == 'loop-exit':
        if (before['destination_count'] != 16384 or
                any(before[k] != after[k] for k in ('queue_count', 'queue_head',
                    'destination_count', 'destination_tail')) or
                after.get('destination_event_hex') is not None):
            issues.append('outbound transfer exit does not establish capacity bypass')
    else:
        issues.append('unknown outbound transfer result point')
    return issues


def summarize(cases, limits):
    results = []
    for case, limit in zip(cases, limits):
        meta, frames = case[0], case[1]
        inputs = {}; rows = []; issues = []; consumed = set()
        dispatch = defaultdict(list); enqueues = defaultdict(list); storage_dispatch=defaultdict(list)
        slot_writes=defaultdict(list)
        key = lambda r: tuple(r.get(k) for k in ('event_type', 'house', 'event_frame', 'payload_hex'))
        for frame in frames.values():
            for event in frame.get('event-enter', []):
                if event['seq'] < limit:
                    dispatch[key(event)].append(event)
                    storage=event.get('event_storage') or {}
                    if (storage.get('queue')=='DoList' and type(storage.get('slot')) is int
                            and 0<=storage['slot']<16384 and not storage.get('read_error')):
                        storage_dispatch[(key(event),storage['slot'])].append(event)
            for event in frame.get('input-queue-result', []):
                parsed = queued_event(event.get('queued_event_hex'))
                if parsed and event['seq'] < limit and event.get('queue_delta_indicates_enqueue') is True:
                    enqueues[tuple(parsed.items())].append(event)
        for index in (dispatch, enqueues,storage_dispatch):
            for values in index.values():
                values.sort(key=lambda r:r['seq'])
        dispatch_seqs = {k:[r['seq'] for r in v] for k,v in dispatch.items()}
        enqueue_seqs = {k:[r['seq'] for r in v] for k,v in enqueues.items()}
        storage_seqs={k:[r['seq'] for r in v] for k,v in storage_dispatch.items()}
        observations = sorted((r for f in frames.values() for kind in KINDS
            for r in f.get(kind, []) if r['seq'] < limit), key=lambda r:r['seq'])
        all_inputs={r['seq']:r for r in observations if r['kind']==KINDS[0]}
        for row in observations:
            before=all_inputs.get(row.get('before_seq'))
            if row['kind']==KINDS[1] and before and not pair_issues(before,row) and row.get('observation_point')=='dequeue-join':
                slot_writes[before['destination_tail']].append(row['seq'])
        for row in observations:
            if row['kind'] == KINDS[0]:
                inputs[row['seq']] = row
                continue
            before = inputs.get(row.get('before_seq'))
            problems = pair_issues(before, row)
            if row.get('before_seq') in consumed:
                problems.append('duplicate outbound transfer result')
            consumed.add(row.get('before_seq'))
            source = queued_event((before or {}).get('queued_event_hex'))
            scheduled = queued_event(row.get('destination_event_hex'))
            origins = []; matches = []; origin_count = match_count = slot_count = 0; slots = []
            if not problems and source is not None:
                k = tuple(source.items()); values = enqueues.get(k, [])
                origin_count = bisect_left(enqueue_seqs.get(k, []), before['seq'])
                origins = values[max(0,origin_count-20):origin_count]
                if scheduled is not None:
                    k = key(scheduled); values = dispatch.get(k, [])
                    begin=bisect_right(dispatch_seqs.get(k, []), row['seq'])
                    match_count=len(values)-begin
                    matches = values[begin:begin+20]
                    slot=before['destination_tail']; values=storage_dispatch.get((k,slot),[])
                    seqs=storage_seqs.get((k,slot),[])
                    writes=slot_writes.get(slot,[])
                    next_write=bisect_right(writes,row['seq'])
                    end=bisect_left(seqs,writes[next_write]) if next_write<len(writes) else len(seqs)
                    begin=bisect_right(seqs,row['seq']);slot_count=max(0,end-begin)
                    slots=[r['seq'] for r in values[begin:min(end,begin+20)]]
            classification = ('transfer-outcome-not-established' if problems else
                'destination-capacity-blocked' if row['observation_point']=='loop-exit' else
                'transferred-to-local-dispatch-queue')
            rows.append(dict(classification=classification, before_seq=(before or {}).get('seq'),
                after_seq=row['seq'], frame=row.get('frame'), evidence_issues=problems,
                original_event=source, scheduled_event=scheduled,
                enqueue_candidate_count=origin_count, enqueue_candidates=[r['seq'] for r in origins],
                dispatch_candidate_count=match_count, dispatch_candidates=[r['seq'] for r in matches],
                matching_storage_candidates=slots,
                matching_storage_candidate_count=slot_count,
                candidate_scope='Time/full-content candidates; storage candidates also require the same local slot before its next observed transfer write. Unobserved writers and repeated commands prevent unique identity proof.',
                network_delivery_proven=False))
            issues.extend(problems)
        for seq, row in inputs.items():
            if seq not in consumed:
                problem='outbound transfer has no result retained before analysis boundary'
                issues.append(problem)
                rows.append(dict(classification='transfer-outcome-not-established',before_seq=seq,
                    after_seq=None,frame=row.get('frame'),evidence_issues=[problem],
                    original_event=queued_event(row.get('queued_event_hex')),scheduled_event=None,
                    enqueue_candidates=[],dispatch_candidates=[],network_delivery_proven=False))
        results.append(dict(client=meta.get('client_id'),observations=rows,issues=issues,
            analysis_boundary='all-retained-records' if limit==float('inf') else 'before-first-differing-crc',
            scope='Selected audited OutList scheduling/serialization paths only. Buffer preparation and local queue transfer do not establish socket transmission or remote receipt.'))
    return results
