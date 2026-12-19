"""Execute current-PE extension helpers on synthetic Infantry objects.

This is local CPU evidence, not game execution or proof of natural reachability.
Run with conda run -n waw2. Never modifies the executable.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_EBX, UC_X86_REG_ESP, UC_X86_REG_EIP
from export_infantry_pe_evidence import EXPECTED_SHA256

OBJ, TYPE, NEXT_TYPE, EXT, RULES = 0x20000000, 0x20002000, 0x20004000, 0x20006000, 0x20008000
STACK, STOP = 0x30000000, 0x3000F000

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Refusing to overwrite evidence')
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == EXPECTED_SHA256
    pe = pefile.PE(data=raw, fast_load=True)
    image = pe.get_memory_mapped_image()
    cases = []

    def machine():
        uc = Uc(UC_ARCH_X86, UC_MODE_32)
        base = pe.OPTIONAL_HEADER.ImageBase
        uc.mem_map(base, (max(len(image), pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095)
        uc.mem_write(base, image)
        uc.mem_map(OBJ, 0x10000)
        uc.mem_map(STACK, 0x10000)
        def w(addr, value):
            uc.mem_write(addr, struct.pack('<I', value & 0xffffffff))
        def r(addr):
            return struct.unpack('<I', bytes(uc.mem_read(addr, 4)))[0]
        w(OBJ, 0x7EB058)
        w(OBJ+0x6C0, TYPE)
        w(TYPE+0xA90, EXT)
        w(TYPE+0xA0, 100)
        w(0x8871E0, RULES)
        w(STACK+0x8000, STOP)
        uc.reg_write(UC_X86_REG_ESP, STACK+0x8000)
        uc.reg_write(UC_X86_REG_ECX, OBJ)
        uc.reg_write(UC_X86_REG_ESI, OBJ)
        uc.reg_write(UC_X86_REG_EBX, OBJ+0x150)
        return uc, w, r

    def execute(uc, entry):
        trace = []
        handle = uc.hook_add(UC_HOOK_CODE, lambda u,a,s,d: trace.append(hex(a)))
        try:
            uc.emu_start(entry, STOP, timeout=1000000, count=3000)
        finally:
            uc.hook_del(handle)
        assert uc.reg_read(UC_X86_REG_EIP) == STOP
        return trace

    # Enter after the frame-modulo gate: the helper's real Infantry type dispatch
    # and health cap execute; caller/eligibility/interval remain outside this test.
    for health, increment, expected in ((50,7,57),(98,7,100),(100,7,100),(110,7,100),(50,0,50),(50,-7,43)):
        uc,w,r = machine()
        w(OBJ+0x6C, health)
        w(RULES+0x19CC, increment)
        w(RULES+0x19C8, 29)
        # The full helper pushed ESI before this entry.
        w(STACK+0x7FFC, OBJ)
        uc.reg_write(UC_X86_REG_ESP, STACK+0x7FFC)
        trace = execute(uc, 0xC30E19)
        actual = r(OBJ+0x6C)
        assert actual == expected
        cases.append({'name':f'infantry_health_{health}_increment_{increment}',
                      'entry':'0xc30e19','health':health,'increment':increment,
                      'actual':actual,'expected':expected,'passed':True,'trace':trace})

    for old_health, old_sequence in ((42,3),(100,28)):
        uc,w,r = machine()
        uc.mem_write(EXT+0xA4, b'\x01')
        w(TYPE+0xEE0, NEXT_TYPE)
        w(NEXT_TYPE+0xA0, 175)
        w(OBJ+0x6C, old_health)
        w(OBJ+0x6C4, old_sequence)
        w(OBJ+0x150, 0x3F800000)
        trace = execute(uc, 0xC28090)
        actual = {'type':r(OBJ+0x6C0),'health':r(OBJ+0x6C),
                  'sequence':r(OBJ+0x6C4),'rank_value_bits':r(OBJ+0x150),
                  'return':uc.reg_read(UC_X86_REG_EAX)}
        expected = {'type':NEXT_TYPE,'health':175,'sequence':old_sequence,'rank_value_bits':0,'return':0}
        assert actual == expected
        cases.append({'name':f'infantry_type_change_sequence_{old_sequence}',
                      'entry':'0xc28090','actual':actual,'expected':expected,
                      'passed':True,'trace':trace})
    result = {'schema':'infantry-extension-helper-emulation-v1','binary_sha256':digest,
              'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'passed':len(cases),'total':len(cases),'cases':cases,
              'limitations':['Synthetic zero-filled objects and rules; actual Infantry vtable and type getter.',
                             'No helper calls stubbed; health test starts after interval gate.',
                             'Transformation tests force extension flag and valid replacement type.',
                             'Does not establish INI key binding, initialization, caller eligibility, gameplay, saves or multiplayer.',
                             'Current sample includes extension sections of unproven origin.']}
    with args.output.open('x',encoding='utf-8') as out:
        json.dump(result,out,ensure_ascii=False,indent=2)
        out.write('\n')
    print(json.dumps({'output':str(args.output),'passed':len(cases),'total':len(cases)}))

if __name__ == '__main__':
    main()
