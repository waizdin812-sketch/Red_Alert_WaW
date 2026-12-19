"""Cross-client flight evidence analysis. Never infers a root cause from CRC alone."""
import argparse
import json
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path
if __package__:
    from .re_input_queue_transfer import KINDS as QUEUE_TRANSFER_KINDS, queued_event, summarize as queue_transfers
    from .re_association_evidence import KINDS as ASSOCIATION_KINDS, summarize as association_summary, assignment_origins
    from .re_damage_evidence import DamageLinks, damage_context, damage_summary, area_context
    from .re_event_payload import decode_event
    from .re_mission_evidence import KINDS as MISSION_KINDS, mission_summary, compare_missions, queued_mission_origins
    from .re_target_policy_evidence import KINDS as POLICY_KINDS, summarize as policy_summary
    from .re_target_timer import validate as timer_validate
    from .re_object_identity import KINDS as ID_KINDS, summarize as id_summary, command_origins
    from .re_object_destruction import KINDS as DESTRUCTION_KINDS, summarize as destruction_summary
    from .re_invalidation_evidence import KINDS as INVALIDATION_KINDS, summarize as invalidation_summary
    from .re_invalidation_context import KINDS as NOTIFY_KINDS, summarize as notification_summary, damage_origins
    from .re_rng_evidence import valid_snapshot, validate_links, initial_boundary, validate_initialization
    from .re_seed_artifact import seed_artifact_evidence
    from .re_difference_inventory import KINDS as PRODUCTION_KINDS, inventory
    from .re_history_summary import compare_summaries
    from .re_production_evidence import compare_production
    from .re_production_write_evidence import KINDS as PRODUCTION_WRITE_KINDS, compare_writes
else:
    from re_input_queue_transfer import KINDS as QUEUE_TRANSFER_KINDS, queued_event, summarize as queue_transfers
    from re_association_evidence import KINDS as ASSOCIATION_KINDS, summarize as association_summary, assignment_origins
    from re_damage_evidence import DamageLinks, damage_context, damage_summary, area_context
    from re_event_payload import decode_event
    from re_mission_evidence import KINDS as MISSION_KINDS, mission_summary, compare_missions, queued_mission_origins
    from re_target_policy_evidence import KINDS as POLICY_KINDS, summarize as policy_summary
    from re_target_timer import validate as timer_validate
    from re_object_identity import KINDS as ID_KINDS, summarize as id_summary, command_origins
    from re_object_destruction import KINDS as DESTRUCTION_KINDS, summarize as destruction_summary
    from re_invalidation_evidence import KINDS as INVALIDATION_KINDS, summarize as invalidation_summary
    from re_invalidation_context import KINDS as NOTIFY_KINDS, summarize as notification_summary, damage_origins
    from re_rng_evidence import valid_snapshot, validate_links, initial_boundary, validate_initialization
    from re_seed_artifact import seed_artifact_evidence
    from re_difference_inventory import KINDS as PRODUCTION_KINDS, inventory
    from re_history_summary import compare_summaries
    from re_production_evidence import compare_production
    from re_production_write_evidence import KINDS as PRODUCTION_WRITE_KINDS, compare_writes


def filter_predicate(op,left,right):
    if type(left) is not int or type(right) is not int or not (0<=left<=0xffffffff and 0<=right<=0xffffffff):
        raise ValueError('invalid predicate operand')
    if op=='eq': return left==right
    if op=='ne': return left!=right
    if op=='and-zero': return left&right==0
    if op=='signed-le':
        signed=lambda x:x if x<0x80000000 else x-0x100000000
        return signed(left)<=signed(right)
    raise ValueError('unknown predicate')


def queue_check_issues(row):
    issues=[]
    count=row.get('queue_count');tail=row.get('queue_tail')
    if (type(count) is not int or not 0<=count<=128 or
            type(tail) is not int or not 0<=tail<128 or
            type(row.get('accepted_by_capacity')) is not bool or
            row.get('accepted_by_capacity')!=(count<128)):
        issues.append('invalid input queue capacity check')
    if 'attempted_event_hex' in row and queued_event(row['attempted_event_hex']) is None:
        issues.append('invalid attempted event snapshot')
    return issues


def queue_pair_issues(source,row):
    issues=[]
    if (source is None or source['seq']>=row['seq'] or
            any(source.get(k)!=row.get(k) for k in ('name','thread','frame','event_seq'))):
        issues.append('invalid input queue check/result link')
    elif (source.get('queue_count')!=row.get('queue_count_before') or
          source.get('queue_tail')!=row.get('queue_tail_before')):
        issues.append('input queue snapshot changed before handler entry')
    if type(row.get('queue_delta_indicates_enqueue')) is not bool:
        issues.append('invalid input queue outcome')
    if 'return_value' in row and (type(row['return_value']) is not bool or
            row['return_value'] is not row.get('queue_delta_indicates_enqueue')):
        issues.append('input queue return disagrees with observed enqueue result')
    before=row.get('queue_count_before');after=row.get('queue_count_after')
    delta=row.get('queue_count_delta');tail=row.get('queue_tail_before');tail_after=row.get('queue_tail_after')
    valid=(all(type(v) is int for v in (before,after,delta,tail,tail_after)) and
           0<=before<=128 and 0<=after<=128 and 0<=tail<128 and 0<=tail_after<128 and after-before==delta)
    if not valid:
        issues.append('inconsistent input queue result')
    else:
        expected=before<128 and delta==1 and tail_after==(tail+1)%128
        if row.get('queue_delta_indicates_enqueue')!=expected:
            issues.append('inconsistent input queue result')
        if not expected and (delta!=0 or tail_after!=tail):
            issues.append('unexplained input queue transition')
    raw=row.get('queued_event_hex');parsed=queued_event(raw)
    if row.get('queue_delta_indicates_enqueue') is not (raw is not None):
        issues.append('input queue event snapshot does not match enqueue result')
    if raw is not None and parsed is None: issues.append('invalid queued event snapshot')
    if source and parsed and 'attempted_event_hex' in source:
        attempted=queued_event(source['attempted_event_hex'])
        if attempted is not None and attempted!=parsed:
            issues.append('queued event differs from attempted event')
    return issues


