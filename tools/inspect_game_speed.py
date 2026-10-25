"""Read-only shipped-binary evidence for the game-speed investigation."""
import hashlib
import json
from pathlib import Path
import struct

import capstone
import pefile


def inspect(path):
    data = path.read_bytes()
    pe = pefile.PE(data=data)
    base = pe.OPTIONAL_HEADER.ImageBase
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    decoder.detail = True
    decoder.skipdata = True
    def disasm(va, size):
        return [f'{i.address:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str}'
                for i in decoder.disasm(pe.get_data(va-base, size), va)]
    result = dict(path=str(path), sha256=hashlib.sha256(data).hexdigest(),
                  base=hex(base), hooks=[], references={})
    if path.suffix.lower() == '.dll':
        exports = {s.name.decode(): base+s.address for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name}
        for section in pe.sections:
            if section.Name.rstrip(b'\0') != b'.syhks00':
                continue
            for offset in range(section.PointerToRawData,
                                section.PointerToRawData+section.SizeOfRawData,16):
                address, size, ptr = struct.unpack_from('<III',data,offset)
                if not ptr:
                    continue
                name = pe.get_string_at_rva(ptr-base).decode(errors='replace')
                if ('speed' in name.lower() or 0x55e000 <= address < 0x55e500
                        or 0x4e1f00 <= address < 0x4e2500):
                    target = exports.get(name)
                    result['hooks'].append(dict(address=hex(address),size=size,name=name,
                        target=hex(target) if target else None,
                        code=disasm(target,160) if target else []))
        strings = {}
        for value in (b'DisableGameSpeed\0', b'SpeedControl\0'):
            offset = data.find(value)
            if offset >= 0:
                strings[base+pe.get_rva_from_offset(offset)] = value.decode().strip('\0')
        targets = {0xa8eb60:'GameOptions.GameSpeed',0xa8eddc:'SpeedControl',**strings}
    else:
        targets = {0xa8eb60:'GameOptions.GameSpeed',0xa8eddc:'SpeedControl'}
        result['game_ui'] = disasm(0x4e2000,0x230)
        result['sync_delay'] = disasm(0x55e000,0x3c0)
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        for ins in decoder.disasm(section.get_data(),base+section.VirtualAddress):
            if not ins.id:
                continue
            for operand in ins.operands:
                value = (operand.imm if operand.type == capstone.x86.X86_OP_IMM
                         else operand.mem.disp if operand.type == capstone.x86.X86_OP_MEM else None)
                if value in targets:
                    result['references'].setdefault(targets[value],[]).append(
                        dict(address=hex(ins.address),instruction=f'{ins.mnemonic} {ins.op_str}',
                             context=disasm(ins.address,64)))
    return result


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    result = [inspect(root/name) for name in ('CnCNet-Spawner-NP2.dll','gamemd.exe')]
    output = root/'docs/game_speed_binary_evidence.json'
    output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(output)
    for item in result:
        print(item['path'],item['sha256'])
        print('hooks',[(h['name'],h['target']) for h in item['hooks']])
        print('references',{k:len(v) for k,v in item['references'].items()})
