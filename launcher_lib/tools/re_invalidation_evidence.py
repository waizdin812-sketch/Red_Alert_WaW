"""Observed target setter inside invalidation; not proof of a specific store."""
KINDS=('invalidation-target-before','invalidation-target-after')

def summarize(rows):
    pending={};pairs=[];issues=[]
    for row in rows:
        if row['kind']==KINDS[0]:
            pending[row['seq']]=row
            if row.get('site')!=dict(module='gamemd.exe',rva='0x307a33'):
                issues.append('unverified invalidation call site')
            if row.get('argument')!=dict(pointer='0x0',candidate_id=None):
                issues.append('invalidation target argument is not null')
            if row.get('old_target')!=row.get('expired'):
                issues.append('invalidation target does not match expired pointer')
        elif row['kind']==KINDS[1]:
            before=pending.pop(row.get('before_seq'),None)
            if before is None: issues.append('orphan invalidation return');continue
            if (row.get('site')!=dict(module='gamemd.exe',rva='0x307a39') or
                row['seq']<=before['seq'] or
                any(row.get(k)!=before.get(k) for k in ('frame','thread','event_seq')) or
                any(row.get('object',{}).get(k)!=before.get('object',{}).get(k)
                    for k in ('pointer','candidate_id','vtable'))):
                issues.append('invalid invalidation return context')
            pairs.append(dict(before_seq=before['seq'],after_seq=row['seq'],frame=row.get('frame'),
                receiver=before.get('object'),expired=before.get('expired'),method=before.get('method'),
                old_target=before.get('old_target'),final_target=row.get('final_target')))
    if pending: issues.append('unconfirmed invalidation calls')
    return dict(pairs=pairs,issues=issues,root_cause_confirmed=False,
        limitation='Call input/return observations only; no full notification ancestry or intermediate store coverage.')
