"""Validate explicit notification nesting; synchronous context is not causal proof."""
KINDS=('invalidation-notify-before','invalidation-notify-after')

def damage_origins(case,limit=float('inf')):
    """Reconstruct same-thread observed call nesting, never nearest-frame matching."""
    if __package__:
        from .re_damage_evidence import DamageLinks,damage_context,area_context
    else:
        from re_damage_evidence import DamageLinks,damage_context,area_context
    kinds=('damage-enter','damage-leave','area-enter','area-leave')+KINDS
    rows=sorted((r for f in case[1].values() for k in kinds for r in f.get(k,[])
                 if r['seq']<limit),key=lambda r:r['seq'])
    links=DamageLinks();origins=[]
    # Restrict context resolution to retained rows too: later returns cannot
    # explain the first differing CRC occurrence.
    retained={frame:{k:[r for r in values if r['seq']<limit] for k,values in f.items()}
              for frame,f in case[1].items()}
    bounded=(case[0],retained)
    for row in rows:
        if row['kind']==KINDS[0]:
            ds=links.stacks[row.get('thread')];ars=links.area_stacks[row.get('thread')]
            local=dict(row,damage_seq=ds[-1] if ds else None,area_seq=ars[-1] if ars else None)
            origins.append(dict(notification_seq=row['seq'],frame=row.get('frame'),
                status='observed-synchronous-damage-context' if ds else 'no-active-recorded-damage',
                damage_context=damage_context(bounded,local),area_context=area_context(bounded,local)))
        else:links.consume(row)
    issues=list(links.issues)
    if len(case)>3:issues.extend(case[3])
    if case[0].get('dropped') or case[0].get('probe_errors'):issues.append('capture loss/errors')
    if issues:
        for origin in origins:origin['status']='unreliable-call-nesting'
    return dict(client=case[0].get('client_id'),origins=origins,issues=list(dict.fromkeys(issues)),
        root_cause_confirmed=False,meaning='Same-thread entry/return nesting only; incomplete function coverage and upstream fault remain unproven.')

def summarize(rows):
    stacks={};entries={};chains=[];issues=[]
    for row in rows:
        kind=row['kind'];thread=row.get('thread');stack=stacks.setdefault(thread,[])
        active=stack[-1] if stack else None
        if kind==KINDS[0]:
            if row.get('parent_invalidation_seq')!=active or row.get('invalidation_seq')!=active:
                issues.append('invalid notification parent link')
            if row.get('site')!=dict(module='gamemd.exe',rva='0x3258d0'):
                issues.append('unverified notification site')
            if row.get('removed_low_byte') not in (0,1):
                issues.append('unsupported notification removed flag')
            entries[row['seq']]=dict(before=row,children=[],rng=[],association=[])
            stack.append(row['seq'])
        elif kind==KINDS[1]:
            entry=entries.get(row.get('before_seq'))
            if not entry or active!=row.get('before_seq') or row.get('invalidation_seq')!=active:
                issues.append('invalid notification return nesting');continue
            before=entry['before']
            if row['seq']<=before['seq'] or any(row.get(k)!=before.get(k) for k in ('frame','thread','event_seq','expired')):
                issues.append('invalid notification return context')
            chains.append(dict(before_seq=before['seq'],after_seq=row['seq'],frame=before['frame'],
                caller=before.get('caller'),expired=before.get('expired'),
                removed_low_byte=before.get('removed_low_byte'),
                target_call_sequences=entry['children'],rng_sequences=entry['rng'],
                association_sequences=entry['association']))
            stack.pop();entries.pop(before['seq'])
        else:
            if row.get('invalidation_seq') is not None and row.get('invalidation_seq')!=active:
                issues.append('record references inactive notification')
            if active is not None and kind in ('invalidation-target-before','rng','rng-range-result',
                    'association-check-before','association-check-after'):
                if row.get('invalidation_seq')!=active:issues.append('missing child notification context')
                if kind=='invalidation-target-before':entries[active]['children'].append(row['seq'])
                elif kind.startswith('association-'):entries[active]['association'].append(row['seq'])
                else:entries[active]['rng'].append(row['seq'])
    if entries:issues.append('unconfirmed notification calls')
    return dict(chains=chains,issues=issues,root_cause_confirmed=False,
        scope='Observed network targets only; no proof of all notifications, object lifetimes, or upstream causal fault.')
