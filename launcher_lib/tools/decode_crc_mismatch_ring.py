"""Decode the separate CRC mismatch ring schema used by future captures."""
import argparse
import json
import struct
from pathlib import Path


def decode(data):
    if len(data) < 64:
        raise ValueError('Truncated CRC capture')
    magic, version, capacity, width, hoff, roff, total, source = struct.unpack_from('<8s6I32s', data)
    if magic != b'WAWCRNG\0' or version != 1:
        raise ValueError('Unsupported CRC capture format')
    if not 2 <= capacity <= 65536 or capacity & (capacity - 1) or width != 32:
        raise ValueError('Invalid CRC ring dimensions')
    if hoff != 64 or roff != 64 + 12 or total != len(data) or total != roff + capacity * width:
        raise ValueError('Inconsistent CRC capture length/layout')
    nxt, sequence, retained = struct.unpack_from('<III', data, hoff)
    if nxt >= capacity or retained > capacity or nxt != (sequence & (capacity - 1)):
        raise ValueError('Invalid CRC ring header')
    rows = []
    start = (nxt - retained) & (capacity - 1)
    for i in range(retained):
        slot = (start + i) & (capacity - 1)
        seq, frame, kind, local, remote, event, event_frame, aux = struct.unpack_from('<8I', data, roff + slot * width)
        sender, event_type, delay = aux & 0xff, (aux >> 8) & 0xff, (aux >> 16) & 0xff
        if kind != 7 or seq != ((sequence - retained + 1 + i) & 0xFFFFFFFF):
            raise ValueError('Invalid CRC record')
        source_frame = (event_frame - delay) & 0xFFFFFFFF
        rows.append(dict(sequence=seq, frame=frame, local_crc=local, remote_crc=remote,
            event_address=hex(event), event_frame=event_frame, sender=sender,
            event_type=event_type, delay=delay, source_frame=source_frame, slot=slot))
    return dict(version=version, source_exe_sha256=source.hex(), capacity=capacity,
        retained=retained, sequence=sequence, records=rows,
        limitations=['CRC records are local observations and do not establish the remote first divergence.',
                     'Source frame is modulo 2^32: event_frame-delay.',
                     'Event payload and execution order are not present in this schema.'])


def encode(records, capacity=8, source=b'\0' * 32, sequence=None):
    """Build a deterministic fixture/capture image from CRC row dictionaries."""
    if not 2 <= capacity <= 65536 or capacity & (capacity - 1) or len(source) != 32:
        raise ValueError('Invalid CRC ring parameters')
    if sequence is None:
        sequence = len(records)
    retained = min(len(records), capacity)
    if sequence < retained:
        raise ValueError('Sequence precedes retained records')
    roff, total = 76, 76 + capacity * 32
    out = bytearray(total)
    struct.pack_into('<8s6I32s', out, 0, b'WAWCRNG\0', 1, capacity, 32, 64, roff, total, source)
    struct.pack_into('<III', out, 64, sequence & (capacity - 1), sequence, retained)
    for i, row in enumerate(records[-retained:]):
        seq = sequence - retained + 1 + i
        slot = (sequence - retained + i) & (capacity - 1)
        aux = row['sender'] | (row['event_type'] << 8) | (row['delay'] << 16)
        struct.pack_into('<8I', out, roff + slot * 32, seq, row['frame'], 7,
            row['local_crc'], row['remote_crc'], int(row['event_address'], 0)
            if isinstance(row['event_address'], str) else row['event_address'],
            row['event_frame'], aux)
    return bytes(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args()
    print(json.dumps(decode(args.input.read_bytes()), indent=2))


if __name__ == '__main__':
    main()
