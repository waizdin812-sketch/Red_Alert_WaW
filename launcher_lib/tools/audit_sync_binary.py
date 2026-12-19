"""Fingerprint and decode 359 SYNC paths; static evidence, not a cause verdict."""
from __future__ import annotations
import argparse
import hashlib
import json
import struct
from pathlib import Path

SHA256 = '0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba'
WINDOWS = {
    'area_damage_entry': (0x489280, 0x4892DD),
    'aircraft_damage_entry': (0x4165C0, 0x4165EC),
    'building_damage_entry': (0x442230, 0x442260),
    'scenario_seed_handoff': (0x52FC2D, 0x52FEBE),
    'scenario_allocation_prefix': (0x52BA60, 0x52BABE),
    'scenario_constructor_prefix': (0x6832C0, 0x6832DF),
    'scenario_reset_prefix': (0x683560, 0x68357C),
    'event_dispatch_entry': (0x4C6CB0, 0x4C6CD7),
    'event_production_constructor': (0x4C6970, 0x4C69DC),
    'event_placement_constructor': (0x4C6AE0, 0x4C6B60),
    'event_sell_cell_handler': (0x4C6FB3, 0x4C6FDE),
    'event_production_handlers': (0x4C70E1, 0x4C718C),
    'event_produce_359_extension': (0xB9EE80, 0xB9EEA7),
    'production_eligibility_prefix': (0x4FA350, 0x4FA4AA),
    'find_factory': (0x5F7900, 0x5F7A8C),
    'building_temporal_disable': (0x4521C0, 0x452202),
    'building_temporal_enable': (0x452210, 0x452246),
    'building_online': (0x452260, 0x45235C),
    'building_offline_write_prefix': (0x452360, 0x4523A6),
    'main_crc': (0x64DAB0, 0x64DE7D),
    'frame_crc_caller': (0x647260, 0x64733B),
    'framesync_receiver': (0x64C380, 0x64C6FD),
    'diagnostic_capture': (0x650A90, 0x6516E9),
    'scenario_random': (0x65C780, 0x65C7D1),
    'scenario_random_ranged': (0x65C7E0, 0x65C88D),
    'scenario_random_initializer': (0x65C6D0, 0x65C77A),
}
# All observations occur BEFORE the specified instruction executes.
SITES = [
    (0x65C6D0,'random-initialize-entry','83ec14',['ECX=destination RNG (may be stack temporary); seed=u32(ESP+4); do not filter only current Scenario']),
    (0x52FE2C,'scenario-rng-copy-a','b9fd000000',['ESI=source; EDI=Scenario+0x218; next MOV sets ECX=0xFD; REP MOVSD at 0x52FE31; confirm at 0x52FE33']),
    (0x52FE7B,'scenario-rng-copy-b','b9fd000000',['ESI=source; EDI=Scenario+0x218; next MOV sets ECX=0xFD; REP MOVSD at 0x52FE80; confirm at 0x52FE82']),
    (0x52BA94,'scenario-pointer-registration','a330b2a800',['Stores constructor return EAX after CALL 0x6832C0; constructor RNG initialization precedes global registration']),
    (0x4521C0,'temporal-power-off-store','c6816006000000',['old=u8(ECX+0x660); proposed=0; confirm at 0x4521C7']),
    (0x452210,'temporal-power-on-store','c6816006000001',['old=u8(ECX+0x660); proposed=1; confirm at 0x452217']),
    (0x452287,'online-power-store','888660060000',['old=u8(ESI+0x660); proposed=AL; confirm at 0x45228D']),
    (0x452393,'offline-power-store','c6866006000000',['old=u8(ESI+0x660); proposed=0; confirm at 0x45239A']),
    (0x5F7900,'find-factory-entry','83ec08',['ECX=type; stack+4/+8/+12=flags; stack+16=house; returns Building pointer or null']),
    (0x5F7933,'factory-status-input','8a8681000000',['candidate=ESI; index=EBP; byte[ESI+0x81]!=0 rejects']),
    (0x5F794E,'factory-category-input','3981b80e0000',['u32(ECX+0xEB8)!=EAX rejects']),
    (0x5F7962,'factory-power-input','8a8660060000',['byte[ESI+0x660]==0 rejects when requirePower path is taken']),
    (0x5F797A,'factory-mission-return','83f813',['EAX==0x13 rejects; value returned by candidate virtual+0x184']),
    (0x5F7983,'factory-mission-field','83beb400000013',['u32(ESI+0xB4)==0x13 rejects']),
    (0x5F79A8,'factory-canbuild-return','85c0',['signed EAX<=0 rejects; return from 0x4F7870']),
    (0x5F79BB,'factory-owner-mask','8b4c2410',['u32(ESP+0x10)&EAX==0 rejects; both masks from virtual+0x70']),
    (0x4FA42A, 'produce-eligibility-call-input', '8be8',
     ['EAX=resolved type object before MOV EBP,EAX',
      'virtual target=u32(u32(EAX)+0x94), call occurs at 0x4FA438',
      'owner=EDI; args pushed after observation: owner,1,1,0']),
    (0x4FA43E, 'produce-eligibility-result', '85c0',
     ['EAX=return from object virtual method +0x94 at 0x4FA438',
      'next conditional at 0x4FA445: EAX!=0 goes to 0x4FA46A',
      'EAX==0 falls through 0x4FA447; remaining inputs/writers not yet traced']),
    (0x4C6CB0, 'event-dispatch-entry', '81ec70030000',
     ['event=ECX', 'type=u8(event)', 'executed=u8(event+1)',
      'house=s8(event+2)', 'event_frame=u32(event+3)',
      'payload=104 opaque bytes at event+7; do not compare unused bytes as semantic state']),
    (0x64C6F0, 'framesync-compare', '3bd6',
     ['local_crc=EDX', 'event_crc=ESI', 'record=0x8B4204+3*EAX',
      'event_frame=u32(record+3)', 'delay=u8(record+0xD)',
      'crc_source_frame=event_frame-delay', 'sender=u8(record+2)',
      'event_type=u8(record)', 'current_frame=u32(0xA8ED84)']),
    (0x64C6F2, 'framesync-branch', '0f8569050000', ['ZF after comparison; ZF=0 takes mismatch path']),
    (0x64DAB0, 'main-crc-entry', '8b0df83da800', ['current_frame; accumulator is NOT a result at entry']),
    (0x64DB4A, 'collection-1-store', 'a3fc51ac00', ['old=u32(0xAC51FC)', 'new=EAX', 'ESI; logical object identity still needs verification']),
    (0x64DC0E, 'collection-2-store', 'a3fc51ac00', ['old=u32(0xAC51FC)', 'new=EAX', 'EBX']),
    (0x64DCA6, 'collection-3-store', 'a3fc51ac00', ['old=u32(0xAC51FC)', 'new=EAX', 'ESI']),
    (0x64DCDD, 'collection-4-store', 'a3fc51ac00', ['old=u32(0xAC51FC)', 'new=EAX', 'EDI']),
    (0x64DD73, 'layer-store', '890dfc51ac00', ['old=u32(0xAC51FC)', 'new=ECX', 'EBP', 'EDI']),
    (0x64DE1F, 'logic-store', '890dfc51ac00', ['old=u32(0xAC51FC)', 'new=ECX', 'EBP']),
    (0x64DE3F, 'scenario-random-call', 'e83ce90000', ['state=ECX', 'old_accumulator=u32(0xAC51FC)', 'indices=u32(ECX+4),u32(ECX+8); read only']),
    (0x64DE44, 'scenario-random-return', '8b15fc51ac00', ['random_return=EAX', 'old_accumulator=u32(0xAC51FC)']),
    (0x64DE54, 'random-contribution-store', '890dfc51ac00', ['old=u32(0xAC51FC)', 'new=ECX=ROL32(old,1)+EAX modulo 2^32']),
    (0x64DE70, 'diagnostic-capture-call', 'e81b2c0000', ['history_index=ECX', 'main_crc=u32(0xAC51FC)']),
    (0x64731C, 'main-crc-call', 'e88f670000', ['current_frame; NOT a ring store']),
    (0x647334, 'crc-ring-store', '8914857444b000', ['ring_index=EAX', 'new_ring_crc=EDX', 'old_ring_crc=u32(0xB04474+4*EAX)']),
    (0x650AB7, 'diagnostic-random-call-branch-0', 'e8c4bc0000', ['state=ECX; advances state unless disabled']),
    (0x650AF2, 'diagnostic-random-call-branch-1', 'e889bc0000', ['state=ECX; advances state unless disabled']),
]

