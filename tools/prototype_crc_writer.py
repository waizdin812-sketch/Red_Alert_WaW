"""Synthetic CRC mismatch writer using the generic EXE ring primitive."""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import *
from prototype_factory_ring import payload
from decode_crc_mismatch_ring import decode


def writer_bridge(address, ring_writer):
    # Entry: EAX=event index, EDX=local CRC, ESI=remote CRC.
    # Preserve all registers, derive event fields, then cdecl-call generic writer.
    code = bytearray(b'\x9c\x60\x8b\x0d' + struct.pack('<I', 0xA8ED84))
    code += b'\x89\xd5\x89\xc3'  # EBP=local CRC, EBX=event index
    code += b'\x8d\x3c\x40\x81\xc7' + struct.pack('<I', 0x20008000) + b'\x8b\x17'  # EDI=event; EDX=event frame
    code += b'\x8b\x57\x03'
    # pack sender | type<<8 | delay<<16 into EAX
    code += b'\x0f\xb6\x47\x00\xc1\xe0\x08\x0f\xb6\x4f\x02\x09\xc8\x0f\xb6\x4f\x0d\xc1\xe1\x10\x09\xc8'
    # reverse cdecl args: aux,eventFrame,event,remote,local,kind,frame
    code += b'\x50\x52\x57\x56\x55\x6a\x07\x53'
    code += b'\xff\x15' + struct.pack('<I', 0x20000FF0)
    code += b'\x83\xc4\x1c\x61\x9d\xc3'
    return bytes(code)


def main():
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == '0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba'
    p = pefile.PE(data=raw)
    cases = []
    for event_index, local, remote in ((5, 0x11111111, 0x22222222), (37, 0xFFFFFFFF, 0)):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(0x400000, (p.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
        u.mem_write(0x400000, p.get_memory_mapped_image())
        u.mem_map(0x20000000, 0x30000)
        bridge, writer, header, records, sp = 0x20000000, 0x20001000, 0x20002000, 0x20003000, 0x2002F000
        def w(a, v): u.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF))
        event = 0x20008000 + event_index * 3
        w(event + 3, 0xFFFFFFF0 + event_index)
        u.mem_write(event + 2, bytes((4,)))
        u.mem_write(event, bytes((7,)))
        u.mem_write(event + 0xD, bytes((19,)))
        w(0xA8ED84, 0xABCDEF01)
        u.mem_write(writer, payload(header, records, 8))
        w(0x20000FF0, writer)
        u.mem_write(bridge, writer_bridge(bridge, writer))
        w(sp, 0x2000F000)
        regs = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
        for i, reg in enumerate(regs): u.reg_write(reg, 0x12000000 + i)
        u.reg_write(UC_X86_REG_EAX, event_index); u.reg_write(UC_X86_REG_EDX, local)
        u.reg_write(UC_X86_REG_ESI, remote); u.reg_write(UC_X86_REG_ESP, sp)
        u.reg_write(UC_X86_REG_EFLAGS, 0x603)
        u.emu_start(bridge, 0x2000F000, count=1000)
        assert u.reg_read(UC_X86_REG_EIP) == 0x2000F000
        data = bytearray(76 + 8 * 32)
        struct.pack_into('<8s6I32s', data, 0, b'WAWCRNG\0', 1, 8, 32, 64, 76, len(data), bytes(32))
        struct.pack_into('<III', data, 64, 1, 1, 1)
        data[76:108] = u.mem_read(records, 32)
        print('raw_record', struct.unpack('<8I', bytes(data[76:108])))
        print('header', struct.unpack_from('<III', data, 64), 'crc_tuple', struct.unpack_from('<7I4B', data, 76))
        decoded = decode(bytes(data))
        row = decoded['records'][0]
        assert row['frame'] == 0xABCDEF01 and row['local_crc'] == local and row['remote_crc'] == remote
        assert row['event_address'] == hex(event) and row['event_frame'] == 0xFFFFFFF0 + event_index
        assert (row['sender'], row['event_type'], row['delay']) == (4, 7, 19)
        cases.append(dict(event_index=event_index, passed=True, row=row))
    result = dict(sha256=digest, cases=cases, limitations=[
        'Synthetic bridge and generic writer; no PE or network integration.',
        'Packed sender/type/delay is local schema and must be unpacked by decoder.',
        'No first-mismatch latch, event history, dump trigger or cross-client alignment.'])
    Path('log/re_crc_writer_bridge_20261114.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__': main()
