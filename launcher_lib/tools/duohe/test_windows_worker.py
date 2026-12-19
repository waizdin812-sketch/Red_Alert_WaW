"""PE checks and actual x86 execution; not a Windows loader/runtime test."""
from pathlib import Path
import struct
import random
import ctypes
import pefile
import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_EIP
from test_sync_snapshot import OriginalEngine, as_native, Snapshot

HERE = Path(__file__).resolve().parent


def test_windows_exports_and_self_contained_runtime(windows_dll):
    pe = windows_dll
    assert pe.FILE_HEADER.Machine == 0x14c
    exports = {x.name.decode() for x in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    assert {'sync_initialize', 'sync_shutdown', 'sync_compute', 'sync_workers_used',
            'sync_contribution'} <= exports
    dependencies = {e.dll.decode().lower() for e in pe.DIRECTORY_ENTRY_IMPORT}
    assert not any(n in dependencies for n in ['libc++.dll', 'libwinpthread-1.dll', 'libunwind.dll'])


def test_syringe_registration_is_scoped_to_verified_prefix(windows_dll):
    pe = windows_dll
    exports = {x.name.decode(): x.address for x in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    assert 'DuoheSyncPrefix' in exports
    assert 'SyringeHandshake' in exports
    sections = [s for s in pe.sections if s.Name.rstrip(b'\0') == b'.syhks00']
    assert len(sections) == 1
    hook, length, name, reserved = struct.unpack_from('<IIII', sections[0].get_data())
    assert (hook, length, reserved) == (0x64DAC8, 6, 0)
    assert pe.get_string_at_rva(name - pe.OPTIONAL_HEADER.ImageBase) == b'DuoheSyncPrefix'
    assert not any(sections[0].get_data()[16:])


def test_handshake_accepts_other_executables_with_valid_registration(windows_dll):
    pe = windows_dll
    exports = {x.name.decode(): x.address for x in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    base = pe.OPTIONAL_HEADER.ImageBase
    uc.mem_map(base, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
    for section in pe.sections:
        uc.mem_write(base + section.VirtualAddress, section.get_data())
    uc.mem_map(0x2000000, 0x10000)
    for size, hooks, length, timestamp, crc, expected in [
        (32, 1, 6479872, 1004491854, 0x5E0BB5BF, 0),
        (32, 1, 6479872, 1004491854, 0x5E0BB5BE, 0),
        (32, 1, 6479871, 0, 0x5E0BB5BF, 0),
        (32, 2, 6479872, 1004491854, 0x5E0BB5BF, 1),
        (0, 1, 6479872, 1004491854, 0x5E0BB5BF, 0x80070057),
    ]:
        uc.mem_write(0x2001000, struct.pack('<8I', size, hooks, 0, length, timestamp, crc, 0, 0))
        uc.mem_write(0x2008000, struct.pack('<II', 0x200F000, 0x2001000))
        uc.reg_write(UC_X86_REG_ESP, 0x2008000)
        uc.emu_start(base + exports['SyringeHandshake'], 0x200F000, count=1000)
        assert uc.reg_read(UC_X86_REG_EAX) == expected


def test_disabled_adapter_preserves_original_branches_and_registers(windows_dll):
    pe = windows_dll
    exports = {x.name.decode(): x.address for x in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    base = pe.OPTIONAL_HEADER.ImageBase
    uc.mem_map(base, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
    for section in pe.sections:
        uc.mem_write(base + section.VirtualAddress, section.get_data())
    uc.mem_map(0x2000000, 0x10000)
    entry = next(x.address for e in pe.DIRECTORY_ENTRY_IMPORT for x in e.imports
                 if x.name == b'GetModuleHandleW')
    uc.mem_write(entry, struct.pack('<I', 0x200E000))
    def wrong_host(uc, address, size, user):
        if address != 0x200E000:
            return
        stack = uc.reg_read(UC_X86_REG_ESP)
        ret = struct.unpack('<I', uc.mem_read(stack, 4))[0]
        uc.reg_write(UC_X86_REG_EAX, 0)
        uc.reg_write(UC_X86_REG_ESP, stack + 8)
        uc.reg_write(UC_X86_REG_EIP, ret)
    uc.hook_add(UC_HOOK_CODE, wrong_host)
    for count, expected in [(0, 0x64DB57), (17, 0x64DACE), (0xFFFFFFFF, 0x64DB57)]:
        registers = struct.pack('<10I', 0x64DAC8, 0x246, 1, 2, 3, 4, 5, 6, count, 0)
        uc.mem_write(0x2001000, registers)
        uc.mem_write(0x2008000, struct.pack('<II', 0x200F000, 0x2001000))
        uc.reg_write(UC_X86_REG_ESP, 0x2008000)
        uc.emu_start(base + exports['DuoheSyncPrefix'], 0x200F000, count=10000)
        assert uc.reg_read(UC_X86_REG_EAX) == expected
        assert bytes(uc.mem_read(0x2001000, 40)) == registers


def test_windows_x86_kernel_matches_original_game(windows_dll):
    pe = windows_dll
    exports = {x.name.decode(): x.address for x in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    assert 'sync_contribution' in exports, 'Export pure kernel for x86 differential validation'
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    base = pe.OPTIONAL_HEADER.ImageBase
    uc.mem_map(base, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
    for section in pe.sections:
        uc.mem_write(base + section.VirtualAddress, section.get_data())
    uc.mem_map(0x2000000, 0x10000)
    original = OriginalEngine()
    rng = random.Random(3595901)
    for index in range(200):
        face = (rng.getrandbits(32), rng.getrandbits(32), rng.choice([-1, 50, 120]),
                0, rng.choice([0, 1, 3, 500]), rng.choice([0, 1, 127, 32768, 65535]))
        turret = (rng.getrandbits(32), rng.getrandbits(32), -1, 0, 11, 3)
        item = (rng.randint(-2147483648, 2147483647),
                rng.randint(-2147483648, 2147483647), face, turret)
        groups = [[], [], []]
        groups[index % 3] = [item]
        rows = as_native(groups)
        uc.mem_write(0x2001000, bytes(rows))
        uc.mem_write(0x2008000, struct.pack('<III', 0x200F000, 0x2001000, 100))
        uc.reg_write(UC_X86_REG_ESP, 0x2008000)
        uc.emu_start(base + exports['sync_contribution'], 0x200F000, count=10000)
        assert uc.reg_read(UC_X86_REG_EAX) == original.sync_prefix(groups, 100)
        assert uc.reg_read(UC_X86_REG_ESP) == 0x2008004


@pytest.mark.parametrize("mask, expected_lanes", [(0, 0), (8, 0), (0x81, 2), (0xff, 4)])
def test_enabled_adapter_snapshot_and_commit_matches_original(windows_dll, mask, expected_lanes):
    # Exercise real compiled adapter. Only OS/allocator/worker boundary calls
    # are replaced; the worker kernel and real threads have separate tests.
    pe = windows_dll
    exports = {x.name.decode(): x.address for x in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    original = OriginalEngine()
    uc = original.uc
    base = pe.OPTIONAL_HEADER.ImageBase
    uc.mem_map(base, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
    for section in pe.sections:
        uc.mem_write(base + section.VirtualAddress, section.get_data())
    uc.mem_map(0x4000000, 0x1000000)
    symbols = {}
    for entry in pe.DIRECTORY_ENTRY_IMPORT:
        for imp in entry.imports:
            stub = 0x4001000 + len(symbols) * 16
            symbols[stub] = imp.name.decode() if imp.name else str(imp.ordinal)
            uc.mem_write(imp.address, struct.pack('<I', stub))
    allocation = [0x4010000]
    recorded = []
    def return_from_call(value, cleanup=0):
        stack = uc.reg_read(UC_X86_REG_ESP)
        ret = struct.unpack('<I', uc.mem_read(stack, 4))[0]
        uc.reg_write(UC_X86_REG_EAX, value)
        uc.reg_write(UC_X86_REG_ESP, stack + 4 + cleanup)
        uc.reg_write(UC_X86_REG_EIP, ret)
    def hook(uc, address, size, user):
        if address == base + exports['sync_compute']:
            args = struct.unpack('<5I', uc.mem_read(uc.reg_read(UC_X86_REG_ESP) + 4, 20))
            pointer, count, frame, workers, output = args
            assert workers == expected_lanes and frame == 100
            data = bytes(uc.mem_read(pointer, count * ctypes.sizeof(Snapshot)))
            recorded.append(data)
            from sync_snapshot import contribution, ordered_reduce
            values = []
            for row in (Snapshot * count).from_buffer_copy(data):
                def face(f): return (f.target, f.initial, f.start, f.unused, f.duration, f.speed)
                values.append(contribution((row.x, row.y, face(row.primary), face(row.secondary)), frame, row.has_secondary))
            uc.mem_write(output, struct.pack('<I', ordered_reduce(values)))
            return_from_call(0)
            return
        name = symbols.get(address)
        if not name:
            return
        stack = uc.reg_read(UC_X86_REG_ESP)
        args = struct.unpack('<6I', uc.mem_read(stack + 4, 24))
        if name == 'GetModuleHandleW':
            return_from_call(0x400000, 4)
        elif name == 'GetCurrentProcess':
            return_from_call(0xffffffff)
        elif name == 'GetProcessAffinityMask':
            uc.mem_write(args[1], struct.pack('<I', mask))
            uc.mem_write(args[2], struct.pack('<I', 0xff))
            return_from_call(int(bool(mask)), 12)
        elif name == 'GetModuleFileNameW':
            path = 'C:\\game\\gamemd.exe'
            uc.mem_write(args[1], (path + '\0').encode('utf-16le'))
            return_from_call(len(path), 12)
        elif name == 'GetPrivateProfileIntW':
            expected = (r'C:\game\duohe.ini' + '\0').encode('utf-16le')
            assert bytes(uc.mem_read(args[3], len(expected))) == expected
            assert args[2] == 0  # no configuration in the package: stay disabled
            return_from_call(1, 16)
        elif name in ('malloc', '_aligned_malloc'):
            pointer = allocation[0]
            allocation[0] += (args[0] + 15) & ~15
            assert allocation[0] < 0x4F00000
            return_from_call(pointer)
        elif name in ('free', '_aligned_free'):
            return_from_call(0)
        elif name == 'memcpy':
            uc.mem_write(args[0], bytes(uc.mem_read(args[1], args[2])))
            return_from_call(args[0])
        elif name == 'memcmp':
            a, b = bytes(uc.mem_read(args[0], args[2])), bytes(uc.mem_read(args[1], args[2]))
            return_from_call(0 if a == b else 1)
        elif name == 'wcsrchr':
            pointer, last = args[0], 0
            while True:
                value = struct.unpack('<H', uc.mem_read(pointer, 2))[0]
                if value == args[1]: last = pointer
                if value == 0: break
                pointer += 2
            return_from_call(last)
        else:
            raise AssertionError('Unimplemented imported boundary: ' + name)
    uc.hook_add(UC_HOOK_CODE, hook)
    face = (12345, 321, -1, 0, 5, 7)
    groups = [[(i * 13, -i * 17, face, face) for i in range(1500)] for _ in range(3)]
    # OriginalEngine reserves only 0x400000 bytes of object memory. Enlarge it
    # for this integration batch, without mapping over the emulated stack.
    uc.mem_map(0x2400000, 0xC00000)
    expected = original.sync_prefix(groups, 100)
    uc.mem_write(0xAC51FC, struct.pack('<I', 0))
    registers = [0x64DAC8, 0x202, 1, 2, 3, 4, 5, 6, 1500, 0]
    uc.mem_write(0x4008000, struct.pack('<10I', *registers))
    uc.mem_write(0x3008000, struct.pack('<II', 0x300F000, 0x4008000))
    uc.reg_write(UC_X86_REG_ESP, 0x3008000)
    uc.emu_start(base + exports['DuoheSyncPrefix'], 0x300F000, count=5000000)
    if not expected_lanes:
        assert uc.reg_read(UC_X86_REG_EAX) == 0x64DACE
        assert not recorded and allocation == [0x4010000]
        assert bytes(uc.mem_read(0x4008000, 40)) == struct.pack('<10I', *registers)
        return
    assert uc.reg_read(UC_X86_REG_EAX) == 0x64DCB3
    assert len(recorded) == 1
    assert len(recorded[0]) == 4500 * ctypes.sizeof(Snapshot)
    assert struct.unpack('<I', uc.mem_read(0xAC51FC, 4))[0] == expected
    registers[-1] = expected
    assert bytes(uc.mem_read(0x4008000, 40)) == struct.pack('<10I', *registers)
