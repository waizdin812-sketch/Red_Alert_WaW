"""Validate selected machine-store confirmations and local factory lifetimes.

No hardware watchpoints, all-writer coverage, or general root-cause assertion.
Raw pointers and local lifecycle sequence numbers never match across clients.
"""
from collections import defaultdict
import json

if __package__:
    from .re_event_payload import decode_event
else:
    from re_event_payload import decode_event

KINDS=('production-write-before','production-write-after','factory-lifetime')
CONTEXT=('production-enter','production-leave','event-enter','event-leave')


def key(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'))


def analyze_client(case,limit=float('inf')):
    meta,frames=case[:2]
    rows=sorted((r for f in frames.values() for kind in KINDS+CONTEXT for r in f.get(kind,[]) if r['seq']<limit),key=lambda r:r['seq'])
    events={r['seq']:r for r in rows if r['kind']=='event-enter'}
    calls={r['seq']:r for r in rows if r['kind']=='production-enter'}
    returns={r['call_seq']:r for r in rows if r['kind']=='production-leave'}
    issues=[];pending={};life_entries={};lives={};active={};writes=[];lifetimes=[]
    def command(seq):
        if seq is None:return None
        event=events.get(seq)
        if not event:
            issues.append('production write event history missing');return {'missing':True}
        decoded=decode_event(event,meta)
        if decoded['status']!='decoded':issues.append('production write command semantics unavailable')
        return dict(frame=event['frame'],event_type=event['event_type'],house=event['house'],
                    event_frame=event['event_frame'],decoded=decoded)
    for row in rows:
        kind=row['kind']
        if kind=='factory-lifetime':
            phase=row['phase'];pointer=row['pointer']
            if phase.endswith('-enter'):
                if row['seq'] in life_entries:issues.append('duplicate factory lifetime entry')
                life_entries[row['seq']]=row
                if phase=='construct-enter' and (pointer in active or row.get('prior_unclosed_birth') is not None):
                    issues.append('factory address reused without recorded destruction')
                if phase=='destroy-enter':
                    birth=(row.get('lifetime') or {}).get('birth_seq')
                    if active.get(pointer)!=birth or birth not in lives:issues.append('destruction without live factory birth')
                    elif row.get('state',{}).get('factory_id')!=lives[birth]['factory_id']:
                        issues.append('destruction candidate identity differs')
            else:
                entry=life_entries.pop(row.get('enter_seq'),None)
                if not entry or any(entry.get(k)!=row.get(k) for k in ('pointer','thread','event_seq')):
                    issues.append('invalid factory lifecycle return');continue
                if entry['phase'].replace('enter','leave')!=phase:
                    issues.append('factory lifecycle phase mismatch');continue
                if phase=='construct-leave':
                    state=row.get('state') or {};factory_id=state.get('factory_id')
                    if row.get('returned_pointer')!=pointer or type(factory_id) is not int:
                        issues.append('factory constructor identity invalid');continue
                    anchor=dict(factory_id=factory_id,frame=row['frame'],command=command(row.get('event_seq')),
                                caller=entry.get('caller'),site=entry.get('site'))
                    life=dict(birth_seq=row['seq'],entry_seq=entry['seq'],pointer=pointer,factory_id=factory_id,
                              anchor=anchor,destroy_entry_seq=None,destroy_leave_seq=None)
                    lives[row['seq']]=life;active[pointer]=row['seq'];lifetimes.append(life)
                else:
                    birth=(entry.get('lifetime') or {}).get('birth_seq');life=lives.get(birth)
                    if row.get('lifetime')!=entry.get('lifetime'):issues.append('destruction lifetime return differs')
                    if life:
                        life.update(destroy_entry_seq=entry['seq'],destroy_leave_seq=row['seq'])
                    if active.get(pointer)==birth:active.pop(pointer,None)
            continue
        if kind=='production-write-before':
            if row['seq'] in pending:issues.append('duplicate production store entry')
            pending[row['seq']]=row
            continue
        if kind!='production-write-after':continue
        before=pending.pop(row.get('before_seq'),None)
        if not before:
            issues.append('orphan production store confirmation');continue
        errors=[]
        if any(before.get(k)!=row.get(k) for k in ('thread','frame','event_seq','pointer','factory_id','name','call_seq','lifetime')):
            errors.append('production store identity/timing changed')
        left=before.get('fields',[]);right=row.get('fields',[])
        if not left or [(f['name'],f['offset'],f['width']) for f in left]!=[(f['name'],f['offset'],f['width']) for f in right]:
            errors.append('production store field layout mismatch')
        numeric=[];pointer_values=[]
        for old,new in zip(left,right):
            if old.get('proposed_value')!=new.get('actual_value'):
                errors.append('production store confirmation differs from input')
            width=old.get('width')
            if width not in (1,4) or any(type(v) is not int or not 0<=v<2**(8*width)
                    for v in [old.get('old_value'),old.get('proposed_value'),new.get('actual_value')]):
                errors.append('invalid production store value width')
            operand=old.get('operand')
            if operand:
                predicted=operand['value']-(operand.get('subtract_value') or 0)
                if width in (1,4) and predicted%(2**(8*width))!=old['proposed_value']:
                    errors.append('production store operand calculation mismatch')
            item=dict(name=old['name'],offset=old['offset'],width=width,old=old['old_value'],
                      proposed=old['proposed_value'],actual=new.get('actual_value'),operand=operand,
                      instruction=old.get('instruction'))
            if old['name']=='object_pointer':
                pointer_values.append(item)
                # Pointer equality is local only; product lifecycle is not yet recorded.
                numeric.append(dict(name=old['name'],old_nonnull=bool(item['old']),new_nonnull=bool(item['actual'])))
            else:numeric.append(item)
        birth=(before.get('lifetime') or {}).get('birth_seq');life=lives.get(birth)
        if (not life or active.get(before['pointer'])!=birth or life['pointer']!=before['pointer'] or
                life['factory_id']!=before['factory_id'] or
                (before.get('lifetime') or {}).get('candidate_id')!=before['factory_id']):errors.append('store without matching live factory birth')
        call_seq=before.get('call_seq');call=calls.get(call_seq);leave=returns.get(call_seq)
        if call_seq is not None:
            if (not call or not leave or not call_seq<before['seq']<row['seq']<leave['seq'] or
                    call.get('thread')!=before['thread'] or call.get('frame')!=before['frame'] or
                    call.get('event_seq')!=before.get('event_seq') or
                    call.get('name')!=before.get('call_name') or
                    call.get('state',{}).get('pointer')!=before['pointer'] or
                    call.get('state',{}).get('factory_id')!=before['factory_id']):
                errors.append('production store call link invalid or incomplete')
        anchor=dict(frame=before['frame'],site=before.get('site'),name=before['name'],
            confirm_site=before.get('confirm_site'),
            lifetime=life['anchor'] if life else None,command=command(before.get('event_seq')),
            call_name=before.get('call_name'),caller=call.get('caller') if call else None)
        writes.append(dict(anchor=anchor,before_seq=before['seq'],after_seq=row['seq'],
                           fields=numeric,local_pointer_fields=pointer_values,issues=errors))
        issues.extend(errors)
    if pending:issues.append('unconfirmed production stores before comparison boundary')
    if life_entries:issues.append('incomplete factory lifecycle call before comparison boundary')
    return dict(client=meta.get('client_id'),writes=writes,lifetimes=lifetimes,issues=list(dict.fromkeys(issues)))


def comparable_fields(fields):
    """Compare only bits consumed by each audited store; preserve raw evidence.

    A MOV of BL/AL records the full source register for local inspection, but
    its unrelated upper 24 bits must not create a cross-client divergence.
    """
    result=[]
    for field in fields:
        value=dict(field)
        operand=field.get('operand')
        if operand and field.get('width') in (1,4):
            operand=dict(operand)
            modulus=2**(8*field['width'])
            for name in ('value','subtract_value'):
                if type(operand.get(name)) is int:
                    operand[name]%=modulus
            value['operand']=operand
        result.append(value)
    return result


def compare_writes(cases,limits=None,display_limit=100):
    limits=limits if limits is not None else [float('inf')]*len(cases)
    if len(limits)!=len(cases):raise ValueError('One write boundary per client required')
    clients=[analyze_client(c,b) for c,b in zip(cases,limits)]
    groups=[]
    for client in clients:
        group=defaultdict(list)
        for write in client['writes']:group[key(write['anchor'])].append(write)
        groups.append(group)
    findings=[];matched=0
    for anchor in sorted(set().union(*(set(g) for g in groups))):
        matches=[g.get(anchor,[]) for g in groups]
        if any(len(v)!=1 for v in matches):
            findings.append(dict(classification='write-alignment-unresolved',anchor=json.loads(anchor),counts=[len(v) for v in matches]));continue
        writes=[v[0] for v in matches]
        modules=set()
        def collect(value):
            if isinstance(value,dict):
                if 'module' in value:modules.add(value['module'])
                for v in value.values():collect(v)
            elif isinstance(value,list):
                for v in value:collect(v)
        for w in writes:collect(w['anchor'])
        compatible=all(module and all(c[0].get('module_hashes',{}).get(module) for c in cases) and
            len({c[0]['module_hashes'][module] for c in cases})==1 for module in modules)
        if any(w['issues'] for w in writes) or not compatible:
            findings.append(dict(classification='write-evidence-incomplete',anchor=json.loads(anchor),evidence=writes));continue
        matched+=1
        reference=comparable_fields(writes[0]['fields'])
        if any(comparable_fields(w['fields'])!=reference for w in writes[1:]):
            findings.append(dict(classification='confirmed-store-input-or-result-difference',anchor=json.loads(anchor),evidence=writes))
    return dict(clients=clients,matched_writes=matched,total=len(findings),findings=findings[:display_limit],
        omitted=max(0,len(findings)-display_limit),issues=[c['client']+': '+i for c in clients for i in c['issues']],
        root_cause_confirmed=False,scope='Selected confirmed instruction blocks and recorded factory births. Raw product pointers compare only by nullness; product lifetime, unobserved operands and other writers remain unknown. Timed stores without an active command are not attributed to the nearest earlier command.')
