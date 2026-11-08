"""Link retained production calls to commands and before/after state.

Call boundaries locate observations, not the instruction that wrote a field.
Candidate factory IDs do not establish lifecycle identity across processes.
"""
from collections import defaultdict
import json

if __package__:
    from .re_difference_inventory import semantic
    from .re_event_payload import decode_event
else:
    from re_difference_inventory import semantic
    from re_event_payload import decode_event


def _key(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


def _changes(before, after, path=''):
    if isinstance(before, dict) and isinstance(after, dict):
        result = []
        for field in sorted(set(before) | set(after)):
            name = path + '.' + field if path else field
            if field not in before or field not in after:
                result.append(dict(field=name, before=before.get(field), after=after.get(field),
                                   before_present=field in before, after_present=field in after))
            else:
                result.extend(_changes(before[field], after[field], name))
        return result
    return [] if before == after else [dict(field=path, before=before, after=after)]


def _snapshot_issues(state):
    if not isinstance(state, dict):
        return ['missing production snapshot']
    issues = []
    for field in ('read_error', 'queue_read_error', 'queue_truncated', 'null_factory'):
        if state.get(field):
            issues.append('production snapshot: ' + field)
    if type(state.get('factory_id')) is not int:
        issues.append('missing candidate factory identity')
    return issues


def _different_fields(values):
    """Keep every client's value; the host is not a reference truth."""
    paths = set()
    def flatten(value, prefix='', result=None):
        result = {} if result is None else result
        if isinstance(value, dict) and value:
            for key, child in value.items():
                flatten(child, prefix+'.'+key if prefix else key, result)
        else:
            result[prefix] = value
        return result
    flat = [flatten(value) for value in values]
    for fields in flat:
        paths.update(fields)
    result = []
    for path in sorted(paths):
        entries = [dict(present=path in fields, value=fields.get(path)) for fields in flat]
        if any(value != entries[0] for value in entries[1:]):
            result.append(dict(field=path, values=entries))
    return result


def _client_calls(case, limit):
    meta, frames = case[:2]
    rows = sorted((r for f in frames.values() for kind in
                   ('event-enter', 'production-enter', 'production-leave')
                   for r in f.get(kind, []) if r['seq'] < limit), key=lambda r: r['seq'])
    events = {r['seq']: r for r in rows if r['kind'] == 'event-enter'}
    entries, stacks, completed = {}, defaultdict(list), []
    issues = []

    def command(seq):
        chain, seen, errors = [], set(), []
        while seq is not None:
            if seq in seen or seq not in events:
                errors.append('production command history missing or cyclic')
                break
            seen.add(seq)
            row = events[seq]
            decoded = decode_event(row, meta)
            if decoded['status'] != 'decoded':
                errors.append('production command semantics unavailable')
            chain.append(dict(seq=seq, frame=row.get('frame'), event_frame=row.get('event_frame'),
                              event_type=row.get('event_type'), house=row.get('house'),
                              decoded=decoded))
            seq = row.get('parent_event_seq')
        return list(reversed(chain)), errors

    for row in rows:
        if row['kind'] == 'event-enter':
            continue
        stack = stacks[row.get('thread')]
        if row['kind'] == 'production-enter':
            problems = _snapshot_issues(row.get('state'))
            expected_parent = stack[-1]['entry']['seq'] if stack else None
            if row.get('parent_call_seq') != expected_parent:
                problems.append('production parent call missing or inconsistent')
            context, errors = command(row.get('event_seq'))
            problems.extend(errors)
            if stack:
                problems.extend(stack[-1]['issues'])
            call_path = (stack[-1]['call_path'] if stack else []) + [row.get('name')]
            record = dict(entry=row, context=context, call_path=call_path, issues=problems)
            if row['seq'] in entries:
                problems.append('duplicate production sequence')
            entries[row['seq']] = record
            stack.append(record)
            continue
        record = entries.get(row.get('call_seq'))
        if record is None:
            issues.append('orphan production return at seq ' + str(row['seq']))
            continue
        entry = record['entry']
        if record.get('leave') is not None:
            record['issues'].append('duplicate production return')
            continue
        if not stack or stack[-1] is not record:
            record['issues'].append('production return nesting mismatch')
        else:
            stack.pop()
        if any(entry.get(k) != row.get(k) for k in ('name', 'thread', 'event_seq')):
            record['issues'].append('production return identity mismatch')
        if any((entry.get('state') or {}).get(k) != (row.get('state') or {}).get(k)
               for k in ('pointer', 'factory_id')):
            record['issues'].append('production factory changed across call')
        record['issues'].extend(_snapshot_issues(row.get('state')))
        record['leave'] = row
        completed.append(record)
    for record in entries.values():
        if 'leave' not in record:
            issues.append('production call incomplete before comparison boundary: ' + str(record['entry']['seq']))
    for record in completed:
        issues.extend('seq ' + str(record['entry']['seq']) + ': ' + error for error in record['issues'])
    return completed, list(dict.fromkeys(issues))


def compare_production(cases, limits=None, limit=200):
    """Compare unique command/call/factory anchors; never align by raw seq."""
    limits = limits if limits is not None else [float('inf')] * len(cases)
    if len(limits) != len(cases):
        raise ValueError('Each production stream requires its own sequence boundary')
    clients, groups, findings, issues = [], [], [], []
    total = 0
    first_difference = None
    for case, boundary in zip(cases, limits):
        calls, errors = _client_calls(case, boundary)
        client = case[0]['client_id']
        clients.append(dict(client=client, completed_calls=len(calls), issues=errors))
        issues.extend(client + ': ' + error for error in errors)
        grouped = defaultdict(list)
        for call in calls:
            row = call['entry']
            state = row.get('state') or {}
            command = [{k: e[k] for k in ('frame', 'event_frame', 'event_type', 'house')} |
                       {'fields': e['decoded'].get('fields'), 'decode_status': e['decoded']['status']}
                       for e in call['context']]
            anchor = dict(frame=row.get('frame'), command=command, call_path=call['call_path'],
                          factory_id=state.get('factory_id'), owner=semantic(state.get('owner')))
            call['anchor'] = anchor
            grouped[_key(anchor)].append(call)
        groups.append(grouped)
    # A single command can call the same factory method from distinct sites
    # (e.g. explicit cancellation followed by destructor cleanup). Refine only
    # when every client supplies exactly the same unique caller set. Never
    # align indistinguishable repeats by ordinal or by their resulting values.
    for key in set().union(*(set(group) for group in groups)):
        matched=[group.get(key,[]) for group in groups]
        if not any(len(rows)>1 for rows in matched):continue
        sites=[[_key(c['entry'].get('caller')) for c in rows] for rows in matched]
        if (not all(len(s)>1 and len(set(s))==len(s) for s in sites) or
                any(set(s)!=set(sites[0]) for s in sites[1:])):continue
        if any(not (c['entry'].get('caller') or {}).get('module') or
               not (c['entry'].get('caller') or {}).get('rva') for rows in matched for c in rows):continue
        for group,rows in zip(groups,matched):
            del group[key]
            for call in rows:
                anchor=dict(call['anchor'],caller_site=call['entry']['caller'])
                call['anchor']=anchor
                group[_key(anchor)]=[call]
    keys = set().union(*(set(group) for group in groups))

    def keep(item):
        nonlocal total, first_difference
        total += 1
        if first_difference is None and item['classification'] in (
                'production-observed-input-divergence', 'production-call-transition-divergence'):
            first_difference = item
        if len(findings) < limit:
            findings.append(item)

    for key in sorted(keys, key=lambda k: (json.loads(k).get('frame') or 0, k)):
        matched = [group.get(key, []) for group in groups]
        counts = [len(rows) for rows in matched]
        anchor = json.loads(key)
        if any(n != 1 for n in counts):
            keep(dict(classification='production-call-alignment-unresolved', anchor=anchor,
                      counts=counts, entry_sequences=[[r['entry']['seq'] for r in rows] for rows in matched]))
            continue
        calls = [rows[0] for rows in matched]
        if any(c['issues'] for c in calls):
            keep(dict(classification='production-call-evidence-incomplete', anchor=anchor,
                      issues=[c['issues'] for c in calls]))
            continue
        modules = {(c['entry'].get('caller') or {}).get('module') for c in calls}
        for c in calls:
            for state in (c['entry']['state'], c['leave']['state'], c['entry'].get('type')):
                # Vtable offsets are comparable only within matching module binaries.
                def collect(value):
                    if isinstance(value, dict):
                        if 'module' in value:
                            modules.add(value.get('module'))
                        for v in value.values():
                            collect(v)
                    elif isinstance(value, list):
                        for v in value:
                            collect(v)
                collect(state)
        compatible = True
        for module in modules:
            hashes = [case[0].get('module_hashes', {}).get(module) for case in cases]
            if module is None or None in hashes or len(set(hashes)) != 1:
                compatible = False
        if not compatible:
            keep(dict(classification='production-call-evidence-incomplete', anchor=anchor,
                      issues=['production caller/state module identity missing or different']))
            continue
        before = [semantic(c['entry']['state']) for c in calls]
        after = [semantic(c['leave']['state']) for c in calls]
        returns = [dict(present='return_value' in c['leave'], value=c['leave'].get('return_value')) for c in calls]
        types = [semantic(c['entry'].get('type')) for c in calls]
        callers = [c['entry'].get('caller') for c in calls]
        unequal = lambda values: any(v != values[0] for v in values[1:])
        if not any(unequal(v) for v in (before, after, returns, types, callers)):
            continue
        classification = ('production-observed-input-divergence' if any(unequal(v) for v in (before, types, callers))
                          else 'production-call-transition-divergence')
        evidence = [dict(client=case[0]['client_id'], entry_seq=c['entry']['seq'],
                         leave_seq=c['leave']['seq'], leave_frame=c['leave'].get('frame'),
                         event_chain=c['context'], caller=c['entry'].get('caller'),
                         raw_arguments=c['entry'].get('args'), type=typ,
                         before=b, after=a, changes=_changes(b, a), return_value=ret)
                    for case, c, b, a, ret, typ in zip(cases, calls, before, after, returns, types)]
        keep(dict(classification=classification, anchor=anchor, evidence=evidence,
                  cross_client_fields=dict(before=_different_fields(before), after=_different_fields(after),
                                           return_value=_different_fields(returns), type=_different_fields(types))))
    return dict(clients=clients, findings=findings, total=total, shown=len(findings), omitted=total-len(findings),
                first_retained_call_difference=first_difference, issues=list(dict.fromkeys(issues)),
                root_cause_confirmed=False,
                scope='Retained complete calls before each local CRC boundary. Earliest retained frame only; ordering between different calls in the same frame is not established. Candidate factory IDs only; repeated anchors are ambiguous. Raw arguments remain unverified. Call changes may include nested calls; exact writes, hidden inputs and lifecycle reuse remain unknown.')
