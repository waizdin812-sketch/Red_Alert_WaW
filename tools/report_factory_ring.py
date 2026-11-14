"""Report decoded ring observations without inferring fault causality."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
if __package__:
    from .decode_factory_ring import decode
else:
    from decode_factory_ring import decode

def summarize(capture):
    rows = capture['records']
    lifetimes = {}
    pending, pairs, unmatched = {}, [], []
    for row in rows:
        identity = row['observed_lifetime']
        key = (row['factory'], identity)
        if row['kind'] == 1:
            if identity is None:
                unmatched.append(dict(sequence=row['sequence'], reason='missing-constructor'))
            else:
                pending.setdefault(key, []).append(row)
        elif row['kind'] == 5:
            stack = pending.get(key, []) if identity is not None else []
            if stack and stack[-1]['caller'] == row['caller']:
                before = stack.pop()
                pairs.append(dict(lifetime=identity, factory=row['factory'],
                    entry_sequence=before['sequence'], exit_sequence=row['sequence'],
                    queue_before=before['queue_count'], queue_after=row['queue_count'],
                    object_before=before['object'], object_after=row['object'],
                    raw_exit_eax=row['auxiliary'], request_execution='unknown'))
            else:
                unmatched.append(dict(sequence=row['sequence'], reason='unmatched-exit'))
        if identity is None:
            continue
        key = (row['factory'], identity)
        group = lifetimes.setdefault(key, dict(factory=row['factory'], lifetime=identity,
            first_frame=row['frame'], last_frame=row['frame'], operations=collections.Counter()))
        group['last_frame'] = row['frame']
        group['operations'][row['operation']] += 1
    for stack in pending.values():
        unmatched.extend(dict(sequence=r['sequence'], reason='missing-exit') for r in stack)
    addresses = collections.Counter(key[0] for key in lifetimes)
    return dict(selftest=capture['selftest'], retained=len(rows),
        first_mismatch=capture.get('first_mismatch'),
        frame_range=[rows[0]['frame'], rows[-1]['frame']] if rows else None,
        ring_full=capture['retained'] == capture['capacity'],
        unknown_lifetime_records=sum(r['observed_lifetime'] is None for r in rows),
        operation_counts=dict(collections.Counter(r['operation'] for r in rows)),
        null_product_counts=dict(collections.Counter(r['operation'] for r in rows if r['object']=='0x0')),
        reused_addresses={a:n for a,n in addresses.items() if n>1},
        lifetimes=list(lifetimes.values()), restart_pairs=pairs, unmatched_restarts=unmatched,
        source_exe_sha256=capture['source_exe_sha256'],
        limitations=capture['limitations'] + [
            'Null products are observations, not fault diagnoses.',
            'No complete event execution history, registry snapshot or original divergence instruction.',
            'Missing destructor entry is not proof of a leak.'])

def markdown(result):
    lines = ['# Factory observation report', '',
        'Self-test: '+str(result['selftest'])+'; capture provenance must be checked separately.',
        '', 'Retained records: '+str(result['retained']),
        'Frame range: '+str(result['frame_range']),
        'Unknown constructor history: '+str(result['unknown_lifetime_records']), '',
        '| Operation | Count | Null product |', '|---|---:|---:|']
    for name,count in result['operation_counts'].items():
        lines.append('| {} | {} | {} |'.format(name,count,result['null_product_counts'].get(name,0)))
    mismatch=result.get('first_mismatch')
    lines += ['', '## First observed mismatch', '']
    if mismatch:
        lines += ['Observed frame: {}; source frame: {}.'.format(mismatch['frame'],mismatch['source_frame']),
            'Local CRC: `{:08X}`; remote CRC: `{:08X}`.'.format(mismatch['local_crc'],mismatch['remote_crc']),
            'Sender: {}; event type: {}; event frame: {}; delay: {}.'.format(
                mismatch['sender'],mismatch['event_type'],mismatch['event_frame'],mismatch['delay']),
            'Native diagnostic flag: {}; expected report: {}.'.format(
                mismatch['raw_enable_mp_sync_debug'],mismatch['selected_report_if_mismatch']),
            mismatch['scope']]
    else:
        lines.append('No committed mismatch metadata in this capture; this does not prove synchronization.')
    lines += ['', '## Observed address reuse', '', '| Local address | Constructor lifetimes |', '|---|---:|']
    lines += ['| {} | {} |'.format(a,n) for a,n in result['reused_addresses'].items()]
    lines += ['', '## Restart observations', '',
        'Matched: {}; unmatched: {}.'.format(len(result['restart_pairs']),len(result['unmatched_restarts'])),
        'Raw exit EAX alone does not establish that a production request executed.', '',
        '## Evidence limits', '']
    lines += ['- '+item for item in result['limitations']]
    return '\n'.join(lines)+'\n'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--allow-selftest',action='store_true')
    args=parser.parse_args()
    companion=args.output.with_suffix('.json')
    if args.output.suffix.lower()!='.md' or args.output.exists() or companion.exists():
        parser.error('Require a new .md output and unused .json companion')
    raw=args.input.read_bytes()
    result=summarize(decode(raw,allow_selftest=args.allow_selftest))
    result['capture_sha256']=hashlib.sha256(raw).hexdigest()
    args.output.write_text(markdown(result),encoding='utf-8')
    companion.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(args.output)

if __name__=='__main__': main()
