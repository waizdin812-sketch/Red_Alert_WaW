"""Exact signed 32-bit model of audited 0x41BF40, not an RE diagnosis."""
def signed(value):
    value &= 0xffffffff
    return value if value<0x80000000 else value-0x100000000

def predicate(start,duration,clock):
    if any(type(v) is not int or not -0x80000000<=v<=0x7fffffff for v in (start,duration,clock)):
        raise ValueError('Expected signed 32-bit timer fields')
    remaining=duration
    if start!=-1:
        elapsed=signed(clock-start)
        remaining=0 if elapsed>=duration else signed(duration-elapsed)
    return int(remaining>0)

def validate(rows):
    pending={};pairs=[];issues=[]
    for row in rows:
        if row['kind']=='mission-timer-before':
            pending[row['seq']]=row
            if row.get('site')!=dict(module='gamemd.exe',rva='0x1bf40') or row.get('caller')!=dict(module='gamemd.exe',rva='0x82b328'):
                issues.append('invalid timer predicate site/caller')
        elif row['kind']=='mission-timer-after':
            before=pending.pop(row.get('before_seq'),None)
            if before is None: issues.append('orphan timer return');continue
            if any(row.get(k)!=before.get(k) for k in ('frame','thread','event_seq','call_seq')):
                issues.append('invalid timer call context')
            try: expected=predicate(before.get('start'),before.get('duration'),before.get('clock'))
            except ValueError: issues.append('invalid timer inputs');continue
            if row.get('predicate_low_byte')!=expected: issues.append('timer model differs from native return')
            pairs.append(dict(before_seq=before['seq'],after_seq=row['seq'],start=before['start'],
                duration=before['duration'],clock=before['clock'],expected=expected,actual=row.get('predicate_low_byte')))
    if pending: issues.append('missing timer returns')
    return dict(pairs=pairs,issues=issues,root_cause_confirmed=False)
