"""Fingerprint NP2 and export its indirect writes to the game sync-debug flag."""
import hashlib
import json
from pathlib import Path

import capstone
import pefile


def audit(path):
    raw = Path(path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != 'a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a':
        raise ValueError('Unsupported DLL')
    pe = pefile.PE(data=raw)
    base = pe.OPTIONAL_HEADER.ImageBase
    pointer = int.from_bytes(pe.get_data(0x32018, 4), 'little')
    assert pointer == 0xB04880
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    windows = {}
    for name, start, end in [('settings_export', 0x1A20, 0x1A39),
                             ('set_debug_true', 0x1560, 0x159D),
                             ('clear_debug_conditionally', 0xA68E, 0xA6B4),
                             ('read_mpdebug', 0x18A8, 0x18C1),
                             ('read_quickmatch', 0x6D7F, 0x6D9E)]:
        instructions = list(decoder.disasm(pe.get_data(start, end-start), base+start))
        cursor = base + start
        for ins in instructions:
            assert ins.address == cursor
            cursor += ins.size
        assert cursor == base + end
        windows[name] = [dict(va=hex(i.address), rva=hex(i.address-base),
                              bytes=i.bytes.hex(), instruction=i.mnemonic+' '+i.op_str)
                         for i in instructions]
    strings = {hex(rva): pe.get_data(rva, 80).split(b'\0')[0].decode('ascii')
               for rva in (0x25348, 0x25394, 0x26F88, 0x26B7C)}
    assert strings['0x25394'] == 'MPDEBUG'
    assert strings['0x26f88'] == 'QuickMatch'
    result = dict(dll_sha256=digest, image_base=hex(base), kind='static-file-bytes',
                  config_strings=strings,
                  pointer_rva='0x32018', pointer_value=hex(pointer), windows=windows,
                  observations=['At RVA 0x1595 load pointer, RVA 0x159A write byte 1.',
                                'At RVA 0xA6A7 load pointer, RVA 0xA6AC write byte 0.',
                                'True branch guarded by config byte +4; clear branch by config byte +0x972.'],
                  limitations=['Read helper is called with section/key/default; parsing semantics not emulated.',
                               'No runtime flag observation, incident branch trace, or first-desync cause.'])
    pe.close()
    return result


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dll', default='CnCNet-Spawner-NP2.dll')
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    result = audit(args.dll)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
    print(json.dumps(dict(output=str(args.output), pointer_value=result['pointer_value'],
                          windows=list(result['windows']))))
