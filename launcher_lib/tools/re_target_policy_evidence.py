"""Validate observed EXE359 target policy call and conditional zero store."""
KINDS=('mission-policy-before','mission-clear-before','mission-policy-after')

def summarize(rows):
    pending={}; calls={}; chains=[]; issues=[]
    sites={'mission-policy-before':'0x82b33f','mission-clear-before':'0x82b348',
           'mission-policy-after':'0x82b352'}
    for row in rows:
        kind=row['kind']
        if kind=='mission-call-before': calls[row['seq']]=row
        if kind=='mission-call-after':
            if any(p['row'].get('call_seq')==row.get('before_seq') for p in pending.values()):
                issues.append('target call returned before policy confirmation')
            calls.pop(row.get('before_seq'),None)
        if kind not in KINDS: continue
        call=calls.get(row.get('call_seq'))
        if (not call or call.get('name')!='target' or
            any(row.get(k)!=call.get(k) for k in ('thread','event_seq','frame')) or
            any(row.get('object',{}).get(k)!=call.get('object',{}).get(k) for k in ('pointer','candidate_id','vtable'))):
            issues.append('invalid policy target call context')
        if row.get('site')!=dict(module='gamemd.exe',rva=sites[kind]):
            issues.append('invalid policy site')
        if kind==KINDS[0]:
            if row.get('method')!=dict(module='gamemd.exe',rva='0xf9a50'):
                issues.append('invalid owner predicate method')
            pending[row['seq']]={'row':row,'clear':None}
        elif kind==KINDS[1]:
            p=pending.get(row.get('policy_seq'))
            if not p or p['clear'] is not None: issues.append('orphan/duplicate target clear'); continue
            if row.get('call_seq')!=p['row'].get('call_seq') or row.get('predicate_low_byte')!=0:
                issues.append('clear predicate/context mismatch')
            if row.get('offset')!=0x2b4 or row.get('proposed_value')!=dict(pointer='0x0',candidate_id=None):
                issues.append('invalid zero store evidence')
            p['clear']=row
        else:
            p=pending.pop(row.get('before_seq'),None)
            if p is None: issues.append('orphan policy return'); continue
            before=p['row']; clear=p['clear']; value=row.get('predicate_low_byte')
            if (type(value) is not int or not 0<=value<=255 or
                any(row.get(k)!=before.get(k) for k in ('thread','event_seq','frame','call_seq'))):
                issues.append('invalid policy return/context')
            if (value==0)!=(clear is not None) or row.get('clear_seq')!=(clear['seq'] if clear else None):
                issues.append('predicate branch/store disagreement')
            expected=dict(pointer='0x0',candidate_id=None) if clear else before.get('current_target')
            if row.get('actual_value')!=expected: issues.append('unexplained target policy result')
            chains.append(dict(before_seq=before['seq'],after_seq=row['seq'],call_seq=row.get('call_seq'),
                frame=row.get('frame'),predicate_low_byte=value,cleared=clear is not None,
                before_target=before.get('current_target'),actual_target=row.get('actual_value')))
    if pending: issues.append('unconfirmed target policy calls')
    return dict(chains=chains,issues=issues,root_cause_confirmed=False,
        limitations='Owner pointers local only; callee internals and lifetime identity remain unproven.')
