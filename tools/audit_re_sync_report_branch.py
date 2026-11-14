"""Export hash-guarded static evidence for the alternate SYNC report writer."""
import hashlib
import json
from pathlib import Path

import capstone
import pefile


def emulate_selector(pe):
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_ECX
    results = []
    for enabled in (0, 1):
        machine = Uc(UC_ARCH_X86, UC_MODE_32)
        for address in (0x64C000, 0xB04000, 0x8B4000, 0x2000000):
            machine.mem_map(address, 0x1000)
        machine.mem_write(0x64CC61, pe.get_data(0x24CC61, 0x5E))
        machine.mem_write(0xB04880, bytes([enabled]))
        machine.reg_write(UC_X86_REG_ESP, 0x2000800)
        calls = []

        def observe(uc, address, size, data):
            if address in (0x64CC98, 0x64CCBA):
                calls.append(dict(site=hex(address), slot=uc.reg_read(UC_X86_REG_ECX)))
                # Stub the writer; execute all selector and loop instructions.
                uc.reg_write(UC_X86_REG_EIP, address + 5)

        machine.hook_add(UC_HOOK_CODE, observe)
        machine.emu_start(0x64CC61, 0x64CCBF, count=10000)
        assert machine.reg_read(UC_X86_REG_EIP) == 0x64CCBF
        if enabled:
            assert len(calls) == 256
            assert [c['slot'] for c in calls] == list(range(256))
            assert all(c['site'] == '0x64cc98' for c in calls)
        else:
            assert len(calls) == 1 and calls[0]['site'] == '0x64ccba'
        results.append(dict(enable_mp_sync_debug=enabled, calls=calls, passed=True))
    return results


def audit(path):
    raw = Path(path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != '0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba':
        raise ValueError('Unsupported EXE; refusing fixed addresses')
    pe = pefile.PE(data=raw)
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    windows = {}
    for name, start, end in [('selector', 0x64CC61, 0x64CCBF),
                             ('native_command_line_enable', 0x52F8DB, 0x52F8FB),
                             ('native_debug_toggle', 0x537AF0, 0x537B33),
                             ('history_capture', 0x650A90, 0x6516E9),
                             ('history_writer', 0x6516F0, 0x652061)]:
        instructions = list(decoder.disasm(pe.get_data(start - 0x400000, end - start), start))
        cursor = start
        for ins in instructions:
            if ins.address != cursor:
                raise ValueError('Decode gap')
            cursor += ins.size
        if cursor != end:
            raise ValueError('Incomplete decode')
        windows[name] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                              mnemonic=i.mnemonic, operands=i.op_str) for i in instructions]
    calls = [i for i in windows['history_writer'] if i['mnemonic'] == 'call']
    capture_calls = [i for i in windows['history_capture'] if i['mnemonic'] == 'call']
    strings = {}
    for address in (0x839194, 0x839188, 0x83917C, 0x82657C, 0x8279D8, 0x8279C4):
        strings[hex(address)] = pe.get_data(address - 0x400000, 96).split(b'\0')[0].decode('ascii')
    selector_experiments = emulate_selector(pe)
    pe.close()
    return dict(sha256=digest, kind='static-file-bytes', windows=windows,
                calls=calls, capture_calls=capture_calls, strings=strings,
                selector_experiments=selector_experiments,
                direct_factory_report_call_present=any(i['operands'] in ('0x4ca430', '0x64dea0') for i in calls),
                limitations=['Selector uses actual bytes with writer calls stubbed; not live gameplay.',
                             'Direct calls only; indirect targets and callee bodies not resolved.',
                             'No live execution, no proof of incident configuration or first desync cause.'])


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', default='gamemd.exe')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.exe)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
    print(json.dumps(dict(output=str(args.output), calls=len(result['calls']),
                          direct_factory_report_call_present=result['direct_factory_report_call_present'],
                          strings=result['strings'])))
