"""Observed ID assignment epochs, not allocation/free lifetime proof."""
KINDS=('object-id-before','object-id-after')

def command_origins(case,limit=float('inf')):
    """One chronological pass, local pointer lookup, no cross-client lifetime claim."""
    if __package__:
        from .re_object_destruction import KINDS as DESTROY_KINDS, summarize as destroyed
    else:
        from re_object_destruction import KINDS as DESTROY_KINDS, summarize as destroyed
    rows=sorted((r for f in case[1].values() for kind in (*KINDS,*DESTROY_KINDS,'mission-call-before')
                 for r in f.get(kind,[]) if r['seq']<limit),key=lambda r:r['seq'])
    summary=summarize(rows)
    destruction=destroyed(rows)
    ends={r['after_seq']:r for r in destruction['completed']}
    assignments={a['after_seq']:a for a in summary['assignments']}
    latest={}; ended={}; links=[]
    for row in rows:
        assignment=assignments.get(row['seq'])
        if assignment is not None:
            latest[assignment['pointer']]=assignment
            ended.pop(assignment['pointer'],None)
        if row['seq'] in ends:
            end=ends[row['seq']];ended[end['pointer']]=end
        if row['kind']!='mission-call-before': continue
        obj=row.get('object',{}); prior=latest.get(obj.get('pointer'))
        status='no-prior-observed-assignment'
        if prior is not None:
            status='matches-last-observed-assignment' if prior['assigned_id']==obj.get('candidate_id') else 'identity-changed-without-observed-assignment'
        if obj.get('pointer') in ended:
            status='reference-after-observed-destruction-without-new-assignment'
        if summary['issues'] or destruction['issues']:
            status='invalid-assignment-evidence'
        links.append(dict(call_seq=row['seq'],event_seq=row.get('event_seq'),name=row.get('name'),
            frame=row.get('frame'),status=status,observed_candidate_id=obj.get('candidate_id'),assignment=prior,
            last_observed_destruction=ended.get(obj.get('pointer'))))
    return dict(client=case[0].get('client_id'),assignment_count=len(summary['assignments']),
        issues=summary['issues']+destruction['issues'],command_links=links,root_cause_confirmed=False,
        limitation=summary['limitation'])

def summarize(rows):
    pending={}; history={}; issues=[]; assignments=[]
    for row in rows:
        if row['kind']==KINDS[0]:
            if row['seq'] in pending: issues.append('duplicate ID assignment entry')
            pending[row['seq']]=row
            if row.get('site')!=dict(module='gamemd.exe',rva='0x10230'):
                issues.append('unverified ID assignment site')
        elif row['kind']==KINDS[1]:
            before=pending.pop(row.get('before_seq'),None)
            if before is None: issues.append('orphan ID assignment return');continue
            if any(row.get(k)!=before.get(k) for k in ('frame','thread','event_seq','pointer')):
                issues.append('ID assignment context mismatch');continue
            if row['seq']<=before['seq']:
                issues.append('invalid ID assignment sequence order');continue
            pointer=row.get('pointer')
            try: address=int(pointer,16) if isinstance(pointer,str) else 0
            except ValueError: address=0
            if not 0<address<=0xffffffff:
                issues.append('invalid object pointer');continue
            value=row.get('assigned_id')
            if type(value) is not int or not 0<=value<=0xffffffff:
                issues.append('invalid assigned ID');continue
            previous=history.get(row['pointer'])
            entry=dict(pointer=row['pointer'],assigned_id=value,old_id=before.get('old_id'),
                before_seq=before['seq'],after_seq=row['seq'],frame=row['frame'],
                observed_assignment_epoch=previous['observed_assignment_epoch']+1 if previous else 1,
                previous_assignment_seq=previous['after_seq'] if previous else None)
            assignments.append(entry);history[row['pointer']]=entry
    if pending: issues.append('unconfirmed ID assignments')
    return dict(assignments=assignments,issues=issues,root_cause_confirmed=False,
        limitation='Epoch counts observed assignments only; no proof of allocation, destruction, all ID writers or save/load identity.')
