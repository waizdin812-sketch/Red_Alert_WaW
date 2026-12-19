"""Local mission call/write evidence; no inferred object lifetime or root cause."""
import json

CALL_KINDS = ('mission-call-before', 'mission-call-after',
              'mission-target-write-before', 'mission-target-write-after')
TARGET_WRITE_KINDS = ('mission-target-write-before', 'mission-target-write-after')
KINDS = CALL_KINDS + ('mission-queue-write-before', 'mission-queue-write-after',
                      'mission-activation-before', 'mission-activation-after')
SITES = {
    'convert': ('0xc73aa', '0xc73b0'),
    'queue': ('0xc73b9', '0xc73bf'),
    'target': ('0xc7467', '0xc746d'),
    'destination': ('0xc747c', '0xc7482'),
}


def target_store_chain(rows, before, after):
    selected = [r for r in rows if r['kind'] in TARGET_WRITE_KINDS
                and r.get('call_seq') == before['seq']]
    if len(selected) != 2 or [r['kind'] for r in selected] != list(TARGET_WRITE_KINDS):
        return None, 'missing or ambiguous ordinary target store pair'
    a, b = selected
    if not before['seq'] < a['seq'] < b['seq'] < after['seq'] or b.get('before_seq') != a['seq']:
        return None, 'invalid target store ordering/link'
    for row, rva in [(a, '0x82b2f6'), (b, '0x82b2fc')]:
        if (row.get('site') != {'module': 'gamemd.exe', 'rva': rva}
                or row.get('offset') != 0x2b4
                or any(row.get(k) != before.get(k) for k in ('event_seq', 'frame', 'thread'))
                or any(row.get('object', {}).get(k) != before.get('object', {}).get(k)
                       for k in ('pointer', 'candidate_id', 'vtable'))):
            return None, 'target store site/context/identity mismatch'
    values = [a.get('old_value'), a.get('proposed_value'), b.get('actual_value'), after.get('final_target')]
    if any(not valid_target(v) for v in values):
        return None, 'missing target value evidence'
    if a['proposed_value'] != b['actual_value']:
        return None, 'target store did not match source register'
    semantic = lambda v: dict(candidate_id=v['candidate_id'], is_null=v['pointer'] == '0x0')
    return dict(old=semantic(values[0]), proposed=semantic(values[1]), actual=semantic(values[2]),
                final=semantic(values[3]), final_changed_after_store=values[2] != values[3]), None


def valid_target(value):
    if not isinstance(value, dict):
        return False
    pointer = value.get('pointer')
    try:
        address = int(pointer, 16) if isinstance(pointer, str) else -1
    except ValueError:
        return False
    candidate = value.get('candidate_id')
    return (0 <= address <= 0xffffffff and
            ((address == 0 and candidate is None) or
             (address != 0 and type(candidate) is int and 0 <= candidate <= 0xffffffff)))


