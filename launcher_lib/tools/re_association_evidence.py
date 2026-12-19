"""Raw field +11C invalidation branch; business meaning remains a candidate."""
KINDS=('association-check-before','association-check-after')


def assignment_origins(case,limit=float('inf')):
    """Local confirmed stores before consumers, invalidated by identity/lifetime events."""
    kinds=KINDS+('field-write-before','field-write-after','object-id-before','object-destroy-before')
    rows=sorted((r for f in case[1].values() for k in kinds for r in f.get(k,[])
        if r['seq']<limit),key=lambda r:r['seq'])
    pending={};latest={};links=[];issues=[]
    for r in rows:
        k=r['kind'];pointer=r.get('pointer')
        if k in ('object-id-before','object-destroy-before'):
            latest.pop(pointer,None)
        elif k=='field-write-before' and r.get('offset')==0x11c:
            latest.pop(pointer,None)
            pending[r['seq']]=r
        elif k=='field-write-after':
            w=pending.pop(r.get('before_seq'),None)
            if w is None:continue
            context=('pointer','candidate_id','thread','frame','event_seq','offset')
            if any(r.get(key)!=w.get(key) for key in context) or r['seq']<=w['seq'] or r.get('actual_value')!=w.get('proposed_value'):
                issues.append('invalid association assignment confirmation');continue
            if w.get('name')=='Assignment.Field11C':
                if (w.get('site')!=dict(module='gamemd.exe',rva='0x33a768') or
                    r.get('site')!=dict(module='gamemd.exe',rva='0x33a76e') or
                    r.get('vtable')!=w.get('vtable')):
                    issues.append('unverified association assignment site or identity');continue
                context=w.get('method_context')
                if context is not None and (not w.get('method_context_matches') or
                    context.get('method')!=dict(module='gamemd.exe',rva='0x339ec0') or
                    any(context.get(key)!=w.get(key) for key in ('pointer','candidate_id','vtable','thread','event_seq'))):
                    issues.append('invalid association method context');continue
                latest[pointer]=dict(before=w,after=r)
        elif k==KINDS[0]:
            prior=latest.get(pointer);status='no-prior-confirmed-assignment'
            if prior:
                w=prior['before'];a=prior['after']
                if w.get('candidate_id')!=r.get('candidate_id') or w.get('vtable')!=r.get('vtable'):
                    status='identity-changed-since-assignment'
                elif a.get('actual_value')!=r.get('old_value'):
                    status='field-changed-without-observed-writer'
                else:status='matches-prior-confirmed-assignment'
            links.append(dict(consumer_seq=r['seq'],frame=r.get('frame'),status=status,assignment=prior))
    if pending:issues.append('unconfirmed association assignments')
    issues.extend(case[3] if len(case)>3 else [])
    if case[0].get('dropped') or case[0].get('probe_errors'):issues.append('capture loss/errors')
    if issues:
        for link in links:link['status']='unreliable-assignment-evidence'
    return dict(client=case[0].get('client_id'),links=links,issues=list(dict.fromkeys(issues)),
        root_cause_confirmed=False,limitation='Only confirmed local writer73A768; incomplete writer/destructor coverage. Matching value is not proof of unchanged intervening state.')


def predicts_store(row):
    def u32(key):
        value=row.get(key)
        if type(value) is not int or not 0 <= value <= 0xffffffff:
            raise ValueError('invalid association operand '+key)
        return value
    zero=u32('zero_register')
    if zero != 0:
        raise ValueError('association zero-register invariant failed')
    old,expired=u32('old_value'),u32('expired_pointer')
    if old != expired or old == 0:
        return False
    alive=u32('alive_raw')
    if alive > 255:
        raise ValueError('invalid association alive byte')
    if alive == 0 or u32('health_raw') == 0:
        return True
    return u32('global_raw') != 0


def summarize(rows):
    pending={};writes={};confirmed={};pairs=[];issues=[]
    for row in rows:
        kind=row['kind']
        if kind=='field-write-before' and row.get('name')=='Invalidation.Field11C':
            writes[row['seq']]=row
        elif kind=='field-write-after' and row.get('before_seq') in writes:
            confirmed[row['before_seq']]=row
        elif kind==KINDS[0]:
            pending[row['seq']]=row
            if row.get('site')!=dict(module='gamemd.exe',rva='0x3078b2'):
                issues.append('unverified association branch entry')
        elif kind==KINDS[1]:
            before=pending.pop(row.get('before_seq'),None)
            if before is None:
                issues.append('orphan association branch exit');continue
            start=len(issues)
            if row.get('site')!=dict(module='gamemd.exe',rva='0x3078db') or row['seq']<=before['seq'] or any(
                row.get(k)!=before.get(k) for k in ('frame','thread','event_seq','pointer','candidate_id','vtable','invalidation_seq')):
                issues.append('invalid association branch context')
            try:
                expected=predicts_store(before)
            except ValueError as error:
                issues.append(str(error));expected=None
            write=writes.get(row.get('write_seq'));after=confirmed.get(row.get('write_seq'))
            observed=write is not None
            if row.get('write_seq') is not None and write is None:
                issues.append('association store reference missing')
            if expected is not None and expected!=observed:
                issues.append('association branch prediction differs from observed store')
            if observed:
                if (write.get('site')!=dict(module='gamemd.exe',rva='0x3078d5') or
                    write.get('branch_seq')!=before['seq'] or write.get('offset')!=0x11c or
                    write.get('proposed_value')!=0 or write.get('old_value')!=before.get('old_value') or
                    any(write.get(k)!=before.get(k) for k in ('frame','thread','event_seq','pointer','candidate_id','vtable','invalidation_seq')) or
                    after is None or not before['seq']<write['seq']<after['seq']<row['seq']):
                    issues.append('invalid association store evidence')
                if after is not None and (after.get('actual_value')!=0 or after.get('offset')!=0x11c or any(
                    after.get(k)!=before.get(k) for k in ('frame','thread','event_seq','pointer','candidate_id','invalidation_seq'))):
                    issues.append('invalid association store confirmation')
            expected_value=0 if expected else before.get('old_value')
            if expected is not None and row.get('actual_value')!=expected_value:
                issues.append('association exit value differs from branch prediction')
            pairs.append(dict(before_seq=before['seq'],after_seq=row['seq'],frame=row.get('frame'),
                pointer=before.get('pointer'),candidate_id=before.get('candidate_id'),
                invalidation_seq=before.get('invalidation_seq'),predicted_store=expected,observed_store=observed,
                old_value=before.get('old_value'),actual_value=row.get('actual_value'),
                operands={k:before.get(k) for k in ('expired_pointer','alive_raw','health_raw','global_raw')},
                valid=len(issues)==start))
    if pending: issues.append('unfinished association branches')
    return dict(pairs=pairs,issues=issues,root_cause_confirmed=False,
        limitation='Only +11C branch at7078B2; watched network targets only. No full assignment/lifetime coverage or cross-client pointer identity.')
