"""Bounded byte-candidate inventory, never a control-flow completeness claim."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct

from tools.audit_sync_binary import SHA256

COUNT = 0xA802C8


def audit(exe: Path, xrefs: Path | None = None) -> dict:
    import capstone
    from capstone import x86_const as x86
    import pefile

    raw = exe.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != SHA256:
        raise ValueError('Unsupported EXE SHA-256; candidate addresses rejected')
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    decoder.detail = True
    candidates = {}
    sections = []
    with pefile.PE(data=raw, fast_load=True) as pe:
        base = pe.OPTIONAL_HEADER.ImageBase
        if base != 0x400000 or pe.FILE_HEADER.Machine != 0x14C:
            raise ValueError('Expected x86 preferred image base 0x400000')
        for section in pe.sections:
            if not section.Characteristics & 0x20000000:
                continue
            data = section.get_data()
            start = base + section.VirtualAddress
            sections.append(dict(name=section.Name.rstrip(b'\0').decode('ascii', 'replace'),
                                 va=hex(start), raw_bytes=len(data)))
            cursor = 0
            while True:
                offset = data.find(struct.pack('<I', COUNT), cursor)
                if offset < 0:
                    break
                cursor = offset + 1
                # MOV moffs32 has one opcode byte; MOV r/m32,r32 has two.
                # Decoding from these bounded candidates does not establish reachability.
                for prefix in (1, 2):
                    begin = offset - prefix
                    if begin < 0:
                        continue
                    ins = next(decoder.disasm(data[begin:begin + 15], start + begin, count=1), None)
                    if not ins or ins.mnemonic != 'mov' or len(ins.operands) != 2:
                        continue
                    target = ins.operands[0]
                    if (target.type != x86.X86_OP_MEM or target.size != 4 or
                            target.mem.base or target.mem.index or target.mem.disp != COUNT):
                        continue
                    candidates[ins.address] = dict(va=hex(ins.address),
                        file_offset=pe.get_offset_from_rva(ins.address-base),
                        bytes=ins.bytes.hex(), size=ins.size,
                        next_va=hex(ins.address+ins.size),
                        instruction=ins.mnemonic+' '+ins.op_str,
                        status='byte-candidate; control flow and runtime not established')
    result = dict(exe_sha256=digest, source=str(exe.resolve()),
        scope='Executable-section direct absolute MOV dword stores to OutList.count only',
        capstone_version=capstone.__version__, sections=sections,
        candidate_count=len(candidates), candidates=[candidates[a] for a in sorted(candidates)],
        limitations=[
            'Byte-pattern candidate starts may be data or unreachable/misaligned instructions.',
            'Indirect, aliased, other-opcode, DLL and runtime-patched writes are excluded.',
            'This is an audit inventory, not a list of safe hook sites or complete inputs.',
            'Provider xrefs can omit patched paths; absence is not proof of no write.'])
    windows = {}
    with pefile.PE(data=raw, fast_load=True) as pe:
        for name, (start, end) in {
                'general_stack_enqueue':(0x6521c0,0x65222f),
                'rewrite_copy_and_remove':(0x649dfb,0x649f69),
                'serialized_rewrite_copy_remove':(0x64b9b3,0x64bdae),
                'dolist_dispatch':(0x64c8f8,0x64c916),
                'alternate_dispatch':(0x64cbf4,0x64cc0f)}.items():
            instructions = list(decoder.disasm(pe.get_data(start-base,end-start),start))
            if not instructions or sum(i.size for i in instructions) != end-start:
                raise ValueError('Incomplete instruction window: '+name)
            windows[name] = dict(start=hex(start), end_exclusive=hex(end),
                instructions=[dict(va=hex(i.address),bytes=i.bytes.hex(),
                    instruction=i.mnemonic+' '+i.op_str) for i in instructions])
    result['verified_decode_windows'] = windows
    if xrefs is not None:
        evidence = json.loads(xrefs.read_text(encoding='utf-8-sig'))
        if evidence['subject']['digest']['sha256'] != digest:
            raise ValueError('REA xrefs image identity differs')
        if int(evidence['parameters']['address'], 16) != COUNT:
            raise ValueError('REA xrefs target differs')
        addresses = {int(a, 16) for a in evidence['normalized_result']}
        result['rea_comparison'] = dict(evidence_id=evidence['evidence_id'],
            candidate_stores_missing_from_xrefs=[hex(a) for a in sorted(candidates.keys()-addresses)],
            candidate_stores_present_in_xrefs=sum(a in addresses for a in candidates))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, default=Path('gamemd.exe'))
    parser.add_argument('--xrefs', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.exe, args.xrefs)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k not in ('candidates', 'sections','verified_decode_windows')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
