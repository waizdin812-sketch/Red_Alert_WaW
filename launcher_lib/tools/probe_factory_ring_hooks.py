"""Synthetic execution of Factory entry trampolines, with real displaced bytes."""
import hashlib
import argparse
import json
import struct
from pathlib import Path

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP,
    UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_EFLAGS)
from prototype_factory_ring import payload


SITES = (
    (0x4CA5A0, 1, 'restart', '568bf1578b4650'),
    (0x4C9FF0, 2, 'abandon', '83ec0c568bf1'),
    (0x4CA1A0, 3, 'complete', '83ec0c33d2'),
    (0x4CA770, 4, 'destruct', '51568bf1b201'),
)


def relative(op, site, target):
    return op + struct.pack('<i', target - site - len(op) - 4)


def trampoline(address, writer, kind, displaced, continuation, once_dump=None):
    code = bytearray(b'\x9c\x60\x8b\x54\x24\x24')  # save; edx=original return address
    code += b'\x6a\x00\x52\xff\x71\x50\xff\x71\x58\x51'
    code += b'\x68' + struct.pack('<I', kind)
    code += b'\xff\x35' + struct.pack('<I', 0xA8ED84)
    code += relative(b'\xe8', address + len(code), writer)
    code += b'\x83\xc4\x1c'  # discard writer args
    if once_dump is not None:
        dump, flag = once_dump
        # Self-test fixture only: once on this owned simulation-thread entry.
        code += b'\x83\x3d' + struct.pack('<I', flag) + b'\x00\x75\x0f'
        code += b'\xc7\x05' + struct.pack('<II', flag, 1)
        code += relative(b'\xe8', address + len(code), dump)
    code += b'\x61\x9d'  # restore before displaced code
    code += displaced
    code += relative(b'\xe9', address + len(code), continuation)
    return bytes(code)


def restart_exit_trampoline(address, writer):
    # At 4CA611: ESI=Factory; stack=saved EDI, saved ESI, caller return.
    # EAX is raw exit state: only a path that executed RequestProduction has
    # a meaningful request result. Do not label every exit as request success.
    code = bytearray(b'\x9c\x60\x8b\x54\x24\x2c')
    code += b'\x50\x52\xff\x76\x50\xff\x76\x58\x56\x6a\x05'
    code += b'\xff\x35' + struct.pack('<I', 0xA8ED84)
    code += relative(b'\xe8', address + len(code), writer)
    code += b'\x83\xc4\x1c\x61\x9d\x5f\x5e\xc3'
    return bytes(code)