def queued_mission_origins(case, limit=float('inf')):
    """Link a confirmed +B4 write to a later observed +B4 consumer snapshot."""
    relevant=KINDS+('object-id-before','object-destroy-before')
    rows=sorted((r for frame in case[1].values() for kind in relevant
                 for r in frame.get(kind,[]) if r['seq']<limit),key=lambda r:r['seq'])
    pending_writes={};pending_activations={};latest={};writes=[];consumers=[];issues=[]
    calls={r['seq']:r for frame in case[1].values() for r in frame.get('mission-call-before',[])
           if r['seq']<limit}
    for row in rows:
        kind=row['kind'];pointer=row.get('pointer')
        identity=(pointer,row.get('candidate_id'),json.dumps(row.get('vtable'),sort_keys=True))
        if kind in ('object-id-before','object-destroy-before'):
            for key in list(latest):
                if key[0]==pointer:latest.pop(key,None)
        elif kind=='mission-queue-write-before':
            pending_writes[row['seq']]=row
        elif kind=='mission-queue-write-after':
            before=pending_writes.pop(row.get('before_seq'),None)
            if before is None:
                issues.append('orphan queued-mission store confirmation');continue
            valid=(row['seq']>before['seq'] and
                all(row.get(k)==before.get(k) for k in ('thread','event_seq','pointer','candidate_id','vtable','offset')) and
                before.get('site')==dict(module='gamemd.exe',rva='0x82bdb4') and
                row.get('site')==dict(module='gamemd.exe',rva='0x82bdba') and
                before.get('offset')==0xb4 and row.get('offset')==0xb4 and
                before.get('proposed_value')==row.get('actual_value'))
            call=calls.get(before.get('source_call_seq'))
            if before.get('source_call_seq') is not None:
                valid=valid and call is not None and call.get('name')=='queue' and call.get('event_seq')==before.get('event_seq')
                valid=valid and call.get('object',{}).get('pointer')==pointer and call.get('object',{}).get('candidate_id')==before.get('candidate_id')
                valid=valid and call.get('argument',{}).get('mission')==before.get('proposed_value')
            if not valid:
                issues.append('invalid queued-mission write or source call');continue
            item=dict(before=before,after=row,source_call=call)
            latest[identity]=item;writes.append(item)
        elif kind=='mission-activation-before':
            pending_activations[row['seq']]=row
        elif kind=='mission-activation-after':
            before=pending_activations.pop(row.get('before_seq'),None)
            if before is None:
                issues.append('orphan mission activation return');continue
            valid=(row['seq']>before['seq'] and before.get('site')==dict(module='gamemd.exe',rva='0x1b3570') and
                row.get('site')==dict(module='gamemd.exe',rva='0x1b3642') and row.get('identity_unchanged') is True and
                before.get('thread')==row.get('thread') and
                all(before.get('object',{}).get(k)==row.get('object',{}).get(k) for k in ('pointer','candidate_id','vtable')))
            if not valid:issues.append('invalid mission activation context')
            obj=before.get('object',{});key=(obj.get('pointer'),obj.get('candidate_id'),json.dumps(obj.get('vtable'),sort_keys=True))
            source=latest.get(key)
            status='no-prior-confirmed-queued-write'
            if source and source['after']['seq']<before['seq']:
                if source['after'].get('actual_value')==obj.get('queued_mission'):
                    status='matches-prior-queued-write'
                else:status='queued-value-differs-from-prior-write'
            consumers.append(dict(before=before,after=row,status=status,queued_write=source,
                elapsed_frames=(before.get('frame')-source['after'].get('frame')) if source else None,
                queued_value_before=obj.get('queued_mission'),mission_before=obj.get('mission'),
                mission_after=row.get('object',{}).get('mission'),queued_value_after=row.get('object',{}).get('queued_mission'),
                activation_value_matches=(source is not None and
                    row.get('object',{}).get('mission')==source['after'].get('actual_value')),
                valid=valid))
    if pending_writes:issues.append('unfinished queued-mission writes')
    if pending_activations:issues.append('unfinished mission activation calls')
    if len(case)>3 and case[3]:issues.append('capture sequence or evidence-link issues')
    if case[0].get('dropped') or case[0].get('probe_errors'):issues.append('capture loss/errors')
    return dict(client=case[0].get('client_id'),writes=writes,consumers=consumers,
        issues=list(dict.fromkeys(issues)),root_cause_confirmed=False,
        limitation='Only the confirmed +B4 store at C2BDB4 and consumer 5B3570 are covered. Other writers, object generations and unobserved state changes remain unknown.')


