import struct
from pathlib import Path

import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX
from unicorn.x86_const import UC_X86_REG_EIP, UC_X86_REG_ESP

from launcher_lib.core.patch import psychic_sensor_line_guard as patch


@pytest.mark.parametrize('pixel,word,continuation', [
    (0x20001000, 1, 0x4C0CD5),
    (0x20001000, 0, 0x4C0CE9),
    (0x20001FFE, 1, 0x4C0CD5),
    (0x20001FFF, None, 0x4C0E17),
    (0x20002000, None, 0x4C0E17),
    (0x20000FFE, None, 0x4C0E17),
])
def test_pixel_compare_and_unlock_path(pixel, word, continuation):
    base = 0xC00000
    buffer = 0x20003000
    stack = 0x20004800
    code, entries = patch.build_payload(base)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    for address, size in [(0x4C0000, 0x1000), (0x87E000, 0x1000),
                          (base, 0x1000), (0x20001000, 0x1000),
                          (buffer, 0x2000)]:
        cpu.mem_map(address, size)
    cpu.mem_write(base, code)
    cpu.mem_write(patch.ABUFFER_POINTER, struct.pack('<I', buffer))
    cpu.mem_write(buffer + 0x18, struct.pack('<II', 0x20001000, 0x20002000))
    if word is not None:
        cpu.mem_write(pixel, struct.pack('<H', word))
    registers = {UC_X86_REG_EAX: pixel, UC_X86_REG_ECX: buffer,
                 UC_X86_REG_EDX: 8, UC_X86_REG_ESP: stack}
    for register, value in registers.items():
        cpu.reg_write(register, value)
    cpu.emu_start(entries['pixel_guard'], continuation, count=100)
    assert cpu.reg_read(UC_X86_REG_EIP) == continuation
    for register, value in registers.items():
        assert cpu.reg_read(register) == value


def test_patch_installation_and_restore(tmp_path):
    image = tmp_path / 'gamemd.exe'
    image.write_bytes((Path(__file__).resolve().parents[1] / 'gamemd.exe').read_bytes())
    result = patch.apply(image)
    assert result['success'], result
    assert patch.is_applied(image)
    installed = image.read_bytes()
    assert patch.apply(image)['patches_applied'] == 0
    assert patch.remove(image)['success']
    assert not patch.is_applied(image)
    assert patch.apply(image)['success']
    assert image.read_bytes() == installed


@pytest.mark.parametrize('locked,readable,pixel,continuation', [
    (False, True, 0x20001000, 0x4C0E20),
    (True, False, 0x20001000, 0x4C0E17),
    (True, True, 0x20002000, 0x4C0E17),
    (True, True, 0x20001000, 0x4C0826),
])
def test_line_entry(locked, readable, pixel, continuation):
    base, stack, buffer = 0xC00000, 0x20004800, 0x20003000
    code, entries = patch.build_payload(base)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    for page in (0x4C0000, 0x7E1000, 0x87E000, base, buffer, 0x20004000):
        cpu.mem_map(page, 0x1000)
    cpu.mem_write(base, code)
    cpu.mem_write(patch.ABUFFER_POINTER, struct.pack('<I', buffer))
    cpu.mem_write(buffer + 0x18, struct.pack('<III', 0x20001000, 0x20002000, 0x1000))
    cpu.mem_write(patch.IS_BAD_READ_PTR_IAT, struct.pack('<I', 0x7E1800))
    # Stdcall result for the two readability checks.
    cpu.mem_write(0x7E1800, b'\xb8' + struct.pack('<I', not readable) + b'\xc2\x08\x00')
    cpu.mem_write(stack + 0x14, struct.pack('<I', pixel))
    destination = 0x20005000 if locked else 0
    cpu.reg_write(UC_X86_REG_ESP, stack)
    cpu.reg_write(UC_X86_REG_EAX, destination)
    cpu.emu_start(entries['line_guard'], continuation, count=200)
    assert cpu.reg_read(UC_X86_REG_EIP) == continuation
    assert cpu.reg_read(UC_X86_REG_ESP) == stack
    assert cpu.reg_read(UC_X86_REG_EAX) == destination
    assert cpu.mem_read(stack + 0x38, 4) == struct.pack('<I', destination)


@pytest.mark.parametrize('before,native,corrected', [
    (0x20001FFE, 0x20002000, 0x20001000),
    (0x20000FFC, 0x20001FFE, 0x20001FFE),
    (0x20001002, 0x20001004, 0x20001004),
])
def test_descending_line_wrap(before, native, corrected):
    base, buffer = 0xC00000, 0x20003000
    code, entries = patch.build_payload(base)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    for page in (0x4C0000, base, buffer):
        cpu.mem_map(page, 0x1000)
    cpu.mem_write(base, code)
    cpu.mem_write(0x4C0D32, patch.HOOKS[0x4C0D32][1])
    cpu.mem_write(buffer + 0x18, struct.pack('<III', 0x20001000, 0x20002000, 0x1000))
    cpu.reg_write(UC_X86_REG_ECX, buffer)
    for entry, expected in [(0x4C0D32, native), (entries['wrap_pixel'], corrected)]:
        cpu.reg_write(UC_X86_REG_EAX, before)
        cpu.emu_start(entry, 0x4C0D3F, count=30)
        assert cpu.reg_read(UC_X86_REG_EIP) == 0x4C0D3F
        assert cpu.reg_read(UC_X86_REG_EAX) == expected
