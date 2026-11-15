"""Read-only instruction evidence for delayed damage attribution in NPSE."""
import argparse
import hashlib
import json
from pathlib import Path

import capstone
import pefile

WINDOWS = {
    'animation_damage': (0x424604, 0x42464C),
    'animation_impact': (0x469C87, 0x469C98),
    'animation_trailer': (0x4242E1, 0x424322),
    'animation_invalidation': (0x425150, 0x4251E7),
    'animation_crc': (0x425410, 0x425448),
    'radiation_create': (0x4691A6, 0x46920B),
    'radiation_weapon_extension': (0xB95000, 0xB95013),
    'radiation_cell_lookup': (0xB94CD0, 0xB94D05),
    'radiation_damage': (0x4DA5F0, 0x4DA63B),
    'radiation_damage_extension': (0xB93248, 0xB9327D),
    'radiation_constructor': (0x65B1E0, 0x65B29A),
    'radiation_load': (0x65B3D0, 0x65B446),
    'radiation_save': (0x65B450, 0x65B467),
    'abstract_serialization': (0x410320, 0x4103DA),
}


def inspect(path):
    raw = Path(path).read_bytes()
    pe = pefile.PE(data=raw)
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    windows = {}
    for name, (start, end) in WINDOWS.items():
        data = pe.get_data(start - pe.OPTIONAL_HEADER.ImageBase, end - start)
        windows[name] = {
            'start': hex(start), 'end_exclusive': hex(end),
            'sha256': hashlib.sha256(data).hexdigest(),
            'instructions': [dict(address=hex(i.address), bytes=i.bytes.hex(),
                                  instruction=i.mnemonic + ' ' + i.op_str)
                             for i in decoder.disasm(data, start)],
        }
    return dict(binary=str(Path(path).resolve()),
                sha256=hashlib.sha256(raw).hexdigest(), windows=windows,
                limitations=['Static instructions only; no live execution or award validation.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, default=Path('gamemd.exe'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = inspect(args.exe)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(output=str(args.output), sha256=result['sha256'],
                          windows=len(result['windows']))))
