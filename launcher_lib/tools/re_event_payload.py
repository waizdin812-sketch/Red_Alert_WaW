"""359 event fields supported by both constructor and executed handler reads.

Offsets below are relative to payload (event+7). Never compare unused tail bytes.
Names are local YRpp hypotheses; instruction windows establish offsets and widths.
"""
import struct

if __package__:
    from .audit_sync_binary import SHA256
else:
    from audit_sync_binary import SHA256

SUPPORTED_PROFILES={'359-rng-crc-events-v4','359-rng-crc-events-v5','359-rng-crc-events-v6','359-rng-crc-events-v7','359-rng-crc-events-v8','359-rng-crc-events-v9','359-rng-crc-events-v10','359-rng-crc-events-v11-damage'}
SUPPORTED_PROFILES.add('359-rng-crc-events-v12-area-damage')
SUPPORTED_PROFILES.add('359-rng-crc-events-v13-production')


def mission_fields(raw):
    """Ordinary type4 dispatch. Planning==1 takes a separate unaudited path."""
    if len(raw)!=104:
        raise ValueError('Expected full 104-byte event payload')
    if raw[22]==1:
        return None
    def target(offset):
        kind=raw[offset+4]
        return {'id':struct.unpack_from('<I',raw,offset)[0] if kind else 0,'kind':kind}
    # 4C74A2 tests follow kind for nonzero; 4C71xx tests planning for exactly 1.
    # Null target IDs and byte6/padding are not semantic inputs on this path.
    return {'source':target(0),'mission':raw[5],'target':target(7),
            'destination':target(12),'follow':target(17),'planning':False}


def decode_event(row,meta):
    if meta.get('exe_sha256')!=SHA256 or meta.get('profile') not in SUPPORTED_PROFILES:
        return {'status':'unsupported-binary-or-profile'}
    kind=row.get('event_type')
    names={4:'MegaMission',0x0B:'Place',0x0E:'Produce',0x0F:'Suspend',0x10:'Abandon',0x17:'SellCell',0x26:'ProduceBulk',0x2E:'AbandonAll'}
    if kind not in names:
        return {'status':'unsupported-event-type','event_type':kind}
    try:
        raw=bytes.fromhex(row['payload_hex'])
    except (KeyError,TypeError,ValueError):
        return {'status':'invalid-payload'}
    if len(raw)!=104: return {'status':'invalid-payload'}
    if kind==4:
        fields=mission_fields(raw)
        if fields is None:
            return {'status':'unsupported-event-variant','event_name':'MegaMission',
                    'reason':'Planning byte equals 1; separate 0x637E00 path not audited'}
        evidence=['0x4C6860..0x4C68DD','0x4C71CA..0x4C74CB',
                  '0x6FFBE0..0x6FFDFA','0x646E90..0x646F62']
    elif kind==0x17:
        fields={'cell_x':struct.unpack_from('<h',raw,0)[0],
                'cell_y':struct.unpack_from('<h',raw,2)[0]}
        evidence=['0x4C6FB3..0x4C6FDE']
    else:
        fields={'abstract_type':struct.unpack_from('<i',raw,0)[0],
                'type_index':struct.unpack_from('<i',raw,4)[0],
                'naval':struct.unpack_from('<I',raw,8)[0]!=0}
        evidence=['0x4C6970..0x4C69DC','0x4C70E1..0x4C718C']
        if kind==0x0E: evidence.append('0xB9EE80..0xB9EEA7')
        if kind==0x26: evidence.extend(['0xB9EE00','0xB9EE30','0xB9EEB0'])
        if kind==0x0B:
            fields.update(cell_x=struct.unpack_from('<h',raw,12)[0],
                          cell_y=struct.unpack_from('<h',raw,14)[0])
            evidence.append('0x4C6AE0..0x4C6B60')
    return {'status':'decoded','event_name':names[kind],'fields':fields,
            'evidence_windows':evidence,
            'scope':'Dispatch-consumed fields only. Enum/index identities require matching game inputs; downstream reads and runtime patches may add semantics.'}