def load_case(path):
    path=Path(path)
    meta=json.loads((path/'manifest.json').read_text(encoding='utf-8'))
    kinds=('rng','rng-state','rng-init-before','rng-init-after','rng-copy-before','rng-copy-after',
           'seed-write-before','seed-write-after','damage-enter','damage-leave','damage-branch','rng-range-result','area-enter','area-leave',
           'crc','object-input','object-contribution','event-enter','event-leave',
           'event-branch','event-call-input','factory-enter','factory-check','factory-leave',
           'input-queue-check','input-queue-result',
           'field-write-before','field-write-after','writer-enter','writer-leave',
           'mission-timer-before','mission-timer-after') + MISSION_KINDS + POLICY_KINDS + ID_KINDS + DESTRUCTION_KINDS + INVALIDATION_KINDS + NOTIFY_KINDS + ASSOCIATION_KINDS
    kinds += PRODUCTION_KINDS
    kinds += PRODUCTION_WRITE_KINDS
    kinds += QUEUE_TRANSFER_KINDS
    frames=defaultdict(lambda: {k:[] for k in kinds})
    mismatches=[]
    issues=[]
    retention=meta.get('retention',{})
    rotated=retention.get('detail',{}).get('evicted_rows',0)>0
    previous=(meta.get('retained_first_seq') or 1)-1 if rotated else 0
    if rotated: issues.append('rolling retention: earlier detail evicted; context may begin inside a call')
    if retention.get('detail',{}).get('oversized_rows'): issues.append('oversized detail records omitted')
    previous_crc_frame=None
    count=0
    event_stacks=defaultdict(list)
    branch_inputs={}
    input_queue_checks={}
    factories={}
    writes={}
    seed_writes={}
    writers={}
    damage_links=DamageLinks(meta.get('damage_capture',False),meta.get('area_capture',False))
    with (path/'events.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            if not line.strip(): continue
            row=json.loads(line)
            if row['seq']!=previous+1: issues.append('sequence gap')
            previous=row['seq']
            count+=1
            kind=row['kind']
            if kind=='fixture-intervention': meta['observed_test_intervention']=True
            damage_links.consume(row)
            if kind=='writer-enter': writers[row['seq']]={'row':row,'writes':0}
            if kind=='writer-leave':
                entry=writers.pop(row.get('writer_seq'),None)
                if entry is None or entry['row'].get('thread')!=row.get('thread') or entry['writes']!=row.get('observed_writes'):
                    issues.append('invalid writer return link')
            if kind=='field-write-before' and row.get('writer_seq') is not None:
                entry=writers.get(row['writer_seq'])
                if entry is None or any(entry['row'].get(k)!=row.get(k) for k in ('thread','pointer','candidate_id','vtable')):
                    issues.append('invalid writer entry link')
                else: entry['writes']+=1
            if kind=='field-write-before': writes[row['seq']]=row
            if kind=='field-write-after':
                source=writes.pop(row.get('before_seq'),None)
                if source is None or any(source.get(k)!=row.get(k) for k in ('thread','pointer','candidate_id','offset')):
                    issues.append('invalid field write pair')
                elif row.get('actual_value')!=source.get('proposed_value'):
                    issues.append('field write confirmation differs from proposed value')
            if kind=='seed-write-before':
                seed_writes[row['seq']]=row
            if kind=='seed-write-after':
                source=seed_writes.pop(row.get('before_seq'),None)
                if source is None or source.get('thread')!=row.get('thread'):
                    issues.append('invalid seed write pair')
                elif source.get('proposed_value')!=row.get('actual_value'):
                    issues.append('seed write confirmation differs from proposed value')
            if kind=='event-call-input': branch_inputs[row['seq']]=row
            if kind=='input-queue-check':
                input_queue_checks[row['seq']]=row
                issues.extend(queue_check_issues(row))
            if kind=='input-queue-result':
                source=input_queue_checks.pop(row.get('queue_check_seq'),None)
                issues.extend(queue_pair_issues(source,row))
            if kind=='factory-enter':
                source=branch_inputs.get(row.get('input_seq'))
                if source is None or any(source.get(k)!=row.get(k) for k in ('thread','event_seq')):
                    issues.append('invalid factory call input')
                factories[row['seq']]=row
            elif kind in ('factory-check','factory-leave'):
                source=factories.get(row.get('factory_seq'))
                if source is None or any(source.get(k)!=row.get(k) for k in ('thread','event_seq')):
                    issues.append('invalid factory context')
                if kind=='factory-check':
                    if source is None or source.get('input_seq')!=row.get('input_seq'):
                        issues.append('invalid factory input link')
                    try:
                        expected=filter_predicate(row.get('op'),row.get('left'),row.get('right'))
                        if type(row.get('rejects_candidate')) is not bool or expected!=row['rejects_candidate']:
                            issues.append('invalid factory predicate')
                    except ValueError: issues.append('invalid factory predicate')
                if kind=='factory-leave': factories.pop(row.get('factory_seq'),None)
            if kind=='event-branch':
                source=branch_inputs.pop(row.get('input_seq'),None)
                if source is None or any(source.get(k)!=row.get(k) for k in ('thread','event_seq','name','virtual_method')):
                    issues.append('invalid branch input/return link')
            if kind=='event-enter':
                stack=event_stacks[row.get('thread')]
                if row.get('parent_event_seq')!=(stack[-1] if stack else None):
                    issues.append('invalid event parent context')
                stack.append(row['seq'])
            elif kind=='event-leave':
                stack=event_stacks[row.get('thread')]
                if not stack or stack[-1]!=row.get('event_seq'):
                    issues.append('invalid event return context')
                else: stack.pop()
            elif 'event_seq' in row:
                stack=event_stacks[row.get('thread')]
                if row.get('event_seq')!=(stack[-1] if stack else None):
                    issues.append('invalid active event context')
            if row['kind']=='crc':
                if previous_crc_frame is not None and row['frame']<previous_crc_frame:
                    issues.append('frame reset; separate match/load epochs required')
                previous_crc_frame=row['frame']
            if row['kind'] in kinds: frames[row['frame']][row['kind']].append(row)
            if row['kind']=='mismatch': mismatches.append(row)
    if count!=meta.get('rows') or previous!=meta.get('last_seq',previous): issues.append('manifest count mismatch')
    if meta.get('status')=='stopped' and any(event_stacks.values()):
        issues.append('capture stopped inside event dispatch')
    if meta.get('status')=='stopped' and branch_inputs:
        issues.append('capture stopped inside observed virtual call')
    if meta.get('status')=='stopped' and factories:
        issues.append('capture stopped inside factory lookup')
    if meta.get('status') in ('stopped','mismatch-frozen') and input_queue_checks:
        issues.append('capture stopped inside input queue handler')
    if writes: issues.append('unconfirmed field write')
    if seed_writes: issues.append('unconfirmed seed write')
    if writers and meta.get('status')=='stopped': issues.append('capture stopped inside writer function')
    issues.extend(damage_links.finish(meta.get('status')))
    issues.extend(validate_links(frames,meta.get('profile') in ('359-rng-crc-events-v9','359-rng-crc-events-v10','359-rng-crc-events-v11-damage','359-rng-crc-events-v12-area-damage','359-rng-crc-events-v13-production')))
    issues.extend(validate_initialization(frames))
    issues.extend(mission_summary((meta,frames))['issues'])
    policy_rows=sorted((r for f in frames.values() for kind in MISSION_KINDS+POLICY_KINDS
                        for r in f[kind]),key=lambda r:r['seq'])
    issues.extend(policy_summary(policy_rows)['issues'])
    timer_rows=sorted((r for f in frames.values() for kind in ('mission-timer-before','mission-timer-after')
                       for r in f[kind]),key=lambda r:r['seq'])
    issues.extend(timer_validate(timer_rows)['issues'])
    id_rows=sorted((r for f in frames.values() for kind in ID_KINDS for r in f[kind]),key=lambda r:r['seq'])
    issues.extend(id_summary(id_rows)['issues'])
    destruction_rows=sorted((r for f in frames.values() for kind in DESTRUCTION_KINDS for r in f[kind]),key=lambda r:r['seq'])
    issues.extend(destruction_summary(destruction_rows)['issues'])
    invalidation_rows=sorted((r for f in frames.values() for kind in INVALIDATION_KINDS for r in f[kind]),key=lambda r:r['seq'])
    issues.extend(invalidation_summary(invalidation_rows)['issues'])
    issues.extend(association_summary(sorted((r for f in frames.values()
        for kind in ASSOCIATION_KINDS+('field-write-before','field-write-after') for r in f[kind]),
        key=lambda r:r['seq']))['issues'])
    notification_rows=sorted((r for f in frames.values() for kind in NOTIFY_KINDS+INVALIDATION_KINDS+ASSOCIATION_KINDS+('rng','rng-range-result')
                              for r in f[kind]),key=lambda r:r['seq'])
    issues.extend(notification_summary(notification_rows)['issues'])
    issues.extend(assignment_origins((meta,frames))['issues'])
    issues.extend(queue_transfers([(meta,frames)],[float('inf')])[0]['issues'])
    return meta,frames,mismatches,issues


def event_context(case,row):
    """Local sequence links are evidence references, never cross-client identities."""
    if row is None or row.get('event_seq') is None: return None
    events={r['seq']:r for frame in case[1].values() for r in frame['event-enter']}
    ordinals={seq:n for n,seq in enumerate(sorted(events))}
    chain=[]
    cursor=row['event_seq']
    seen=set()
    while cursor is not None:
        if cursor in seen or cursor not in events:
            return {'link_error':cursor,'chain':chain}
        seen.add(cursor)
        event=events[cursor]
        chain.append({**{k:event.get(k) for k in ('seq','frame','event_type','house','event_frame','caller','payload_hex')},
                      'dispatch_ordinal':ordinals[cursor],
                      'decoded_payload':decode_event(event,case[0])})
        cursor=event.get('parent_event_seq')
    chain.reverse()
    return {'chain':chain,'meaning':'Observed synchronous call nesting only; opaque payload and temporal nesting do not prove causation.'}


def event_boundary(cases,limits,issues):
    logs=[sorted((r for f in c[1].values() for r in f['event-enter'] if r['seq']<limit),key=lambda r:r['seq'])
          for c,limit in zip(cases,limits)]
    if any(len({r.get('thread') for r in log})>1 for log in logs):
        issues.append('event dispatch executes on multiple threads; ordinal alignment uncertain')
    fields=('frame','event_type','house','event_frame','caller')
    for ordinal in range(max(map(len,logs),default=0)):
        rows=[log[ordinal] if ordinal<len(log) else None for log in logs]
        values=[{k:r.get(k) for k in fields} if r else None for r in rows]
        headers_equal=all(v==values[0] for v in values[1:])
        decoded=[decode_event(r,c[0]) if r else None for c,r in zip(cases,rows)]
        if any(d and d['status']=='invalid-payload' for d in decoded): issues.append('invalid event payload')
        if headers_equal:
            if not all(d and d['status']=='decoded' for d in decoded):
                # Keep opaque bytes as evidence, but never promote them to a
                # semantic command difference.  Previously this `continue`
                # silently discarded the only pre-CRC clue for an unknown
                # event type or an unsupported variant.
                raw_payloads=[r.get('payload_hex') if r else None for r in rows]
                if all(value==raw_payloads[0] for value in raw_payloads[1:]):
                    continue
                differing=[]
                for offset in range(max((len(value or '') for value in raw_payloads),default=0)//2):
                    values_at=[value[offset*2:offset*2+2] if value is not None else None
                               for value in raw_payloads]
                    if len(set(values_at))>1:
                        differing.append(offset)
                issues.append('event payload differs with incomplete semantic decoder')
                return {'kind':'event-payload-opaque-divergence','ordinal':ordinal,
                        'values':values,'decoded_payloads':decoded,
                        'payload_diff_offsets':differing[:256],
                        'evidence_sequences':[r['seq'] if r else None for r in rows],
                        'meaning':'Raw event bytes differ before the CRC boundary, but the event variant is not fully decoded; padding or unused bytes may be involved. Root cause remains unknown.'}
            fields_values=[d['fields'] for d in decoded]
            if all(v==fields_values[0] for v in fields_values[1:]): continue
        for row in rows:
            if row is None: continue
            name=row.get('caller',{}).get('module')
            hashes=[c[0].get('module_hashes',{}).get(name) for c in cases]
            if name is None or None in hashes or len(set(hashes))!=1:
                issues.append('event caller module identity missing/different')
        return {'kind':'event-payload-input-divergence' if headers_equal else 'event-dispatch-order-or-header-divergence','ordinal':ordinal,
                'values':values,'evidence_sequences':[r['seq'] if r else None for r in rows],
                'decoded_payloads':decoded,
                'meaning':'Dispatch order/header or verified consumed payload differs before the CRC boundary. Queue origin and upstream cause remain unproven.'}
    return None


def input_queue_evidence(cases,limits):
    """Report selected enqueue attempts; content matches are not delivery IDs."""
    result=[]
    for case,limit in zip(cases,limits):
        meta,frames=case[0],case[1]
        checks={r['seq']:r for frame in frames.values() for r in frame['input-queue-check'] if r['seq']<limit}
        dispatch_index=defaultdict(list)
        key=lambda r:tuple(r.get(k) for k in ('event_type','house','event_frame','payload_hex'))
        for event in sorted((r for f in frames.values() for r in f['event-enter'] if r['seq']<limit),key=lambda r:r['seq']):
            dispatch_index[key(event)].append(event)
        sequences={k:[r['seq'] for r in v] for k,v in dispatch_index.items()}
        rows=[];paired=set()
        outcomes=sorted((r for f in frames.values() for r in f['input-queue-result'] if r['seq']<limit),key=lambda r:r['seq'])
        for row in outcomes:
            check=checks.get(row.get('queue_check_seq'));parsed=queued_event(row.get('queued_event_hex'))
            problems=queue_pair_issues(check,row)+(queue_check_issues(check) if check else [])
            if row.get('queue_check_seq') in paired: problems.append('duplicate input queue result')
            paired.add(row.get('queue_check_seq'))
            matches=[]
            if parsed and not problems and row.get('queue_delta_indicates_enqueue') is True:
                k=key(parsed);candidates=dispatch_index.get(k,[])
                matches=candidates[bisect_right(sequences.get(k,[]),row['seq']):]
            if problems: classification='queue-outcome-not-established'
            elif check['accepted_by_capacity'] is False and row.get('queue_count_delta')==0:
                classification='rejected-at-observed-capacity-check'
            elif row.get('queue_delta_indicates_enqueue') is True and matches:
                classification='local-queue-entry-matched-to-dispatch'
            elif row.get('queue_delta_indicates_enqueue') is True:
                classification='queue-growth-without-matching-dispatch-before-crc'
            else: classification='queue-outcome-not-established'
            rows.append(dict(classification=classification,check_seq=row.get('queue_check_seq'),
                result_seq=row['seq'],frame=row['frame'],name=row.get('name'),evidence_issues=problems,
                queue_count_before=row.get('queue_count_before'),queue_count_after=row.get('queue_count_after'),
                queue_count_delta=row.get('queue_count_delta'),accepted_by_capacity=(check or {}).get('accepted_by_capacity'),
                attempted_event=queued_event((check or {}).get('attempted_event_hex')),queued_event=parsed,
                dispatch_match_count=len(matches),
                dispatch_link_status='content-candidates-only' if matches else 'no-content-candidate',
                matching_dispatches=[dict(seq=e['seq'],frame=e['frame'],event_type=e['event_type']) for e in matches[:20]],
                scope='Selected cancel/produce paths and general enqueue helper only. Local queue evidence and later exact-content candidates do not prove unique identity, network delivery or root cause.'))
        for seq,check in checks.items():
            if seq not in paired:
                rows.append(dict(classification='queue-outcome-not-established',check_seq=seq,result_seq=None,
                    frame=check['frame'],name=check.get('name'),queue_count_before=check.get('queue_count'),
                    queue_count_after=None,accepted_by_capacity=check.get('accepted_by_capacity'),
                    attempted_event=queued_event(check.get('attempted_event_hex')),matching_dispatches=[],
                    evidence_issues=['No paired result retained before the analysis boundary.']))
        result.append(dict(client=meta.get('client_id'),observations=sorted(rows,key=lambda r:r.get('check_seq') or r['result_seq']),
            analysis_boundary='before-first-differing-crc' if limit!=float('inf') else 'all-retained-records',
            absence_meaning='No selected UI queue observation was retained within this analysis boundary; this does not prove no UI attempt occurred.'))
    return result


def event_branch_boundary(cases,limits,issues):
    logs=[sorted((r for f in c[1].values() for r in f['event-branch'] if r['seq']<limit),key=lambda r:r['seq'])
          for c,limit in zip(cases,limits)]
    for ordinal in range(max(map(len,logs),default=0)):
        rows=[log[ordinal] if ordinal<len(log) else None for log in logs]
        if any(r is None for r in rows):
            return {'kind':'event-branch-count-divergence','ordinal':ordinal,
                    'meaning':'Different observed branch count; command/call alignment is not established.'}
        contexts=[event_context(c,r) for c,r in zip(cases,rows)]
        # Only compare paths within the same recorded command header and known payload.
        command_keys=[]
        for context in contexts:
            chain=context.get('chain',[]) if context else []
            if not chain or context.get('link_error'):
                command_keys.append(None)
                continue
            keys=[]
            for event in chain:
                decoded=event['decoded_payload']
                if decoded['status']!='decoded':
                    keys=None
                    break
                keys.append({k:event[k] for k in ('frame','event_type','house','event_frame','dispatch_ordinal')}
                            | {'fields':decoded['fields']})
            command_keys.append(keys)
        values=[{k:r.get(k) for k in ('site','name','predicate_nonzero','next_path','virtual_method')} for r in rows]
        if all(v==values[0] for v in values[1:]): continue
        if any(k is None for k in command_keys) or any(k!=command_keys[0] for k in command_keys[1:]):
            issues.append('branch command identity unknown/different')
        for r,c in zip(rows,cases):
            if r.get('predicate_nonzero')!=(r.get('value')!=0): issues.append('invalid branch predicate')
            for identity in (r.get('site'),r.get('virtual_method')):
                name=(identity or {}).get('module')
                hashes=[x[0].get('module_hashes',{}).get(name) for x in cases]
                if name is None or None in hashes or len(set(hashes))!=1:
                    issues.append('branch module identity missing/different')
        return {'kind':'event-branch-input-divergence','ordinal':ordinal,'values':values,
                'raw_values':[r['value'] for r in rows],
                'evidence_sequences':[r['seq'] for r in rows],'event_contexts':contexts,
                'meaning':'Observed predicate or virtual target sampled before the call differs. Input/return links identify the observation pair; predicate predicts the verified branch path. Upstream inputs/writers remain unproven.'}
    return None


def writer_guard(entry):
    """Predicate implied by verified original code, not an observed branch hit."""
    if not entry: return None
    f=entry.get('fields',{})
    if entry.get('name')=='GoOnline' and all(k in f for k in ('has_power','blocker_504')):
        permits=f['has_power']==0 and f['blocker_504']==0
        reason='has_power == 0 AND blocker_504 == 0'
    elif entry.get('name')=='GoOffline' and all(k in f for k in ('has_power','type_power_ee4','type_flag_1573')):
        power=f['type_power_ee4']
        power=power if power<0x80000000 else power-0x100000000
        permits=f['has_power']!=0 and (power>0 or f['type_flag_1573']!=0)
        reason='has_power != 0 AND (signed type_power_ee4 > 0 OR type_flag_1573 != 0)'
    else: return None
    return {'predicted_permits_write':permits,'predicate':reason,
            'scope':'Entry snapshot and verified file instructions; concurrent changes/runtime patches remain unobserved.'}


def writer_evidence(case,consumer):
    """Local address+ID correlation, not proof of object lifetime or complete writers."""
    if consumer.get('name')!='power-state-660' or not consumer.get('pointer'): return None
    before={r['seq']:r for f in case[1].values() for r in f['field-write-before']}
    candidates=[]
    for f in case[1].values():
        for after in f['field-write-after']:
            source=before.get(after.get('before_seq'))
            if source is None or after['seq']>=consumer['seq']: continue
            if source['seq']>=after['seq'] or any(source.get(k)!=after.get(k) for k in ('pointer','candidate_id','offset','thread')): continue
            if source.get('proposed_value')!=after.get('actual_value'): continue
            if any(after.get(k)!=consumer.get(k) for k in ('pointer','candidate_id')) or after.get('offset')!=0x660: continue
            if source.get('vtable')!=consumer.get('vtable'): continue
            candidates.append((after,source))
    if not candidates: return {'status':'no-observed-writer','meaning':'Capture does not cover all writes or initialization.'}
    after,source=max(candidates,key=lambda pair:pair[0]['seq'])
    entries={r['seq']:r for f in case[1].values() for r in f.get('writer-enter',[])}
    entry=entries.get(source.get('writer_seq'))
    return {'status':'last-observed-write','write_before_seq':source['seq'],'write_after_seq':after['seq'],
            'writer':source['name'],'site':source['site'],'frame':source['frame'],
            'caller':source.get('caller'),'writer_entry':entry,'entry_guard':writer_guard(entry),
            'old_value':source['old_value'],'proposed_value':source['proposed_value'],
            'confirmed_value':after['actual_value'],'consumer_value':consumer['left'],
            'matches_consumer':after['actual_value']==consumer['left'],
            'event_context':event_context(case,source),
            'meaning':'Same local address, candidate ID and vtable; last observed confirmed write only. Unobserved writes and object reuse remain possible.'}


def factory_boundary(cases,limits,issues):
    logs=[sorted((r for f in c[1].values() for r in f['factory-check'] if r['seq']<limit),key=lambda r:r['seq'])
          for c,limit in zip(cases,limits)]
    for ordinal in range(max(map(len,logs),default=0)):
        rows=[log[ordinal] if ordinal<len(log) else None for log in logs]
        if any(r is None for r in rows):
            return {'kind':'factory-check-count-divergence','ordinal':ordinal,
                    'meaning':'Factory traversal/branch coverage differs; no field writer established.'}
        fields=('index','candidate_id','vtable','site','name','left','right','op','rejects_candidate')
        values=[{k:r.get(k) for k in fields} for r in rows]
        if all(v==values[0] for v in values[1:]): continue
        contexts=[event_context(c,r) for c,r in zip(cases,rows)]
        keys=[]
        for context in contexts:
            chain=context.get('chain',[]) if context else []
            key=[]
            for e in chain:
                if e['decoded_payload']['status']!='decoded': key=None; break
                key.append({k:e[k] for k in ('dispatch_ordinal','frame','event_type','house','event_frame')}
                           | {'fields':e['decoded_payload']['fields']})
            keys.append(key if chain else None)
        if any(k is None for k in keys) or any(k!=keys[0] for k in keys[1:]):
            issues.append('factory command identity unknown/different')
        for row in rows:
            for identity in (row.get('site'),row.get('vtable')):
                name=(identity or {}).get('module')
                hashes=[c[0].get('module_hashes',{}).get(name) for c in cases]
                if name is None or None in hashes or len(set(hashes))!=1:
                    issues.append('factory module identity missing/different')
        aligned=all(all(r.get(k)==rows[0].get(k) for k in ('index','candidate_id','vtable','site','name')) for r in rows[1:])
        return {'kind':'factory-filter-input-divergence' if aligned else 'factory-traversal-or-identity-divergence',
                'ordinal':ordinal,'values':values,'event_contexts':contexts,
                'preceding_writes':[writer_evidence(c,r) for c,r in zip(cases,rows)],
                'evidence_sequences':[r['seq'] for r in rows],
                'meaning':'Observed factory-filter operands differ. Rejection is predicted from the verified instruction; object lifetime identity and upstream writers remain to verify.'}
    return None

def object_boundary(cases,common,end,issues):
    """Match traversal positions first; don't align unrelated objects by raw pointers."""
    for frame in (f for f in common if f<=end):
        crcs=[c[1][frame]['crc'] for c in cases]
        if len({len(rows) for rows in crcs})!=1: continue
        ordinal=next((i for i in range(len(crcs[0])) if any(r[i]['crc']!=crcs[0][i]['crc'] for r in crcs[1:])),len(crcs[0])-1)
        limits=[r[ordinal]['seq'] if frame==end else float('inf') for r in crcs]
        maps=[]
        inputs=[]
        for case,limit in zip(cases,limits):
            by_key={}
            for row in case[1][frame]['object-contribution']:
                if row['seq']>=limit: continue
                key=(row['call'],row['collection'],row['index'])
                if key in by_key: issues.append('duplicate object traversal key')
                by_key[key]=row
            maps.append(by_key)
            inputs.append({r['seq']:r for r in case[1][frame]['object-input'] if r['seq']<limit})
        # Key iteration is traversal order (call, set1/set2/set3, index), not code addresses.
        for key in sorted(set.union(*(set(m) for m in maps))):
            rows=[m.get(key) for m in maps]
            if any(r is None for r in rows):
                return {'kind':'object-traversal-count-divergence','frame':frame,'key':key,
                        'meaning':'Different collection traversal or missing observations; writer not established.'}
            sources=[m.get(r['input_seq']) for m,r in zip(inputs,rows)]
            if any(s is None for s in sources):
                issues.append('missing object input/contribution link')
                continue
            ids=[(r['object_id'],s['vtable']) for r,s in zip(rows,sources)]
            if any(i!=ids[0] for i in ids[1:]):
                return {'kind':'object-identity-or-order-divergence','frame':frame,'key':key,
                        'identities':ids,'meaning':'Objects may differ or be reordered; do not attribute fields to the same object.'}
            values=[r['contribution'] for r in rows]
            if all(v==values[0] for v in values[1:]): continue
            for source in sources:
                name=source['vtable'].get('module')
                hashes=[c[0].get('module_hashes',{}).get(name) for c in cases]
                if name is None or None in hashes or len(set(hashes))!=1:
                    issues.append('object vtable module identity missing/different')
            return {'kind':'object-crc-input-divergence','frame':frame,'key':key,
                    'candidate_object_id':rows[0]['object_id'],'contributions':values,
                    'coordinates':[s['coordinates'] for s in sources],
                    'evidence_sequences':[{'input':s['seq'],'store':r['seq']} for s,r in zip(sources,rows)],
                    'meaning':'This object contributes differently after removing inherited accumulator differences. Coordinates are sampled inputs; facing/other inputs and writer still require tracing.'}
    return None

def random_continuity(case,limit):
    """Replay observed XOR transitions from snapshots or known slots, not inferred seeds."""
    rows=sorted((r for frame in case[1].values() for kind in ('rng-state','rng')
                 for r in frame[kind] if r['seq']<limit),key=lambda r:r['seq'])
    slots={}
    expected_indices=None
    last=None
    findings=[]
    for row in rows:
        if row['kind']=='rng-state':
            slots={}
            expected_indices=None
            last=None
            if valid_snapshot(row):
                slots={n:{'value':v,'seq':row['seq'],'source':'observed-state-snapshot'} for n,v in enumerate(row['table'])}
                expected_indices=(row['i'],row['j'])
            continue
        if row['disabled']:
            if row['result']!=0:
                findings.append({'kind':'disabled-rng-return-unexpected','seq':row['seq']})
            continue
        i,j=row['i'],row['j']
        reasons=[]
        if not (0<=i<250 and 0<=j<250):
            reasons.append({'kind':'out-of-range-index','indices':[i,j]})
        if expected_indices is not None and (i,j)!=expected_indices:
            reasons.append({'kind':'unexpected-index-transition','expected':expected_indices,'actual':[i,j]})
        for index,value in ((i,row['a']),(j,row['b'])):
            if index in slots and slots[index]['value']!=value:
                reasons.append({'kind':'slot-changed-outside-observed-transition','index':index,
                                'previous':slots[index],'actual':value})
        expected_result=(row['a']^row['b'])&0xffffffff
        if expected_result!=row['result']:
            reasons.append({'kind':'return-does-not-match-recorded-inputs','expected':expected_result,'actual':row['result']})
        if reasons:
            findings.append({'kind':'unexplained-random-state-transition','frame':row['frame'],
                'previous_rng_seq':last,'rng_seq':row['seq'],'caller':row['caller'],'details':reasons,
                'meaning':'Captured RNG calls alone do not explain state. Possible reset/reseed, uninstrumented write/call, concurrent access or capture error; no writer is identified.'})
            # A reset invalidates inferred values in every other slot.
            slots={}
        slots[j]={'value':row['b'],'seq':row['seq'],'source':'observed-input'}
        slots[i]={'value':row['result'],'seq':row['seq'],'source':'observed-return'}
        expected_indices=((i+1)%250,(j+1)%250)
        last=row['seq']
        if len(findings)>=20: break
    return findings

def analyze(paths):
    """Callable by the launcher, off its GUI thread. Each path is a client directory."""
    if len(paths)<2: raise ValueError('At least two client recordings are required')
    cases=[load_case(p) for p in paths]
    metas=[c[0] for c in cases]
    result={'verdict':'insufficient-evidence','root_cause_confirmed':False,
            'clients':[m['client_id'] for m in metas], 'coverage_issues':[],
            'observations':[], 'next_steps':[]}
    issues=result['coverage_issues']
    result['retention']=[dict(client=m['client_id'],retention=m.get('retention',{}),
                             production_coverage=m.get('production_coverage')) for m in metas]
    if any(m.get('test_intervention') or m.get('observed_test_intervention') for m in metas):
        issues.append('test interventions are not observational multiplayer evidence')
        return result
    if any(m.get('capture_scope')=='local-validation' for m in metas):
        issues.append('local validation recordings are not a multiplayer match')
        return result
    for key in ('match_id','profile','exe_sha256','participants'):
        if any(m.get(key) is None for m in metas) or len({m.get(key) for m in metas})!=1: issues.append('incompatible '+key)
    if len(set(result['clients']))!=len(paths): issues.append('duplicate client identity')
    if issues: return result
    result['difference_inventory']=inventory(cases)
    result['summary_history']=compare_summaries(paths)
    result['semantic_coverage_warnings']=[item['client']+': unsupported event semantics (see difference inventory)'
        for item in result['difference_inventory']['unsupported_events'] if item['events']]
    if len(paths)!=metas[0]['participants']: issues.append('missing participants')
    if len({m.get('objects',False) for m in metas})!=1: issues.append('different object capture profiles')
    for m,_,_,gaps in cases:
        if gaps or m.get('dropped') or m.get('probe_errors'): issues.append(m['client_id']+': missing/error records')
        issues.extend(m['client_id']+': '+gap for gap in dict.fromkeys(gaps))
        if m.get('status') not in ('stopped','mismatch-frozen'): issues.append(m['client_id']+': incomplete capture')
        if m.get('start_frame')!=0: issues.append(m['client_id']+': earlier history unavailable')
    sets=[{f for f,v in c[1].items() if v['crc']} for c in cases]
    common=sorted(set.intersection(*sets))
    if not common:
        result['input_queue_evidence']=input_queue_evidence(cases,[float('inf')]*len(cases))
        result['input_queue_transfers']=queue_transfers(cases,[float('inf')]*len(cases))
        issues.append('no common CRC frames')
        return result
    first=None
    for frame in common:
        values=[[r['crc'] for r in c[1][frame]['crc']] for c in cases]
        if len({len(v) for v in values})!=1:
            issues.append(f'frame {frame}: CRC call counts differ; alignment ambiguous')
            continue
        if any(v!=values[0] for v in values[1:]):
            first={'frame':frame,'values':values}
            break
    result['first_observed_crc_difference']=first
    result['mismatch_events']=[{'client':c[0]['client_id'],'events':c[2]} for c in cases]
    if first is None:
        result['input_queue_evidence']=input_queue_evidence(cases,[float('inf')]*len(cases))
        result['input_queue_transfers']=queue_transfers(cases,[float('inf')]*len(cases))
        result['verdict']='no-shared-crc-difference-observed' if not issues else 'insufficient-evidence'
        return result
    end=first['frame']
    if len({min(s) for s in sets})!=1: issues.append('different first recorded CRC frames')
    for i,seen in enumerate(sets):
        if not set(range(common[0],end+1)).issubset(seen): issues.append(metas[i]['client_id']+': frame gaps')
    result['object_boundary']=object_boundary(cases,common,end,issues)
    end_crcs=[c[1][end]['crc'] for c in cases]
    end_occurrence=next(i for i in range(len(end_crcs[0])) if any(r[i]['crc']!=end_crcs[0][i]['crc'] for r in end_crcs[1:]))
    limits=[r[end_occurrence]['seq'] for r in end_crcs]
    result['production_evidence']=compare_production(cases,limits)
    issues.extend(result['production_evidence']['issues'])
    result['production_write_evidence']=compare_writes(cases,limits)
    issues.extend(result['production_write_evidence']['issues'])
    result['damage_evidence']=[damage_summary(c,limit) for c,limit in zip(cases,limits)]
    result['association_assignment_origins']=[assignment_origins(c,limit) for c,limit in zip(cases,limits)]
    result['association_evidence']=[dict(client=c[0]['client_id'],**association_summary(sorted(
        (r for f in c[1].values() for kind in ASSOCIATION_KINDS+('field-write-before','field-write-after')
         for r in f[kind] if r['seq']<limit),key=lambda r:r['seq']))) for c,limit in zip(cases,limits)]
    result['mission_evidence']=[mission_summary(c,limit) for c,limit in zip(cases,limits)]
    result['queued_mission_origins']=[queued_mission_origins(c,limit) for c,limit in zip(cases,limits)]
    result['object_identity_origins']=[command_origins(c,limit) for c,limit in zip(cases,limits)]
    result['invalidation_damage_origins']=[damage_origins(c,limit) for c,limit in zip(cases,limits)]
    result['invalidation_contexts']=[dict(client=c[0]['client_id'],**notification_summary(sorted(
        (r for f in c[1].values() for kind in NOTIFY_KINDS+INVALIDATION_KINDS+ASSOCIATION_KINDS+('rng','rng-range-result')
         for r in f[kind] if r['seq']<limit),key=lambda r:r['seq']))) for c,limit in zip(cases,limits)]
    result['mission_comparison']=compare_missions(cases,limits,event_context)
    result['target_policy_evidence']=[policy_summary(sorted((r for f in c[1].values()
        for kind in MISSION_KINDS+POLICY_KINDS for r in f[kind] if r['seq']<limit),
        key=lambda r:r['seq'])) for c,limit in zip(cases,limits)]
    for evidence in result['mission_evidence']:
        issues.extend(evidence['client']+': '+problem for problem in evidence['issues'])
    result['rng_initial_boundary']=initial_boundary(cases,limits)
    result['seed_artifact_evidence']=seed_artifact_evidence(paths,metas,result['rng_initial_boundary'])
    result['event_boundary']=event_boundary(cases,limits,issues)
    result['input_queue_evidence']=input_queue_evidence(cases,limits)
    result['input_queue_transfers']=queue_transfers(cases,limits)
    result['event_branch_boundary']=event_branch_boundary(cases,limits,issues)
    result['factory_boundary']=factory_boundary(cases,limits,issues)
    result['random_state_continuity']=[{'client':c[0]['client_id'],
        'findings':random_continuity(c,crcs[end_occurrence]['seq'])} for c,crcs in zip(cases,end_crcs)]
    if any(r['findings'] for r in result['random_state_continuity']):
        issues.append('unexplained RNG state transitions; missing writer/reset or capture error')
    fields=('caller','disabled','i','j','a','b','mode','low','high','result')
    for frame in (f for f in common if f<=end):
        # The first CRC difference cannot be caused by RNG calls recorded later
        # in that frame. Stop each stream at its first differing CRC occurrence.
        crc_rows=[c[1][frame]['crc'] for c in cases]
        counts={len(r) for r in crc_rows}
        if len(counts)!=1: continue
        occurrence=next((n for n in range(len(crc_rows[0]))
                         if any(r[n]['crc']!=crc_rows[0][n]['crc'] for r in crc_rows[1:])),len(crc_rows[0])-1)
        limits=[r[occurrence]['seq'] if frame==end else float('inf') for r in crc_rows]
        logs=[[r for r in c[1][frame]['rng'] if r['seq']<limit] for c,limit in zip(cases,limits)]
        if any(len({r.get('thread') for r in log})>1 for log in logs):
            issues.append(f'frame {frame}: RNG executes on multiple threads; ordinal alignment uncertain')
        for ordinal in range(max(map(len,logs))):
            rows=[log[ordinal] if ordinal<len(log) else None for log in logs]
            values=[{k:r.get(k) for k in fields} if r else None for r in rows]
            if all(v==values[0] for v in values[1:]): continue
            callers=[r.get('caller') if r else None for r in rows]
            if any(r is None for r in rows): kind='random-call-count-divergence'
            elif any(c!=callers[0] for c in callers[1:]): kind='random-call-path-divergence'
            elif any(tuple(r.get(k) for k in fields[1:-1])!=tuple(rows[0].get(k) for k in fields[1:-1]) for r in rows[1:]): kind='random-input-state-divergence'
            else: kind='random-result-divergence'
            result['observations'].append({'kind':kind,'frame':frame,'ordinal':ordinal,'values':values,
                'event_contexts':[event_context(c,r) for c,r in zip(cases,rows)],
                'damage_contexts':[damage_context(c,r) for c,r in zip(cases,rows)],
                'area_contexts':[area_context(c,r) for c,r in zip(cases,rows)],
                'meaning':'First unequal recorded RNG ordinal; added/removed calls can shift later ordinals. Originating writer not proven.'})
            for caller in callers:
                if caller is None: continue
                name=caller.get('module')
                hashes=[m.get('module_hashes',{}).get(name) for m in metas]
                if name is None or None in hashes or len(set(hashes))!=1: issues.append('caller module identity missing/different: '+str(name))
            break
        if result['observations']: break
    localized=bool(result['observations'] or result['object_boundary'] or result['event_boundary'] or result['event_branch_boundary'] or result['factory_boundary'])
    result['verdict']='execution-divergence-localized' if localized and not issues else 'insufficient-evidence'
    result['next_steps']=(['Resolve recorded caller module+RVA in the exact binary.',
        'Instrument caller branch inputs, logical object identity and upstream writers.',
        'Validate with a controlled reproduction; suppressing the popup is not a fix.']
        if result['observations'] else ['RNG observations agree. Instrument object CRC contributions and upstream writers; other state paths remain unobserved.'])
    if (result.get('rng_initial_boundary') or {}).get('seed_input_boundary'):
        result['next_steps'].insert(0,'Different initializer seed arguments reproduce the observed initial states. Trace seed configuration reads and upstream writes; verify with an independent controlled reversal.')
    if result['object_boundary']:
        result['next_steps'].insert(0,'Trace recorded object fields and facing inputs back to their writers; identity/order differences must be resolved first.')
    if result['event_boundary']:
        result['next_steps'].insert(0,'Trace the first unequal native dispatch to its queue insertion and decode only verified type-specific payload fields.')
    if result['event_branch_boundary']:
        result['next_steps'].insert(0,'Trace the unequal branch input into the recorded virtual method return, its concrete vtable target, and upstream fields. Test a controlled reproduction.')
    if result['factory_boundary']:
        result['next_steps'].insert(0,'Trace the first unequal factory filter operand to its object field writer or called function; validate candidate lifetime identity and controlled reproduction.')
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clients',nargs='+',type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    result=analyze(args.clients)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+chr(10),encoding='utf-8')
    print(json.dumps({'verdict':result['verdict'],'output':str(args.output)}))

if __name__=='__main__': main()