def mission_summary(case, limit=float('inf')):
    """Validate only recorded calls, allowing arbitrary subsets of mission paths."""
    rows = sorted((r for frame in case[1].values() for kind in CALL_KINDS
                   for r in frame.get(kind, []) if r['seq'] < limit), key=lambda r: r['seq'])
    events = {r['seq']: r for f in case[1].values() for r in f['event-enter']}
    leaves = {r.get('event_seq'): r for f in case[1].values() for r in f['event-leave']}
    pending = {}; stores = {}; stacks = {}; calls = []; issues = []
    def issue(row, message):
        issues.append(str(row['seq']) + ': ' + message)
    for row in rows:
        kind = row['kind']
        if kind == 'mission-call-before':
            pending[row['seq']] = row
            stacks.setdefault(row.get('thread'), []).append(row['seq'])
            event = events.get(row.get('event_seq'))
            leave = leaves.get(row.get('event_seq'))
            if (event is None or event.get('event_type') != 4 or
                    any(row.get(k) != event.get(k) for k in ('frame', 'thread')) or
                    not event['seq'] < row['seq'] or
                    (leave is not None and row['seq'] >= leave['seq'])):
                issue(row, 'invalid mission dispatch context')
            site = SITES.get(row.get('name'))
            if not site or row.get('site') != dict(module='gamemd.exe', rva=site[0]):
                issue(row, 'unverified mission call site')
            obj = row.get('object', {})
            if not valid_target(obj) or obj.get('pointer') == '0x0' or not isinstance(obj.get('vtable'), dict):
                issue(row, 'missing receiver identity evidence')
            if not isinstance(row.get('method'), dict):
                issue(row, 'missing concrete method evidence')
        elif kind in TARGET_WRITE_KINDS:
            call = pending.get(row.get('call_seq'))
            stack = stacks.get(row.get('thread'), [])
            if call is None or call.get('name') != 'target' or not stack or stack[-1] != row.get('call_seq'):
                issue(row, 'orphan or nonactive target store')
            stores.setdefault(row.get('call_seq'), []).append(row)
        else:
            before = pending.pop(row.get('before_seq'), None)
            stack = stacks.get(row.get('thread'), [])
            if before is None:
                issue(row, 'orphan mission return'); continue
            if not stack or stack[-1] != before['seq']:
                issue(row, 'invalid mission return nesting')
            else:
                stack.pop()
            site = SITES.get(before.get('name'))
            leave = leaves.get(before.get('event_seq'))
            if (any(row.get(k) != before.get(k) for k in ('name', 'event_seq', 'frame', 'thread'))
                    or row.get('identity_unchanged') is not True or row.get('read_error')
                    or any(row.get('object', {}).get(k) != before.get('object', {}).get(k)
                           for k in ('pointer', 'candidate_id', 'vtable'))
                    or not site or row.get('site') != dict(module='gamemd.exe', rva=site[1])
                    or leave is None or not row['seq'] < leave['seq']):
                issue(row, 'invalid mission return context/identity/site')
            store_rows = stores.pop(before['seq'], [])
            store = None
            if store_rows:
                store, error = target_store_chain(store_rows, before, row)
                if error: issue(row, error)
            if before.get('name') == 'target' and not valid_target(row.get('final_target')):
                issue(row, 'missing final target evidence')
            calls.append(dict(name=before.get('name'), event_seq=before.get('event_seq'),
                before_seq=before['seq'], after_seq=row['seq'], frame=before.get('frame'),
                method=before.get('method'), receiver=before.get('object'),
                argument=before.get('argument'), argument_raw=before.get('argument_raw'),
                returned_object=row.get('object'), converted_mission=row.get('converted_mission'),
                final_target=row.get('final_target'), ordinary_target_store=store,
                store_coverage='confirmed-ordinary-store' if store else 'not-observed',
                store_sequences=[r['seq'] for r in store_rows]))
    for row in pending.values(): issue(row, 'mission return outside retained evidence boundary')
    if stores: issues.append('unmatched target store evidence')
    return dict(client=case[0].get('client_id'), observed_calls=len(calls),
        evidence_present=bool(rows), issues=issues, calls=calls, root_cause_confirmed=False,
        limitations=['Recorded call subsets only; missing ordinary stores do not prove a different branch.',
            'Pointers and sequence numbers are local; candidate IDs lack lifetime/generation proof.',
            'Final target changes do not identify the unobserved intervening writer.',
            'No causal attribution from this local summary alone.'])


