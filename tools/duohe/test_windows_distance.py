"""Execute the built x86 distance kernel against original game instructions."""
import random
import struct
from pathlib import Path
import pefile
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_FPCW
from test_sync_snapshot import OriginalEngine
from test_distance_worker import original_distance

HERE = Path(__file__).resolve().parent

def test_runtime_reference_relocation_changes_addresses_only():
    from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_EDX
    pe=pefile.PE(str(HERE.parents[1]/'gamemd.exe'))
    engine=OriginalEngine()
    uc=engine.uc
    base=0x5000000
    uc.mem_map(base,(pe.OPTIONAL_HEADER.SizeOfImage+4095)&~4095)
    for section in pe.sections:
        uc.mem_write(base+section.VirtualAddress,section.get_data())
    for address in (0x4CAC46,0x4CAC55,0x4CAC5C,0x4CAC69,0x4CAC9C,0x7C5F15,0x7C5F28):
        target=base+address-0x400000
        value=struct.unpack('<I',uc.mem_read(target,4))[0]
        uc.mem_write(target,struct.pack('<I',value+base-0x400000))
    for control in (0x7F,0x27F,0xE7F,0xF7F):
        for xyz in ((0,0,0),(3,4,0),(17,-41,999),(-2147483648,)*3):
            expected=original_distance(engine,xyz,control)
            uc.mem_write(0x3008000,struct.pack('<I',0x300F000))
            uc.reg_write(UC_X86_REG_ESP,0x3008000)
            uc.reg_write(UC_X86_REG_ECX,0x2000000)
            uc.reg_write(UC_X86_REG_FPCW,control)
            uc.emu_start(base+0x1C380,0x300F000,count=1000)
            assert (uc.reg_read(UC_X86_REG_EAX),uc.reg_read(UC_X86_REG_EDX))==expected

def test_compiled_distance_matches_original_and_preserves_control():
    path = HERE / 'build/duohe_distance_candidate.dll'
    assert path.exists(), 'Windows distance candidate has not been built'
    pe = pefile.PE(str(path))
    exports = {x.name.decode(): x.address for x in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    assert {'distance_one', 'distance_batch', 'distance_shutdown', 'distance_workers_used'} <= exports.keys()
    assert pe.FILE_HEADER.Machine == 0x14C
    assert {e.dll.decode().lower() for e in pe.DIRECTORY_ENTRY_IMPORT} <= {'kernel32.dll', 'msvcrt.dll'}
    engine = OriginalEngine()
    reference = OriginalEngine()
    uc = engine.uc
    base = pe.OPTIONAL_HEADER.ImageBase
    uc.mem_map(base, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
    for section in pe.sections:
        uc.mem_write(base + section.VirtualAddress, section.get_data())
    rng = random.Random(489470)
    cases = [(0,0,0), (3,4,0), (1,1,1), (-2147483648,)*3]
    cases += [tuple(rng.randint(-2147483648,2147483647) for _ in range(3)) for _ in range(100)]
    for control in (0x7F,0x47F,0x87F,0xC7F,0x27F,0x67F,0xA7F,0xE7F,0x37F,0x77F,0xB7F,0xF7F):
        for xyz in cases:
            expected = original_distance(reference, xyz, control)
            uc.mem_write(0x2000000, struct.pack('<iii', *xyz))
            uc.mem_write(0x3008000, struct.pack('<6I', 0x300F000,0x2000000,control,0x8650BC,0x2000100,0))
            uc.reg_write(UC_X86_REG_ESP, 0x3008000)
            uc.reg_write(UC_X86_REG_FPCW, 0x37F)
            uc.emu_start(base + exports['distance_one'],0x300F000,count=10000)
            assert uc.reg_read(UC_X86_REG_EAX) == 0
            assert struct.unpack('<II', uc.mem_read(0x2000100,8)) == expected, (xyz,hex(control))
            assert uc.reg_read(UC_X86_REG_ESP) == 0x3008004
            assert uc.reg_read(UC_X86_REG_FPCW) == 0x37F