def constructor_exit_trampoline(address, writer):
    # ESI=initialized Factory; original caller return at ESP+20.
    code = bytearray(b'\x9c\x60\x8b\x54\x24\x38')
    code += b'\x6a\x00\x52\xff\x76\x50\xff\x76\x58\x56\x6a\x06'
    code += b'\xff\x35' + struct.pack('<I', 0xA8ED84)
    code += relative(b'\xe8', address + len(code), writer)
    code += b'\x83\xc4\x1c\x61\x9d'
    code += bytes.fromhex('8bc65e5b83c40c')
    code += relative(b'\xe9', address + len(code), 0x4C9A02)
    return bytes(code)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path)
    args = parser.parse_args()
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == '0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba'
    pe = pefile.PE(data=raw)
    mapped = pe.get_memory_mapped_image()
    base, writer, header, records, fac, sp = (0x20000000, 0x20001000,
        0x20002000, 0x20003000, 0x20008000, 0x2001F000)
    candidate_mapped = None
    candidate_digest = None
    candidate_size = 0
    if args.candidate:
        candidate_raw = args.candidate.read_bytes()
        candidate_digest = hashlib.sha256(candidate_raw).hexdigest()
        meta = json.loads(args.candidate.with_suffix(args.candidate.suffix + '.json').read_text(encoding='utf-8'))
        assert meta['candidate_sha256'] == candidate_digest and meta['input_sha256'] == digest
        candidate_pe = pefile.PE(data=candidate_raw)
        candidate_mapped = candidate_pe.get_memory_mapped_image()
        candidate_size = candidate_pe.OPTIONAL_HEADER.SizeOfImage
        writer, header, records = (int(meta[k], 16) for k in ('writer', 'header', 'records'))
    regs = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
            UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
            UC_X86_REG_EFLAGS)
    cases = []
    for site, kind, name, hexbytes in SITES:
        displaced = bytes.fromhex(hexbytes)
        assert pe.get_data(site - 0x400000, len(displaced)) == displaced
        for obj, count, flags in ((0, 0, 0x202), (0x12340000, 7, 0x603), (0, 512, 0x246)):
            snapshots = []
            for patched in (False, True):
                u = Uc(UC_ARCH_X86, UC_MODE_32)
                loaded = candidate_mapped if patched and candidate_mapped is not None else mapped
                image_size = candidate_size if patched and candidate_mapped is not None else pe.OPTIONAL_HEADER.SizeOfImage
                u.mem_map(0x400000, (max(len(loaded), image_size) + 4095) & ~4095)
                u.mem_write(0x400000, loaded)
                u.mem_map(base, 0x20000)
                def w(a, v): u.mem_write(a, struct.pack('<I', v))
                w(fac + 0x58, obj)
                w(fac + 0x50, count)
                w(0xA8ED84, 12345)
                u.mem_write(sp - 32, b'\xa5' * 96)
                w(sp, 0x654321)
                for i, reg in enumerate(regs[:-2]): u.reg_write(reg, 0x11000000 + i)
                u.reg_write(UC_X86_REG_ECX, fac)
                u.reg_write(UC_X86_REG_ESP, sp)
                u.reg_write(UC_X86_REG_EFLAGS, flags)
                if patched and candidate_mapped is None:
                    u.mem_write(writer, payload(header, records, 8))
                    u.mem_write(base, trampoline(base, writer, kind, displaced, site + len(displaced)))
                    u.mem_write(site, relative(b'\xe9', site, base) + b'\x90' * (len(displaced) - 5))
                u.emu_start(site, site + len(displaced), count=300)
                assert u.reg_read(UC_X86_REG_EIP) == site + len(displaced)
                current_sp = u.reg_read(UC_X86_REG_ESP)
                # SUB ESP allocates uninitialized locals: their prior contents are
                # outside the ABI contract. Compare saved PUSH values and caller
                # stack separately, without claiming equivalence of stale bytes.
                saved_bytes = {'restart': 8, 'abandon': 4, 'complete': 0, 'destruct': 8}[name]
                snapshots.append(([u.reg_read(r) for r in regs],
                    bytes(u.mem_read(current_sp, saved_bytes)) if saved_bytes else b'',
                    bytes(u.mem_read(sp, 32))))
                if patched:
                    actual = struct.unpack('<8I', bytes(u.mem_read(records, 32)))
                    assert actual == (1, 12345, kind, fac, obj, count, 0x654321, 0)
                    assert bytes(u.mem_read(header, 12)) == struct.pack('<III', 1, 1, 1)
            assert snapshots[0] == snapshots[1], name
            cases.append(dict(name=name, site=hex(site), object=obj, queue=count,
                              flags=flags, continuation_equivalent=True))
    # Exit hook spans the original POP/POP/RET plus two unreachable NOPs.
    # Preserve true return behavior rather than stopping before RET.
    assert pe.get_data(0x4CA611 - 0x400000, 5) == bytes.fromhex('5f5ec39090')
    if candidate_mapped is None or any(h['kind'] == 5 for h in meta['hooks']):
        for result in (0, 3, 0xFFFFFFFF):
            snapshots = []
            for patched in (False, True):
                u = Uc(UC_ARCH_X86, UC_MODE_32)
                loaded = candidate_mapped if patched and candidate_mapped is not None else mapped
                size = candidate_size if patched and candidate_mapped is not None else pe.OPTIONAL_HEADER.SizeOfImage
                u.mem_map(0x400000, (max(len(loaded), size) + 4095) & ~4095)
                u.mem_write(0x400000, loaded)
                u.mem_map(base, 0x20000)
                def w(a, v): u.mem_write(a, struct.pack('<I', v))
                stop = base + 0xF000
                w(sp, 0xDEADBEEF); w(sp + 4, 0xAABBCCDD); w(sp + 8, stop)
                w(fac + 0x50, 2); w(fac + 0x58, 0); w(0xA8ED84, 12345)
                for i, reg in enumerate(regs[:-2]): u.reg_write(reg, 0x11000000 + i)
                u.reg_write(UC_X86_REG_ESI, fac)
                u.reg_write(UC_X86_REG_EAX, result)
                u.reg_write(UC_X86_REG_ESP, sp)
                u.reg_write(UC_X86_REG_EFLAGS, 0x603)
                if patched and candidate_mapped is None:
                    u.mem_write(writer, payload(header, records, 8))
                    u.mem_write(base, restart_exit_trampoline(base, writer))
                    u.mem_write(0x4CA611, relative(b'\xe9', 0x4CA611, base))
                u.emu_start(0x4CA611, stop, count=300)
                assert u.reg_read(UC_X86_REG_EIP) == stop
                snapshots.append([u.reg_read(r) for r in regs])
                if patched:
                    actual = struct.unpack('<8I', bytes(u.mem_read(records, 32)))
                    assert actual == (1, 12345, 5, fac, 0, 2, stop, result)
            assert snapshots[0] == snapshots[1]
            cases.append(dict(name='restart-exit', raw_eax=result, return_equivalent=True))
    out = Path('log/re_factory_ring_candidate_hooks_20261113.json' if args.candidate else 'log/re_factory_ring_hooks_20261113.json')
    out.write_text(json.dumps(dict(sha256=digest, candidate_sha256=candidate_digest, cases=cases,
        limitations=['Candidate mapped from PE when supplied; otherwise synthetic placement. No Windows loader execution.',
                     'Comparison stops after displaced prologue, not full function execution; uninitialized stack locals excluded.',
                     'Valid Factory pointer required; no lifecycle ID or nested/reentrant support.',
                     'No disk flush, event history, NP2-loaded-memory compatibility or multiplayer verification.']), indent=2) + '\n', encoding='utf-8')
    print(out)


if __name__ == '__main__':
    main()
