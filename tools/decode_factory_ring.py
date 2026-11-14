"""Decode version-1 EXE Factory ring dumps; reject truncated/inconsistent files."""
import argparse
import json
import struct
from pathlib import Path

KINDS = {1: 'restart-entry', 2: 'abandon-entry', 3: 'complete-entry',
         4: 'destructor-entry', 5: 'restart-exit-raw-eax', 6: 'constructor-exit'}


def decode(data, allow_selftest=False):
    if len(data) < 64:
        raise ValueError('Truncated file header')
    magic, version, capacity, width, hoff, roff, total, source = struct.unpack_from('<8s6I32s', data)
    selftest = magic == b'WAWFTST\0'
    if selftest and not allow_selftest:
        raise ValueError('Self-test capture; explicit allow_selftest required')
    if magic not in (b'WAWFRNG\0', b'WAWFTST\0') or version not in (1,2):
        raise ValueError('Unsupported magic or version')
    if not 2 <= capacity <= 65536 or capacity & (capacity - 1):
        raise ValueError('Invalid ring capacity')
    if width != 32 or hoff != 64 or roff < hoff + 12 or roff % 4:
        raise ValueError('Invalid record/header layout')
    if total != len(data) or total != roff + capacity * width:
        raise ValueError('Truncated, extended or inconsistent file length')
    mismatch=None
    if version==2:
        if roff<120: raise ValueError('Missing mismatch metadata space')
        commit,frame,local,remote,event,event_frame,sender,event_type,delay,flag=struct.unpack_from('<10I',data,80)
        if commit not in (0,1): raise ValueError('Invalid mismatch metadata commit')
        if commit:
            if local==remote or max(sender,event_type,delay,flag)>255:
                raise ValueError('Invalid mismatch metadata values')
            mismatch=dict(frame=frame,local_crc=local,remote_crc=remote,event_address=hex(event),
                event_frame=event_frame,sender=sender,event_type=event_type,delay=delay,
                source_frame=(event_frame-delay)&0xffffffff,raw_enable_mp_sync_debug=flag,
                selected_report_if_mismatch='history-slots' if flag else 'current-player',
                scope='First observed unequal CRC comparison; not the original simulation divergence or later branch trace')
    next_slot, sequence, retained = struct.unpack_from('<III', data, hoff)
    if next_slot >= capacity or retained > capacity:
        raise ValueError('Invalid runtime ring bounds')
    if next_slot != sequence & (capacity - 1):
        raise ValueError('Ring slot and sequence disagree')
    if retained < capacity and (sequence != retained or next_slot != retained):
        raise ValueError('Inconsistent partially filled ring')
    start = (next_slot - retained) & (capacity - 1)
    rows = []
    lifetimes = {}
    for index in range(retained):
        slot = (start + index) & (capacity - 1)
        seq, frame, kind, factory, obj, queued, caller, auxiliary = struct.unpack_from('<8I', data, roff + slot * width)
        if kind not in KINDS:
            raise ValueError(f'Unsupported record kind {kind}; refusing Factory-field interpretation')
        if seq != (sequence - retained + 1 + index) & 0xFFFFFFFF:
            raise ValueError(f'Uncommitted or inconsistent sequence at slot {slot}')
        # A constructor return starts a new observed lifetime at this address.
        # Keep the ID through destructor-internal calls; do not infer a new
        # lifetime until a subsequent constructor record actually appears.
        if kind == 6:
            lifetimes[factory] = dict(id=f'{slot}:{seq}', destructor_seen=False)
        lifetime = lifetimes.get(factory)
        if kind == 4 and lifetime is not None:
            lifetime['destructor_seen'] = True
        rows.append(dict(sequence=seq, frame=frame, kind=kind,
            operation=KINDS.get(kind, 'unknown'), factory=hex(factory), object=hex(obj),
            queue_count=queued, caller=hex(caller), auxiliary=auxiliary, slot=slot,
            observed_lifetime=lifetime['id'] if lifetime else None,
            destructor_entry_seen=lifetime['destructor_seen'] if lifetime else None))
    return dict(format_version=version, selftest=selftest, source_exe_sha256=source.hex(), capacity=capacity,
        retained=retained, next_slot=next_slot, sequence=sequence, records=rows,
        first_mismatch=mismatch,
        limitations=['Lifetime IDs are capture-local constructor associations; missing/overwritten constructors remain unknown.',
                     'Destructor entry does not prove destruction completed; nested destructor calls retain the observed lifetime.',
                     'Entry snapshots alone do not establish return values or original RE cause.',
                     'A full ring may have overwritten history; exact overwrite count is not recorded.',
                     'Structural checks do not authenticate content or detect every data corruption.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--allow-selftest', action='store_true')
    args = parser.parse_args()
    result = decode(args.input.read_bytes(), allow_selftest=args.allow_selftest)
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        if args.output.exists(): parser.error('Refusing to overwrite output')
        args.output.write_text(text, encoding='utf-8')
    else:
        print(text)


if __name__ == '__main__':
    main()
