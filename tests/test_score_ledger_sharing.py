"""Independent launcher recorder and overlay must share score events."""
import struct
from unittest.mock import patch
import pytest
from launcher_lib.utils import score_breakdown_monitor as monitor


@pytest.fixture
def memory():
    data = {}
    def read(handle, address, size):
        return bytes(data.get(address+i, 0) for i in range(size))
    def write(handle, address, value):
        for i, byte in enumerate(value): data[address+i] = byte
    with patch.object(monitor, 'read_mem', read), patch.object(monitor, 'write_mem', write):
        yield read, write


def seed(write):
    hook = monitor.ScoreLedgerHook(1, 0x400000)
    hook.ring = 0x20000000
    for i, spec in enumerate(monitor.PATCHES):
        target = hook.va(spec.rva); cave = 0x21000000+i*256
        write(1, cave, hook._cave_code(spec, target, cave))
        write(1, target, b'\xe9'+monitor.rel32(target+5, cave)+b'\x90'*(len(spec.original)-5))
    return hook


def test_recorder_and_overlay_both_receive_player_and_ai_categories(memory):
    read, write = memory
    recorder = seed(write)
    overlay = monitor.ScoreLedgerHook(2, 0x400000)
    assert overlay._attach_existing()
    assert overlay.ring == recorder.ring
    events = [(1, 0x123400, 0, 200), (2, 0x123400, 200, 700),
              (1, 0x567800, 0, 300), (2, 0x567800, 300, 900)]
    for i, event in enumerate(events):
        write(1, recorder.ring+16+i*16, struct.pack('<IIII', *event))
    write(1, recorder.ring, struct.pack('<I', len(events)))
    assert recorder.poll() == events
    assert overlay.poll() == events
    assert recorder.poll() == []
    # Closing the recorder must not remove hooks or free the overlay buffer.
    recorder.uninstall()
    again = monitor.ScoreLedgerHook(3, 0x400000)
    assert again._attach_existing()
    assert again.poll() == events


def test_unknown_cave_is_rejected_without_modifying_code(memory):
    read, write = memory
    seed(write)
    spec = monitor.PATCHES[0]; target = spec.rva
    old = read(1, target, len(spec.original))
    cave = target+5+struct.unpack('<i', old[1:5])[0]
    write(1, cave+8, b'\xff')
    with pytest.raises(RuntimeError, match='incompatible'):
        monitor.ScoreLedgerHook(2, 0x400000)._attach_existing()
    assert read(1, target, len(old)) == old


def test_late_reader_does_not_replay_overwritten_slots(memory):
    read, write = memory
    hook = seed(write)
    end = hook.SLOTS+7
    write(1, hook.ring, struct.pack('<I', end))
    reader = monitor.ScoreLedgerHook(2, 0x400000)
    assert reader._attach_existing()
    assert reader.read_index == 7
    assert len(reader.poll()) == hook.SLOTS


@pytest.mark.parametrize('spec', monitor.PATCHES, ids=lambda spec: spec.name)
def test_generated_caves_record_category_house_and_delta(spec):
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
    from unicorn import x86_const as regs
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    for address, size in [(0x1000000, 0x1000), (0x2000000, 0x20000),
                          (0x3000000, 0x10000), (0x4000000, 0x10000)]:
        u.mem_map(address, size)
    hook = monitor.ScoreLedgerHook(1, 0x400000)
    hook.ring = 0x2000000
    cave, target, house = 0x1000000, 0x1000800, 0x3000000
    u.mem_write(house+monitor.POINT_TOTAL_OFFSET, struct.pack('<I', 100))
    for name in ('eax', 'ecx', 'ebp', 'esi', 'edi'):
        u.reg_write(getattr(regs, 'UC_X86_REG_'+name.upper()), 0)
    u.reg_write(getattr(regs, 'UC_X86_REG_'+spec.house_reg.upper()), house)
    if spec.new_reg == 'add_ebp':
        u.reg_write(regs.UC_X86_REG_EBP, 200)
    else:
        u.reg_write(getattr(regs, 'UC_X86_REG_'+spec.new_reg.upper()), 300)
    u.reg_write(regs.UC_X86_REG_ESP, 0x4008000)
    u.mem_write(cave, hook._cave_code(spec, target, cave))
    u.emu_start(cave, target+len(spec.original), count=100)
    assert struct.unpack('<IIII', u.mem_read(hook.ring+16, 16)) == (spec.category, house, 100, 300)
    assert struct.unpack('<I', u.mem_read(house+monitor.POINT_TOTAL_OFFSET, 4))[0] == 300
