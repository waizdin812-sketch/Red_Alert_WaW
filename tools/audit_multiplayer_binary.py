"""Read-only binary evidence and isolated replay of launcher EXE patches."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from launcher_lib.core.patch import jumpover_list, fix_rng, ini_auto_loading

def inspect(path, regions):
    data = path.read_bytes()
    pe = pefile.PE(data=data)
    base = pe.OPTIONAL_HEADER.ImageBase
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    result = dict(path=str(path), sha256=hashlib.sha256(data).hexdigest(),
                  size=len(data), image_base=hex(base), sections=[
                      dict(name=s.Name.rstrip(b'\0').decode(), rva=hex(s.VirtualAddress),
                           size=s.Misc_VirtualSize) for s in pe.sections])
    result['disassembly'] = {}
    for name, rva, size in regions:
        result['disassembly'][name] = [
            f'{i.address:08X} {i.bytes.hex()} {i.mnemonic} {i.op_str}'
            for i in decoder.disasm(pe.get_data(rva, size), base+rva)]
    result['player_count_string_offsets'] = [
        hex(i) for i in range(len(data)) if data.startswith(b'PlayerCount\0', i)]
    return result

def main():
    official = Path('D:/GAME/yuri/Yuris Revenge/Game')
    report = {'binaries': []}
    for path, regions in [
        (ROOT/'CnCNet-Spawner-NP2.dll', [('recv',0xB7F0,0x120),
          ('send',0xB910,0x110),('failure',0xBA20,0x50),
          ('checker',0xBE10,0x200),('snapshot',0xC010,0xA0),
          ('key',0xC110,0x70)]),
        (ROOT/'gamemd.exe', [('house_sort',0x287F10,0x1D0)]),
        (ROOT/'.temp/release/gamemd.exe', []),
        (official/'gamemd-spawn.exe', []),
        (official/'CnCNet-Spawner.dll', []),
    ]:
        report['binaries'].append(inspect(path, regions))
    with tempfile.TemporaryDirectory(prefix='waw-patch-audit-') as folder:
        copy = Path(folder)/'gamemd.exe'
        shutil.copyfile(ROOT/'.temp/release/gamemd.exe', copy)
        report['patch_replay'] = []
        for patch in (jumpover_list, fix_rng, ini_auto_loading):
            result = patch.apply(str(copy))
            report['patch_replay'].append(dict(name=patch.NAME, result=result,
                                              verified=patch.is_applied(str(copy))))
            if not result['success']:
                break
        report['replayed_sha256'] = hashlib.sha256(copy.read_bytes()).hexdigest()
        report['replay_matches_current'] = copy.read_bytes() == (ROOT/'gamemd.exe').read_bytes()
    output = ROOT/'doc/multiplayer_binary_evidence.json'
    output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k != 'binaries'}, indent=2))
    print(output)

if __name__ == '__main__':
    main()