def compare_missions(cases, limits, context_for):
    """Compare observed execution under identical decoded command contexts.

    A first differing sample is not necessarily a first wrong write. No resync
    by payload or candidate ID is attempted after a command/order mismatch.
    """
    summaries = [mission_summary(c, limit) for c, limit in zip(cases, limits)]
    result = dict(status='not-observed', boundary=None, issues=[],
                  compared_calls=0, root_cause_confirmed=False,
                  identity_scope='Candidate IDs only; object lifetimes/generations unverified.')
    if not any(s['evidence_present'] for s in summaries):
        return result
    if len(cases) < 2 or len(cases) != len(limits):
        result['issues'].append('At least two cases with one cutoff each are required')
    if any(s['issues'] for s in summaries):
        result['issues'].append('Invalid or incomplete local mission evidence')
    if not all(s['evidence_present'] for s in summaries):
        result['issues'].append('Mission evidence missing on some clients')
    for case,limit in zip(cases,limits):
        meta=case[0]
        if ((len(case)>3 and case[3]) or meta.get('dropped') or meta.get('probe_errors')):
            result['issues'].append('Capture has missing/error records; command ordinals unreliable')
        threads={r.get('thread') for f in case[1].values() for r in f['event-enter'] if r['seq']<limit}
        if len(threads)>1:
            result['issues'].append('Multiple dispatch threads; cross-client ordinal alignment uncertain')
    for key in ('match_id', 'profile', 'exe_sha256', 'participants'):
        values = [c[0].get(key) for c in cases]
        if None in values or any(v != values[0] for v in values[1:]):
            result['issues'].append('Incompatible mission ' + key)
    if len({c[0].get('client_id') for c in cases}) != len(cases):
        result['issues'].append('Duplicate mission client identity')
    if cases[0][0].get('participants') != len(cases):
        result['issues'].append('Missing mission participants')
    if result['issues']:
        result['status'] = 'unresolved'; return result
    logs = [sorted(s['calls'], key=lambda r:r['before_seq']) for s in summaries]
    def same(values):
        return all(v == values[0] for v in values[1:])
    def target(value):
        if not valid_target(value):
            raise ValueError('Missing or invalid target argument/return evidence')
        return dict(candidate_id=value['candidate_id'], is_null=int(value['pointer'],16)==0)
    def state(value):
        if not isinstance(value, dict) or any(type(value.get(k)) is not int for k in ('mission','queued_mission')):
            raise ValueError('Missing mission state fields')
        return {k:value[k] for k in ('mission','queued_mission')}
    def argument(call):
        if call['name'] == 'convert':
            if type(call.get('argument_raw')) is not int:
                raise ValueError('Missing convert input')
            return call['argument_raw']
        arg = call.get('argument')
        if call['name'] == 'queue':
            if not isinstance(arg,dict) or any(type(arg.get(k)) is not int for k in ('mission','force')):
                raise ValueError('Missing queue input')
            return arg
        value = target(arg)
        if call['name'] == 'destination':
            if type(arg.get('force')) is not int: raise ValueError('Missing destination force')
            value['force'] = arg['force']
        return value
    for ordinal in range(max(map(len, logs), default=0)):
        calls = [log[ordinal] if ordinal < len(log) else None for log in logs]
        if any(c is None for c in calls):
            result['issues'].append('Observed mission call counts differ; path versus coverage unknown')
            result['status'] = 'unresolved'; break
        contexts = [context_for(c, call) for c, call in zip(cases, calls)]
        keys = []
        for context in contexts:
            chain = (context or {}).get('chain', [])
            if not chain or context.get('link_error') or any(e['decoded_payload']['status'] != 'decoded' for e in chain):
                keys.append(None); continue
            keys.append([{k:e[k] for k in ('frame','event_type','house','event_frame','dispatch_ordinal')}
                         | dict(fields=e['decoded_payload']['fields']) for e in chain])
        if any(k is None for k in keys) or not same(keys):
            result['issues'].append('Command order/input differs or is unsupported; downstream calls are not aligned')
            result['status'] = 'unresolved'; break
        # Require identical module hashes for every concrete code identity used.
        identities = [identity for call in calls for identity in (call['method'],call['receiver']['vtable'])]
        identities += [e.get('caller') for context in contexts for e in context['chain']]
        for identity in identities:
            name = (identity or {}).get('module')
            hashes = [c[0].get('module_hashes',{}).get(name) for c in cases]
            if name is None or not (identity or {}).get('rva') or not all(hashes) or not same(hashes):
                result['issues'].append('Mission code module identity missing/different'); break
        if result['issues']:
            result['status'] = 'unresolved'; break
        references = [dict(client=c[0]['client_id'], event_seq=r['event_seq'],
                           before_seq=r['before_seq'], after_seq=r['after_seq'],
                           store_sequences=r['store_sequences']) for c,r in zip(cases,calls)]
        def boundary(stage, values):
            result.update(status='observed-divergence', boundary=dict(stage=stage,
                call_ordinal=ordinal, frame=calls[0]['frame'], values=values,
                evidence=references, command_contexts=contexts,
                meaning='First differing sampled stage in aligned recorded calls; upstream cause and complete writer coverage unproven.'))
        stages = [('call-path', [c['name'] for c in calls]),
                  ('receiver-candidate', [dict(candidate_id=c['receiver']['candidate_id'],vtable=c['receiver']['vtable']) for c in calls]),
                  ('concrete-method', [c['method'] for c in calls])]
        try:
            stages += [('pre-call-state',[state(c['receiver']) for c in calls]),
                       ('call-input',[argument(c) for c in calls])]
            stores = [c['ordinary_target_store'] for c in calls]
            if any(s is not None for s in stores) and not all(s is not None for s in stores):
                # Evaluate earlier sampled stages before this coverage gap.
                store_gap = True
            else:
                store_gap = False
                if all(s is not None for s in stores):
                    stages += [(label,[s[field] for s in stores]) for label,field in
                               [('pre-store-target','old'),('store-source','proposed'),('confirmed-store','actual')]]
            for stage, values in stages:
                if not same(values): boundary(stage,values); break
            if result['boundary']: break
            if store_gap:
                result['issues'].append('Ordinary target store coverage differs; redirect/clear branch not established')
                result['status']='unresolved'; break
            returns=[state(c['returned_object']) for c in calls]
            if not same(returns): boundary('post-call-state',returns); break
            if calls[0]['name']=='convert':
                values=[c['converted_mission'] for c in calls]
                if any(type(v) is not int for v in values): raise ValueError('Missing converted mission result')
                if not same(values): boundary('converted-mission',values); break
            if calls[0]['name']=='target':
                values=[target(c['final_target']) for c in calls]
                if not same(values):
                    boundary('target-return-after-confirmed-store' if all(s is not None for s in stores) else 'target-return',values); break
        except ValueError as error:
            result['issues'].append(str(error)); result['status']='unresolved'; break
        result['compared_calls'] += 1
    else:
        result['status']='observed-stages-equal'
    return result
