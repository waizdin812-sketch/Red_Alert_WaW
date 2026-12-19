"""Observed local damage call ancestry, never a cross-client identity proof."""
from collections import defaultdict


class DamageLinks:
    def __init__(self, required=False, area_required=False):
        self.required = required
        self.area_required = area_required
        self.stacks = defaultdict(list)
        self.area_stacks = defaultdict(list)
        self.area_entries = {}
        self.entries = {}
        self.issues = []

    def consume(self, row):
        kind = row.get('kind')
        stack = self.stacks[row.get('thread')]
        area_stack = self.area_stacks[row.get('thread')]
        if kind == 'area-enter':
            if row.get('parent_area_seq') != (area_stack[-1] if area_stack else None):
                self.issues.append('invalid area parent context')
            if row.get('damage_seq') != (stack[-1] if stack else None):
                self.issues.append('invalid area damage context')
            if row.get('inputs', {}).get('coordinates_read_error'):
                self.issues.append('unreadable area entry snapshot')
            self.area_entries[row['seq']] = row
            area_stack.append(row['seq'])
        elif kind == 'area-leave':
            entry = self.area_entries.get(row.get('area_seq'))
            if not area_stack or area_stack[-1] != row.get('area_seq') or entry is None or any(entry.get(k) != row.get(k) for k in ('event_seq','damage_seq')) or row.get('damage_seq') != (stack[-1] if stack else None):
                self.issues.append('invalid area return context')
            else:
                area_stack.pop()
        elif kind in ('damage-enter','damage-leave','damage-branch','rng','rng-range-result'):
            if self.area_required and 'area_seq' not in row:
                self.issues.append('missing active area context')
            if 'area_seq' in row and row['area_seq'] != (area_stack[-1] if area_stack else None):
                self.issues.append('invalid active area context')
        if kind == 'damage-enter':
            if row.get('parent_damage_seq') != (stack[-1] if stack else None):
                self.issues.append('invalid damage parent context')
            if row.get('object', {}).get('read_errors') or row.get('object', {}).get('read_error') or row.get('inputs', {}).get('damage_read_error'):
                self.issues.append('unreadable damage entry snapshot')
            self.entries[row['seq']] = row
            stack.append(row['seq'])
        elif kind == 'damage-leave':
            entry = self.entries.get(row.get('damage_seq'))
            if not stack or stack[-1] != row.get('damage_seq') or entry is None or entry.get('event_seq') != row.get('event_seq'):
                self.issues.append('invalid damage return context')
            else:
                stack.pop()
        elif kind in ('rng', 'rng-range-result', 'damage-branch'):
            if self.required and 'damage_seq' not in row:
                self.issues.append('missing RNG damage context')
            if 'damage_seq' in row and row['damage_seq'] != (stack[-1] if stack else None):
                self.issues.append('invalid active damage context')

    def finish(self, status):
        # A freeze may happen inside an active call: preserve that open context.
        # A manual stop inside a call is incomplete coverage, not a corrupt return.
        if status == 'stopped' and any(self.stacks.values()):
            self.issues.append('capture stopped inside damage function')
        if status == 'stopped' and any(self.area_stacks.values()):
            self.issues.append('capture stopped inside area function')
        return self.issues


def area_context(case, row):
    if row is None or row.get('area_seq') is None:
        return None
    entries = {r['seq']: r for frame in case[1].values() for r in frame.get('area-enter', [])}
    chain, seen = [], set()
    cursor = row['area_seq']
    while cursor is not None:
        if cursor in seen or cursor not in entries:
            return {'link_error': cursor, 'chain': chain}
        seen.add(cursor)
        entry = entries[cursor]
        chain.append(entry)
        cursor = entry.get('parent_area_seq')
    chain.reverse()
    return {'chain': chain, 'meaning': 'Observed DamageArea ancestry only; each sequence identifies a local invocation, not a synchronized attack identity or proof of splash causation.'}


def damage_context(case, row):
    if row is None or row.get('damage_seq') is None:
        return None
    entries = {r['seq']: r for frame in case[1].values() for r in frame.get('damage-enter', [])}
    returns = {r['damage_seq']: r for frame in case[1].values() for r in frame.get('damage-leave', [])}
    chain, seen = [], set()
    cursor = row['damage_seq']
    while cursor is not None:
        if cursor in seen or cursor not in entries:
            return {'link_error': cursor, 'chain': chain}
        seen.add(cursor)
        entry = entries[cursor]
        returned = returns.get(cursor)
        chain.append({**entry, 'area_context': area_context(case,entry), 'return_seq': returned['seq'] if returned else None,
                      'return_result': returned['result'] if returned else None})
        cursor = entry.get('parent_damage_seq')
    chain.reverse()
    return {'chain': chain, 'meaning': 'Observed synchronous damage calls enclosing this RNG use. Local pointers and candidate IDs do not establish cross-client object lifetime identity; nesting alone does not prove the desync cause.'}


def damage_summary(case, limit, maximum=20):
    entries = sorted((r for frame in case[1].values() for r in frame.get('damage-enter', [])
                      if r['seq'] < limit), key=lambda r: r['seq'])
    returns = {r['damage_seq']: r for frame in case[1].values() for r in frame.get('damage-leave', []) if r['seq'] < limit}
    rng = defaultdict(list)
    for frame in case[1].values():
        for row in frame['rng']:
            if row['seq'] < limit and row.get('damage_seq') is not None:
                rng[row['damage_seq']].append(row['seq'])
    return {'client': case[0]['client_id'], 'enabled': case[0].get('damage_capture', False),
            'observed_entries': len(entries), 'omitted_entries': max(0, len(entries)-maximum),
            'recent_calls': [{**entry, 'return': returns.get(entry['seq']),
                              'area_context': area_context(case,entry),
                              'rng_sequences': rng[entry['seq']],
                              'open_at_boundary': entry['seq'] not in returns} for entry in entries[-maximum:]],
            'scope': 'Local calls before the first differing CRC; no AOE classification or cross-client object alignment is inferred.'}