def audit(path: Path) -> dict:
    import capstone
    import pefile
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != SHA256:
        raise ValueError(f'Unsupported EXE SHA-256: {digest}; no addresses accepted')
    pe = pefile.PE(data=raw, fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    if base != 0x400000 or pe.FILE_HEADER.Machine != 0x14C:
        raise ValueError('Expected x86 PE at preferred base 0x400000')
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    result = {'sha256': digest, 'image_base': hex(base),
              'source': str(path.resolve()), 'capstone_version': capstone.__version__,
              'evidence_kind': 'static-file-bytes', 'windows': {}}
    table_va=0x4C8114
    entries=struct.unpack('<46I',pe.get_data(table_va-base,46*4))
    expected={0xB:0x4C70E1,0xE:0x4C711B,0xF:0x4C7140,0x10:0x4C7163,
              0x17:0x4C6FB3,0x2E:0x4C7188}
    for event_type,target in expected.items():
        if entries[event_type-1]!=target: raise ValueError('Unexpected native dispatch target')
    result['event_dispatch_table']={'address':hex(table_va),
        'file_offset':pe.get_offset_from_rva(table_va-base),
        'index_rule':'type - 1, types 1..0x2E; entry code at 0x4C6CCD',
        'entries':[{'event_type':i+1,'target':hex(t)} for i,t in enumerate(entries)]}
    for name, (start, end) in WINDOWS.items():
        cursor, rows = start, []
        for ins in decoder.disasm(pe.get_data(start-base, end-start), start):
            if ins.address != cursor:
                raise ValueError(f'Decoding gap in {name} at {cursor:#x}')
            rows.append({'address': f'0x{ins.address:08X}', 'rva': hex(ins.address-base),
                         'file_offset': pe.get_offset_from_rva(ins.address-base),
                         'bytes': ins.bytes.hex(), 'size': ins.size,
                         'instruction': f'{ins.mnemonic} {ins.op_str}'.strip()})
            cursor += ins.size
        if cursor != end:
            raise ValueError(f'Incomplete decode {name}: {cursor:#x} != {end:#x}')
        result['windows'][name] = {'start': hex(start), 'end_exclusive': hex(end),
                                   'instructions': rows}
    pe.close()
    return result

def build_plan(binary: dict) -> dict:
    instructions = {r['address']: r for w in binary['windows'].values() for r in w['instructions']}
    sites = []
    for va, role, expected, fields in SITES:
        address = f'0x{va:08X}'
        ins = instructions.get(address)
        if ins is None or ins['bytes'] != expected:
            raise ValueError(f'Unverified instruction at {address}: {ins}')
        sites.append({**ins, 'role': role, 'phase': 'before-instruction', 'record': fields})
    if len({s['address'] for s in sites}) != len(sites):
        raise ValueError('Duplicate observation site')
    return {'schema_version': 2, 'target': 'gamemd.exe', 'sha256': binary['sha256'],
            'image_base': binary['image_base'], 'breakpoints': sites,
            'capture_protocol': [
                'Developer observation plan only; measure runtime overhead before player deployment.',
                'Validate runtime base, disk hash AND loaded bytes; Syringe/other hooks can change memory.',
                'Breakpoints stop BEFORE instructions: store registers contain proposed new values, memory contains old values.',
                'Never call target RNG or CRC functions to inspect them: they advance scenario random state.',
                'Align match, CRC source frame, sender and logical object identity; pointers are process-local.',
                'Preserve execution sequence. Sorting addresses is not execution order. Missing hits are coverage uncertainty.',
            ], 'excluded_candidates': {'0x0069873D': 'No validated simulation role',
                '0x0064DE4A': 'MOV ECX,EDX, not an accumulator store'},
            'limitations': ['Static sites do not establish any incident root cause.',
                'Object identity and incoming event semantics still need runtime verification.',
                'No multiplayer recorder performance or compatibility test performed.']}

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, default=Path('gamemd.exe'))
    parser.add_argument('--output', type=Path, default=Path('docs/sync-binary-audit.json'))
    parser.add_argument('--plan-output', type=Path)
    args = parser.parse_args()
    result = audit(args.exe)
    plan = build_plan(result)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    if args.plan_output:
        args.plan_output.write_text(json.dumps(plan, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'output': str(args.output), 'sha256': result['sha256'],
                      'verified_sites': len(plan['breakpoints']),
                      'instructions': sum(len(w['instructions']) for w in result['windows'].values())}))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
