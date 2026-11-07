"""Observed building destructor completion, not universal allocator tracking."""
KINDS=('object-destroy-before','object-destroy-after')

def summarize(rows):
    pending={};completed=[];issues=[]
    for row in rows:
        if row['kind']==KINDS[0]:
            if row['seq'] in pending: issues.append('duplicate destruction entry')
            pending[row['seq']]=row
            if row.get('site')!=dict(module='gamemd.exe',rva='0x59f20'):
                issues.append('unverified destruction site')
            if type(row.get('delete_flags')) is not int:
                issues.append('missing destructor delete flags')
        elif row['kind']==KINDS[1]:
            before=pending.pop(row.get('before_seq'),None)
            if before is None: issues.append('orphan destructor return');continue
            if row['seq']<=before['seq'] or any(row.get(k)!=before.get(k) for k in ('thread','frame','event_seq','pointer','candidate_id')):
                issues.append('invalid destructor return context');continue
            completed.append(dict(pointer=before.get('pointer'),candidate_id=before.get('candidate_id'),
                before_seq=before['seq'],after_seq=row['seq'],frame=row.get('frame'),
                delete_requested=bool(before.get('delete_flags',0)&1),caller=before.get('caller')))
    if pending:issues.append('unconfirmed destructor calls')
    return dict(completed=completed,issues=issues,root_cause_confirmed=False,
        limitation='Only building deleting wrapper observed; does not prove all destruction/free paths or allocator result.')

def lifecycle_links(rows):
    from .re_object_identity import summarize as identities
    ids=identities(rows);destroy=summarize(rows)
    assignments={a['after_seq']:a for a in ids['assignments']}
    ends={a['after_seq']:a for a in destroy['completed']}
    latest={};links=[]
    for row in rows:
        if row['seq'] in assignments:
            a=assignments[row['seq']];latest[a['pointer']]=a
        if row['seq'] in ends:
            end=ends[row['seq']];start=latest.get(end['pointer'])
            links.append(dict(destruction=end,assignment=start,
                id_matches=bool(start and start['assigned_id']==end['candidate_id'])))
    return dict(links=links,issues=ids['issues']+destroy['issues'],root_cause_confirmed=False,limitation=destroy['limitation'])
